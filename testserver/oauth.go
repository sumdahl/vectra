package main

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"io"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"sync"
	"time"
)

// The only client and user. Both have characters that need encoding.
const (
	clientID     = "vectra app"
	clientSecret = "s:e+c%ret"
	userName     = "ann"
	userPassword = "p&w ü"
)

type login struct{ challenge, redirect, scope string }

type authorizer struct {
	mu sync.Mutex
	// Codes and refresh tokens work once.
	codes   map[string]login
	refresh map[string]string
	tokens  map[string]time.Time
	// How many tokens were given for each scope.
	given map[string]int
	// What came to /vectra/seen, by name.
	seen map[string][]visit
}

type visit struct {
	Authorization string `json:"authorization"`
	Body          string `json:"body"`
}

func addOAuth(mux *http.ServeMux) {
	a := &authorizer{codes: map[string]login{}, refresh: map[string]string{}, tokens: map[string]time.Time{}, given: map[string]int{}, seen: map[string][]visit{}}
	mux.HandleFunc("POST /vectra/oauth/token", a.token)
	mux.HandleFunc("GET /vectra/oauth/authorize", a.authorize)
	mux.HandleFunc("/vectra/oauth/api", a.api)
	mux.HandleFunc("GET /vectra/oauth/given", func(w http.ResponseWriter, r *http.Request) {
		a.mu.Lock()
		defer a.mu.Unlock()
		writeJSON(w, http.StatusOK, a.given[r.URL.Query().Get("scope")])
	})
	mux.HandleFunc("/vectra/seen/{name}", a.look)
	mux.HandleFunc("GET /vectra/seen/{name}/all", func(w http.ResponseWriter, r *http.Request) {
		a.mu.Lock()
		defer a.mu.Unlock()
		writeJSON(w, http.StatusOK, append([]visit{}, a.seen[r.PathValue("name")]...))
	})
}

func random() string {
	b := make([]byte, 16)
	rand.Read(b)
	return base64.RawURLEncoding.EncodeToString(b)
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(v)
}

// client reads who is asking. A client may show its secret in one place only.
func client(r *http.Request) bool {
	id, secret, inHeader := r.BasicAuth()
	if !inHeader {
		return r.PostForm.Get("client_id") == clientID && r.PostForm.Get("client_secret") == clientSecret
	}
	id, idErr := url.QueryUnescape(id)
	secret, secretErr := url.QueryUnescape(secret)
	return idErr == nil && secretErr == nil && id == clientID && secret == clientSecret && !r.PostForm.Has("client_secret")
}

func (a *authorizer) token(w http.ResponseWriter, r *http.Request) {
	refuse := func(status int, code, why string) {
		writeJSON(w, status, map[string]string{"error": code, "error_description": why})
	}
	if err := r.ParseForm(); err != nil {
		refuse(400, "invalid_request", "not a form")
		return
	}
	if !client(r) {
		refuse(401, "invalid_client", "unknown client, or the wrong secret")
		return
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	scope, again := r.PostForm.Get("scope"), true
	switch r.PostForm.Get("grant_type") {
	case "client_credentials":
		again = false
	case "password":
		if r.PostForm.Get("username") != userName || r.PostForm.Get("password") != userPassword {
			refuse(400, "invalid_grant", "wrong name or password")
			return
		}
	case "authorization_code":
		code := r.PostForm.Get("code")
		l, ok := a.codes[code]
		delete(a.codes, code)
		sum := sha256.Sum256([]byte(r.PostForm.Get("code_verifier")))
		if !ok || l.redirect != r.PostForm.Get("redirect_uri") || l.challenge != base64.RawURLEncoding.EncodeToString(sum[:]) {
			refuse(400, "invalid_grant", "wrong code, redirect_uri or code_verifier")
			return
		}
		scope = l.scope
	case "refresh_token":
		old := r.PostForm.Get("refresh_token")
		kept, ok := a.refresh[old]
		delete(a.refresh, old)
		if !ok {
			refuse(400, "invalid_grant", "unknown refresh token")
			return
		}
		scope = kept
	default:
		refuse(400, "unsupported_grant_type", "")
		return
	}
	seconds, err := strconv.Atoi(r.URL.Query().Get("seconds"))
	if err != nil {
		seconds = 3600
	}
	access := random()
	a.tokens[access] = time.Now().Add(time.Duration(seconds) * time.Second)
	a.given[scope]++
	answer := map[string]any{"access_token": access, "token_type": "Bearer", "expires_in": seconds}
	if again {
		next := random()
		a.refresh[next] = scope
		answer["refresh_token"] = next
	}
	writeJSON(w, 200, answer)
}

// authorize is a login page where the user has already said yes, or no with ?deny=1.
func (a *authorizer) authorize(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	back, err := url.Parse(q.Get("redirect_uri"))
	if err != nil || back.Hostname() != "127.0.0.1" || q.Get("client_id") != clientID || q.Get("response_type") != "code" || q.Get("code_challenge_method") != "S256" || q.Get("state") == "" {
		http.Error(w, "bad login request", http.StatusBadRequest)
		return
	}
	answer := url.Values{"state": {q.Get("state")}}
	if q.Get("deny") != "" {
		answer.Set("error", "access_denied")
	} else {
		code := random()
		a.mu.Lock()
		a.codes[code] = login{q.Get("code_challenge"), q.Get("redirect_uri"), q.Get("scope")}
		a.mu.Unlock()
		answer.Set("code", code)
	}
	back.RawQuery = answer.Encode()
	http.Redirect(w, r, back.String(), http.StatusFound)
}

func (a *authorizer) api(w http.ResponseWriter, r *http.Request) {
	token, _ := strings.CutPrefix(r.Header.Get("Authorization"), "Bearer ")
	a.mu.Lock()
	ends, ok := a.tokens[token]
	a.mu.Unlock()
	if !ok || time.Now().After(ends) || r.URL.Query().Has("access_token") {
		w.Header().Set("WWW-Authenticate", `Bearer error="invalid_token"`)
		writeJSON(w, http.StatusUnauthorized, map[string]bool{"ok": false})
		return
	}
	// An API that repeats what it got is the worst case for hiding a token.
	writeJSON(w, http.StatusOK, map[string]any{"ok": true, "sent": r.Header.Get("Authorization")})
}

// look writes down who came, and asks for a digest login each time. With ?to= it redirects those that log in.
func (a *authorizer) look(w http.ResponseWriter, r *http.Request) {
	body, _ := io.ReadAll(io.LimitReader(r.Body, 1<<16))
	name, authorization := r.PathValue("name"), r.Header.Get("Authorization")
	a.mu.Lock()
	a.seen[name] = append(a.seen[name], visit{authorization, string(body)})
	a.mu.Unlock()
	if to := r.URL.Query().Get("to"); to != "" && authorization != "" {
		http.Redirect(w, r, to, http.StatusTemporaryRedirect)
		return
	}
	w.Header().Add("WWW-Authenticate", `Basic realm="r"`)
	w.Header().Add("WWW-Authenticate", `Digest realm="r", qop="auth", algorithm=MD5, nonce="`+random()+`"`)
	w.WriteHeader(http.StatusUnauthorized)
}
