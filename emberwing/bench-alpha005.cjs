"use strict";
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { indexLines } = require("../browser/extensions/emberwing/extension/pages.js");

async function trial(mode, filename) {
  const file = await fs.openAsBlob(filename);
  const start = performance.now();
  let count, last, first, hit, keep;
  if (mode === "whole") {
    const data = (await file.text()).replace(/\n$/, "").split("\n");
    keep = data;
    count = data.length;
    first = data.slice(0, 20);
    last = data.slice(-20);
    hit = data.findIndex(line => line.toLowerCase().includes("final-marker"));
  } else {
    const data = await indexLines(file);
    keep = data;
    count = data.count;
    first = await data.read(0);
    last = await data.read(data.pages - 1);
    hit = await data.search("final-marker");
  }
  assert.equal(count, 100000);
  assert.equal(first.length, 20);
  assert.equal(last.length, 20);
  assert.equal(hit, count - 1);
  assert(last.at(-1).includes("FINAL-MARKER"));
  const elapsedMs = Math.round(performance.now() - start);
  const peakMiB = process.resourceUsage().maxRSS / 1024;
  assert(keep);
  console.log(JSON.stringify({mode,peakMiB,elapsedMs,count,hit}));
}

async function main() {
  if (process.argv[2]) return trial(process.argv[2], process.argv[3]);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "emberwing-"));
  try {
    const file = path.join(dir, "test.txt");
    const fd = fs.openSync(file, "wx");
    for (let batch = 0; batch < 100; batch++) {
      const block = Array.from({length:1000}, (_,i) => {
        const n = batch * 1000 + i;
        return (n + (n === 99999 ? " FINAL-MARKER" : " observation")).padEnd(1023,".") + "\n";
      });
      fs.writeFileSync(fd, block.join(""));
    }
    fs.closeSync(fd);
    const trials = [];
    for (const mode of ["whole","pages","pages","whole","whole","pages"]) {
      trials.push(JSON.parse(execFileSync(process.execPath, [__filename, mode, file], { encoding:"utf8" })));
    }
    console.log(JSON.stringify({platform:os.platform(),node:process.version,
      bytes:fs.statSync(file).size,trials},null,2));
  } finally {
    fs.rmSync(dir, {recursive:true,force:true});
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
