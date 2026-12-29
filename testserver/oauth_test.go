package main

import (
	"encoding/json"
	"net/http"
	"net/url"
	"strings"
	"testing"
)

func TestTokensAreCheckedAndRefreshOnce(t *testing.T) {
	at, client := startTest(t)
	ask := func(form url.Values) (int, map[string]any) {
		req, _ := http.NewRequest("POST", at.HTTP+"/vectra/oauth/token", strings.NewReader(form.Encode()))
		req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		req.SetBasicAuth(url.QueryEscape(clientID), url.QueryEscape(clientSecret))
		res, err := client.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		defer res.Body.Close()
		var got map[string]any
		if err := json.NewDecoder(res.Body).Decode(&got); err != nil {
			t.Fatal(err)
		}
		return res.StatusCode, got
	}
	status, got := ask(url.Values{"grant_type": {"password"}, "username": {userName}, "password": {userPassword}})
	if status != 200 || got["refresh_token"] == nil {
		t.Fatalf("password: %d %v", status, got)
	}
	again := url.Values{"grant_type": {"refresh_token"}, "refresh_token": {got["refresh_token"].(string)}}
	if status, _ := ask(again); status != 200 {
		t.Errorf("refresh: %d", status)
	}
	if status, _ := ask(again); status != 400 {
		t.Errorf("a refresh token worked twice: %d", status)
	}
	if status, _ := ask(url.Values{"grant_type": {"authorization_code"}, "code": {"x"}}); status != 400 {
		t.Errorf("an unknown code worked: %d", status)
	}
	for token, want := range map[string]int{got["access_token"].(string): 200, "x": 401} {
		req, _ := http.NewRequest("GET", at.HTTP+"/vectra/oauth/api", nil)
		req.Header.Set("Authorization", "Bearer "+token)
		res, err := client.Do(req)
		if err != nil || res.StatusCode != want {
			t.Errorf("api: %v %v, want %d", res, err, want)
		}
	}
}
