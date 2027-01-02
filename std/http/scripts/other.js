// std/http/scripts/other.js
// A server of Node for interop.sh: chunks, gzip, a
// redirect, a kept connection, and a body that it
// counts and sends back in pieces.
const http = require('http');
const zlib = require('zlib');
http.createServer((req, res) => {
  if (req.url === '/chunks') {
    res.write('one\n'); res.write('two\n'); res.end('three\n');
  } else if (req.url === '/gzip') {
    res.writeHead(200, { 'Content-Encoding': 'gzip' });
    res.end(zlib.gzipSync('zipped\n'.repeat(1000)));
  } else if (req.url === '/moved') {
    res.writeHead(302, { Location: '/chunks' }); res.end();
  } else if (req.url === '/close') {
    res.writeHead(200, { Connection: 'close' }); res.end('last\n');
  } else if (req.url === '/count') {
    let n = 0;
    req.on('data', (d) => { n += d.length; });
    req.on('end', () => {
      res.write(req.headers['transfer-encoding'] + ' ' + n + '\n');
      for (let k = 0; k < 40; k++) res.write(Buffer.alloc(5000, 120));
      res.end();
    });
  } else {
    res.writeHead(404); res.end('nothing\n');
  }
}).listen(Number(process.argv[2]), '127.0.0.1');
