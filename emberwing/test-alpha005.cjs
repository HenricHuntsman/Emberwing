"use strict";
const { indexLines } = require("../browser/extensions/emberwing/extension/pages.js");
const assert = require("node:assert/strict");
const file = s => new Blob([s]);
async function test() {
  for (const n of [1, 19, 20, 21, 39, 40, 41, 1001]) {
    const lines = Array.from({length:n}, (_,i) => i % 3 ? "index " + i : "🔥 " + i);
    for (const tail of ["", "\r\n"]) {
      const idx = await indexLines(file(lines.join("\r\n") + tail));
      assert.equal(idx.count,n);
      const rows = [];
      for (let p = 0; p < idx.pages; p++) rows.push(...await idx.read(p));
      assert.deepEqual(rows,lines);
      assert.equal(await idx.search("🔥",n-1),0);
      assert.equal(await idx.search("absent"),-1);
      assert.equal(await idx.search("INDEX 1"),n > 1 ? 1 : -1);
    }
  }
  const large = await indexLines(file("x".repeat(524287) + "🔥\n\nLast"));
  assert.equal(await large.search("🔥"),0);
  assert.equal(await large.search("last"),2);
  assert.equal(await large.search("last",-1,()=>true),-1);
  assert.deepEqual((await large.read(0)).slice(1),["","Last"]);
  await assert.rejects(large.read(1), RangeError);
  assert.equal(await indexLines(file("abc"),()=>true),null);
  await assert.rejects(indexLines(file("")),/empty/);
  await assert.rejects(indexLines(file("x".repeat(1048577))), /1 MiB/);
  console.log("PASS page boundaries, CRLF, UTF-8, search, wrap, cancellation and limits");
}
test().catch(error => { console.error(error); process.exitCode = 1; });
