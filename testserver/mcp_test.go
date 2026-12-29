package main

import (
	"context"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

func TestOfficialClientFindsEveryPage(t *testing.T) {
	at, client := startTest(t)
	for _, path := range []string{"/vectra/mcp", "/vectra/mcp/legacy", "/vectra/mcp/modern"} {
		ctx, cancel := context.WithTimeout(t.Context(), 10*time.Second)
		defer cancel()
		session, err := mcp.NewClient(&mcp.Implementation{Name: "test", Version: "1"}, nil).Connect(ctx, &mcp.StreamableClientTransport{Endpoint: at.HTTP + path, HTTPClient: client}, nil)
		if err != nil {
			t.Fatal(path, err)
		}
		count := 0
		for _, err := range session.Tools(ctx, nil) {
			if err != nil {
				t.Fatal(path, err)
			}
			count++
		}
		if count != 7 {
			t.Errorf("%s has %d tools", path, count)
		}
		res, err := session.CallTool(ctx, &mcp.CallToolParams{Name: "route", Arguments: map[string]any{"region": "north"}})
		if err != nil || res.IsError {
			t.Errorf("%s: route gave %v and the error %v", path, res, err)
		}
		session.Close()
	}
}
