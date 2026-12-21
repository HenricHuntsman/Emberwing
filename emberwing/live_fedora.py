"""Interactive live-tab memory measurement without browser automation or access to chat text."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
CGROUP = Path("/sys/fs/cgroup")
MIB = 1024 * 1024


def measure(group):
    stat = dict(line.split() for line in (group / "memory.stat").read_text().splitlines())
    used = int(stat["anon"]) + int(stat["shmem"])
    if used <= 0 or not (group / "cgroup.procs").read_text().strip():
        raise RuntimeError("The measurement group has no active browser.")
    return round(used / MIB, 3)


def sample(group, process):
    print("Keep the selected tab visible and idle for 15 seconds.", flush=True)
    time.sleep(5)
    values = []
    for _ in range(10):
        if process.poll() is not None:
            raise RuntimeError("Browser closed before measurement finished.")
        values.append(measure(group))
        time.sleep(1)
    print(f"Median {median(values):.1f} MiB")
    return values


def compare(trials):
    result = {}
    for name, left, right in [
        ("firefox_vs_default", "firefox", "default"),
        ("firefox_vs_recent", "firefox", "recent"),
        ("default_vs_recent", "default", "recent"),
    ]:
        pairs = []
        for row in trials:
            a, b = row.get(left), row.get(right)
            if not a or not b:
                continue
            if left == "default" and a["turns"] != b["turns"]:
                continue
            before, after = median(a["live"]), median(b["live"])
            if before <= 0:
                raise ValueError("Invalid baseline")
            delta = before - after
            pairs.append({
                "round": row["round"], "before_MiB": before, "after_MiB": after,
                "saved_MiB": delta, "saved_percent": 100 * delta / before,
                "incremental_saved_MiB": delta - median(a["blank"]) + median(b["blank"]),
            })
        result[name] = {"pairs": pairs, "n": len(pairs)}
        if pairs:
            result[name]["medians"] = {
                k: round(median(p[k] for p in pairs), 2) for k in pairs[0] if k != "round"
            }
    return result


def group_for(unit, process):
    for _ in range(100):
        if process.poll() is not None:
            break
        response = subprocess.run(
            ["systemctl", "--user", "show", unit, "--property=ControlGroup", "--value"],
            text=True, capture_output=True
        )
        path = response.stdout.strip()
        if path.endswith("/" + unit):
            group = CGROUP / path.lstrip("/")
            if (group / "memory.stat").is_file():
                return group
        time.sleep(0.1)
    raise RuntimeError("Could not verify an isolated systemd scope for this browser.")


def collect(name, binary, folder, row, persist):
    profile = folder / name
    profile.mkdir(exist_ok=True, mode=0o700)
    unit = "ew" + uuid.uuid4().hex + ".scope"
    print(f"\nOpening {name} in its separate benchmark profile.", flush=True)
    process = subprocess.Popen([
        "systemd-run", "--user", "--scope", "--quiet", "--unit=" + unit,
        binary, "-no-remote", "-profile", str(profile), "https://chatgpt.com/"
    ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        group = group_for(unit, process)
        ready = input("Sign in in the browser. Keep one maximised tab on the empty ChatGPT home page. "
                      "Press Enter when ready, or type skip if unavailable. ")
        if ready.strip():
            row["failures"].append(name + ": home unavailable")
            return
        blank = sample(group, process)
        modes = ["firefox"] if name == "firefox" else ["default", "recent"]
        if name == "emberwing" and row["round"] % 2 == 0:
            modes.reverse()
        print("Open the same saved chat, wait for the last reply, then scroll to the bottom. "
              "Do not send a message or enter any URL in this terminal.")
        for mode in modes:
            turns = None
            if mode == "firefox":
                ok = input("Stock Firefox, no add-on. Type yes if the same final reply is visible, "
                           "or press Enter to record an incomplete load. ")
                if ok.strip().lower() != "yes":
                    row["failures"].append("firefox: incomplete load")
                    continue
            else:
                instruction = ("Restore all turns and verify Offscreen rendering enabled"
                               if mode == "default" else
                               "Choose Show newest 20 turns and verify Recent mode applied")
                print("Alt+Shift+Y. " + instruction + ". Close the popup and return to the bottom.")
                count = input("If the same final reply is visible, enter the detected turn count. "
                              "Press Enter if unavailable or unconfirmed. ").strip()
                if not count.isdecimal() or int(count) <= (20 if mode == "recent" else 0):
                    row["failures"].append(mode + ": mode or load unconfirmed")
                    continue
                turns = int(count)
            row[mode] = {"blank": blank, "live": sample(group, process), "turns": turns}
            persist()
    except (OSError, RuntimeError) as error:
        row["failures"].append(name + ": scope or browser unavailable")
        print(error)
    finally:
        persist()
        if process.poll() is None:
            print("Close only this benchmark browser now. Waiting for it to exit.", flush=True)
            process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--firefox", default=shutil.which("firefox"))
    parser.add_argument("--emberwing", default=str(ROOT / "obj-emberwing/dist/bin/emberwing"))
    args = parser.parse_args()
    osinfo = platform.freedesktop_os_release()
    if osinfo["ID"] != "fedora":
        parser.error("Run inside a Fedora desktop session. Detected " + osinfo["PRETTY_NAME"])
    if os.geteuid() == 0 or not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        parser.error("Use a regular desktop user.")
    if not 1 <= args.rounds <= 20:
        parser.error("Select 1 to 20 rounds.")
    versions = {}
    for name in ("firefox", "emberwing"):
        binary = getattr(args, name)
        if not binary or not os.access(binary, os.X_OK):
            parser.error("Missing executable for " + name)
        version = subprocess.check_output([binary, "--version"], text=True, timeout=20).strip()
        if name not in version.lower():
            parser.error("Unexpected version for " + name)
        versions[name] = version
    if os.path.samefile(args.firefox, args.emberwing):
        parser.error("Please select two different browser executables.")
    if not (CGROUP / "memory.stat").exists():
        parser.error("cgroup v2 memory accounting required.")
    subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "true"], check=True)
    state = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "emberwing-006"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        parser.error("Use a private, user-owned state directory.")
    report = state / ("live-" + time.strftime("%Y%m%d-%H%M%S") + ".json")
    data = {"os": osinfo["PRETTY_NAME"], "kernel": platform.release(),
            "versions": versions, "metric": "scope anon + shmem MiB",
            "validation": "User-confirmed conversation and modes", "trials": []}
    print("Local profiles retain sign-ins under", state)
    print("Report location", report)
    report.touch(mode=0o600, exist_ok=False)

    def persist():
        data["summary"] = compare(data["trials"])
        tmp = report.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2))
        tmp.replace(report)

    for number in range(1, args.rounds + 1):
        row = {"round": number, "failures": []}
        data["trials"].append(row)
        order = ["firefox", "emberwing"]
        if number % 2 == 0:
            order.reverse()
        for name in order:
            collect(name, getattr(args, name), state, row, persist)
    for title, result in data["summary"].items():
        if not result["n"]:
            print(title, "no valid pair")
        else:
            m = result["medians"]
            print(f"{title} · {result['n']} pair(s) · {m['saved_MiB']:+.2f} MiB "
                  f"({m['saved_percent']:+.2f}%) saved")
    print("Report saved to", report)


if __name__ == "__main__":
    main()
