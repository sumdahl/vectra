package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"slices"
	"strings"
	"testing"
	"time"
)

func startTest(t *testing.T) (addresses, *http.Client) {
	t.Helper()
	s, err := start()
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(s.close)
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM([]byte(s.addresses.CA)) {
		t.Fatal("the printed CA isn't a certificate")
	}
	transport := &http.Transport{TLSClientConfig: &tls.Config{RootCAs: roots}, ForceAttemptHTTP2: true}
	t.Cleanup(transport.CloseIdleConnections)
	return s.addresses, &http.Client{Transport: transport, Timeout: 20 * time.Second}
}

func get(t *testing.T, client *http.Client, url string) (*http.Response, []byte) {
	t.Helper()
	res, err := client.Get(url)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	body, err := io.ReadAll(res.Body)
	if err != nil {
		t.Fatal(err)
	}
	return res, body
}

func TestServesHTTPBinOverHTTPAndHTTPS(t *testing.T) {
	at, client := startTest(t)
	for _, base := range []string{at.HTTP, at.HTTPS} {
		if res, body := get(t, client, base+"/get?a=1"); res.StatusCode != 200 || !json.Valid(body) {
			t.Errorf("%s/get: status %d, body %q", base, res.StatusCode, body)
		}
		if res, _ := get(t, client, base+"/status/500"); res.StatusCode != 500 {
			t.Errorf("%s/status/500: got %d", base, res.StatusCode)
		}
	}
}

func TestOffersEachTLSVersionAndHTTP2(t *testing.T) {
	at, client := startTest(t)
	for _, c := range []struct {
		url     string
		version uint16
	}{{at.TLS12, tls.VersionTLS12}, {at.TLS13, tls.VersionTLS13}, {at.HTTPS, tls.VersionTLS13}} {
		res, _ := get(t, client, c.url+"/get")
		if res.TLS.Version != c.version {
			t.Errorf("%s: got %s", c.url, tls.VersionName(res.TLS.Version))
		}
		if res.ProtoMajor != 2 {
			t.Errorf("%s: got %s, want HTTP/2", c.url, res.Proto)
		}
	}

	only12 := client.Transport.(*http.Transport).Clone()
	only12.TLSClientConfig.MaxVersion = tls.VersionTLS12
	if _, err := (&http.Client{Transport: only12}).Get(at.TLS13); err == nil {
		t.Error("the TLS 1.3 address accepted TLS 1.2")
	}
}

func TestBadCertificatesAreRefusedForTheRightReason(t *testing.T) {
	at, client := startTest(t)

	_, err := client.Get(at.Expired)
	var invalid x509.CertificateInvalidError
	if !errors.As(err, &invalid) || invalid.Reason != x509.Expired {
		t.Errorf("expired: %v", err)
	}
	_, err = client.Get(at.Untrusted)
	var unknown x509.UnknownAuthorityError
	if !errors.As(err, &unknown) {
		t.Errorf("untrusted: %v", err)
	}
	_, err = client.Get(at.WrongHost)
	var host x509.HostnameError
	if !errors.As(err, &host) {
		t.Errorf("wrong host: %v", err)
	}
}

func TestStallsBeforeHeadersAndDuringTheBody(t *testing.T) {
	at, client := startTest(t)
	fetch := func(path string) (*http.Response, error) {
		ctx, cancel := context.WithTimeout(t.Context(), 300*time.Millisecond)
		t.Cleanup(cancel)
		req, err := http.NewRequestWithContext(ctx, "GET", at.HTTP+path, nil)
		if err != nil {
			t.Fatal(err)
		}
		return client.Do(req)
	}

	if _, err := fetch("/vectra/stall/headers"); !errors.Is(err, context.DeadlineExceeded) {
		t.Errorf("headers: %v", err)
	}
	res, err := fetch("/vectra/stall/body")
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	body, err := io.ReadAll(res.Body)
	if string(body) != "partial" || !errors.Is(err, context.DeadlineExceeded) {
		t.Errorf("body: %q, %v", body, err)
	}
}

func TestBrokenResponses(t *testing.T) {
	at, client := startTest(t)
	if _, err := client.Get(at.HTTP + "/vectra/close"); !errors.Is(err, io.EOF) {
		t.Errorf("close: %v", err)
	}
	if _, err := client.Get(at.HTTP + "/vectra/malformed"); err == nil || !strings.Contains(err.Error(), "malformed") {
		t.Errorf("malformed: %v", err)
	}
	res, err := client.Get(at.HTTP + "/vectra/cut")
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	if body, err := io.ReadAll(res.Body); string(body) != "partial" || !errors.Is(err, io.ErrUnexpectedEOF) {
		t.Errorf("cut: %q, %v", body, err)
	}
}

func TestSendsDuplicateHeaders(t *testing.T) {
	at, client := startTest(t)
	res, _ := get(t, client, at.HTTP+"/vectra/duplicate-headers")
	if got := res.Header.Values("X-Twice"); !slices.Equal(got, []string{"first", "second"}) {
		t.Errorf("got %q", got)
	}
}

func TestJSONHasTheExactSizeAndLines(t *testing.T) {
	at, client := startTest(t)
	for _, size := range []int{100, 101, 163, 5_000, 10 << 20} {
		for _, line := range []string{"many", "single"} {
			_, body := get(t, client, fmt.Sprintf("%s/vectra/json?size=%d&line=%s", at.HTTP, size, line))
			if len(body) != size || !json.Valid(body) {
				t.Errorf("size %d, %s: got %d bytes, valid %v", size, line, len(body), json.Valid(body))
			}
			if single := !bytes.Contains(body, []byte("\n")); size >= 5_000 && single != (line == "single") {
				t.Errorf("size %d, %s: single line is %v", size, line, single)
			}
		}
	}
	for _, size := range []string{"", "x", "-1", "10", "104857601"} {
		if res, _ := get(t, client, at.HTTP+"/vectra/json?size="+size); res.StatusCode != 400 {
			t.Errorf("size %q: got %d", size, res.StatusCode)
		}
	}
}

func TestSendsTheLargestJSON(t *testing.T) {
	at, client := startTest(t)
	res, err := client.Get(fmt.Sprintf("%s/vectra/json?size=%d", at.HTTP, maxJSONSize))
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	if n, err := io.Copy(io.Discard, res.Body); n != maxJSONSize || err != nil {
		t.Errorf("got %d bytes, %v", n, err)
	}
}

func TestPrintsAddressesThenStopsWhenInputCloses(t *testing.T) {
	stdin, closeInput := io.Pipe()
	output, stdout := io.Pipe()
	done := make(chan error, 1)
	go func() { done <- run(stdin, stdout) }()

	line, err := bufio.NewReader(output).ReadBytes('\n')
	if err != nil {
		t.Fatal(err)
	}
	var at addresses
	if err := json.Unmarshal(line, &at); err != nil {
		t.Fatal(err)
	}
	for _, url := range []string{at.HTTP, at.HTTPS, at.TLS12, at.TLS13, at.Expired, at.Untrusted, at.WrongHost} {
		if !strings.Contains(url, "://127.0.0.1:") {
			t.Errorf("%q isn't on this computer only", url)
		}
	}
	client := &http.Client{Timeout: 5 * time.Second}
	get(t, client, at.HTTP+"/get")

	closeInput.Close()
	select {
	case err := <-done:
		if err != nil {
			t.Error(err)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("still running after its input closed")
	}
	client.CloseIdleConnections()
	if _, err := client.Get(at.HTTP + "/get"); err == nil {
		t.Error("still answering after it stopped")
	}
}

func postGraphQL(t *testing.T, client *http.Client, url, token, query string) (int, string) {
	t.Helper()
	body, _ := json.Marshal(map[string]any{"query": query})
	req, _ := http.NewRequest("POST", url, bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	if token != "" {
		req.Header.Set("Authorization", "Bearer "+token)
	}
	res, err := client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	answer, err := io.ReadAll(res.Body)
	if err != nil {
		t.Fatal(err)
	}
	return res.StatusCode, string(answer)
}

func TestGraphQL(t *testing.T) {
	at, client := startTest(t)
	for _, test := range []struct {
		path, token, query string
		status             int
		want               string
	}{
		{"", "", `{ user(id: "1") { name posts { title } } }`, 200, `{"data":{"user":{"name":"Ada","posts":[{"title":"Notes"}]}}}`},
		{"", "", `{ search(text: "x") { ... on Post { title } ... on User { name } } }`, 200, `{"title":"x"}`},
		{"", "", `mutation { addPost(input: {title: "New"}) { title } }`, 200, `"title":"New"`},
		{"", "", `{ broken }`, 200, `"errors":[`},
		{"/private", "", `{ broken }`, 401, "a token is needed"},
		{"/private", graphQLToken, `{ user(id: "1") { name } }`, 200, "Ada"},
	} {
		status, answer := postGraphQL(t, client, at.HTTP+"/graphql"+test.path, test.token, test.query)
		if status != test.status || !strings.Contains(answer, test.want) {
			t.Errorf("%s %s: %d %s", test.path, test.query, status, answer)
		}
	}
	if _, answer := postGraphQL(t, client, at.HTTP+"/graphql/hidden", "", `{ __schema { queryType { name } } }`); strings.Contains(answer, "Query") {
		t.Errorf("the hidden schema was sent: %s", answer)
	}
	_, answer := postGraphQL(t, client, at.HTTP+"/graphql/large", "", "")
	var large struct {
		Data struct {
			Schema struct {
				Types []struct{ Name string }
			} `json:"__schema"`
		}
	}
	if err := json.Unmarshal([]byte(answer), &large); err != nil || len(large.Data.Schema.Types) < 5000 {
		t.Errorf("large: %d types, %v", len(large.Data.Schema.Types), err)
	}
	t.Logf("the large schema has %d bytes", len(answer))
}
