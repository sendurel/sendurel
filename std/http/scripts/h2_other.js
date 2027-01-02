// std/http/scripts/h2_other.js
// A server of Node that speaks HTTP/2 without TLS,
// for interop_h2.sh: gzip, a redirect, a body that
// it counts, a large answer, trailers, an answer
// before the answer, a stream that it refuses once,
// and a connection that it leaves.
const http2 = require('http2');
const zlib = require('zlib');
let sessions = 0;
let refused = false;
const server = http2.createServer();
server.on('session', () => { sessions++; });
server.on('stream', (stream, headers) => {
  const path = headers[':path'];
  const session = stream.session;
  stream.on('error', () => {});
  if (path === '/hello') {
    stream.respond({ ':status': 200 });
    stream.end('hello ' + headers[':authority'] + '\n');
  } else if (path === '/gzip') {
    stream.respond({ ':status': 200, 'content-encoding': 'gzip' });
    stream.end(zlib.gzipSync('zipped\n'.repeat(1000)));
  } else if (path === '/moved') {
    stream.respond({ ':status': 302, location: '/hello' });
    stream.end();
  } else if (path === '/count') {
    let n = 0;
    stream.on('data', (d) => { n += d.length; });
    stream.on('end', () => {
      stream.respond({ ':status': 200 });
      stream.write(headers[':method'] + ' ' + n + '\n');
      for (let k = 0; k < 40; k++) stream.write(Buffer.alloc(5000, 120));
      stream.end();
    });
  } else if (path === '/big') {
    stream.respond({ ':status': 200, 'content-length': 2000000 });
    stream.end(Buffer.from('big\n'.repeat(500000)));
  } else if (path === '/trailers') {
    stream.respond({ ':status': 200 }, { waitForTrailers: true });
    stream.on('wantTrailers', () => {
      stream.sendTrailers({ 'x-sum': '1' });
    });
    stream.end('with trailers\n');
  } else if (path === '/early') {
    stream.additionalHeaders({ ':status': 103, link: '</a>' });
    stream.respond({ ':status': 200 });
    stream.end('after a hint\n');
  } else if (path === '/refuse') {
    if (!refused) {
      refused = true;
      stream.close(http2.constants.NGHTTP2_REFUSED_STREAM);
    } else {
      stream.respond({ ':status': 200 });
      stream.end('taken the second time\n');
    }
  } else if (path === '/leave') {
    stream.respond({ ':status': 200 });
    stream.end('leaving\n');
    session.goaway();
  } else if (path === '/sessions') {
    stream.respond({ ':status': 200 });
    stream.end(sessions + ' connections\n');
  } else {
    stream.respond({ ':status': 404 });
    stream.end('nothing\n');
  }
});
server.listen(Number(process.argv[2]), '127.0.0.1');
