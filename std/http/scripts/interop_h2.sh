#!/bin/sh
# std/http/scripts/interop_h2.sh
# Tries HTTP/2 without TLS both ways over the
# sockets of this machine: the server with curl,
# and the client with a server of Node and with
# the server of this package. It prints what each
# said, and `interop: ok` when all is as expected.
# SNDL names the tool. Run from the root.
set -u
SNDL=${SNDL:-out/ci/sndl}
H=std/http/scripts
D=$(mktemp -d)
A= B= C=
trap 'kill $A $B $C 2>/dev/null; rm -rf "$D"' EXIT
for p in h2_serve h2_fetch pieces; do
  "$SNDL" build $H/$p.sndl -o "$D/$p" > "$D/build.log" 2>&1 || { cat "$D/build.log"; exit 1; }
done
"$D/h2_serve" 18091 & A=$!
node $H/h2_other.js 18092 & B=$!
"$D/pieces" 18093 & C=$!
sleep 1
head -c 3000000 /dev/zero > "$D/big"
N=http://127.0.0.1:18092
S=http://127.0.0.1:18091
{
  curl -s --http2-prior-knowledge $S/a
  curl -s --http2-prior-knowledge -d hello $S/b
  curl -s --http2-prior-knowledge -T "$D/big" $S/c
  curl -s --http2-prior-knowledge $S/d $S/e -w '%{http_version} %{num_connects}\n'
  curl -s $S/f -w '%{http_version}\n'
  "$D/h2_fetch" $N/hello $N/gzip $N/moved $N/big $N/trailers \
    $N/early $N/refuse $N/none many $N/count pieces $N/count \
    $N/sessions $N/leave $N/hello $N/sessions
  "$D/h2_fetch" $S/g many $S/h http://localhost:18091/i
  "$D/h2_fetch" pieces http://127.0.0.1:18093/j | wc -c
} > "$D/got" 2>&1
cat > "$D/want" <<'X'
GET /a 0
POST /b 5
PUT /c 3000000
GET /d 0
2 1
GET /e 0
2 0
GET /f 0
1.1
http://127.0.0.1:18092/hello: 200 22 hello 127.0.0.1:18092
http://127.0.0.1:18092/gzip: 200 7000 zipped
http://127.0.0.1:18092/moved: 200 22 hello 127.0.0.1:18092
http://127.0.0.1:18092/big: 200 2000000 big
http://127.0.0.1:18092/trailers: 200 14 with trailers
http://127.0.0.1:18092/early: 200 13 after a hint
http://127.0.0.1:18092/refuse: 200 22 taken the second time
http://127.0.0.1:18092/none: 404 8 nothing
http://127.0.0.1:18092/count: 100 of 100
http://127.0.0.1:18092/count: 200 PUT 300000 200011
http://127.0.0.1:18092/sessions: 200 14 1 connections
http://127.0.0.1:18092/leave: 200 8 leaving
http://127.0.0.1:18092/hello: 200 22 hello 127.0.0.1:18092
http://127.0.0.1:18092/sessions: 200 14 2 connections
http://127.0.0.1:18091/g: 200 9 GET /g 0
http://127.0.0.1:18091/h: 100 of 100
http://localhost:18091/i: 200 9 GET /i 0
300038
X
cat "$D/got"
cmp -s "$D/got" "$D/want" || { echo "interop: not as expected"; diff "$D/got" "$D/want"; exit 1; }
echo "interop: ok"
