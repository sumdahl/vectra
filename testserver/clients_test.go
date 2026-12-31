package main

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"net/http"
	"strings"
	"testing"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	testgrpc "google.golang.org/grpc/interop/grpc_testing"
	"software.sslmate.com/src/go-pkcs12"
)

func TestClientCertificates(t *testing.T) {
	s, err := start()
	if err != nil {
		t.Fatal(err)
	}
	defer s.close()
	at := s.addresses
	pair, err := tls.X509KeyPair([]byte(at.Client.Certificate), []byte(at.Client.Key))
	if err != nil {
		t.Fatal(err)
	}
	key, cert, _, err := pkcs12.DecodeChain(at.Client.P12, at.Client.Password)
	if err != nil {
		t.Fatal(err)
	}
	fromP12 := tls.Certificate{Certificate: [][]byte{cert.Raw}, PrivateKey: key}
	roots := x509.NewCertPool()
	roots.AppendCertsFromPEM([]byte(at.CA))

	for _, c := range []struct {
		address string
		with    []tls.Certificate
		name    string
		refused bool
	}{
		{at.Mutual, []tls.Certificate{pair}, clientName, false},
		{at.Mutual, []tls.Certificate{fromP12}, clientName, false},
		{at.Mutual, nil, "", true},
		{at.Asks, []tls.Certificate{pair}, clientName, false},
		{at.Asks, nil, "", false},
	} {
		transport := &http.Transport{TLSClientConfig: &tls.Config{RootCAs: roots, Certificates: c.with}}
		response, err := (&http.Client{Transport: transport}).Get(c.address + "/vectra/client")
		if c.refused {
			if err == nil {
				t.Errorf("%s accepted a client without a certificate", c.address)
			}
			continue
		}
		if err != nil {
			t.Fatal(err)
		}
		var got struct{ Client string }
		if err := json.NewDecoder(response.Body).Decode(&got); err != nil || got.Client != c.name {
			t.Errorf("got %q and %v, not %q", got.Client, err, c.name)
		}
		response.Body.Close()
	}

	for _, with := range [][]tls.Certificate{{pair}, nil} {
		creds := credentials.NewTLS(&tls.Config{RootCAs: roots, Certificates: with})
		conn, err := grpc.NewClient(strings.TrimPrefix(at.MutualGRPC, "https://"), grpc.WithTransportCredentials(creds))
		if err != nil {
			t.Fatal(err)
		}
		_, err = testgrpc.NewTestServiceClient(conn).EmptyCall(context.Background(), &testgrpc.Empty{})
		if (err == nil) != (with != nil) {
			t.Errorf("with %d certificates: %v", len(with), err)
		}
		conn.Close()
	}
}
