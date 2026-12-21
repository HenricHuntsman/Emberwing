"use strict";

const selector = 'main :is(article, section):is([data-testid^="conversation-turn-"], [data-turn-id])';
const pauseAttribute = "data-emberwing-paused";

const recentAttribute = "data-emberwing-recent";
function statusReport() {
  const turns = document.querySelectorAll(selector);
  const recent = document.documentElement.hasAttribute(recentAttribute);
  const first = turns[0];
  const last = turns[turns.length - 1];
  return {
    count: turns.length,
    recent,
    compactApplied: Boolean(recent && turns.length > 20 &&
      getComputedStyle(first).getPropertyValue("--emberwing-older").trim() === "1" &&
      getComputedStyle(first).display === "none" && getComputedStyle(last).display !== "none"),
    paused: document.documentElement.hasAttribute(pauseAttribute),
    active: Boolean(first && getComputedStyle(first).contentVisibility === "auto"),
  };
}

function snapshot() {
  const rows = [];
  let length = 0;
  for (const node of document.querySelectorAll('main [data-message-author-role]')) {
    const role = node.getAttribute("data-message-author-role");
    if (role !== "assistant" && role !== "user") continue;
    const text = node.textContent.trim();
    if (!text) continue;
    length += text.length;
    if (length > 8000000 || rows.length >= 50000) {
      return { error: "The page is too large for a safe copy. Use the local export reader." };
    }
    rows.push({ role, text });
  }
  return { rows };
}

browser.runtime.onMessage.addListener((message, sender) => {
  if (sender.id !== browser.runtime.id) return undefined;
  if (message.type === "copy") return Promise.resolve(snapshot());
  const root = document.documentElement;
  if (message.type === "recent") {
    root.removeAttribute(pauseAttribute);
    root.toggleAttribute(recentAttribute);
    return Promise.resolve(statusReport());
  }
  if (message.type === "toggle") {
    root.toggleAttribute(pauseAttribute);
    if (root.hasAttribute(recentAttribute)) root.removeAttribute(recentAttribute);
  }
  if (message.type === "toggle" || message.type === "status") {
    return Promise.resolve(statusReport());
  }
  return undefined;
});
