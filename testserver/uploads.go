package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
)

// part is what arrived of a body, or of one part of a form.
type part struct {
	Name   string `json:"name,omitempty"`
	File   string `json:"file,omitempty"`
	Type   string `json:"type"`
	Size   int64  `json:"size"`
	SHA256 string `json:"sha256"`
}

func addUploads(mux *http.ServeMux) {
	mux.HandleFunc("/vectra/upload", receive)
	// The body isn't read, so an upload that doesn't fit into the connection's buffers stands still.
	mux.HandleFunc("/vectra/upload/stall", func(_ http.ResponseWriter, r *http.Request) { <-r.Context().Done() })
}

// receive says what it got, without keeping it.
func receive(w http.ResponseWriter, r *http.Request) {
	answer := struct {
		Method string `json:"method"`
		Length int64  `json:"length"`
		Parts  []part `json:"parts"`
	}{Method: r.Method, Length: r.ContentLength}
	take := func(p part, from io.Reader) error {
		hash := sha256.New()
		size, err := io.Copy(hash, from)
		p.Size, p.SHA256 = size, hex.EncodeToString(hash.Sum(nil))
		answer.Parts = append(answer.Parts, p)
		return err
	}
	form, err := r.MultipartReader()
	if err != nil {
		err = take(part{Type: r.Header.Get("Content-Type")}, r.Body)
	} else {
		for {
			p, next := form.NextPart()
			if next == io.EOF {
				break
			}
			if err = next; err != nil {
				break
			}
			if err = take(part{Name: p.FormName(), File: p.FileName(), Type: p.Header.Get("Content-Type")}, p); err != nil {
				break
			}
		}
	}
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(answer)
}
