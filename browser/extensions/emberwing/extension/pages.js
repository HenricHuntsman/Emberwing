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
  async function* scan(begin, until, stop) {
    let p = Math.floor(begin / 20);
    while (p * 20 < until && !stop()) {
      let end = p + 1;
      while (end * 20 < until && offsets[end + 1] - offsets[p] <= chunk) end++;
      const block = await file.slice(offsets[p], offsets[end]).text();
      if (stop()) return;
      const rows = block.split("\n");
      yield {rows, base: p * 20, limit: Math.min(end * 20, until)};
      p = end;
    }
  }
  async function search(term, previous = -1, stop = () => false) {
    const key = term.trim().toLowerCase();
    if (!key || previous >= count || previous < -1) return -1;
    for (const [start, end] of [[previous + 1, count], [0, previous + 1]]) {
      for await (const {rows, base, limit} of scan(start, end, stop)) {
        if (stop()) return -1;
        for (let i = Math.max(0, start - base); base + i < limit; i++) {
          if (rows[i].toLowerCase().includes(key)) return base + i;
        }
      }
    }
    return -1;
  }
  async function passages(query, stop = () => false) {
    const terms = [...new Set(query.slice(0, 256).toLowerCase().split(/\s+/).filter(Boolean))].slice(0, 8);
    const hits = [];
    if (!terms.length) return hits;
    for await (const {rows, base, limit} of scan(0, count, stop)) {
      for (let number = base; number < limit; number++) {
        const row = rows[number - base].replace(/\r$/, "");
        if (stop()) return [];
        const lower = row.toLowerCase();
        let score = 0, first = Infinity;
        for (const word of terms) {
          const pos = lower.indexOf(word);
          if (pos >= 0) {
            score++;
            first = Math.min(first, pos);
          }
        }
        if (!score || (hits.length === 5 && hits[4].score >= score)) continue;
        const start = Math.max(0, first - 100);
        const excerpt = (start ? "…" : "") + row.slice(start, start + 480) +
          (start + 480 < row.length ? "…" : "");
        hits.push({number, score, excerpt});
        hits.sort((a, b) => b.score - a.score || a.number - b.number);
        if (hits.length > 5) hits.pop();
        if (hits.length === 5 && hits[4].score === terms.length) return hits;
      }
    }
    return stop() ? [] : hits;
  }
  return { count, pages: offsets.length - 1, read, search, passages };
}
if (typeof module !== "undefined" && module.exports) module.exports = { indexLines };
