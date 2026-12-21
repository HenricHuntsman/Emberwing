"use strict";

const el = id => document.getElementById(id);
function openReader(tabId) {
  const url = new URL(browser.runtime.getURL("reader.html"));
  if (tabId !== undefined) url.searchParams.set("source", tabId);
  browser.tabs.create({ url: url.href });
}
el("local").onclick = () => openReader();

async function check(type) {
  try {
    const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
    const result = await browser.tabs.sendMessage(tab.id, { type }, { frameId: 0 });
    el("status").textContent = result.paused ? "Paused on this page." :
      result.active ? "Offscreen rendering enabled · " + result.count + " turns detected." :
      "No optimised turns detected yet. Try the reader if the page stalls.";
    el("toggle").disabled = false;
    el("toggle").textContent = result.paused ? "Resume on this page" : "Pause on this page";
    el("copy").disabled = false;
    el("copy").onclick = () => openReader(tab.id);
  } catch {
    el("status").textContent = "Open or reload chatgpt.com after loading the add-on. Save any draft before reloading.";
    el("toggle").disabled = el("copy").disabled = true;
  }
}
el("toggle").onclick = () => check("toggle");
check("status");
el("large").onclick = () => browser.tabs.create({ url: browser.runtime.getURL("text.html") });
