package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"net/http"
	"net/url"
	"strings"
	"testing"
	"time"

	"github.com/aws/aws-sdk-go-v2/aws"
	v4 "github.com/aws/aws-sdk-go-v2/aws/signer/v4"
	"github.com/dghubble/oauth1"
	"github.com/golang-jwt/jwt/v5"
)

func answer(t *testing.T, client *http.Client, req *http.Request) (int, string) {
	t.Helper()
	res, err := client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	body, _ := io.ReadAll(res.Body)
	return res.StatusCode, string(body)
}

func TestAWSSignaturesAreChecked(t *testing.T) {
	at, client := startTest(t)
	sign := func(secret, session, signedBody string) (int, string) {
		req, _ := http.NewRequest("POST", at.HTTP+"/vectra/signed/aws?b=2&a=1%202", strings.NewReader("hello"))
		sum := sha256.Sum256([]byte(signedBody))
		keys := aws.Credentials{AccessKeyID: awsKey, SecretAccessKey: secret, SessionToken: session}
		if err := v4.NewSigner().SignHTTP(context.Background(), keys, req, hex.EncodeToString(sum[:]), "execute-api", "eu-central-1", time.Now()); err != nil {
			t.Fatal(err)
		}
		return answer(t, client, req)
	}
	if status, body := sign(awsSecret, "", "hello"); status != 200 {
		t.Errorf("a good signature: %d %s", status, body)
	}
	if status, body := sign(awsSecret, awsToken, "hello"); status != 200 {
		t.Errorf("a session token: %d %s", status, body)
	}
	for name, bad := range map[string][3]string{"secret": {"x", "", "hello"}, "session": {awsSecret, "x", "hello"}, "body": {awsSecret, "", "other"}} {
		if status, _ := sign(bad[0], bad[1], bad[2]); status != 401 {
			t.Errorf("a wrong %s: %d", name, status)
		}
	}
}

func TestJWTsAreChecked(t *testing.T) {
	at, client := startTest(t)
	good, _ := jwt.NewWithClaims(jwt.SigningMethodHS384, jwt.MapClaims{"sub": "ann"}).SignedString([]byte(jwtSecret))
	old, _ := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{"exp": 1}).SignedString([]byte(jwtSecret))
	other, _ := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{}).SignedString([]byte("x"))
	none, _ := jwt.NewWithClaims(jwt.SigningMethodNone, jwt.MapClaims{}).SignedString(jwt.UnsafeAllowNoneSignatureType)
	for _, c := range []struct {
		header, param string
		want          int
	}{{good, "", 200}, {"", good, 200}, {good, good, 401}, {"", "", 401}, {old, "", 401}, {other, "", 401}, {none, "", 401}} {
		req, _ := http.NewRequest("GET", at.HTTP+"/vectra/signed/jwt?token="+url.QueryEscape(c.param), nil)
		if c.header != "" {
			req.Header.Set("Authorization", "Bearer "+c.header)
		}
		if status, body := answer(t, client, req); status != c.want {
			t.Errorf("%+v: %d %s", c, status, body)
		}
	}
}

// The library signs whole requests here, so this also checks how the server puts the signed text together.
func TestOAuth1SignaturesAreChecked(t *testing.T) {
	at, _ := startTest(t)
	for _, c := range []struct {
		signer oauth1.Signer
		secret string
		want   int
	}{
		{&oauth1.HMACSigner{ConsumerSecret: consumerSecret}, tokenSecret, 200},
		{&oauth1.HMAC256Signer{ConsumerSecret: consumerSecret}, tokenSecret, 200},
		{&oauth1.HMACSigner{ConsumerSecret: "x"}, tokenSecret, 401},
		{&oauth1.HMACSigner{ConsumerSecret: consumerSecret}, "x", 401},
	} {
		config := &oauth1.Config{ConsumerKey: consumerKey, Signer: c.signer, Realm: "r"}
		client := config.Client(context.Background(), oauth1.NewToken(userToken, c.secret))
		req, _ := http.NewRequest("POST", at.HTTP+"/vectra/signed/oauth1?b=2%203&a=%C3%BC", bytes.NewReader([]byte("c=1&d=x%26y")))
		req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		if status, body := answer(t, client, req); status != c.want {
			t.Errorf("%s with %q: %d %s", c.signer.Name(), c.secret, status, body)
		}
	}
}
