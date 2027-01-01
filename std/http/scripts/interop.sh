#!/bin/sh
# std/http/scripts/interop.sh
# Tries the server with curl, and the client with a
# server of Node and with Python's http.server, over
# the sockets of this machine. It prints what each
# said, and `interop: ok` when all is as expected.
# SNDL names the tool. Run from the root.
set -u
SNDL=${SNDL:-out/ci/sndl}
H=std/http/scripts
D=$(mktemp -d)
A= B= C=
trap 'kill $A $B $C 2>/dev/null; rm -rf "$D"' EXIT
"$SNDL" build $H/serve.sndl -o "$D/serve" > "$D/build.log" 2>&1 || { cat "$D/build.log"; exit 1; }
"$SNDL" build $H/fetch.sndl -o "$D/fetch" >> "$D/build.log" 2>&1 || { cat "$D/build.log"; exit 1; }
"$D/serve" 18081 & A=$!
node $H/other.js 18082 & B=$!
(cd "$D" && echo "a file" > file.txt && exec python3 -m http.server 18083 --bind 127.0.0.1 > /dev/null 2>&1) & C=$!
sleep 1
head -c 300000 /dev/zero > "$D/big"
{
  curl -s http://127.0.0.1:18081/a
  curl -s -d hello http://127.0.0.1:18081/b
  curl -s -H "Transfer-Encoding: chunked" -d hello http://127.0.0.1:18081/c
  curl -s -T "$D/big" http://127.0.0.1:18081/d
  curl -s -H "Expect: 100-continue" -T "$D/big" http://127.0.0.1:18081/e
  curl -s --http1.0 http://127.0.0.1:18081/f
  curl -s -I http://127.0.0.1:18081/g | head -1 | tr -d '\r'
  curl -s http://127.0.0.1:18081/h http://127.0.0.1:18081/i -w '%{num_connects}\n'
  curl -s -o /dev/null -w '%{http_code}\n' -H "Content-Length: 3" \
    -H "Transfer-Encoding: chunked" -d abc http://127.0.0.1:18081/j
  "$D/fetch" http://127.0.0.1:18082/chunks http://127.0.0.1:18082/gzip \
    http://127.0.0.1:18082/moved http://127.0.0.1:18082/close \
    http://127.0.0.1:18082/none http://127.0.0.1:18083/file.txt \
    http://127.0.0.1:18083/missing http://localhost:18081/self
} > "$D/got" 2>&1
cat > "$D/want" <<'X'
GET /a 0
POST /b 5
POST /c 5
PUT /d 300000
PUT /e 300000
GET /f 0
HTTP/1.1 200 OK
GET /h 0
1
GET /i 0
0
400
http://127.0.0.1:18082/chunks: 200 14 one
http://127.0.0.1:18082/gzip: 200 7000 zipped
http://127.0.0.1:18082/moved: 200 14 one
http://127.0.0.1:18082/close: 200 5 last
http://127.0.0.1:18082/none: 404 8 nothing
http://127.0.0.1:18083/file.txt: 200 7 a file
X
head -18 "$D/got" > "$D/first"
cat "$D/got"
cmp -s "$D/first" "$D/want" || { echo "interop: the first 18 lines are not as expected"; diff "$D/first" "$D/want"; exit 1; }
grep -q "missing: 404" "$D/got" && grep -q "self: 200" "$D/got" || { echo "interop: the last lines are not as expected"; exit 1; }
echo "interop: ok"
