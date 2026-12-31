package main

import (
	"crypto/tls"
	"io"
	"log"
	"net"
	"net/http"
	"time"

	"github.com/mccutchen/go-httpbin/v2/httpbin"
	"google.golang.org/grpc"
)

// addresses is what the server prints when it is ready.
type addresses struct {
	HTTP      string `json:"http"`
	HTTPS     string `json:"https"` // TLS 1.2 or 1.3, HTTP/2 or HTTP/1.1
	TLS12     string `json:"tls12"`
	TLS13     string `json:"tls13"`
	Expired   string `json:"expired"`
	Untrusted string `json:"untrusted"`
	WrongHost string `json:"wrong_host"`
	GRPC      string `json:"grpc"`
	GRPCS     string `json:"grpcs"`
	// Streams answers gRPC calls in broken and endless ways, with HTTP/2 and without TLS.
	Streams string `json:"streams"`
	// Mutual and MutualGRPC refuse a client without a certificate. Asks takes one, and also a client without one.
	Mutual     string     `json:"mutual"`
	MutualGRPC string     `json:"mutual_grpc"`
	Asks       string     `json:"asks"`
	Client     clientPair `json:"client"`
	// CA is the PEM certificate to trust. Every address except Untrusted chains to it.
	CA string `json:"ca"`
}

type server struct {
	addresses addresses
	running   []*http.Server
	// These don't use net/http.
	runningGRPC []*grpc.Server
}

func start() (*server, error) {
	certs, err := newCertificates()
	if err != nil {
		return nil, err
	}
	s := &server{addresses: addresses{CA: certs.ca, Client: certs.client}}
	handler := newHandler()
	mutual := withClients(serverTLS(certs.valid, tls.VersionTLS12, tls.VersionTLS13), certs.clientCAs, tls.RequireAndVerifyClientCert)
	for _, l := range []struct {
		address *string
		tls     *tls.Config
	}{
		{&s.addresses.HTTP, nil},
		{&s.addresses.HTTPS, serverTLS(certs.valid, tls.VersionTLS12, tls.VersionTLS13)},
		{&s.addresses.TLS12, serverTLS(certs.valid, tls.VersionTLS12, tls.VersionTLS12)},
		{&s.addresses.TLS13, serverTLS(certs.valid, tls.VersionTLS13, tls.VersionTLS13)},
		{&s.addresses.Expired, serverTLS(certs.expired, tls.VersionTLS12, tls.VersionTLS13)},
		{&s.addresses.Untrusted, serverTLS(certs.untrusted, tls.VersionTLS12, tls.VersionTLS13)},
		{&s.addresses.Mutual, mutual},
		{&s.addresses.Asks, withClients(serverTLS(certs.valid, tls.VersionTLS12, tls.VersionTLS13), certs.clientCAs, tls.VerifyClientCertIfGiven)},
		{&s.addresses.WrongHost, serverTLS(certs.wrongHost, tls.VersionTLS12, tls.VersionTLS13)},
	} {
		if *l.address, err = s.listen(handler, l.tls, nil); err != nil {
			s.close()
			return nil, err
		}
	}
	if s.addresses.GRPC, err = s.listenGRPC(nil); err == nil {
		s.addresses.GRPCS, err = s.listenGRPC(serverTLS(certs.valid, tls.VersionTLS12, tls.VersionTLS13))
	}
	if err == nil {
		s.addresses.MutualGRPC, err = s.listenGRPC(mutual.Clone())
	}
	if err == nil {
		// The other servers without TLS only speak HTTP/1.1.
		protocols := new(http.Protocols)
		protocols.SetUnencryptedHTTP2(true)
		s.addresses.Streams, err = s.listen(newStreamsHandler(), nil, protocols)
	}
	if err != nil {
		s.close()
		return nil, err
	}
	return s, nil
}

// listen serves handler on a free port of this computer only. Without protocols, it speaks the usual ones.
func (s *server) listen(handler http.Handler, config *tls.Config, protocols *http.Protocols) (string, error) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return "", err
	}
	srv := &http.Server{
		Handler:           handler,
		TLSConfig:         config,
		Protocols:         protocols,
		ReadHeaderTimeout: 10 * time.Second,
		// Refused handshakes are expected here and would only be noise.
		ErrorLog: log.New(io.Discard, "", 0),
	}
	s.running = append(s.running, srv)
	if config == nil {
		go srv.Serve(listener)
		return "http://" + listener.Addr().String(), nil
	}
	go srv.ServeTLS(listener, "", "")
	return "https://" + listener.Addr().String(), nil
}

func (s *server) close() {
	for _, srv := range s.running {
		srv.Close()
	}
	for _, srv := range s.runningGRPC {
		srv.Stop()
	}
}

func serverTLS(cert tls.Certificate, lowest, highest uint16) *tls.Config {
	return &tls.Config{Certificates: []tls.Certificate{cert}, MinVersion: lowest, MaxVersion: highest}
}

func newHandler() http.Handler {
	mux := http.NewServeMux()
	addFaults(mux)
	addUploads(mux)
	addSockets(mux)
	addGraphQL(mux)
	addOAuth(mux)
	addEvents(mux)
	addSigning(mux)
	addMCP(mux)
	addClients(mux)
	mux.Handle("/", httpbin.New(
		httpbin.WithMaxBodySize(maxJSONSize),
		httpbin.WithMaxDuration(time.Minute),
	))
	return mux
}
