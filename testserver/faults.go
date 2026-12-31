package main

import (
	"bufio"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"time"
)

const maxJSONSize = 100 << 20

// addFaults adds what go-httpbin doesn't offer: broken, stalled and very large responses.
func addFaults(mux *http.ServeMux) {
	mux.HandleFunc("GET /vectra/stall/headers", func(_ http.ResponseWriter, r *http.Request) {
		<-r.Context().Done()
	})
	mux.HandleFunc("GET /vectra/stall/body", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Length", "100")
		io.WriteString(w, "partial")
		http.NewResponseController(w).Flush()
		<-r.Context().Done()
	})
	mux.HandleFunc("GET /vectra/close", sendRaw(""))
	mux.HandleFunc("/vectra/close/second", closeSecond())
	mux.HandleFunc("/vectra/close/idle", closeIdle)
	mux.HandleFunc("GET /vectra/hang", hangAfter())
	mux.HandleFunc("GET /vectra/cut", sendRaw("HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\npartial"))
	mux.HandleFunc("GET /vectra/malformed", sendRaw("this is not HTTP\r\n\r\n"))
	mux.HandleFunc("GET /vectra/duplicate-headers", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Add("X-Twice", "first")
		w.Header().Add("X-Twice", "second")
	})
	mux.HandleFunc("GET /vectra/json", sendJSON)
}

// sendRaw writes response to the connection as it is, then closes it.
// It needs HTTP/1.1, because HTTP/2 connections can't be taken over.
func sendRaw(response string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		conn, _, err := http.NewResponseController(w).Hijack()
		if err != nil {
			http.Error(w, "this endpoint needs HTTP/1.1", http.StatusHTTPVersionNotSupported)
			return
		}
		defer conn.Close()
		io.WriteString(conn, response)
	}
}

// closeSecond answers the first request on each connection with how many
// requests came for ?name=, and closes at the second one without an answer.
func closeSecond() http.HandlerFunc {
	var lock sync.Mutex
	counts, answered := map[string]int{}, map[string]bool{}
	closeNow := sendRaw("")
	return func(w http.ResponseWriter, r *http.Request) {
		io.Copy(io.Discard, r.Body)
		lock.Lock()
		name := r.URL.Query().Get("name")
		counts[name]++
		count, second := counts[name], answered[r.RemoteAddr]
		if second {
			delete(answered, r.RemoteAddr) // A later connection can have the same port.
		} else {
			answered[r.RemoteAddr] = true
		}
		lock.Unlock()
		if second {
			closeNow(w, r)
			return
		}
		fmt.Fprint(w, count)
	}
}

// hangAfter answers the first ?after= requests for ?name= after 5 ms, and no later one.
func hangAfter() http.HandlerFunc {
	var lock sync.Mutex
	counts := map[string]int{}
	return func(w http.ResponseWriter, r *http.Request) {
		after, _ := strconv.Atoi(r.URL.Query().Get("after"))
		name := r.URL.Query().Get("name")
		lock.Lock()
		counts[name]++
		count := counts[name]
		lock.Unlock()
		if count > after {
			<-r.Context().Done()
			return
		}
		time.Sleep(5 * time.Millisecond)
		fmt.Fprint(w, count)
	}
}

// closeIdle answers, and closes the connection a moment later without having
// said so, as servers do with connections that nobody uses.
func closeIdle(w http.ResponseWriter, r *http.Request) {
	io.Copy(io.Discard, r.Body)
	conn, _, err := http.NewResponseController(w).Hijack()
	if err != nil {
		http.Error(w, "this endpoint needs HTTP/1.1", http.StatusHTTPVersionNotSupported)
		return
	}
	defer conn.Close()
	io.WriteString(conn, "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
	time.Sleep(20 * time.Millisecond)
}

// sendJSON sends a valid JSON document of exactly ?size= bytes. It has many
// lines, or a single one with ?line=single.
func sendJSON(w http.ResponseWriter, r *http.Request) {
	const head, tail, end = `{"items":[`, `],"pad":"`, `"}`
	const item = `{"id":%d,"name":"item","price":12.50,"ok":true,"none":null}`
	const firstID = 10_000_000 // Every id has 8 digits, so every item has the same length.
	separator := ",\n  "
	if r.URL.Query().Get("line") == "single" {
		separator = ","
	}
	first := fmt.Sprintf(item, firstID)
	size, err := strconv.Atoi(r.URL.Query().Get("size"))
	room := size - len(head) - len(first) - len(tail) - len(end)
	if err != nil || room < 0 || size > maxJSONSize {
		http.Error(w, "size must be a number of bytes from 100 to 104857600", http.StatusBadRequest)
		return
	}
	step := len(separator) + len(first)

	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Content-Length", strconv.Itoa(size))
	out := bufio.NewWriterSize(w, 64<<10)
	defer out.Flush()
	out.WriteString(head + first)
	for i := range room / step {
		out.WriteString(separator)
		if _, err := fmt.Fprintf(out, item, firstID+1+i); err != nil {
			return // The client has gone.
		}
	}
	out.WriteString(tail + strings.Repeat("x", room%step) + end)
}
