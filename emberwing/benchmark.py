"""Fedora Alpha003 comparison. Run as a normal user in a systemd desktop session."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "browser/base/content"
CASES = ("firefox-full", "firefox-visible", "emberwing-full", "emberwing-visible")
MIB = 1024**2


def fixture(directory):
    for ext in ("css", "js"):
        name = "aboutEmberwing." + ext
        shutil.copyfile(SRC / name, directory / name)
    shutil.copyfile(ROOT / "browser/branding/unofficial/default64.png", directory / "icon.png")
    extension = ROOT / "browser/extensions/emberwing/extension"
    for src, dest in (("pages.js", "emberwingPages.js"), ("text-view.js", "emberwingTextView.js")):
        shutil.copyfile(extension / src, directory / dest)
    html = (SRC / "aboutEmberwing.html").read_text()
    html = html.replace("chrome://browser/content/", "").replace(
        "chrome://branding/content/icon64.png", "icon.png"
    ).replace("chrome:", "'self'")
    page = directory / "reader.html"
    page.write_text(html)
    return page.as_uri()


def metric(group):
    fields = dict(line.split() for line in (group / "memory.stat").read_text().splitlines())
    value = (int(fields["anon"]) + int(fields["shmem"])) / MIB
    if value <= 0:
        raise RuntimeError("Missing memory charge in trial scope")
    return value


def sample(group):
    time.sleep(4)
    values = []
    for _ in range(7):
        values.append(metric(group))
        time.sleep(0.5)
    return values


def trial(args):
    from selenium import webdriver
    from selenium.webdriver.firefox.service import Service
    from selenium.webdriver.support.ui import WebDriverWait

    group = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split("::")[-1].lstrip("/")
    if group.name != args.unit + ".scope":
        raise RuntimeError("No dedicated trial scope")
    metric(group)
    engine, mode = args.case.split("-")
    options = webdriver.FirefoxOptions()
    options.binary_location = getattr(args, engine)
    options.add_argument("-headless")
    options.add_argument("-no-remote")
    with tempfile.TemporaryDirectory() as tmp:
        url = fixture(Path(tmp)) if engine == "firefox" else "about:emberwing"
        service = Service(executable_path=args.driver) if args.driver else Service()
        with webdriver.Firefox(service=service, options=options) as browser:
            browser.set_window_size(1280, 900)
            browser.set_page_load_timeout(60)
            browser.get("about:blank")
            pid = browser.capabilities["moz:processID"]
            if str(pid) not in (group / "cgroup.procs").read_text().split():
                raise RuntimeError("Browser escaped the measurement group")
            blank = sample(group)
            browser.get(url)
            run = browser.execute_script
            wait = WebDriverWait(browser, 45)

            def ready(value):
                wait.until(lambda d: run(
                    "return document.querySelector('#feed')?.dataset.ready"
                ) == value)

            run("document.getElementById('lab').open = true")
            ready("visible")
            if mode == "full":
                run("document.querySelector('#full').click()")
                ready("full")
            for target in ("last", "first"):
                run("document.getElementById(arguments[0]).click()", target)
                expected = "10000" if target == "last" else "1"
                wait.until(lambda d: run(
                    "return document.querySelector('#feed [aria-current]')?.getAttribute('aria-posinset')"
                ) == expected)
            info = run("""
              const feed = document.querySelector('#feed');
              return {mounted:feed.querySelectorAll('article').length,
                      total:feed.querySelector('article').getAttribute('aria-setsize'),
                      width:feed.clientWidth, height:feed.clientHeight};
            """)
            if info["total"] != "10000" or not (
                info["mounted"] == 10000 if mode == "full" else 0 < info["mounted"] < 100
            ):
                raise RuntimeError(f"Unexpected workload: {info}")
            loaded = sample(group)
            if str(pid) not in (group / "cgroup.procs").read_text().split():
                raise RuntimeError("Browser moved during measurement")
            browser.get("about:blank")
            recovery = sample(group)
            return dict(case=args.case, version=browser.capabilities["browserVersion"],
                        binary=options.binary_location, page=info, blank=blank,
                        loaded=loaded, recovery=recovery,
                        increase=median(loaded) - median(blank))


def summary(rows):
    result = {}
    for case in CASES:
        subset = [r for r in rows if r["case"] == case]
        result[case] = {key: median(median(r[key]) for r in subset)
                        for key in ("blank", "loaded", "recovery")}
        result[case]["increase"] = median(r["increase"] for r in subset)
    for name, before, after in (
        ("cross_browser", "firefox-full", "emberwing-visible"),
        ("rendering_only", "emberwing-full", "emberwing-visible"),
        ("matched_visible", "firefox-visible", "emberwing-visible"),
        ("matched_full", "firefox-full", "emberwing-full"),
    ):
        base = result[before]["loaded"]
        saved = base - result[after]["loaded"]
        result[name] = dict(before=before, after=after, saved_MiB=saved,
                            saved_percent=100 * saved / base if base else None,
                            incremental_saved_MiB=result[before]["increase"] - result[after]["increase"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firefox", default=shutil.which("firefox"))
    parser.add_argument("--emberwing", default=str(ROOT / "obj-emberwing/dist/bin/emberwing"))
    parser.add_argument("--driver", default=shutil.which("geckodriver"))
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--case", choices=CASES, help=argparse.SUPPRESS)
    parser.add_argument("--unit", help=argparse.SUPPRESS)
    parser.add_argument("--result", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.case:
        args.result.write_text(json.dumps(trial(args)))
        return
    osinfo = platform.freedesktop_os_release()
    if osinfo["ID"] != "fedora":
        parser.error("Run on Fedora. Detected " + osinfo["PRETTY_NAME"])
    if os.geteuid() == 0 or args.rounds < 1:
        parser.error("Use a regular user and at least one round")
    for name in ("firefox", "emberwing"):
        path = getattr(args, name)
        if not path or not os.access(path, os.X_OK):
            parser.error(f"Missing executable --{name}")
    if os.path.samefile(args.firefox, args.emberwing):
        parser.error("Choose two different binaries")
    import selenium
    out = Path("alpha003-" + time.strftime("%Y%m%d-%H%M%S") + ".json")
    data = dict(os=osinfo["PRETTY_NAME"], kernel=platform.release(),
                selenium=selenium.__version__, metric="scope anon + shmem, MiB",
                revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                trials=[])
    with out.open("x") as stream:
        json.dump(data, stream)
    with tempfile.TemporaryDirectory() as tmp:
        result = Path(tmp) / "trial.json"
        for i in range(args.rounds):
            k = i % len(CASES)
            for case in CASES[k:] + CASES[:k]:
                unit = "emberwing-" + uuid.uuid4().hex
                print(f"Round {i+1} / {case}", flush=True)
                subprocess.run(["systemd-run", "--user", "--scope", "--quiet",
                                "--unit=" + unit, sys.executable, str(Path(__file__).resolve()),
                                "--case", case, "--unit", unit, "--result", str(result),
                                "--firefox", args.firefox, "--emberwing", args.emberwing,
                                *(["--driver", args.driver] if args.driver else [])], check=True)
                row = json.loads(result.read_text())
                result.unlink()
                data["trials"].append(row)
                out.write_text(json.dumps(data, indent=2))
    data["summary"] = summary(data["trials"])
    out.write_text(json.dumps(data, indent=2))
    print(json.dumps(data["summary"], indent=2), out)
    for key in ("cross_browser", "rendering_only", "matched_visible", "matched_full"):
        result = data["summary"][key]
        print(f"{result['before']} minus {result['after']} = "
              f"{result['saved_MiB']:+.1f} MiB ({result['saved_percent']:+.2f}%)")


if __name__ == "__main__":
    main()
