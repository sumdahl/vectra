package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"strconv"
	"strings"
	"sync"

	"github.com/graph-gophers/graphql-go"
)

const graphQLToken = "graphql-token"

const graphQLSchema = `
"Everything that can be asked"
type Query {
	"One user, or null"
	user(id: ID!): User
	users(first: Int = 10): [User!]!
	search(text: String!): [SearchResult!]!
	node(id: ID!): Node
	"Always fails, with status 200"
	broken: String
}
type Mutation {
	addPost(input: NewPost!): Post!
}
interface Node {
	id: ID!
}
type User implements Node {
	id: ID!
	name: String!
	mail: String @deprecated(reason: "Use name")
	role: Role!
	posts: [Post!]!
}
type Post implements Node {
	id: ID!
	title: String!
	author: User!
}
union SearchResult = User | Post
enum Role { ADMIN READER }
input NewPost {
	title: String!
	tags: [String!] = []
}
`

type query struct{}

type mutation struct{}

type root struct {
	query
	mutation
}

type user struct {
	id, name, role string
}

type post struct {
	id, title string
}

// thing is a user or a post, for the interface and the union.
type thing struct{ value any }

var ada = &user{"1", "Ada", "ADMIN"}

func (query) User(args struct{ ID graphql.ID }) *user {
	if string(args.ID) == ada.id {
		return ada
	}
	return nil
}

func (query) Users(struct{ First int32 }) []*user { return []*user{ada} }

func (query) Search(args struct{ Text string }) []*thing {
	return []*thing{{ada}, {&post{"2", args.Text}}}
}

func (query) Node(args struct{ ID graphql.ID }) *thing {
	return &thing{&post{string(args.ID), "Found"}}
}

func (query) Broken() (*string, error) { return nil, errors.New("this field always fails") }

type newPost struct {
	Title string
	Tags  []string
}

func (mutation) AddPost(args struct{ Input newPost }) *post { return &post{"3", args.Input.Title} }

func (u *user) ID() graphql.ID { return graphql.ID(u.id) }
func (u *user) Name() string   { return u.name }
func (u *user) Mail() *string  { return nil }
func (u *user) Role() string   { return u.role }
func (u *user) Posts() []*post { return []*post{{"2", "Notes"}} }

func (p *post) ID() graphql.ID { return graphql.ID(p.id) }
func (p *post) Title() string  { return p.title }
func (p *post) Author() *user  { return ada }

func (t *thing) ID() graphql.ID {
	if u, ok := t.value.(*user); ok {
		return u.ID()
	}
	return t.value.(*post).ID()
}
func (t *thing) ToUser() (*user, bool) { u, ok := t.value.(*user); return u, ok }
func (t *thing) ToPost() (*post, bool) { p, ok := t.value.(*post); return p, ok }

// addGraphQL adds a GraphQL API, the same one behind a token, one that hides its schema, and one with a very large schema.
func addGraphQL(mux *http.ServeMux) {
	open := serveGraphQL(graphql.MustParseSchema(graphQLSchema, &root{}))
	mux.HandleFunc("POST /graphql", open)
	mux.HandleFunc("POST /graphql/private", func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer "+graphQLToken {
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusUnauthorized)
			w.Write([]byte(`{"errors":[{"message":"a token is needed"}]}`))
			return
		}
		open(w, r)
	})
	mux.HandleFunc("POST /graphql/hidden", serveGraphQL(graphql.MustParseSchema(graphQLSchema, &root{}, graphql.DisableIntrospection())))
	mux.HandleFunc("POST /graphql/large", func(w http.ResponseWriter, _ *http.Request) {
		schema, err := largeSchema()
		if err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Content-Length", strconv.Itoa(len(schema)))
		w.Write(schema)
	})
}

func serveGraphQL(schema *graphql.Schema) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var body struct {
			Query         string         `json:"query"`
			OperationName string         `json:"operationName"`
			Variables     map[string]any `json:"variables"`
		}
		if !strings.HasPrefix(r.Header.Get("Content-Type"), "application/json") {
			http.Error(w, "the body must be application/json", http.StatusUnsupportedMediaType)
			return
		}
		if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20)).Decode(&body); err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(schema.Exec(r.Context(), body.Query, body.OperationName, body.Variables))
	}
}

// largeSchema is the answer to every query of /graphql/large: a schema with 5,000 types of 20 fields.
var largeSchema = sync.OnceValues(func() ([]byte, error) {
	const types, fields = 5000, 20
	var text strings.Builder
	text.WriteString("type Query { first: Type0 }\n")
	for i := range types {
		fmt.Fprintf(&text, "\"Number %d\"\ntype Type%d {\n", i, i)
		for f := range fields {
			fmt.Fprintf(&text, "field%d(first: Int = 10): [Type%d!]!\n", f, (i+f+1)%types)
		}
		text.WriteString("}\n")
	}
	schema, err := graphql.ParseSchema(text.String(), nil)
	if err != nil {
		return nil, err
	}
	found, err := schema.ToJSON()
	if err != nil {
		return nil, err
	}
	var answer bytes.Buffer
	answer.WriteString(`{"data":`)
	if err := json.Compact(&answer, found); err != nil {
		return nil, err
	}
	answer.WriteString("}")
	return answer.Bytes(), nil
})
