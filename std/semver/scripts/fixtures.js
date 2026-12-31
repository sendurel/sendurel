// std/semver/scripts/fixtures.js <node-semver>
// Writes data/node-semver.json from the folder
// test/fixtures of a checkout of npm/node-semver,
// for tests/fixtures.sndl. Run from the root:
//
//   node std/semver/scripts/fixtures.js <checkout>
//
// Taken whole: comparisons, equality, valid-versions
// and invalid-versions. A text only npm's loose
// reading takes, as `v1.2.3`, goes to `refused`.
//
// Of the ranges, those that say what a range of ours
// says. Ours is `^`, but before 1.0 it is `~`, so
// `^0.0.1` means another thing and is left out, and
// so are the other operators, `x`, `*`, `||`, `-`
// between two versions and `includePrerelease`.
//
// Left out, since the package has no such function:
// increments, truncations, range-intersection,
// comparator-intersection, and version-not-gt-range
// and version-not-lt-range, which do not say whether
// a range takes the version.
'use strict'
const fs = require('fs')
const path = require('path')
const root = path.resolve(process.argv[2])
const load = (n) => require(path.join(root, 'test/fixtures', n + '.js'))

const isLoose = (o) => o === true || Boolean(o && o.loose)
const strict = /^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$/
const out = {
  valid: [], refused: [], tooBig: [], greater: [], equal: [],
  takes: [], leaves: [], bounds: [], badRanges: [],
}
const refuse = (t) => {
  if (!out.refused.includes(t)) out.refused.push(t)
}

// a pair is used when both texts are versions; what
// is not a version must be refused
function pair (to, a, b) {
  if (strict.test(a) && strict.test(b)) to.push([a, b])
  for (const t of [a, b]) if (!strict.test(t)) refuse(t)
}
for (const [a, b] of load('comparisons')) pair(out.greater, a, b)
for (const [a, b] of load('equality')) pair(out.equal, a, b)
for (const [t, major, minor, patch, pre, build] of load('valid-versions')) {
  if (strict.test(t)) {
    out.valid.push([t, major, minor, patch, pre.join('.'), build.join('.')])
  } else refuse(t)
}
for (const [t, why] of load('invalid-versions')) {
  if (typeof t !== 'string') continue
  // npm stops at 2^53, and SemVer nowhere
  if (why === 'too big') out.tooBig.push(t)
  else refuse(t)
}

// the text of ours that means the same, or null
function ours (range) {
  const m = /^([~^]?)((\d+)(?:\.(\d+)(?:\.(\d+)(?:[-+].*)?)?)?)$/.exec(range)
  if (!m || /\s/.test(range)) return null
  const [, op, text, major, minor, patch] = m
  if (minor === undefined) return text
  if (major !== '0') return op === '^' ? text : null
  if (op === '~') return text
  if (op === '' ) return patch === undefined ? text : null
  return minor === '0' && patch !== undefined ? null : text
}
const add = (to, range, version, options) => {
  const r = ours(range)
  if (r !== null && !isLoose(options) && strict.test(version)) {
    to.push([r, version])
  }
}
for (const [r, v, o] of load('range-include')) {
  if (!(o && o.includePrerelease)) add(out.takes, r, v, o)
}
// what is left out with pre-releases included is left
// out without them too
for (const n of ['range-exclude', 'version-gt-range', 'version-lt-range']) {
  for (const [r, v, o] of load(n)) add(out.leaves, r, v, o)
}
for (const [r, canonical, o] of load('range-parse')) {
  if (o !== undefined) continue
  const text = ours(r)
  if (canonical === null) {
    // not those that only npm's limit refuses
    if (!/\d{16}/.test(r)) out.badRanges.push(r)
  } else if (text !== null) {
    const m = /^(?:>=(\S+) )?<(\S+)-0$/.exec(canonical)
    if (m) out.bounds.push([text, m[1] || '0.0.0', m[2]])
  }
}
const lines = Object.entries(out).map(([k, rows]) =>
  `  ${JSON.stringify(k)}: [\n` +
  rows.map((r) => '    ' + JSON.stringify(r)).join(',\n') + '\n  ]')
const to = path.join(__dirname, '../data')
fs.writeFileSync(path.join(to, 'node-semver.json'), `{\n${lines.join(',\n')}\n}\n`)
fs.copyFileSync(path.join(root, 'LICENSE'), path.join(to, 'node-semver-LICENSE'))
for (const [k, rows] of Object.entries(out)) console.log(k, rows.length)
