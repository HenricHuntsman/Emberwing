#!/usr/bin/env python3
"""Pure reporting for Emberwing Alpha012 measurements; no browser access."""
import argparse
import html
import json
import math
import os
import statistics
from pathlib import Path

MODES = ("firefox", "emberwing-default", "emberwing-recent")
METRICS = ("loaded_MiB", "incremental_MiB", "peak_sampled_MiB", "load_s", "response_s")
PAIRS = ((MODES[0], MODES[1]), (MODES[0], MODES[2]), (MODES[1], MODES[2]))
def finite(x, minimum=0):
    return type(x) in (int, float) and math.isfinite(x) and x >= minimum

def samples(values):
    return isinstance(values, list) and len(values) == 10 and all(finite(x, 0.001) for x in values)

def timings(values):
    return isinstance(values, list) and len(values) == 3 and all(finite(x, 0.001) for x in values)

def live_valid(row):
    return (row.get("status") == "ok" and row.get("verified") is True
            and type(row.get("turns")) is int and row["turns"] > 20
            and samples(row.get("baseline")) and samples(row.get("loaded"))
            and finite(row.get("load_s"), 0.001) and timings(row.get("response_s")))

def offline_valid(row):
    return (row.get("status") == "ok" and row.get("verified") is True
            and samples(row.get("baseline")) and samples(row.get("loaded"))
            and finite(row.get("index_s"), 0.001)
            and all(finite(row.get(k), 0.001) for k in ("page_s", "search_s", "draft_s")))

def metrics(row):
    a, b = statistics.median(row["baseline"]), statistics.median(row["loaded"])
    return dict(loaded_MiB=b, incremental_MiB=b-a, peak_sampled_MiB=max(row["loaded"]),
                load_s=row["load_s"], response_s=statistics.median(row["response_s"]))

def summarize(data):
    out = {"live": {}, "comparisons": {}, "offline": {}}
    rounds = data.get("rounds", [])
    for mode in MODES:
        rows = [r["live"][mode] for r in rounds if mode in r.get("live", {})]
        valid = [metrics(r) for r in rows if live_valid(r)]
        out["live"][mode] = {"attempted": sum(r.get("status") not in (None, "pending") for r in rows),
                            "valid": len(valid), "scheduled": len(rows),
                            "medians": {k: statistics.median(v[k] for v in valid) for k in METRICS} if valid else {}}
    for left, right in PAIRS:
        pairs, excluded = [], []
        for rnd in rounds:
            if left not in rnd.get("live", {}) and right not in rnd.get("live", {}): continue
            a, b = (rnd.get("live", {}).get(m, {}) for m in (left, right))
            if not (live_valid(a) and live_valid(b)):
                excluded.append({"round": rnd["round"], "reason": "missing, failed or unconfirmed workload"})
                continue
            if a["turns"] != b["turns"]:
                excluded.append({"round": rnd["round"], "reason": "turn counts differ"})
                continue
            ma, mb = metrics(a), metrics(b)
            pairs.append({"round": rnd["round"], "turns": a["turns"],
                          "left": ma, "right": mb,
                          "saved_MiB": ma["loaded_MiB"]-mb["loaded_MiB"],
                          "saved_percent": 100*(ma["loaded_MiB"]-mb["loaded_MiB"])/ma["loaded_MiB"],
                          "incremental_saved_MiB": ma["incremental_MiB"]-mb["incremental_MiB"],
                          "load_saved_s": ma["load_s"]-mb["load_s"],
                          "response_saved_s": ma["response_s"]-mb["response_s"]})
        keys = ("saved_MiB", "saved_percent", "incremental_saved_MiB", "load_saved_s", "response_saved_s")
        out["comparisons"][left+" vs "+right] = {"n": len(pairs), "pairs": pairs, "excluded": excluded,
             "medians": {k: statistics.median(p[k] for p in pairs) for k in keys} if pairs else {}}
    rows = [r.get("offline", {}) for r in rounds if "offline" in r]
    good = [r for r in rows if offline_valid(r)]
    fields = ("index_s", "page_s", "search_s", "draft_s")
    out["offline"] = {"scheduled": len(rows),
                      "attempted": sum(r.get("status") not in (None, "pending") for r in rows),
                      "valid": len(good),
                      "medians": ({**{k: statistics.median(r[k] for r in good) for k in fields},
                                   "loaded_MiB": statistics.median(statistics.median(r["loaded"]) for r in good),
                                   "incremental_MiB": statistics.median(statistics.median(r["loaded"])-statistics.median(r["baseline"]) for r in good),
                                   "peak_sampled_MiB": statistics.median(max(r["loaded"]) for r in good)} if good else {})}
    return out

def render(data):
    s = summarize(data)
    def esc(v): return html.escape(str(v), quote=True)
    def num(v): return "—" if v is None else f"{v:.2f}"
    def table(headers, rows):
        return "<table><thead><tr>"+"".join("<th>"+esc(x)+"</th>" for x in headers)+"</tr></thead><tbody>"+ "".join("<tr>"+"".join("<td>"+esc(x)+"</td>" for x in row)+"</tr>" for row in rows)+"</tbody></table>"
    parts = ["<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Emberwing Alpha012 benchmark</title>",
             "<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#182438}table{border-collapse:collapse;width:100%;margin:12px 0 28px}th,td{border:1px solid #cbd5df;padding:8px;text-align:left}th{background:#e8edf4}h1,h2{color:#17355a}.notice{background:#fff1d2;padding:14px}small{color:#475569}</style>",
             "<h1>Emberwing Alpha012 · Fedora comparison</h1>",
             "<p class='notice'><strong>"+("SYNTHETIC TEST DATA — NOT PERFORMANCE EVIDENCE" if data.get("synthetic") else "Operator-confirmed local measurements; not a controlled laboratory benchmark")+"</strong>. The earlier 67.1% was a Node.js file experiment, not a live browser result.</p>",
             "<h2>Environment</h2>",
             table(["Field","Value"], [(k,v) for k,v in data.get("environment",{}).items()]),
             "<h2>Live conversation · valid workload medians</h2>",
             table(["Mode","Valid / attempted / scheduled","Loaded MiB","Increment MiB","Sampled peak MiB","Load s","Interaction s"],
                   [[m,f'{v["valid"]} / {v["attempted"]} / {v["scheduled"]}',*[num(v["medians"].get(k)) for k in METRICS]] for m,v in s["live"].items()]),
             "<p>Memory: scope anon + shmem, ten 1 s samples after five seconds; loaded memory includes baseline. Peak is the maximum of sampled loaded values, not a continuous peak. Timing is operator-observed elapsed time including focus changes, network and reaction time; interaction is median of three identical scroll cycles. No per-tab heap, GPU VRAM or browser-engine-only latency is measured.</p>",
             "<h2>Paired live results</h2><p>Positive savings favour the second mode; percent uses first mode's loaded median within each pair. All displayed deltas are medians of paired deltas, not differences of aggregate medians. No valid pair means no result.</p>",
             table(["Comparison","Valid pairs","Saved MiB","Saved %","Increment saved MiB","Load saved s","Interaction saved s"],
                   [[k,v["n"],*[num(v["medians"].get(x)) for x in ("saved_MiB","saved_percent","incremental_saved_MiB","load_saved_s","response_saved_s")]] for k,v in s["comparisons"].items()]),
             table(["Comparison","Round","Turns","First loaded MiB","Second loaded MiB","Saved %","Excluded reason"],
                   [[name,p["round"],p["turns"],num(p["left"]["loaded_MiB"]),num(p["right"]["loaded_MiB"]),num(p["saved_percent"]),""] for name,v in s["comparisons"].items() for p in v["pairs"]] +
                   [[name,p["round"],"—","—","—","—",p["reason"]] for name,v in s["comparisons"].items() for p in v["excluded"]]),
             "<h2>Offline reader · separate synthetic file workload</h2><p>Not comparable with a live conversation. File indexing, last-page navigation, whole-file search and local prompt drafting are timed separately. No model call or transmission is part of the workload.</p>",
             table(["Fixture","Valid / attempted / scheduled","Loaded MiB","Increment MiB","Sampled peak MiB","Index s","Page s","Search s","Draft s"],
                   [[data.get("fixture",{}).get("description","not run"),f'{s["offline"]["valid"]} / {s["offline"]["attempted"]} / {s["offline"]["scheduled"]}',
                     *[num(s["offline"]["medians"].get(k)) for k in ("loaded_MiB","incremental_MiB","peak_sampled_MiB","index_s","page_s","search_s","draft_s")]]]),
             "<h2>All attempts, including failures</h2>"]
    rows = []
    for rnd in data.get("rounds", []):
        for m,r in [*rnd.get("live",{}).items(), *([("offline",rnd["offline"])] if "offline" in rnd else [])]:
            b,l=r.get("baseline"),r.get("loaded")
            rows.append([rnd["round"],m,r.get("status","pending"),r.get("stage",""),r.get("reason",""),r.get("turns","—"),
                         num(statistics.median(b) if samples(b) else None),num(statistics.median(l) if samples(l) else None),
                         num(r.get("load_s",r.get("index_s"))),num(statistics.median(r["response_s"]) if timings(r.get("response_s")) else None)])
    parts += [table(["Round","Workload","Status","Stage","Reason","Turns","Baseline MiB","Loaded MiB","Load/index s","Interaction s"],rows),
              "<p>See measurements.json for raw sample arrays, offline operation times and attempt order. Profiles are separate and private. Version differences, warm cache, service variability, operator confirmation, scope attribution and mode-dependent visibility limit interpretation. A smaller memory value does not establish a faster browser or a smaller JavaScript heap.</p></html>"]
    return "\n".join(parts)

def atomic_write(path, text):
    path = Path(path)
    tmp = path.with_name(path.name+".tmp")
    fd = os.open(tmp, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp,path)
    finally:
        if tmp.exists(): tmp.unlink()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("measurements",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    data=json.loads(a.measurements.read_text())
    target=a.output or a.measurements.with_name("report.html")
    if target.resolve()==a.measurements.resolve(): p.error("Output must not overwrite input.")
    atomic_write(target,render(data))
    print(target)
if __name__=="__main__": main()
