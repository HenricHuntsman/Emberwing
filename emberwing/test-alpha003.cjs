const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const script = fs.readFileSync(__dirname + "/../browser/base/content/aboutEmberwing.js", "utf8");

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.attrs = {};
    this.style = {};
    this.dataset = {};
    this.clientWidth = 900;
    this.clientHeight = 616;
    this.scrollTop = 0;
  }
  click() {}
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  append(...items) {
    for (const i of items) this.children.push(...(i.tag === "fragment" ? i.children : [i]));
  }
  replaceChildren(...items) { this.children = []; this.append(...items); }
  querySelectorAll(tag) { return this.children.filter(c => c.tag === tag); }
  querySelector(selector) {
    const [, attr, value] = selector.match(/^\[([\w-]+)(?:="(\d+)")?\]$/);
    return this.children.find(c => value ? c.attrs[attr] === value : attr in c.attrs);
  }
}
let saved, openLab;
const nodes = {lab:{open:true, removeEventListener() {}, addEventListener(type, fn) { openLab = fn; }}, size:{value:"10000"}};
const document = {
  getElementById: id => nodes[id] ??= new Element(id),
  createElement: tag => new Element(tag),
  createDocumentFragment: () => new Element("fragment"),
};
const context = vm.createContext({
  Blob, URL:{createObjectURL(blob) { saved = blob; }}, setTimeout() {},
  document, performance, window:{addEventListener() {}}, requestAnimationFrame:fn => fn(),
});
vm.runInContext(script, context);
assert.equal(nodes.feed, undefined);
openLab();
const count = () => nodes.feed.querySelectorAll("article").length;
async function test() {
  assert.equal(count(), 12);
  assert.equal(nodes.feed.dataset.ready, "visible");
  nodes.last.onclick();
  assert.equal(nodes.feed.querySelector("[aria-current]").attrs["aria-posinset"], "10000");
  nodes.first.onclick();
  nodes.full.onclick();
  assert.equal(count(), 10000);
  assert.equal(nodes.feed.dataset.ready, "full");
  nodes.windowed.onclick();
  nodes.query.value = "lighthouse";
  nodes.search.onsubmit({preventDefault() {}});
  assert.equal(nodes.feed.querySelector("[aria-current]").attrs["aria-posinset"], "997");
  const load = (text, size = text.length) => {
    nodes.file.files = [{text:async () => text, size}];
    return nodes.file.onchange();
  };
  await load("one\r\n\n<script>alert(1)</script>\nthree");
  assert.equal(count(), 3);
  assert.equal(nodes.feed.querySelectorAll("article")[1].children[1].textContent,
    "<script>alert(1)</script>");
  nodes.save.onclick();
  assert(!(await saved.text()).includes("alert"));
  await load("x", 8 * 1024 * 1024 + 1);
  assert.match(nodes.notice.textContent, /8 MiB/);
  await load("x\n".repeat(50001));
  assert.match(nodes.notice.textContent, /50,000/);
  await load("   ");
  assert.equal(count(), 3);
  const pending = load("outdated");
  nodes.demo.onclick();
  await pending;
  assert.equal(count(),12);
  console.log("PASS Alpha003 simulated DOM, modes, navigation, search, import, limits and reset");
}
test().catch(error => { console.error(error); process.exitCode = 1; });
