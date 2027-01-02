// cli/scripts/check-doc-search.js <search.js> <index>
// Runs the search of the pages over the index of a
// package, as check-doc.sh asks: by name first, then
// by the words of the summary.
"use strict";
const fs = require("fs");
const search = require(require("path").resolve(process.argv[2]));
const window = {};
new Function("window", fs.readFileSync(process.argv[3], "utf8"))(window);
const index = window.sndlDocIndex;
let bad = 0;
function expect(what, found, wanted) {
  if (found === wanted) return;
  bad = 1;
  console.log("FAIL  " + what + ": expected " + wanted + ", found " + found);
}
function first(q) {
  const r = search(index, q);
  return r.length === 0 ? "" : r[0][0];
}
expect("the whole name", first("shop.total"), "shop.total");
expect("the last name", first("withTax"), "shop.withTax");
expect("any case of letters", first("WITHTAX"), "shop.withTax");
expect("the start of a name", first("firstW"), "shop.firstWhere");
expect("a part of a type", first("BadCount"), "shop.Refusal.BadCount");
expect("a name before a summary", first("rate"), "shop.rates.Rates.rate");
expect("the words of a summary", first("smallest unit"), "shop.Money");
expect("a module", first("shop.rates"), "shop.rates");
expect("nothing", search(index, "zebra").length, 0);
expect("an empty query", search(index, "  ").length, 0);
expect("at most so many", search(index, "s", 3).length, 3);
expect("the address", search(index, "withTax")[0][2], "shop.html#withTax");
process.exit(bad);
