package main

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"time"
)

// openStreams counts the event streams that are running, by their ?name=.
type openStreams struct {
	sync.Mutex
	count map[string]int
}

func (o *openStreams) add(name string, n int) {
	o.Lock()
	defer o.Unlock()
	o.count[name] += n
}

// addEvents adds streams of server-sent events: normal, endless, cut and broken ones.
func addEvents(mux *http.ServeMux) {
	open := &openStreams{count: map[string]int{}}
	mux.HandleFunc("/vectra/events", func(w http.ResponseWriter, r *http.Request) {
		name := r.URL.Query().Get("name")
		open.add(name, 1)
		defer open.add(name, -1)
		sendEvents(w, r)
	})
	mux.HandleFunc("GET /vectra/events/open", func(w http.ResponseWriter, r *http.Request) {
		open.Lock()
		defer open.Unlock()
		fmt.Fprint(w, open.count[r.URL.Query().Get("name")])
	})
	mux.HandleFunc("GET /vectra/events/cut", func(w http.ResponseWriter, _ *http.Request) {
		startEvents(w)
		io.WriteString(w, "data: one\n\ndata: two\n\ndata: thr")
		http.NewResponseController(w).Flush()
		panic(http.ErrAbortHandler)
	})
	const head = "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n"
	mux.HandleFunc("GET /vectra/events/broken", sendRaw(head+"b\r\ndata: one\n\n\r\nthis is no chunk\r\n"))
	// It gives back the token that it got, one half in each event.
	mux.HandleFunc("GET /vectra/events/split", func(w http.ResponseWriter, r *http.Request) {
		value := strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")
		if given := r.URL.Query().Get("value"); given != "" {
			value = given
		}
		letters := []rune(value)
		startEvents(w)
		for _, half := range []string{string(letters[:len(letters)/2]), string(letters[len(letters)/2:])} {
			delta, _ := json.Marshal(map[string]string{"delta": half}) // Text always works.
			fmt.Fprintf(w, "data: %s\n\n", delta)
		}
		io.WriteString(w, "data: end\n\n")
		if r.URL.Query().Get("open") != "" {
			http.NewResponseController(w).Flush()
			<-r.Context().Done()
		}
	})
}

func startEvents(w http.ResponseWriter) {
	w.Header().Set("Content-Type", "text/event-stream; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
}

// sendEvents sends ?count= events, or events without end when it is 0. It waits ?every= milliseconds between them. ?end= is cr, lf or
// crlf, and ?size= is the length of each event's data. With ?bytes=1 each byte goes out alone.
func sendEvents(w http.ResponseWriter, r *http.Request) {
	query := r.URL.Query()
	number := func(name string, usual int) int {
		if n, err := strconv.Atoi(query.Get(name)); err == nil {
			return n
		}
		return usual
	}
	count, every := number("count", 3), time.Duration(number("every", 0))*time.Millisecond
	pad := strings.Repeat("x", min(max(number("size", 0), 0), 8<<20))
	end := map[string]string{"cr": "\r", "crlf": "\r\n"}[query.Get("end")]
	if end == "" {
		end = "\n"
	}
	startEvents(w)
	http.SetCookie(w, &http.Cookie{Name: "stream", Value: "yes", Path: "/"})
	flush := http.NewResponseController(w).Flush
	write := func(text string) bool {
		text = strings.ReplaceAll(text, "\n", end)
		if query.Get("bytes") == "" {
			_, err := io.WriteString(w, text)
			return err == nil && (count == 0 && every == 0 || flush() == nil)
		}
		for i := range len(text) {
			if _, err := io.WriteString(w, text[i:i+1]); err != nil || flush() != nil {
				return false
			}
		}
		return true
	}
	if !write(": a comment\nretry: 5000\n\n") {
		return
	}
	for i := 1; count == 0 || i <= count; i++ {
		if !write(fmt.Sprintf("event: tick\nid: %d\ndata: {\"n\": %d,\ndata: \"pad\": \"%s\"}\n\n", i, i, pad)) {
			return
		}
		if every > 0 {
			select {
			case <-r.Context().Done():
				return
			case <-time.After(every):
			}
		}
	}
}

// newStreamsHandler answers gRPC calls to vectra.test.Streams in ways that gRPC's own server can't. Every message is
// `message Item { string text = 1; }`.
func newStreamsHandler() http.Handler {
	mux := http.NewServeMux()
	call := func(name string, answer func(w http.ResponseWriter, r *http.Request)) {
		mux.HandleFunc("POST /vectra.test.Streams/"+name, func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/grpc")
			w.Header().Set("Trailer", "Grpc-Status")
			answer(w, r)
		})
	}
	call("Endless", func(w http.ResponseWriter, _ *http.Request) {
		for i := 1; ; i++ {
			if _, err := w.Write(item(strconv.Itoa(i))); err != nil {
				return
			}
		}
	})
	call("Cut", func(w http.ResponseWriter, _ *http.Request) {
		w.Write(item("one"))
		w.Write(item("two")[:4])
		http.NewResponseController(w).Flush()
		panic(http.ErrAbortHandler)
	})
	// The second message says that it is compressed.
	call("Broken", func(w http.ResponseWriter, _ *http.Request) {
		bad := item("two")
		bad[0] = 1
		w.Write(append(item("one"), bad...))
		w.Header().Set("Grpc-Status", "0")
	})
	return mux
}

func item(text string) []byte {
	out := binary.BigEndian.AppendUint32([]byte{0}, uint32(len(text)+2))
	return append(append(out, 10, byte(len(text))), text...)
}
