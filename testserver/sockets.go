package main

import (
	"bufio"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

// Frame types, with the bit that says that the message ends here.
const (
	textPart  = 0x01
	text      = 0x81
	lastPart  = 0x80
	wholeData = 0x82
	goodbye   = 0x88
	ping      = 0x89
	pong      = 0x8A
	unknown   = 0x83
	maxSocket = 64 << 20
)

// openSockets counts the connections that addSockets has open now, by their ?name=, so that tests don't count each other's.
var openSockets sync.Map

func countOf(r *http.Request) *atomic.Int64 {
	count, _ := openSockets.LoadOrStore(r.URL.Query().Get("name"), new(atomic.Int64))
	return count.(*atomic.Int64)
}

// addSockets adds WebSocket servers that go-httpbin doesn't offer: fast, silent, closing and broken ones. For an echo, use
// go-httpbin's /websocket/echo.
func addSockets(mux *http.ServeMux) {
	mux.HandleFunc("GET /vectra/ws/open", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, countOf(r).Load()) })
	mux.HandleFunc("GET /vectra/ws/headers", socket(func(c *socketConn, r *http.Request) {
		seen, _ := json.Marshal(map[string]any{"host": r.Host, "uri": r.RequestURI, "headers": r.Header})
		c.send(text, seen)
		c.read()
	}))
	mux.HandleFunc("GET /vectra/ws/flood", socket(func(c *socketConn, r *http.Request) {
		count := number(r, "count")
		for i := range count {
			if c.send(text, fmt.Appendf(nil, `{"message":%d}`, i)) != nil {
				return
			}
		}
		c.out.Flush()
		c.read()
	}))
	mux.HandleFunc("GET /vectra/ws/large", socket(func(c *socketConn, r *http.Request) {
		c.send(wholeData, make([]byte, min(number(r, "size"), maxSocket)))
		c.read()
	}))
	mux.HandleFunc("GET /vectra/ws/close", socket(func(c *socketConn, r *http.Request) {
		c.send(text, []byte("almost done"))
		c.send(goodbye, append(binary.BigEndian.AppendUint16(nil, uint16(number(r, "code"))), r.URL.Query().Get("reason")...))
		c.read()
	}))
	mux.HandleFunc("GET /vectra/ws/cut", socket(func(c *socketConn, _ *http.Request) {
		c.send(text, []byte("whole"))
		c.out.Write([]byte{text, 100, 'h', 'a', 'l', 'f'})
	}))
	mux.HandleFunc("GET /vectra/ws/broken", socket(func(c *socketConn, _ *http.Request) {
		c.send(unknown, []byte("?"))
		kind, content := c.read()
		// Kept, so that a test can ask how the client reacted.
		lastReaction.Store(fmt.Sprintf("%x %x", kind, content))
	}))
	mux.HandleFunc("GET /vectra/ws/reaction", func(w http.ResponseWriter, _ *http.Request) { fmt.Fprint(w, lastReaction.Load()) })
	mux.HandleFunc("GET /vectra/ws/ping", socket(func(c *socketConn, _ *http.Request) {
		c.send(textPart, []byte("pong was "))
		c.send(ping, []byte("beat"))
		kind, content := c.read()
		c.send(lastPart, fmt.Appendf(nil, "%x %s", kind, content))
		c.read()
	}))
	// Never reads, so what the client sends has nowhere to go.
	mux.HandleFunc("GET /vectra/ws/deaf", socket(func(c *socketConn, _ *http.Request) {
		c.out.Flush()
		time.Sleep(20 * time.Second)
	}))
	mux.HandleFunc("GET /vectra/ws/wrong-key", sendRaw("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"+
		"Connection: Upgrade\r\nSec-WebSocket-Accept: AAAAAAAAAAAAAAAAAAAAAAAAAAA=\r\n\r\n"))
}

var lastReaction atomic.Value

type socketConn struct {
	conn net.Conn
	in   *bufio.Reader
	out  *bufio.Writer
}

// socket answers the handshake, runs serve, and closes the connection when it returns.
func socket(serve func(*socketConn, *http.Request)) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Sec-WebSocket-Version") != "13" {
			http.Error(w, "this endpoint needs a WebSocket", http.StatusUpgradeRequired)
			return
		}
		conn, rw, err := http.NewResponseController(w).Hijack()
		if err != nil {
			http.Error(w, "this endpoint needs HTTP/1.1", http.StatusHTTPVersionNotSupported)
			return
		}
		defer conn.Close()
		countOf(r).Add(1)
		defer countOf(r).Add(-1)
		sum := sha1.Sum([]byte(r.Header.Get("Sec-WebSocket-Key") + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"))
		fmt.Fprintf(rw, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n",
			base64.StdEncoding.EncodeToString(sum[:]))
		c := &socketConn{conn, rw.Reader, rw.Writer}
		serve(c, r)
		c.out.Flush()
	}
}

func (c *socketConn) send(kind byte, content []byte) error {
	head := []byte{kind}
	switch n := len(content); {
	case n < 126:
		head = append(head, byte(n))
	case n < 1<<16:
		head = binary.BigEndian.AppendUint16(append(head, 126), uint16(n))
	default:
		head = binary.BigEndian.AppendUint64(append(head, 127), uint64(n))
	}
	c.out.Write(head)
	_, err := c.out.Write(content)
	return err
}

// read sends what waits, then returns the client's next frame. Its kind is 0 when the client is gone, or didn't mask the frame.
func (c *socketConn) read() (byte, []byte) {
	c.out.Flush()
	var head [2]byte
	if _, err := io.ReadFull(c.in, head[:]); err != nil || head[1]&0x80 == 0 {
		return 0, nil
	}
	size := uint64(head[1] & 0x7F)
	if size > 125 {
		return 0, nil // No test sends more to these endpoints.
	}
	var mask [4]byte
	content := make([]byte, size)
	if _, err := io.ReadFull(c.in, mask[:]); err != nil {
		return 0, nil
	}
	if _, err := io.ReadFull(c.in, content); err != nil {
		return 0, nil
	}
	for i := range content {
		content[i] ^= mask[i%4]
	}
	return head[0], content
}

func number(r *http.Request, name string) int {
	n, _ := strconv.Atoi(r.URL.Query().Get(name))
	return n
}
