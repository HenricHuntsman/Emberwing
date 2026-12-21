"use strict";

function branch(chat) {
  const messages = [];
  const seen = new Set();
  let id = chat.current_node;
  while (id) {
    if (seen.has(id) || !Object.hasOwn(chat.mapping, id)) {
      throw Error("Broken conversation branch.");
    }
    seen.add(id);
    const node = chat.mapping[id];
    const m = node.message;
    const role = m?.author?.role;
    if ((role === "user" || role === "assistant") &&
        !m.metadata?.is_visually_hidden_from_conversation) {
      const parts = m.content?.parts;
      const text = Array.isArray(parts) ? parts.filter(p => typeof p === "string").join("\n")
        : typeof m.content?.text === "string" ? m.content.text : "";
      if (text.trim()) messages.push({ role, text });
    }
    id = node.parent;
  }
  return messages.reverse();
}

async function indexExport(file, cancelled) {
  const max = 64 * 1024 * 1024;
  const reader = file.stream().getReader();
  const entries = [];
  let start = 0, depth = 0, offset = 0, skipped = 0;
  let quoted = false, escape = false;
  try {
    while (!cancelled()) {
      const { done, value } = await reader.read();
      if (done) break;
      for (let i = 0; i < value.length; i++, offset++) {
        const c = value[i];
        if (quoted) {
          if (escape) escape = false;
          else if (c === 92) escape = true;
          else if (c === 34) quoted = false;
        } else if (c === 34) quoted = true;
        else if (c === 123) {
          if (depth++ === 0) start = offset;
        } else if (c === 125 && --depth === 0) {
          const end = offset + 1;
          if (end - start > max) {
            skipped++;
            continue;
          }
          const item = JSON.parse(await file.slice(start, end).text());
          if (item.mapping && item.current_node) {
            const date = item.update_time ? new Date(item.update_time * 1000).toLocaleDateString() : "";
            entries.push({ start, end, label: date + " · " + (item.title || "Untitled") });
          }
          if (cancelled()) break;
        }
      }
    }
  } finally {
    await reader.cancel();
  }
  if (depth || quoted) throw Error("Incomplete JSON. Check the extracted file.");
  return { entries, skipped };
}
