"use strict";

// Store only page offsets. A line may span multiple reads.
async function indexLines(file, cancelled = () => false, progress = () => {}) {
  const offsets = [0];
  const chunk = 512 * 1024;
  const maxLine = 1024 * 1024;
  let start = 0, count = 0;
  function line(end) {
    if (end - start > maxLine) throw Error("A line exceeds 1 MiB. Split long lines first.");
    start = end;
    if (++count % 20 === 0) offsets.push(end);
  }
  for (let pos = 0; pos < file.size; pos += chunk) {
    if (cancelled()) return null;
    const bytes = new Uint8Array(await file.slice(pos, pos + chunk).arrayBuffer());
    for (let i = bytes.indexOf(10); i !== -1; i = bytes.indexOf(10, i + 1)) {
      line(pos + i + 1);
    }
    if (pos + bytes.length - start > maxLine) throw Error("A line exceeds 1 MiB. Split long lines first.");
    if (count > 5000000) throw Error("Split files longer than five million lines.");
    if (!cancelled()) progress(Math.floor(100 * (pos + bytes.length) / file.size));
  }
  if (start < file.size) line(file.size);
  if (!count) throw Error("This file is empty.");
  if (count > 5000000) throw Error("Split files longer than five million lines.");
  if (offsets.at(-1) !== file.size) offsets.push(file.size);
  async function read(page) {
    if (!Number.isInteger(page) || page < 0 || page >= offsets.length - 1) {
      throw RangeError("Page out of range");
    }
    const text = await file.slice(offsets[page], offsets[page + 1]).text();
    return text.replace(/\n$/, "").split("\n").map(s => s.replace(/\r$/, ""));
  }
  async function search(term, previous = -1, stop = () => false) {
    const key = term.toLowerCase();
    if (!key) return -1;
    const first = Math.floor((previous + 1) / 20);
    for (let pass = 0; pass < 2; pass++) {
      const until = pass ? previous + 1 : count;
      let p = pass ? 0 : first;
      while (p * 20 < until) {
        if (stop()) return -1;
        let end = p + 1;
        while (end * 20 < until && offsets[end + 1] - offsets[p] <= chunk) end++;
        const block = await file.slice(offsets[p], offsets[end]).text();
        let number = p * 20;
        for (const row of block.split("\n")) {
          if (number >= until) break;
          if ((pass || number > previous) && row.toLowerCase().includes(key)) return number;
          number++;
        }
        p = end;
      }
    }
    return -1;
  }
  return { count, pages: offsets.length - 1, read, search };
}
if (typeof module !== "undefined" && module.exports) module.exports = { indexLines };
