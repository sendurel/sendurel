// std/http/scripts/verdict.go
// What Go's net/http says of the same requests, for
// compare.py: hexadecimal lines on the standard input.
package main

import (
	"bufio"
	"bytes"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"os"
)

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 1<<22), 1<<22)
	for in.Scan() {
		data, _ := hex.DecodeString(in.Text())
		r := bufio.NewReader(bytes.NewReader(data))
		req, err := http.ReadRequest(r)
		if err != nil {
			fmt.Println("400")
			continue
		}
		body, err := io.ReadAll(req.Body)
		if err != nil {
			fmt.Println("400")
			continue
		}
		rest, _ := io.ReadAll(r)
		fmt.Printf("200 %s %s %s %d\n", req.Method,
			hex.EncodeToString([]byte(req.RequestURI)),
			hex.EncodeToString(body), len(rest))
	}
}
