package main

import (
	"bytes"
	"encoding/json"
	"mime/multipart"
	"testing"
)

func TestSaysWhatWasUploaded(t *testing.T) {
	at, client := startTest(t)
	var body bytes.Buffer
	form := multipart.NewWriter(&body)
	file, _ := form.CreateFormFile("f", "a.bin")
	file.Write([]byte("hi"))
	form.Close()
	res, err := client.Post(at.HTTP+"/vectra/upload", form.FormDataContentType(), &body)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	var got struct{ Parts []part }
	want := part{"f", "a.bin", "application/octet-stream", 2, "8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc327aa4"}
	if err := json.NewDecoder(res.Body).Decode(&got); err != nil || len(got.Parts) != 1 || got.Parts[0] != want {
		t.Errorf("got %+v, %v", got, err)
	}
}
