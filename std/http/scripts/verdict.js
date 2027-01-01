// std/http/scripts/verdict.js
// What Node's parser (llhttp) says of the same
// requests, for compare.py: hexadecimal lines on the
// standard input. It does not tell how many bytes are
// left, so that field is `-`.
const { HTTPParser } = require('_http_common');
const lines = require('fs').readFileSync(0, 'utf8').split('\n');
const out = [];
for (const line of lines) {
  if (line === '' && out.length === lines.length - 1) break;
  const data = Buffer.from(line, 'hex');
  const p = new HTTPParser();
  p.initialize(HTTPParser.REQUEST, {});
  let head = null;
  let done = false;
  const body = [];
  p[HTTPParser.kOnHeadersComplete] = (maj, min, headers, method, url) => {
    if (head === null) head = { method, url };
  };
  p[HTTPParser.kOnBody] = (b, start, len) => {
    if (!done) body.push(start === undefined ? b : b.slice(start, start + len));
  };
  p[HTTPParser.kOnMessageComplete] = () => { done = true; };
  let r = data.length ? p.execute(data) : 0;
  if (!(r instanceof Error)) { const f = p.finish(); if (f instanceof Error && !done) r = f; }
  if ((r instanceof Error && !done) || !done || head === null) { out.push('400'); continue; }
  const name = HTTPParser.methods ? HTTPParser.methods[head.method] : head.method;
  out.push(`200 ${name} ${Buffer.from(head.url, 'latin1').toString('hex')} ` +
    `${Buffer.concat(body).toString('hex')} -`);
}
console.log(out.join('\n'));
