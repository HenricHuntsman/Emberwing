const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const dir = __dirname + "/../browser/extensions/emberwing/extension/";
const source = name => fs.readFileSync(dir + name, "utf8");
const manifest = JSON.parse(source("manifest.json"));
assert.deepEqual(manifest.content_scripts[0].matches, ["https://chatgpt.com/*"]);
assert.equal(manifest.content_scripts[0].run_at, "document_start");
assert(!manifest.permissions && !manifest.background);
assert.match(source("live.css"), /content-visibility: auto/);
let handler;
let paused = false;
const turns = Array.from({ length: 10000 }, (_, i) => ({
  textContent: "Text " + i,
  getAttribute: () => i % 2 ? "assistant" : "user",
}));
const document = {
  documentElement: {
    hasAttribute: key => key === "data-emberwing-paused" && paused,
    toggleAttribute: () => { paused = !paused; },
  },
  querySelectorAll: () => turns,
};
const browser = { runtime: {id: "test", onMessage: {addListener(fn) { handler = fn; }}} };
vm.runInNewContext(source("live.js"), {
  browser, document, getComputedStyle: () => ({contentVisibility: paused ? "visible" : "auto"}),
});
const { indexExport, branch } = vm.runInNewContext(
  source("export.js") + "\n({indexExport, branch})"
);
const request = type => handler({type}, {id:"test"});
const node = (parent, text, role = "user") =>
  ({parent, message: {author: {role}, content: {parts: [text]}}});

async function test() {
  assert.equal(handler({type:"copy"}, {id:"different"}), undefined);
  assert.equal((await request("status")).count, 10000);
  assert.equal((await request("toggle")).paused, true);
  assert.equal((await request("toggle")).active, true);
  const copied = await request("copy");
  assert.equal(copied.rows.length, 10000);
  assert.equal(copied.rows[9999].text, "Text 9999");
  const chat = {
    title: 'Sunday } "🔥" {', current_node:"c",
    mapping:{a:node(null,"first"), b:node("a","hidden","system"),
             c:node("b","selected","assistant"), d:node("a","unselected")},
  };
  const file = new Blob([JSON.stringify([chat, {...chat, title:"x".repeat(70000)}])]);
  const {entries} = await indexExport(file, () => false);
  assert.equal(entries.length, 2);
  for (const item of entries) {
    const parsed = JSON.parse(await file.slice(item.start,item.end).text());
    assert.equal(branch(parsed).map(row => row.text).join(" "), "first selected");
  }
  chat.mapping.a.parent = "c";
  assert.throws(() => branch(chat), /Broken/);
  await assert.rejects(indexExport(new Blob(["[{"]), () => false), /Incomplete/);
  class Element {
    constructor() { this.children = []; }
    append(...args) { this.children.push(...args); }
    replaceChildren(fragment) { this.children = fragment?.children || []; }
  }
  const ids = {};
  const main = new Element();
  const context = vm.createContext({
    URL, location:{href:"file:///reader.html"}, window:{scrollTo() {}},
    document: {
      getElementById: id => ids[id] ??= new Element(),
      querySelector: () => main,
      createDocumentFragment: () => new Element(),
      createElement: () => new Element(),
    },
  });
  vm.runInContext(source("reader.js"), context);
  context.display(copied.rows, "test");
  assert.equal(main.children.length, 20);
  ids.last.onclick();
  assert.equal(main.children[19].children[1].textContent, "Text 9999");
  ids.term.value = "Text 8765";
  ids.find.onsubmit({preventDefault() {}});
  assert.equal(main.children[0].children[1].textContent, "Text 8765");
  console.log("PASS simulated live controls, 10,000 messages, 20-row reader, search and export branches");
}
test().catch(error => { console.error(error); process.exitCode = 1; });
