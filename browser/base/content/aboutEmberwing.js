"use strict";

function startLab() {
  const el = id => document.getElementById(id);
  const feed = el("feed");
  const runs = [];
  let imported = false, ticket = 0;
  let messages, height, windowed = true, selected = -1, lastQuery = "";
  let previous = "", revision = 0, frame = 0, elapsed = null;
  function range(n, top, viewport, row, compact) {
    if (!compact) return [0, n];
    return [Math.max(0, Math.floor(Math.max(0, top) / row) - 8),
      Math.min(n, Math.ceil((top + viewport) / row) + 8)];
  }
  function findNext(data, query, start) {
    for (let step = 1; step <= data.length; step++) {
      const i = (start + step) % data.length;
      if (data[i].toLowerCase().includes(query)) return i;
    }
    return -1;
  }
  function stats() {
    el("stats").textContent = feed.querySelectorAll("article").length + " of " +
      messages.length.toLocaleString() + " message elements mounted · " +
      (elapsed === null ? "Rendering…" : elapsed + " ms at last mode or size change");
  }
  function render(top) {
    top = Math.max(0, Math.min(top, Math.max(0, messages.length * height - feed.clientHeight)));
    const n = messages.length;
    const [a,b] = range(n, top, feed.clientHeight, height, windowed);
    const key = a + "/" + b;
    if (key === previous) return;
    previous = key;
    const fragment = document.createDocumentFragment();
    function space(count) {
      const spacer = document.createElement("div");
      spacer.setAttribute("aria-hidden","true");
      spacer.style.height = count * height + "px";
      fragment.append(spacer);
    }
    space(a);
    for (let i = a; i < b; i++) {
      const row = document.createElement("article");
      row.style.height = height + "px";
      row.setAttribute("role","listitem");
      row.setAttribute("aria-posinset", i + 1);
      row.setAttribute("aria-setsize", n);
      if (i === selected) row.setAttribute("aria-current","true");
      const title = document.createElement("strong");
      title.textContent = "Message " + (i + 1);
      const body = document.createElement("p");
      body.textContent = imported ? messages[i] : messages[i].split(" · ")[1];
      row.append(title,body);
      fragment.append(row);
    }
    space(n-b);
    feed.replaceChildren(fragment);
    stats();
  }
  function rebuild(compact, reset = false) {
    const token = ++revision;
    const anchor = reset ? 0 : Math.max(0, Math.floor(feed.scrollTop / height));
    height = feed.clientWidth < 550 ? 236 : 154;
    windowed = compact;
    el("windowed").setAttribute("aria-pressed", compact);
    el("full").setAttribute("aria-pressed", !compact);
    previous = "";
    elapsed = null;
    delete feed.dataset.ready;
    const start = performance.now();
    render(anchor * height);
    feed.scrollTop = anchor * height;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (revision !== token) return;
      elapsed = Math.round(performance.now()-start);
      feed.dataset.ready = compact ? "visible" : "full";
      runs.push({mode: compact ? "visible" : "full", messages:messages.length,
        mounted:feed.querySelectorAll("article").length, width:feed.clientWidth,
        height:feed.clientHeight, secondFrameMs:elapsed});
      stats();
    }));
  }
  function reset() {
    ticket++;
    imported = false;
    el("file").value = "";
    el("query").value = "";
    el("size").disabled = false;
    selected = -1;
    lastQuery = "";
    el("notice").textContent = "";
    messages = Array.from({length:Number(el("size").value)}, (_,i) =>
      "Message " + (i+1) + " · " + (i % 997 === 996 ?
        "The lighthouse came into view just after sunset. " :
        "A notebook from the coast records the weather each hour. ") +
      "Observation " + (i+1) + " reports a sea breeze and a temperature of " + (16+i%12) + " °C.");
    rebuild(windowed,true);
  }
  function jump(i) {
    selected = i;
    feed.querySelector("[aria-current]")?.removeAttribute("aria-current");
    feed.scrollTop = i * height;
    render(feed.scrollTop);
    feed.querySelector('[aria-posinset="' + (i+1) + '"]')?.setAttribute("aria-current","true");
    el("notice").textContent = "Message " + (i+1) + " of " + messages.length;
  }
  feed.onscroll = () => {
    if (!frame) frame = requestAnimationFrame(() => { frame = 0; render(feed.scrollTop); });
  };
  function parseTranscript(text) {
    const rows = [];
    for (const [line] of text.matchAll(/[^\r\n]+/g)) {
      if (line.trim()) rows.push(line);
      if (rows.length > 50000) throw Error("Too many messages. Use at most 50,000 lines.");
    }
    if (!rows.length) throw Error("This file contains no messages.");
    return rows;
  }
  el("file").onchange = async () => {
    const file = el("file").files[0];
    if (!file) return;
    const id = ++ticket;
    try {
      if (file.size > 8 * 1024 * 1024) throw Error("Choose a file up to 8 MiB.");
      const text = await file.text();
      if (id !== ticket) return;
      messages = parseTranscript(text);
      imported = true;
      selected = -1;
      lastQuery = "";
      el("query").value = "";
      el("size").disabled = true;
      el("notice").textContent = "Transcript loaded locally.";
      rebuild(true, true);
    } catch (error) {
      if (id === ticket) el("notice").textContent = error.message;
    } finally {
      if (id === ticket) el("file").value = "";
    }
  };
  el("demo").onclick = reset;
  el("size").onchange = reset;
  el("windowed").onclick = () => rebuild(true);
  el("full").onclick = () => rebuild(false);
  el("first").onclick = () => jump(0);
  el("last").onclick = () => jump(messages.length-1);
  el("search").onsubmit = event => {
    event.preventDefault();
    const query = el("query").value.trim().toLowerCase();
    if (!query) return;
    const match = findNext(messages,query,query === lastQuery ? selected : -1);
    lastQuery = query;
    if (match >= 0) jump(match);
    else el("notice").textContent = "No matching message.";
  };
  el("save").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(runs,null,2)],{type:"application/json"}));
    link.download = "emberwing-runs.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),10000);
  };
  window.addEventListener("resize", () => rebuild(windowed));
  reset();
}

const lab = document.getElementById("lab");
lab.addEventListener("toggle", function activate() {
  if (lab.open) {
    lab.removeEventListener("toggle", activate);
    startLab();
  }
});
