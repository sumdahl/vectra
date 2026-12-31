package main

import (
	"crypto/ecdsa"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"encoding/pem"
	"net/http"
	"time"

	"software.sslmate.com/src/go-pkcs12"
)

// clientName is the subject of the client's certificate, which /vectra/client says back.
const clientName = "vectra client"

// clientPair is a certificate to log in with, in the forms that people have it in. It is made at every start, like the server's own.
type clientPair struct {
	Certificate string `json:"certificate"`
	Key         string `json:"key"`
	// LockedKey and P12 need the password.
	LockedKey string `json:"locked_key"`
	P12       []byte `json:"p12"`
	Password  string `json:"password"`
}

func newClientPair(by authority, expires time.Time) (clientPair, error) {
	out := clientPair{Password: "p4ss phrase"}
	made, err := by.issue(clientName, expires, x509.ExtKeyUsageClientAuth)
	if err != nil {
		return out, err
	}
	key := made.PrivateKey.(*ecdsa.PrivateKey)
	der, err := x509.MarshalECPrivateKey(key)
	if err != nil {
		return out, err
	}
	// The old way to lock a PEM file is weak, but nothing in Go's library writes the new one, and here it only has to be read.
	locked, err := x509.EncryptPEMBlock(rand.Reader, "EC PRIVATE KEY", der, []byte(out.Password), x509.PEMCipherAES256)
	if err != nil {
		return out, err
	}
	cert, err := x509.ParseCertificate(made.Certificate[0])
	if err != nil {
		return out, err
	}
	out.Certificate = string(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: cert.Raw}))
	out.Key = string(pem.EncodeToMemory(&pem.Block{Type: "EC PRIVATE KEY", Bytes: der}))
	out.LockedKey = string(pem.EncodeToMemory(locked))
	out.P12, err = pkcs12.Modern.Encode(key, cert, []*x509.Certificate{by.cert}, out.Password)
	return out, err
}

func withClients(config *tls.Config, from *x509.CertPool, how tls.ClientAuthType) *tls.Config {
	config.ClientCAs = from
	config.ClientAuth = how
	return config
}

// addClients adds /vectra/client, which says who the client's certificate is for, and from which address and port the connection comes. The
// name is empty without a certificate.
func addClients(mux *http.ServeMux) {
	mux.HandleFunc("/vectra/client", func(w http.ResponseWriter, r *http.Request) {
		name := ""
		if r.TLS != nil && len(r.TLS.VerifiedChains) > 0 {
			name = r.TLS.PeerCertificates[0].Subject.CommonName
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]string{"client": name, "from": r.RemoteAddr})
	})
}
