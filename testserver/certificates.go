package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"math/big"
	"net"
	"time"
)

// certificates are made at every start, so no private key is ever stored.
type certificates struct {
	ca                                   string
	valid, expired, untrusted, wrongHost tls.Certificate
	// clientCAs has the only authority that the servers accept clients from.
	clientCAs *x509.CertPool
	client    clientPair
}

type authority struct {
	cert *x509.Certificate
	key  *ecdsa.PrivateKey
}

func newCertificates() (certificates, error) {
	var out certificates
	trusted, err := newAuthority("Vectra test CA")
	if err != nil {
		return out, err
	}
	other, err := newAuthority("Vectra untrusted test CA")
	if err != nil {
		return out, err
	}
	out.ca = string(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: trusted.cert.Raw}))

	now := time.Now()
	tomorrow := now.Add(24 * time.Hour)
	for _, c := range []struct {
		into    *tls.Certificate
		by      authority
		host    string
		expires time.Time
	}{
		{&out.valid, trusted, "localhost", tomorrow},
		{&out.expired, trusted, "localhost", now.Add(-time.Hour)},
		{&out.untrusted, other, "localhost", tomorrow},
		{&out.wrongHost, trusted, "wrong.example", tomorrow},
	} {
		if *c.into, err = c.by.issue(c.host, c.expires, x509.ExtKeyUsageServerAuth); err != nil {
			return out, err
		}
	}
	clients, err := newAuthority("Vectra test client CA")
	if err != nil {
		return out, err
	}
	out.clientCAs = x509.NewCertPool()
	out.clientCAs.AddCert(clients.cert)
	out.client, err = newClientPair(clients, tomorrow)
	return out, err
}

func newAuthority(name string) (authority, error) {
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return authority{}, err
	}
	template, err := newTemplate(name, time.Now().Add(24*time.Hour))
	if err != nil {
		return authority{}, err
	}
	template.IsCA = true
	template.BasicConstraintsValid = true
	template.KeyUsage = x509.KeyUsageCertSign
	der, err := x509.CreateCertificate(rand.Reader, template, template, key.Public(), key)
	if err != nil {
		return authority{}, err
	}
	cert, err := x509.ParseCertificate(der)
	return authority{cert, key}, err
}

// issue signs a certificate for host. One for localhost is also valid for 127.0.0.1.
func (a authority) issue(host string, expires time.Time, usage x509.ExtKeyUsage) (tls.Certificate, error) {
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return tls.Certificate{}, err
	}
	template, err := newTemplate(host, expires)
	if err != nil {
		return tls.Certificate{}, err
	}
	template.KeyUsage = x509.KeyUsageDigitalSignature
	template.ExtKeyUsage = []x509.ExtKeyUsage{usage}
	template.DNSNames = []string{host}
	if host == "localhost" {
		template.IPAddresses = []net.IP{net.IPv4(127, 0, 0, 1)}
	}
	der, err := x509.CreateCertificate(rand.Reader, template, a.cert, key.Public(), a.key)
	if err != nil {
		return tls.Certificate{}, err
	}
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}, nil
}

func newTemplate(name string, expires time.Time) (*x509.Certificate, error) {
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 120))
	if err != nil {
		return nil, err
	}
	return &x509.Certificate{
		SerialNumber: serial,
		Subject:      pkix.Name{CommonName: name},
		NotBefore:    expires.Add(-48 * time.Hour),
		NotAfter:     expires,
	}, nil
}
