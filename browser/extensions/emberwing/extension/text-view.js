"use strict";

(() => {
  const byId = id => document.getElementById(id);
  const out = byId("text-status");
  const rows = byId("text-rows");
  const controls = byId("text-controls");
  let index, current = 0, last = -1, term = "", job = 0;
  function close() {
    byId("text-name").textContent = "";
    job++;
    index = null;
    term = "";
    last = -1;
    current = 0;
    controls.hidden = true;
    byId("text-file").value = byId("text-query").value = "";
    byId("text-close").hidden = true;
    rows.replaceChildren();
    out.textContent = "";
  }
  async function display(page, focus = -1) {
    const id = ++job;
    try {
      const lines = await index.read(page);
      if (id !== job) return;
      const fragment = document.createDocumentFragment();
      lines.forEach((line, n) => {
        const number = page * 20 + n;
        const row = document.createElement("p");
        const label = document.createElement("strong");
        label.textContent = String(number + 1);
        const content = document.createElement(number === focus ? "mark" : "span");
        content.textContent = line;
        row.append(label, content);
        fragment.append(row);
      });
      rows.replaceChildren(fragment);
      current = page;
      byId("text-first").disabled = byId("text-prev").disabled = page === 0;
      byId("text-last").disabled = byId("text-next").disabled = page === index.pages - 1;
      out.textContent = "Page " + (page + 1) + " of " + index.pages.toLocaleString() +
        " · " + index.count.toLocaleString() + " lines" + (focus >= 0 ? " · Match on line " + (focus + 1) : "");
      if (focus >= 0) rows.querySelector("mark").scrollIntoView({block:"center"});
      else out.scrollIntoView({block:"nearest"});
    } catch {
      if (id === job) out.textContent = "Cannot read this page. Reopen the file.";
    }
  }
  byId("text-file").onchange = async event => {
    const file = event.target.files[0];
    if (!file) return;
    close();
    const id = ++job;
    byId("text-close").hidden = false;
    byId("text-name").textContent = file.name;
    try {
      const result = await indexLines(file, () => id !== job, pct => {
        out.textContent = "Indexing · " + pct + "%";
      });
      if (id !== job) return;
      index = result;
      controls.hidden = false;
      await display(0);
    } catch (error) {
      if (id === job) out.textContent = error.message;
    }
  };
  byId("text-first").onclick = () => display(0);
  byId("text-prev").onclick = () => display(current - 1);
  byId("text-next").onclick = () => display(current + 1);
  byId("text-last").onclick = () => display(index.pages - 1);
  byId("text-close").onclick = close;
  byId("text-search").onsubmit = async event => {
    event.preventDefault();
    const value = byId("text-query").value.trim().toLowerCase();
    if (!value || !index) return;
    const id = ++job;
    out.textContent = "Searching…";
    try {
      const result = await index.search(value, value === term ? last : -1, () => id !== job);
      if (id !== job) return;
      term = value;
      last = result;
      if (last === -1) out.textContent = "No match in this file.";
      else await display(Math.floor(last / 20), last);
    } catch {
      if (id === job) out.textContent = "Cannot search. Reopen the file.";
    }
  };
})();
