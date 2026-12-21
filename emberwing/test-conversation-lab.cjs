const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const html = fs.readFileSync(__dirname + "/conversation-lab.html", "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
new vm.Script(script);
const { range, findNext } = vm.runInNewContext(
  script.slice(script.indexOf("function range"), script.indexOf("function stats")) +
    "({range, findNext})"
);
for (const count of [1000, 10000]) {
  for (const height of [154, 236]) {
    for (const viewport of [224, 616, 1080]) {
      const end = count * height - viewport;
      for (const top of [0, 1, 13 * height, Math.floor(end / 2), end - 1, end]) {
        const [a, b] = range(count, top, viewport, height, true);
        assert(a >= 0 && b <= count && a < b);
        assert(a * height <= top && b * height >= top + viewport);
        assert(b - a <= Math.ceil(viewport / height) + 17);
        assert.deepEqual([...range(count, top, viewport, height, false)], [0, count]);
      }
    }
  }
}
const data = ["Island", "Coast", "Island"];
assert.equal(findNext(data, "island", -1), 0);
assert.equal(findNext(data, "island", 0), 2);
assert.equal(findNext(data, "island", 2), 0);
assert.equal(findNext(data, "missing", 1), -1);
console.log("PASS: 72 viewport cases, full range, search and wraparound");
