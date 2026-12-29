package main

import (
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"sync"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const newestMCP = "2026-07-28"

// A red picture of 2 by 2 pixels.
const redPNG = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR42mO4IyICRAwQCgAfngQRWuz+BgAAAABJRU5ErkJggg=="

// The versions that each server knows. Without a list, it knows all of them.
var mcpVersions = map[string][]string{
	"":        nil,
	"/legacy": {"2025-11-25", "2025-06-18", "2025-03-26"},
	"/modern": {newestMCP},
}

// runMCP is the same server as a program, which talks over its input and output. It says something on its error output too.
func runMCP(path string) error {
	fmt.Fprintln(os.Stderr, "ready to greet")
	s := newMCPServer(mcpVersions[path], &openStreams{count: map[string]int{}})
	return s.Run(context.Background(), &mcp.StdioTransport{})
}

// addMCP adds servers of the Model Context Protocol, made with its official SDK: one for every version, one that only knows those with a
// session, and one that only knows the newest. /vectra/mcp/asks is written by hand, because the SDK refuses to ask a client that can't answer.
func addMCP(mux *http.ServeMux) {
	running := &openStreams{count: map[string]int{}}
	for path, versions := range mcpVersions {
		path = "/vectra/mcp" + path
		server := newMCPServer(versions, running)
		// The SDK serves the newest version only without sessions.
		handler := http.Handler(mcp.NewStreamableHTTPHandler(func(*http.Request) *mcp.Server { return server }, &mcp.StreamableHTTPOptions{PropagateRequestCancellation: true, Stateless: path != "/vectra/mcp/legacy"}))
		mux.Handle(path, handler)
	}
	// How many calls of the tool "slow" with this name are running.
	mux.HandleFunc("GET /vectra/mcp/running", func(w http.ResponseWriter, r *http.Request) {
		running.Lock()
		defer running.Unlock()
		fmt.Fprint(w, running.count[r.URL.Query().Get("name")])
	})
	addAskingMCP(mux)
}

type named struct {
	Name string `json:"name" jsonschema:"who to greet"`
}

type sum struct {
	A int `json:"a"`
	B int `json:"b"`
}

type total struct {
	Total int `json:"total"`
}

type steps struct {
	Name  string `json:"name"`
	Count int    `json:"count" jsonschema:"how many steps, or 0 for no end"`
}

// headerOf gives a header of the request. A program gets none.
func headerOf(req *mcp.CallToolRequest, name string) string {
	if req.Extra == nil {
		return ""
	}
	return req.Extra.Header.Get(name)
}

func said(s string) *mcp.CallToolResult {
	return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: s}}}
}

func newMCPServer(versions []string, running *openStreams) *mcp.Server {
	// Two on each page, so that a client has to ask again.
	s := mcp.NewServer(&mcp.Implementation{Name: "vectra-testserver", Version: "1.0.0"}, &mcp.ServerOptions{PageSize: 2, SupportedProtocolVersions: versions, Instructions: "Greets people."})
	mcp.AddTool(s, &mcp.Tool{Name: "greet", Description: "Says hello."}, func(_ context.Context, _ *mcp.CallToolRequest, in named) (*mcp.CallToolResult, any, error) {
		return said("Hello, " + in.Name), nil, nil
	})
	mcp.AddTool(s, &mcp.Tool{Name: "add", Description: "Adds two numbers."}, func(_ context.Context, _ *mcp.CallToolRequest, in sum) (*mcp.CallToolResult, total, error) {
		return nil, total{in.A + in.B}, nil
	})
	mcp.AddTool(s, &mcp.Tool{Name: "picture", Description: "Gives a text and a red picture."}, func(context.Context, *mcp.CallToolRequest, struct{}) (*mcp.CallToolResult, any, error) {
		data, err := base64.StdEncoding.DecodeString(redPNG)
		res := said("It is red.")
		res.Content = append(res.Content, &mcp.ImageContent{Data: data, MIMEType: "image/png"})
		return res, nil, err
	})
	mcp.AddTool(s, &mcp.Tool{Name: "fail", Description: "Always fails."}, func(context.Context, *mcp.CallToolRequest, struct{}) (*mcp.CallToolResult, any, error) {
		return nil, nil, errors.New("it failed as it should")
	})
	mcp.AddTool(s, &mcp.Tool{Name: "slow", Description: "Tells each step."}, func(ctx context.Context, req *mcp.CallToolRequest, in steps) (*mcp.CallToolResult, any, error) {
		running.add(in.Name, 1)
		defer running.add(in.Name, -1)
		for i := 1; in.Count == 0 || i <= in.Count; i++ {
			// Without a token, the client doesn't want to hear about it.
			if token := req.Params.GetProgressToken(); token != nil {
				if err := req.Session.NotifyProgress(ctx, &mcp.ProgressNotificationParams{ProgressToken: token, Progress: float64(i), Total: float64(in.Count), Message: fmt.Sprint("step ", i)}); err != nil {
					return nil, nil, err
				}
			}
			select {
			case <-ctx.Done():
				return nil, nil, ctx.Err()
			case <-time.After(20 * time.Millisecond):
			}
		}
		return said("done"), nil, nil
	})
	// The SDK checks that the header is there and says the same as the arguments.
	s.AddTool(&mcp.Tool{Name: "route", Description: "Has a region that is in a header too.", InputSchema: json.RawMessage(`{"type":"object","properties":{"region":{"type":"string","x-mcp-header":"Region"}},"required":["region"]}`)},
		func(_ context.Context, req *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			return said("header " + headerOf(req, "Mcp-Param-Region")), nil
		})
	s.AddTool(&mcp.Tool{Name: "header", Description: "Gives back the header Authorization.", InputSchema: json.RawMessage(`{"type":"object"}`)},
		func(_ context.Context, req *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			return said(headerOf(req, "Authorization")), nil
		})
	for _, name := range []string{"review", "summary", "translate"} {
		s.AddPrompt(&mcp.Prompt{Name: name, Description: "Asks for a " + name + ".", Arguments: []*mcp.PromptArgument{{Name: "text", Required: true}}},
			func(_ context.Context, req *mcp.GetPromptRequest) (*mcp.GetPromptResult, error) {
				return &mcp.GetPromptResult{Messages: []*mcp.PromptMessage{{Role: "user", Content: &mcp.TextContent{Text: name + ": " + req.Params.Arguments["text"]}}}}, nil
			})
		s.AddResource(&mcp.Resource{Name: name, URI: "note:///" + name, MIMEType: "text/plain"}, readNote)
	}
	s.AddResourceTemplate(&mcp.ResourceTemplate{Name: "any note", URITemplate: "note:///any/{id}", MIMEType: "text/plain"}, readNote)
	return s
}

func readNote(_ context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
	return &mcp.ReadResourceResult{Contents: []*mcp.ResourceContents{{URI: req.Params.URI, MIMEType: "text/plain", Text: "the note " + req.Params.URI}}}, nil
}

// addAskingMCP adds a server that asks its client for something in the middle of a call. The result of the call is what the client answered.
func addAskingMCP(mux *http.ServeMux) {
	var lock sync.Mutex
	waiting := map[string]chan string{}
	mux.HandleFunc("POST /vectra/mcp/asks", func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(io.LimitReader(r.Body, 1<<20)) // A short body isn't valid JSON below.
		var m struct {
			ID     json.RawMessage `json:"id"`
			Method string          `json:"method"`
		}
		if json.Unmarshal(body, &m) != nil {
			http.Error(w, "that isn't JSON", http.StatusBadRequest)
			return
		}
		answer := func(result string) { fmt.Fprintf(w, `{"jsonrpc":"2.0","id":%s,"result":%s}`, m.ID, result) }
		w.Header().Set("Content-Type", "application/json")
		switch {
		case r.Header.Get("MCP-Protocol-Version") == newestMCP:
			w.WriteHeader(http.StatusBadRequest)
		case m.Method == "initialize":
			w.Header().Set("Mcp-Session-Id", fmt.Sprint(time.Now().UnixNano()))
			answer(`{"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"asks","version":"1"}}`)
		case m.Method == "tools/list":
			answer(`{"tools":[{"name":"ask","inputSchema":{"type":"object"}}]}`)
		case m.Method == "tools/call":
			session := r.Header.Get("Mcp-Session-Id")
			got := make(chan string, 1)
			lock.Lock()
			waiting[session] = got
			lock.Unlock()
			w.Header().Set("Content-Type", "text/event-stream")
			fmt.Fprint(w, "data: {\"jsonrpc\":\"2.0\",\"id\":\"q1\",\"method\":\"sampling/createMessage\",\"params\":{\"messages\":[],\"maxTokens\":9}}\n\n")
			http.NewResponseController(w).Flush()
			select {
			case reply := <-got:
				quoted, _ := json.Marshal(reply) // A string always works.
				fmt.Fprintf(w, "data: {\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"content\":[{\"type\":\"text\",\"text\":%s}]}}\n\n", m.ID, quoted)
			case <-r.Context().Done():
			}
		default:
			if m.Method == "" {
				lock.Lock()
				if got := waiting[r.Header.Get("Mcp-Session-Id")]; got != nil {
					got <- string(body)
					delete(waiting, r.Header.Get("Mcp-Session-Id"))
				}
				lock.Unlock()
			}
			w.WriteHeader(http.StatusAccepted)
		}
	})
}
