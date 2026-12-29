package main

import (
	"io"
	"net/http"
	"strings"
	"testing"
	"time"
)

func TestSendsEventsWithEachLineEnd(t *testing.T) {
	at, client := startTest(t)
	for name, end := range map[string]string{"lf": "\n", "cr": "\r", "crlf": "\r\n"} {
		res, body := get(t, client, at.HTTP+"/vectra/events?count=2&bytes=1&end="+name)
		if got := res.Header.Get("Content-Type"); !strings.HasPrefix(got, "text/event-stream") {
			t.Errorf("the type is %q", got)
		}
		if want := "event: tick\nid: 2\ndata: {\"n\": 2,\ndata: \"pad\": \"\"}\n\n"; !strings.HasSuffix(string(body), strings.ReplaceAll(want, "\n", end)) {
			t.Errorf("%s: got %q", name, body)
		}
	}
}

func TestStreamsBreakAsTheySay(t *testing.T) {
	at, client := startTest(t)
	for _, path := range []string{"cut", "broken"} {
		res, err := client.Get(at.HTTP + "/vectra/events/" + path)
		if err != nil {
			t.Fatal(err)
		}
		body, err := io.ReadAll(res.Body)
		res.Body.Close()
		if err == nil || !strings.HasPrefix(string(body), "data: one\n\n") {
			t.Errorf("%s: got %q and the error %v", path, body, err)
		}
	}
}

func TestCountsOpenStreams(t *testing.T) {
	at, client := startTest(t)
	res, err := client.Get(at.HTTP + "/vectra/events?count=0&every=1&name=a")
	if err != nil {
		t.Fatal(err)
	}
	if _, body := get(t, client, at.HTTP+"/vectra/events/open?name=a"); string(body) != "1" {
		t.Errorf("%s streams are open", body)
	}
	res.Body.Close()
	for range 200 {
		if _, body := get(t, client, at.HTTP+"/vectra/events/open?name=a"); string(body) == "0" {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
	t.Error("the stream is still open")
}

func TestStreamsSpeaksHTTP2WithoutTLS(t *testing.T) {
	at, _ := startTest(t)
	protocols := new(http.Protocols)
	protocols.SetUnencryptedHTTP2(true)
	transport := &http.Transport{Protocols: protocols}
	defer transport.CloseIdleConnections()
	res, err := (&http.Client{Transport: transport}).Post(at.Streams+"/vectra.test.Streams/Broken", "application/grpc", nil)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	body, err := io.ReadAll(res.Body)
	if err != nil || res.Trailer.Get("Grpc-Status") != "0" || string(body[:10]) != "\x00\x00\x00\x00\x05\n\x03one" || body[10] != 1 {
		t.Errorf("got %q, the trailers %v and the error %v", body, res.Trailer, err)
	}
}
