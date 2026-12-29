// ext/color/scripts/check_colorjs.mjs
// Compares ext/color with colorjs.io (npm) on random
// colors: conversions between all spaces, fitting
// into a gamut, mixing, differences and contrast.
//   sndl build -o /tmp/color ext/color/tools/main.sndl
//   npm install colorjs.io    (in some folder)
//   node check_colorjs.mjs /tmp/color \
//     <folder>/node_modules/colorjs.io [seed]
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [driver, library, seedText] = process.argv.slice(2);
const Color = (await import(pathToFileURL(join(resolve(library), "src/index.js")))).default;

let state = BigInt(seedText ?? "1");
function random() {
  state = (state * 6364136223846793005n + 1442695040888963407n) & 0xffffffffffffffffn;
  return Number(state >> 11n) / 2 ** 53;
}
const pick = list => list[Math.floor(random() * list.length)];

// our name -> theirs, and the usual range of the parts
const U = [0, 1];
const spaces = {
  "srgb": ["srgb", U, U, U], "srgb-linear": ["srgb-linear", U, U, U],
  "display-p3": ["p3", U, U, U], "display-p3-linear": ["p3-linear", U, U, U],
  "a98-rgb": ["a98rgb", U, U, U], "prophoto-rgb": ["prophoto", U, U, U],
  "rec2020": ["rec2020", U, U, U],
  "xyz-d50": ["xyz-d50", U, U, U], "xyz-d65": ["xyz-d65", U, U, U],
  "hsl": ["hsl", [0, 360], [0, 100], [0, 100]],
  "hsv": ["hsv", [0, 360], [0, 100], [0, 100]],
  "hwb": ["hwb", [0, 360], [0, 60], [0, 60]],
  "lab": ["lab", [0, 100], [-125, 125], [-125, 125]],
  "lch": ["lch", [0, 100], [0, 150], [0, 360]],
  "oklab": ["oklab", U, [-0.4, 0.4], [-0.4, 0.4]],
  "oklch": ["oklch", U, [0, 0.4], [0, 360]],
};
const hueAt = { hsl: 0, hsv: 0, hwb: 0, lch: 2, oklch: 2 };

function made(name, alpha = 1) {
  const coords = spaces[name].slice(1).map(([low, high]) => low + random() * (high - low));
  return { name, coords, alpha };
}
const said = c => [c.name, ...c.coords, c.alpha].join(" ");
const theirs = c => new Color(spaces[c.name][0], c.coords, c.alpha);
// They keep the hue of a gray between HWB and HSV,
// and we drop it.
const parts = c => [...c.coords, c.alpha].map(x => (x === null || Number.isNaN(x) ? NaN : Number(x)));

const cases = [];
const add = (line, space, want, slack = 1e-7) => cases.push({ line, space, want, slack });
const names = Object.keys(spaces);
const rgb = ["srgb", "display-p3", "a98-rgb", "prophoto-rgb", "rec2020"];

for (let i = 0; i < 20000; i++) {
  const c = made(pick(names)), to = pick(names);
  add(["convert", said(c), to], to, parts(theirs(c).to(spaces[to][0])));
}
for (let i = 0; i < 4000; i++) {
  const c = made(pick(names)), to = pick(rgb);
  add(["fit", said(c), to], to, parts(theirs(c).toGamut({ space: spaces[to][0], method: "css" }).to(spaces[to][0])), 1e-5);
}
for (let i = 0; i < 8000; i++) {
  // colorjs fits both ends into the space first, so
  // they start inside the smallest one
  const a = made("srgb", random()), b = made("srgb", random());
  const t = random(), to = pick(names), hue = pick(["shorter", "longer", "increasing", "decreasing"]);
  const range = theirs(a).range(theirs(b), { space: spaces[to][0], hue, premultiplied: true });
  add(["mix", said(a), said(b), t, to, hue], to, parts(range(t)));
}
for (let i = 0; i < 6000; i++) {
  const a = made(pick(names)), b = made(pick(names));
  const [m, method] = pick([["2000", "2000"], ["76", "76"], ["ok", "OK"]]);
  add(["difference", said(a), said(b), m], null, [theirs(a).deltaE(theirs(b), method)]);
}
for (let i = 0; i < 4000; i++) {
  const a = made("srgb"), b = made("srgb");
  // they take the exact luminance of sRGB, and WCAG
  // its rounded numbers
  add(["contrast", said(a), said(b)], null, [theirs(a).contrast(theirs(b), "WCAG21")], 2e-3);
}

const file = join(mkdtempSync(join(tmpdir(), "color-")), "cases");
writeFileSync(file, cases.map(c => c.line.join("\t")).join("\n") + "\n");
const out = execFileSync(resolve(driver), [file], { encoding: "utf8", maxBuffer: 1 << 28 }).trimEnd().split("\n");
if (out.length !== cases.length) throw new Error(`${out.length} lines for ${cases.length} cases`);

const wrong = {}, seen = {};
cases.forEach((c, i) => {
  const op = c.line[0];
  seen[op] = (seen[op] ?? 0) + 1;
  if (op === "convert" && c.space === "hsv" && c.want[1] === 0) c.want[0] = NaN;
  const got = out[i].split(" ").map(x => (x === "none" ? NaN : Number(x)));
  const ok = got.length === c.want.length && got.every((x, k) => {
    const y = c.want[k];
    if (Number.isNaN(x) || Number.isNaN(y)) return Number.isNaN(x) && Number.isNaN(y);
    let d = Math.abs(x - y);
    if (c.space && hueAt[c.space] === k) d = Math.min(d, Math.abs(360 - d));
    return d <= c.slack * Math.max(1, Math.abs(y));
  });
  if (ok) return;
  wrong[op] = (wrong[op] ?? 0) + 1;
  if (wrong[op] <= 5) console.log(c.line.join(" | "), "\n  ours  ", out[i], "\n  theirs", c.want.join(" "));
});
for (const op of Object.keys(seen)) console.log(`${op}: ${seen[op]} cases, ${wrong[op] ?? 0} differ`);
process.exit(Object.keys(wrong).length ? 1 : 0);
