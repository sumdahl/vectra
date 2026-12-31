package main

import (
	"context"
	"crypto/tls"
	"net"

	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/interop"
	testgrpc "google.golang.org/grpc/interop/grpc_testing"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/reflection"
	"google.golang.org/grpc/status"
)

// listenGRPC serves gRPC's own test service, which every gRPC library is tested with, and tells its schema.
func (s *server) listenGRPC(config *tls.Config) (string, error) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return "", err
	}
	scheme := "http://"
	options := []grpc.ServerOption{grpc.UnaryInterceptor(needJWT)}
	if config != nil {
		scheme = "https://"
		options = append(options, grpc.Creds(credentials.NewTLS(config)))
	}
	srv := grpc.NewServer(options...)
	testgrpc.RegisterTestServiceServer(srv, interop.NewTestServer())
	reflection.Register(srv)
	s.runningGRPC = append(s.runningGRPC, srv)
	go srv.Serve(listener)
	return scheme + listener.Addr().String(), nil
}

// needJWT checks the token of a call that has the metadata needs: jwt.
func needJWT(ctx context.Context, req any, _ *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
	if len(metadata.ValueFromIncomingContext(ctx, "needs")) > 0 {
		sent := metadata.ValueFromIncomingContext(ctx, "authorization")
		if len(sent) != 1 {
			return nil, status.Error(codes.Unauthenticated, "there has to be one login")
		}
		if _, err := readJWT(sent[0], ""); err != nil {
			return nil, status.Error(codes.Unauthenticated, err.Error())
		}
	}
	return handler(ctx, req)
}
