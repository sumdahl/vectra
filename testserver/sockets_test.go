package main

import (
	"bufio"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"testing"
)

func TestSocketAnswersTheHandshakeAndTalks(t *testing.T) {
	at, _ := startTest(t)
	conn, err := net.Dial("tcp", strings.TrimPrefix(at.HTTP, "http://"))
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	// The key and the answer are the example in RFC 6455, section 1.3.
	fmt.Fprint(conn, "GET /vectra/ws/close?code=4001&reason=bye HTTP/1.1\r\nHost: a.test\r\nUpgrade: websocket\r\n"+
		"Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n")
	in := bufio.NewReader(conn)
	res, err := http.ReadResponse(in, nil)
	if err != nil {
		t.Fatal(err)
	}
	if got := res.Header.Get("Sec-WebSocket-Accept"); res.StatusCode != 101 || got != "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=" {
		t.Fatalf("status %d, accept %q", res.StatusCode, got)
	}
	want := "\x81\x0balmost done\x88\x05\x0f\xa1bye"
	got := make([]byte, len(want))
	if _, err := io.ReadFull(in, got); err != nil || string(got) != want {
		t.Fatalf("got %q, %v", got, err)
	}
}
