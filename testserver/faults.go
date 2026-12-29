package main

import (
	"bufio"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"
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
