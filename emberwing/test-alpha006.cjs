"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const root = __dirname + "/../browser/extensions/emberwing/";
const read = file => fs.readFileSync(root + file, "utf8");
const attrs = new Set();
const turns = Array.from({ length: 100 }, (_, n) => ({n}));
const document = {
  documentElement: {
    hasAttribute: key => attrs.has(key),
    removeAttribute: key => attrs.delete(key),
    toggleAttribute: key => attrs.has(key) ? attrs.delete(key) : attrs.add(key),
  },
  querySelectorAll: () => turns,
};
let handler;
const browser = { runtime: {id:"test", onMessage:{addListener(fn) { handler = fn; }}} };
function getComputedStyle(node) {
  const hidden = attrs.has("data-emberwing-recent") && node.n < turns.length - 20;
  return {
    getPropertyValue: () => hidden ? "1" : "",
    display: hidden ? "none" : "block",
    contentVisibility: attrs.has("data-emberwing-paused") ? "visible" : "auto",
  };
}
vm.runInNewContext(read("extension/live.js"), {browser, document, getComputedStyle});
const send = type => handler({type}, {id:"test"});
async function test() {
  assert.match(read("extension/live.css"), /nth-last-child\(n \+ 21 of/);
  assert((await send("recent")).compactApplied);
  assert(!(await send("recent")).recent);
  await send("recent");
  const paused = await send("toggle");
  assert(paused.paused && !paused.recent);
  turns.length = 20;
  assert(!(await send("recent")).compactApplied);
  assert(!attrs.has("data-emberwing-paused"));
  const jar = read("jar.mn");
  const html = read("../../base/content/aboutEmberwing.html");
  for (const [dest, src] of [["emberwingPages.js","pages.js"],["emberwingTextView.js","text-view.js"]]) {
    assert(jar.includes("content/browser/" + dest + " (extension/" + src + ")"));
    assert(html.includes("chrome://browser/content/" + dest));
    assert(read("extension/" + src).length);
  }
  const script = read("extension/text-view.js");
  for (const [, id] of script.matchAll(/byId\("([^"]+)"\)/g)) {
    assert(html.includes('id="' + id + '"'), id);
  }
  const nodes = {};
  function node() {
    return {children:[], append(...items) { this.children.push(...items); },
      replaceChildren(fragment) { this.children = fragment?.children || []; },
      scrollIntoView() {}, querySelector() { return node(); }};
  }
  const ui = vm.createContext({document:{
    getElementById: id => nodes[id] ??= node(),
    createDocumentFragment:node, createElement:node,
  }});
  vm.runInContext(read("extension/pages.js"), ui);
  vm.runInContext(script, ui);
  const file = new Blob(["sample line\n".repeat(99999), "last marker"]);
  await nodes["text-file"].onchange({target:{files:[file]}});
  const rows = nodes["text-rows"];
  assert.equal(rows.children.length, 20);
  await nodes["text-last"].onclick();
  assert.equal(rows.children.at(-1).children[1].textContent, "last marker");
  nodes["text-query"].value = "last marker";
  await nodes["text-search"].onsubmit({preventDefault() {}});
  assert.match(nodes["text-status"].textContent, /Match on line 100000/);
  nodes["text-close"].onclick();
  assert.equal(rows.children.length, 0);
  console.log("PASS 100,000-line simulated browser reader, navigation, search and close");
  console.log("PASS Alpha006 package wiring and simulated recent, restore, pause and short chats");
}
test().catch(error => { console.error(error); process.exitCode = 1; });
