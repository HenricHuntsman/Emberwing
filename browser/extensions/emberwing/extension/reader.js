"use strict";

const el = id => document.getElementById(id);
const list = document.querySelector("main");
const pageSize = 20;
let messages = [], page = 0, match = -1, query = "", revision = 0;

function show(start) {
  page = Math.max(0, Math.min(start, messages.length - 1));
  const end = Math.min(messages.length, page + pageSize);
  const fragment = document.createDocumentFragment();
  for (let i = page; i < end; i++) {
    const row = document.createElement("article");
    const label = document.createElement("strong");
    label.textContent = (i + 1) + " · " + (messages[i].role === "user" ? "You" : "Assistant");
    const text = document.createElement("p");
    text.textContent = messages[i].text;
    row.append(label, text);
    fragment.append(row);
  }
  list.replaceChildren(fragment);
  el("range").textContent = (page + 1) + "–" + end + " of " + messages.length;
  el("first").disabled = el("prev").disabled = page === 0;
  el("next").disabled = el("last").disabled = end === messages.length;
  window.scrollTo(0, 0);
}

function clearReader() {
  messages = [];
  list.replaceChildren();
  el("controls").hidden = true;
  el("term").value = query = "";
  match = -1;
}

function display(rows, notice) {
  clearReader();
  if (!rows.length) {
    el("notice").textContent = "No messages found. Try a local export or another conversation.";
    return;
  }
  messages = rows;
  el("notice").textContent = notice;
  el("controls").hidden = false;
  el("importer").open = false;
  show(0);
}

el("first").onclick = () => show(0);
el("last").onclick = () => show(Math.floor((messages.length - 1) / pageSize) * pageSize);
el("next").onclick = () => show(page + pageSize);
el("prev").onclick = () => show(page - pageSize);
el("find").onsubmit = event => {
  event.preventDefault();
  const term = el("term").value.trim().toLowerCase();
  if (!term) return;
  if (term !== query) match = -1;
  query = term;
  for (let i = 1; i <= messages.length; i++) {
    const n = (match + i) % messages.length;
    if (messages[n].text.toLowerCase().includes(term)) {
      match = n;
      show(n);
      return;
    }
  }
  el("range").textContent = "No match.";
};

el("save").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob(messages.map(m =>
    m.role + "\n" + m.text + "\n\n"), { type: "text/plain;charset=utf-8" }));
  link.download = "Emberwing-conversation.txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
};

el("file").onchange = async () => {
  const file = el("file").files[0];
  if (!file) return;
  const task = ++revision;
  const choices = el("titles");
  clearReader();
  choices.hidden = true;
  choices.replaceChildren(new Option("Choose a conversation", ""));
  el("notice").textContent = "Indexing locally…";
  try {
    const { entries, skipped } = await indexExport(file, () => task !== revision);
    if (task !== revision) return;
    entries.forEach((entry, i) => choices.add(new Option(entry.label, String(i))));
    choices.hidden = !entries.length;
    el("notice").textContent = entries.length + " conversations found. " +
      (skipped ? skipped + " over 64 MiB skipped." : "");
    choices.onchange = async () => {
      const current = ++revision;
      clearReader();
      const entry = entries[choices.value];
      if (!entry) return;
      try {
        const raw = await file.slice(entry.start, entry.end).text();
        if (current === revision) display(branch(JSON.parse(raw)), entry.label);
      } catch {
        if (current === revision) el("notice").textContent = "Cannot read this branch.";
      }
    };
  } catch {
    if (task === revision) el("notice").textContent = "Cannot read this file. Choose an extracted conversations JSON file.";
  }
};

const source = new URL(location.href).searchParams.get("source");
if (source && /^\d+$/.test(source) && typeof browser !== "undefined") {
  const current = ++revision;
  el("notice").textContent = "Reading the loaded messages…";
  browser.tabs.sendMessage(Number(source), { type: "copy" }, { frameId: 0 })
    .then(result => {
      if (current !== revision) return;
      if (result.error) el("notice").textContent = result.error;
      else display(result.rows, "Text from loaded messages only. This copy may be incomplete.");
    }).catch(() => {
      if (current === revision) el("notice").textContent = "Tab unavailable. Try a local export.";
    });
}
