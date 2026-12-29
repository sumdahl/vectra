package main

import (
	"context"
	"testing"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	testgrpc "google.golang.org/grpc/interop/grpc_testing"
)

func TestGRPC(t *testing.T) {
	at, _ := startTest(t)
	conn, err := grpc.NewClient(at.GRPC[len("http://"):], grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	answer, err := testgrpc.NewTestServiceClient(conn).UnaryCall(context.Background(), &testgrpc.SimpleRequest{ResponseSize: 3})
	if err != nil || len(answer.GetPayload().GetBody()) != 3 {
		t.Fatalf("got %v, %v", answer, err)
	}
}
