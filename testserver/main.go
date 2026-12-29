// Command testserver behaves like real APIs, good and bad, so that Vectra is
// tested against something that shares no code with it. It never ships.
//
// It prints one line of JSON with its addresses when it is ready, and stops
// when its standard input closes.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
)

func main() {
	if err := run(os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "testserver:", err)
		os.Exit(1)
	}
}

func run(stdin io.Reader, stdout io.Writer) error {
	s, err := start()
	if err != nil {
		return err
	}
	defer s.close()
	if err := json.NewEncoder(stdout).Encode(s.addresses); err != nil {
		return err
	}
	_, err = io.Copy(io.Discard, stdin)
	return err
}
