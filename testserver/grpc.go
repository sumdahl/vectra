package main

import (
	"crypto/tls"
	"net"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/interop"
	testgrpc "google.golang.org/grpc/interop/grpc_testing"
	"google.golang.org/grpc/reflection"
)

// listenGRPC serves gRPC's own test service, which every gRPC library is tested with, and tells its schema.
func (s *server) listenGRPC(config *tls.Config) (string, error) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return "", err
	}
	scheme := "http://"
	var options []grpc.ServerOption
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
