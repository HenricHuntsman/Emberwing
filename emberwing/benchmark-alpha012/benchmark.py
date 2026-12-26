#!/usr/bin/env python3
"""Run on a regular Fedora desktop; no automation reads a live conversation."""
import argparse
import hashlib
import json
import os
import platform
import select
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from statistics import median
from report import atomic_write, render, MODES, summarize

CGROUP = Path("/sys/fs/cgroup")
MIB = 1024**2
COMMIT = "a3442a5b223894baa2e9e29e3742698ff0c5364e"
COUNT = """document.querySelectorAll('main :is(article, section):is([data-testid^="conversation-turn-"], [data-turn-id])').length"""

class Failed(Exception):
    pass

def cmd(args, timeout=15):
    return subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=timeout, check=True).stdout.strip()

def private_dir(p):
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    if p.is_symlink() or p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise SystemExit("Expected a private, user-owned directory: "+str(p))
    return p

def ask(prompt, timeout=None):
    print(prompt, end=" ", flush=True)
    if timeout is not None and not select.select([sys.stdin], [], [], timeout)[0]:
        print("\nDeadline reached; the next prompt is not a confirmation of this task.")
        raise Failed("timeout")
    r=sys.stdin.readline()
    if not r: raise EOFError
    return r.strip().lower()

def confirm(prompt):
    result=ask(prompt+" [yes / skip / fail / timeout]")
    if result != "yes":
        raise Failed({"skip":"operator skipped","fail":"operator reported failure","timeout":"operator reported timeout"}.get(result,"operator unconfirmed"))

def timed(prompt, limit):
    confirm("Prepare: "+prompt+" Press yes ONLY when ready to start.")
    start=time.monotonic()
    result=ask("GO — perform the action, then here enter yes when visibly complete (fail/timeout otherwise).",limit)
    elapsed=time.monotonic()-start
    if result != "yes":
        raise Failed("timeout" if result=="timeout" else "operator reported failed/incomplete action")
    return round(elapsed,3)

def get_count():
    x=ask("Enter ONLY the detected turn count (or skip):")
    if not x.isdecimal() or len(x)>8 or int(x)<=20:
        raise Failed("turn count unconfirmed / <=20")
    return int(x)

def group_for(unit, process):
    for _ in range(100):
        if process.poll() is not None: break
        try:
            rel=cmd(["systemctl","--user","show",unit,"--property=ControlGroup","--value"],3)
            if rel.endswith("/"+unit):
                p=CGROUP / rel.lstrip("/")
                if (p/"memory.stat").is_file():
                    return p
        except (OSError,subprocess.SubprocessError): pass
        time.sleep(.1)
    raise Failed("isolated scope unavailable")

def measure(group):
    stat=dict(line.split() for line in (group/"memory.stat").read_text().splitlines())
    used=int(stat["anon"])+int(stat["shmem"])
    if used<=0: raise Failed("no accounted browser memory")
    # Local process IDs are used to verify scope existence; never written to output.
    if not any((p.read_text().strip() for p in [group/"cgroup.procs", *group.glob("*/cgroup.procs")])):
        raise Failed("empty browser scope")
    return round(used/MIB,3)

def sample(group, process):
    print("Return focus to the one benchmark tab NOW. Stay idle 15 seconds.",flush=True)
    time.sleep(5)
    values=[]
    for _ in range(10):
        if process.poll() is not None: raise Failed("browser exited during sampling")
        values.append(measure(group))
        time.sleep(1)
    print(f"Sample median: {median(values):.2f} MiB")
    return values

def fixture(p, n):
    # No real transcript or private content. Five matching rows at the END.
    with p.open("x",encoding="utf-8",newline="\n") as f:
        for i in range(1,n+1):
            token=" EW012_UNIQUE_END" if i==n else ""
            if i>n-5: token+=" EW012_DRAFT_MARKER"
            f.write(f"Line {i:08d} | synthetic offline conversation sample | "+("abcd "*20)+token+"\n")
    os.chmod(p,0o600)
    with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    return {"description":f"{n:,} synthetic lines", "lines":n,"bytes":p.stat().st_size,"sha256":digest}

def trial(mode, binary, profile, row, persist, args, file=None):
    unit="ew012-"+uuid.uuid4().hex+".scope"
    proc=None
    def stage(s):
        row.update(stage=s); persist()
    def finish_scope():
        # Only our unique scope; never kill by browser name or normal profile.
        if proc is None or proc.poll() is not None: return
        print("Close ONLY the benchmark window. Waiting up to 20 seconds.")
        try: proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            try: cmd(["systemctl","--user","stop",unit],15)
            except (OSError,subprocess.SubprocessError): pass
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                row.update(cleanup="scope still running; close manually",status="failed",reason="scope cleanup unconfirmed")
    try:
        row.update(status="running",stage="launch");persist()
        profile.mkdir(mode=0o700,exist_ok=True)
        url="about:blank" if file else "https://chatgpt.com/"
        print("\n=== "+mode+" ===")
        proc=subprocess.Popen(["systemd-run","--user","--scope","--quiet","--unit="+unit,
             binary,"-no-remote","-profile",str(profile),url],stdin=subprocess.DEVNULL,
             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        group=group_for(unit,proc)
        stage("baseline")
        if file:
            confirm("Use Alt+Shift+Y > Read large text or log. Close the blank tab. Verify EMBERWING / ALPHA012, no other tabs, no file open. For stricter offline testing disconnect network before this session.")
        else:
            confirm("Sign in directly in this private profile (no sync). Open empty signed-in ChatGPT home. One maximised tab (same monitor/zoom), no onboarding or unrelated tabs. Stock Firefox must have no added extensions.")
            if mode.startswith("emberwing"):
                confirm("Verify popup header Emberwing · Alpha012 and extension version 0.0.12 in about:addons if shown. Close any extra tab. Do not install an older temporary extension.")
            if mode=="emberwing-recent":
                confirm("On HOME via Alt+Shift+Y choose Show newest 20 turns, check button now says Restore all turns; close popup. Navigate by sidebar WITHOUT full reload.")
            elif mode=="emberwing-default":
                confirm("On home use popup to ensure no recent mode or pause. Close popup.")
        row["baseline"]=sample(group,proc);persist()
        if file:
            stage("index")
            print("Synthetic fixture:",file)
            # Prepare selected file in picker before start; final click opens it.
            row["index_s"]=timed("Open file picker, select fixture without confirming. On GO confirm open; wait for Page 1 and correct line count, return here.",args.timeout)
            stage("reader memory")
            confirm(f"Page 1 shows {args.lines} lines total and only 20 rows. No draft open.")
            row["loaded"]=sample(group,proc);persist()
            stage("page")
            row["page_s"]=timed("Click Last; wait for last page with exact final line number.",args.timeout)
            stage("search")
            row["search_s"]=timed("Enter EW012_UNIQUE_END and Find next (start from a new query); wait for Match on final line.",args.timeout)
            stage("draft")
            row["draft_s"]=timed("Replace query with EW012_DRAFT_MARKER; click Prepare AI prompt locally; wait for five local excerpts and editable draft.",args.timeout)
            confirm("Verify five excerpts correspond to final five lines; clear draft, close file. Do not share or send prompt.")
        else:
            stage("load")
            row["load_s"]=timed("From home, open the SAME saved conversation via sidebar when GO appears. Wait for same final reply and scroll to bottom; return here. Never send a message.",args.timeout)
            stage("verify load")
            if mode=="firefox":
                confirm("Verify same first and last reply/turn range as the matched workload; stock Firefox, no Emberwing add-on. Count via Web Console (Ctrl+Shift+K), run the read-only expression printed below, then close console. Do not copy any conversation text.")
                print(COUNT)
            else:
                expected="Recent mode applied" if mode=="emberwing-recent" else "Offscreen rendering enabled"
                confirm("Verify same final reply and loaded turn range; Alt+Shift+Y must show '"+expected+" · N turns detected.' Close popup. Do not switch modes after timing.")
            row["turns"]=get_count();persist()
            stage("loaded memory")
            confirm("Restore bottom focus, close all developer tools/popups, keep browser maximised and stable at bottom.")
            row["loaded"]=sample(group,proc);persist()
            stage("interaction")
            row["response_s"]=[]
            for i in range(3):
                row["response_s"].append(timed(f"Cycle {i+1}/3: at bottom, press Page Up once; wait for visible text to settle; press Page Down once; wait for original final reply to settle. Return here.",args.timeout))
                persist()
            stage("verify workload after interactions")
            if mode=="firefox": print("Repeat the same Web Console count:",COUNT)
            else: print("Recheck popup status and count for this mode; close popup.")
            confirm("Same final reply still visible, no partial load, no changed mode, no stall/crash. Verify turn count again.")
            if get_count()!=row["turns"]: raise Failed("turn count changed during interaction")
        row.update(status="ok",verified=True,stage="complete")
    except Failed as e:
        row.update(status="failed",reason=str(e))
    except (OSError, subprocess.SubprocessError, KeyError, ValueError):
        row.update(status="failed",reason="scope/accounting/browser operation error")
    except (KeyboardInterrupt,EOFError):
        row.update(status="aborted",reason="operator interrupted")
        raise
    finally:
        try: finish_scope()
        finally: persist()

def resolve_browser(value, name):
    located=shutil.which(value) if value else None
    if not located: raise SystemExit("Missing executable for "+name+"; supply absolute path.")
    path=Path(located).resolve()
    try: v=cmd([str(path),"--version"],20)
    except (OSError,subprocess.SubprocessError): raise SystemExit("Cannot read installed binary version for "+name)
    if name not in v.lower(): raise SystemExit("Unexpected version identity for "+name)
    with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    return str(path),v.replace("\n"," "),digest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--firefox",default="firefox")
    p.add_argument("--emberwing",default="emberwing")
    p.add_argument("--rounds",type=int,default=3)
    p.add_argument("--timeout",type=int,default=180,help="Maximum seconds for each timed operation")
    p.add_argument("--lines",type=int,default=200000)
    p.add_argument("--only",choices=("both","live","offline"),default="both")
    p.add_argument("--state",type=Path,default=Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")/"emberwing-012-bench")
    a=p.parse_args()
    if not (1<=a.rounds<=20 and 15<=a.timeout<=900 and 100<=a.lines<=1000000): p.error("rounds 1–20, timeout 15–900, lines 100–1000000")
    if not sys.stdin.isatty() or os.geteuid()==0 or not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        p.error("Run as regular desktop user in an interactive terminal.")
    osinfo=platform.freedesktop_os_release()
    if osinfo.get("ID")!="fedora" or not (CGROUP/"memory.stat").exists(): p.error("Fedora and cgroup v2 required.")
    try: cmd(["systemd-run","--user","--scope","--quiet","true"])
    except (OSError,subprocess.SubprocessError): p.error("Working systemd user scopes required.")
    ew,ev,eh=resolve_browser(a.emberwing,"emberwing")
    env={"OS":osinfo.get("PRETTY_NAME","Fedora"),"kernel":platform.release(),"architecture":platform.machine(),
         "session":os.getenv("XDG_SESSION_TYPE","unknown"),"Emberwing":ev,"Emberwing executable SHA256":eh,
         "source target":COMMIT,"extension target":"0.0.12 (operator check, not binary provenance proof)",
         "timing deadline (s)":a.timeout,"profile policy":"dedicated per mode; reused only across rounds of this run",
         "workload verification":"operator confirms same conversation and turn count; no URL/content collected"}
    if a.only!="offline":
        ff,fv,fh=resolve_browser(a.firefox,"firefox")
        if os.path.samefile(ff,ew): p.error("Choose different Firefox and Emberwing binaries.")
        env.update({"Firefox":fv,"Firefox executable SHA256":fh})
    os.umask(0o077)
    state=private_dir(a.state.expanduser().absolute())
    run=state/(time.strftime("%Y%m%d-%H%M%S")+"-"+uuid.uuid4().hex[:8]);run.mkdir(mode=0o700)
    profiles=private_dir(run/"PRIVATE-profiles")
    results=private_dir(run/"reports")
    data={"schema":1,"synthetic":False,"environment":env,"rounds":[]}
    file=None
    if a.only!="live":
        file=run/"synthetic-offline.txt"
        data["fixture"]=fixture(file,a.lines)
    for n in range(1,a.rounds+1):
        order=list(MODES)
        order=order[(n-1)%3:]+order[:(n-1)%3]
        if ((n-1)//3)%2: order.reverse()
        rnd={"round":n,"order":order if a.only!="offline" else [],"live":{m:{"status":"pending"} for m in MODES} if a.only!="offline" else {}}
        if file: rnd["offline"]={"status":"pending"}
        data["rounds"].append(rnd)
    def persist():
        data["summary"]=summarize(data)
        atomic_write(results/"measurements.json",json.dumps(data,indent=2,allow_nan=False)+"\n")
        atomic_write(results/"report.html",render(data))
    persist()
    print("Reports (share only after review):",results)
    print("Private sign-ins and history (never share):",profiles)
    print("Choose one fixed conversation >20 detected turns. Same account, zoom, window position, no new messages. Keep it fixed across ALL rounds.")
    try:
        for rnd in data["rounds"]:
            for m in rnd["order"]:
                trial(m,ff if m=="firefox" else ew,profiles/m,rnd["live"][m],persist,a)
            if file:
                trial("offline",ew,profiles/"offline",rnd["offline"],persist,a,file)
    except (KeyboardInterrupt,EOFError):
        print("\nInterrupted; partial results saved.")
    finally:
        persist()
        print("Open locally:",results/"report.html")
if __name__=="__main__":main()
