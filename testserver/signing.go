package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"slices"
	"strconv"
	"strings"
	"time"

	"github.com/aws/aws-sdk-go-v2/aws"
	v4 "github.com/aws/aws-sdk-go-v2/aws/signer/v4"
	"github.com/dghubble/oauth1"
	"github.com/golang-jwt/jwt/v5"
)

// The only keys. Some have characters that need encoding.
const (
	awsKey         = "AKIDVECTRA"
	awsSecret      = "aws/s3cret+key"
	awsToken       = "session/t0ken+="
	jwtSecret      = "jwt s3cret ü"
	consumerKey    = "vectra app"
	consumerSecret = "c&s%ret"
	userToken      = "t0ken/1"
	tokenSecret    = "t&s ü"
)

// addSigning adds a path for each kind of signature. Each checks what it got, and answers a WebSocket too.
func addSigning(mux *http.ServeMux) {
	for kind, check := range map[string]func(*http.Request, []byte) (any, error){"aws": checkAWS, "jwt": checkJWT, "oauth1": checkOAuth1} {
		mux.HandleFunc("/vectra/signed/"+kind, func(w http.ResponseWriter, r *http.Request) {
			body, err := io.ReadAll(io.LimitReader(r.Body, 64<<20))
			if err != nil {
				http.Error(w, err.Error(), http.StatusBadRequest)
				return
			}
			found, err := check(r, body)
			if err != nil {
				writeJSON(w, http.StatusUnauthorized, map[string]any{"ok": false, "why": err.Error()})
				return
			}
			if r.Header.Get("Upgrade") != "" {
				socket(func(c *socketConn, _ *http.Request) {
					answer, _ := json.Marshal(found)
					c.send(text, answer)
					c.read()
				})(w, r)
				return
			}
			// An API that repeats what it got is the worst case for hiding a signature.
			writeJSON(w, http.StatusOK, map[string]any{"ok": true, "found": found, "size": len(body), "sent": r.Header.Get("Authorization")})
		})
	}
}

// checkAWS lets the AWS SDK sign the same request, and compares.
func checkAWS(r *http.Request, body []byte) (any, error) {
	sent := r.Header.Get("Authorization")
	rest, ok := strings.CutPrefix(sent, "AWS4-HMAC-SHA256 Credential="+awsKey+"/")
	scope, rest, ok2 := strings.Cut(rest, ", SignedHeaders=")
	names, _, ok3 := strings.Cut(rest, ", Signature=")
	parts := strings.Split(scope, "/")
	if !ok || !ok2 || !ok3 || len(parts) != 4 {
		return nil, errors.New("this isn't an AWS signature by the known key")
	}
	at, err := time.Parse("20060102T150405Z", r.Header.Get("X-Amz-Date"))
	if err != nil || time.Since(at).Abs() > 5*time.Minute {
		return nil, errors.New("X-Amz-Date is missing or too far off")
	}
	signed := strings.Split(names, ";")
	for name := range r.Header {
		if lower := strings.ToLower(name); strings.HasPrefix(lower, "x-amz-") && !slices.Contains(signed, lower) {
			return nil, fmt.Errorf("%s isn't signed", lower)
		}
	}
	again, err := http.NewRequest(r.Method, "http://"+r.Host+r.RequestURI, nil)
	if err != nil {
		return nil, err
	}
	for _, name := range signed {
		switch name {
		case "host":
		case "content-length":
			// Go keeps it apart from the other headers.
			again.ContentLength = r.ContentLength
		default:
			again.Header[http.CanonicalHeaderKey(name)] = r.Header.Values(name)
		}
	}
	sum := sha256.Sum256(body)
	hash := hex.EncodeToString(sum[:])
	if own := r.Header.Get("X-Amz-Content-Sha256"); own != "" && own != hash {
		return nil, errors.New("X-Amz-Content-Sha256 isn't the hash of the body")
	}
	keys := aws.Credentials{AccessKeyID: awsKey, SecretAccessKey: awsSecret}
	if r.Header.Get("X-Amz-Security-Token") != "" {
		keys.SessionToken = awsToken
	}
	err = v4.NewSigner().SignHTTP(r.Context(), keys, again, hash, parts[2], parts[1], at, func(o *v4.SignerOptions) {
		o.DisableURIPathEscaping = parts[2] == "s3"
	})
	if err != nil {
		return nil, err
	}
	if want := again.Header.Get("Authorization"); want != sent {
		return nil, fmt.Errorf("the AWS SDK signs %s", want)
	}
	return map[string]any{"region": parts[1], "service": parts[2], "signed": names, "session": keys.SessionToken != ""}, nil
}

func checkJWT(r *http.Request, _ []byte) (any, error) {
	return readJWT(r.Header.Get("Authorization"), r.URL.Query().Get("token"))
}

// readJWT takes a token from one place only.
func readJWT(header, param string) (any, error) {
	token, inHeader := strings.CutPrefix(header, "Bearer ")
	if inHeader == (param != "") {
		return nil, errors.New("there has to be one token, in the header or the query")
	}
	if !inHeader {
		token = param
	}
	read, err := jwt.Parse(token, func(*jwt.Token) (any, error) { return []byte(jwtSecret), nil }, jwt.WithValidMethods([]string{"HS256", "HS384", "HS512"}))
	if err != nil {
		return nil, err
	}
	return map[string]any{"header": read.Header, "claims": read.Claims}, nil
}

// checkOAuth1 follows section 3.2 of RFC 5849.
func checkOAuth1(r *http.Request, body []byte) (any, error) {
	list, ok := strings.CutPrefix(r.Header.Get("Authorization"), "OAuth ")
	if !ok {
		return nil, errors.New("there is no OAuth header")
	}
	fields := map[string]string{}
	var params [][2]string
	for _, field := range strings.Split(list, ",") {
		name, value, _ := strings.Cut(strings.TrimSpace(field), "=")
		plain, err := url.PathUnescape(strings.Trim(value, `"`))
		if _, twice := fields[name]; err != nil || twice {
			return nil, fmt.Errorf("the field %s is bad", name)
		}
		fields[name] = plain
		if name != "realm" && name != "oauth_signature" {
			params = append(params, [2]string{name, plain})
		}
	}
	seconds, err := strconv.ParseInt(fields["oauth_timestamp"], 10, 64)
	if err != nil || time.Since(time.Unix(seconds, 0)).Abs() > 5*time.Minute || fields["oauth_nonce"] == "" || fields["oauth_consumer_key"] != consumerKey {
		return nil, errors.New("the time, nonce or consumer key is wrong")
	}
	secret := ""
	if fields["oauth_token"] != "" {
		if fields["oauth_token"] != userToken {
			return nil, errors.New("the token is unknown")
		}
		secret = tokenSecret
	}
	more := []string{r.URL.RawQuery}
	if strings.HasPrefix(r.Header.Get("Content-Type"), "application/x-www-form-urlencoded") {
		more = append(more, string(body))
	}
	for _, form := range more {
		read, err := url.ParseQuery(form)
		if err != nil {
			return nil, err
		}
		for name, values := range read {
			for _, value := range values {
				params = append(params, [2]string{name, value})
			}
		}
	}
	pairs := make([]string, len(params))
	for i, p := range params {
		pairs[i] = oauth1.PercentEncode(p[0]) + "=" + oauth1.PercentEncode(p[1])
	}
	// "=" sorts after "%" and digits, so names are compared before values.
	slices.SortFunc(pairs, func(a, b string) int {
		an, av, _ := strings.Cut(a, "=")
		bn, bv, _ := strings.Cut(b, "=")
		if c := strings.Compare(an, bn); c != 0 {
			return c
		}
		return strings.Compare(av, bv)
	})
	scheme := "http"
	if r.TLS != nil {
		scheme = "https"
	}
	base := r.Method + "&" + oauth1.PercentEncode(scheme+"://"+strings.ToLower(r.Host)+r.URL.EscapedPath()) + "&" + oauth1.PercentEncode(strings.Join(pairs, "&"))
	var signer oauth1.Signer = &oauth1.HMACSigner{ConsumerSecret: consumerSecret}
	if fields["oauth_signature_method"] == "HMAC-SHA256" {
		signer = &oauth1.HMAC256Signer{ConsumerSecret: consumerSecret}
	}
	want, err := signer.Sign(secret, base)
	if err != nil {
		return nil, err
	}
	if signer.Name() != fields["oauth_signature_method"] || want != fields["oauth_signature"] {
		return nil, fmt.Errorf("the signature isn't the one over %s", base)
	}
	return map[string]any{"method": signer.Name(), "token": fields["oauth_token"], "realm": fields["realm"]}, nil
}
