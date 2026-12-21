#!/usr/bin/env python3
"""Emberwing Alpha007 • per-user Fedora installer for the experimental desktop build."""
import argparse
import configparser
import contextlib
import fcntl
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import uuid

SOURCE = "https://github.com/HenricHuntsman/Emberwing.git"
PIN = "52613fc1b92016124451d4ad908991e717b1c723"
ICON = "browser/chrome/icons/default/default128.png"
OWNER = "io.github.henrichuntsman.Emberwing"
MARK = ".emberwing-install.json"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(args, cwd=None, env=None):
    subprocess.run(args, check=True, cwd=cwd, env=env)


def source_tree(given):
    if given:
        src = given.resolve()
    else:
        require(shutil.which("git"), "Install Git with sudo dnf install git and run again.")
        cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
        src = cache.resolve() / "emberwing" / PIN[:12]
        src.mkdir(parents=True, exist_ok=True)
        if not (src / ".git").is_dir():
            require(not any(src.iterdir()), f"Nonempty cache directory {src}")
            run(["git", "init", "-q"], src)
        head = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=src,
                              capture_output=True, text=True).stdout.strip()
        if not head:
            print("Downloading the pinned Emberwing sources. This may take several GiB.", flush=True)
            run(["git", "fetch", "--depth=1", "--no-tags", SOURCE, PIN], src)
            run(["git", "checkout", "--detach", PIN], src)
        else:
            require(head == PIN, f"Unexpected source revision in {src}")
        require(not subprocess.check_output(["git", "status", "--porcelain",
                                               "--untracked-files=no"], cwd=src),
                "Cached source was modified. Use --source with a trusted checkout.")
    require((src / "mach").is_file() and (src / "emberwing/linux.mozconfig").is_file()
            and (src / "emberwing/build-linux.sh").is_file(), "Expected a full Emberwing checkout.")
    print("Using source tree", src, flush=True)
    return src


def build(src, bootstrap):
    env = dict(os.environ, MOZCONFIG=str(src / "emberwing/linux.mozconfig"),
               CARGO_BUILD_JOBS="1", MOZ_MAKE_FLAGS="-j1")
    run(["bash", "emberwing/build-linux.sh"] + (["--bootstrap"] if bootstrap else []), src, env)
    run(["nice", "-n", "15", "./mach", "package"], src, env)
    return src / "obj-emberwing/dist/emberwing"


def inspect_package(folder):
    require(folder.is_dir() and not folder.is_symlink(), f"Missing staged browser directory {folder}")
    for item in ("emberwing", "application.ini", "libxul.so", "omni.ja", "browser/omni.ja", ICON):
        require((folder / item).is_file() and (folder / item).stat().st_size, f"Incomplete package, missing {item}")
    app = configparser.ConfigParser(interpolation=None)
    app.read(folder / "application.ini", encoding="utf-8")
    require(app.get("App", "Name", fallback="") == "Emberwing" and
            app.get("App", "Vendor", fallback="") == "DragonHub",
            "Expected an Emberwing build from DragonHub. Firefox cannot be substituted.")
    require(os.access(folder / "emberwing", os.X_OK), "Browser executable is not runnable.")
    for path in folder.rglob("*"):
        if path.is_symlink():
            require(not path.readlink().is_absolute() and
                    path.resolve(strict=True).is_relative_to(folder.resolve()),
                    f"Non-portable symlink {path}")
    version = app.get("App", "Version", fallback="").strip()
    require(version, "Missing browser version in application.ini.")
    return version


def verify(folder):
    version = inspect_package(folder)
    output = subprocess.check_output([str(folder / "emberwing"), "--version"],
                                     text=True, timeout=30)
    require("Emberwing" in output and version in output, "Browser version check failed.")
    return version


def present(path):
    return path.exists() or path.is_symlink()


def link(path, target):
    temp = path.with_name(".ew-" + uuid.uuid4().hex)
    try:
        temp.symlink_to(target)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Installer:
    def __init__(self, home, data):
        self.root = home / ".local/opt/emberwing"
        self.current = self.root / "current"
        self.command = home / ".local/bin/emberwing"
        self.desktop = data / "applications" / (OWNER + ".desktop")
        self.links = {self.command: self.current / "emberwing",
                      self.desktop: self.current / (OWNER + ".desktop")}

    def release(self, name):
        require(isinstance(name, str) and len(name) == 32 and
                all(c in "0123456789abcdef" for c in name), "Invalid release identifier.")
        directory = self.root / name
        require(not directory.is_symlink() and (directory / MARK).is_file(),
                f"Unrecognised release {directory}")
        meta = json.loads((directory / MARK).read_text())
        require(meta.get("owner") == OWNER and meta.get("id") == name, "Release marker mismatch.")
        return meta

    def check_links(self):
        require(not self.root.is_symlink(), "Refusing a redirected install directory.")
        for path, target in self.links.items():
            if present(path):
                require(path.is_symlink() and path.readlink() == target,
                        f"Refusing to replace existing file {path}")
        if not present(self.current):
            return None
        require(self.current.is_symlink(), "Unexpected current installation path.")
        return self.release(str(self.current.readlink()))

    def entry(self):
        base = str(self.current)
        require(not any(c in base for c in '\n\r\t"\\`$%'), "Unsupported character in install path.")
        return ("[Desktop Entry]\nType=Application\nName=Emberwing\n"
                "Comment=DragonHub experimental web browser\n"
                f'Exec="{base}/emberwing" %u\nIcon={base}/{ICON}\n'
                "Terminal=false\nCategories=Network;WebBrowser;\nStartupNotify=true\n")

    def install(self, folder):
        old = self.check_links()
        require(not folder.resolve().is_relative_to(self.root.resolve()) and
                not self.root.resolve().is_relative_to(folder.resolve()), "Source overlaps install tree.")
        inspect_package(folder)
        name = uuid.uuid4().hex
        dest = self.root / name
        self.root.mkdir(parents=True, exist_ok=True)
        created = []
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            staged = Path(temp) / "pkg"
            shutil.copytree(folder, staged, symlinks=True)
            version = verify(staged)
            for item in (MARK, OWNER + ".desktop"):
                require(not present(staged / item), f"Package contains reserved file {item}")
            entry = staged / (OWNER + ".desktop")
            entry.write_text(self.entry())
            if shutil.which("desktop-file-validate"):
                run(["desktop-file-validate", str(entry)])
            meta = {"owner": OWNER, "id": name, "version": version,
                    "previous": old["id"] if old else None}
            (staged / MARK).write_text(json.dumps(meta))
            staged.rename(dest)
            try:
                for path, target in self.links.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if not present(path):
                        path.symlink_to(target)
                        created.append(path)
                link(self.current, name)
            except Exception:
                for path in created:
                    path.unlink(missing_ok=True)
                shutil.rmtree(dest)
                raise
        print("Installed Emberwing", version, "for this user. Open Emberwing in Applications.")
        print("Command", self.command)

    def rollback(self):
        old = self.check_links()
        require(old and old["previous"], "No earlier installation is available.")
        previous = self.release(old["previous"])
        verify(self.root / previous["id"])
        link(self.current, previous["id"])
        print("Restored Emberwing", previous["version"])

    def uninstall(self):
        self.check_links()
        if not self.root.exists():
            print("Emberwing is not installed.")
            return
        owned = []
        for path in self.root.iterdir():
            if path.is_dir() and not path.is_symlink() and (path / MARK).is_file():
                self.release(path.name)
                owned.append(path)
        for path in (*self.links, self.current):
            path.unlink(missing_ok=True)
        for path in owned:
            shutil.rmtree(path)
        print("Removed installer-managed releases and launchers. Profiles and build cache retained.")


@contextlib.contextmanager
def locked(root):
    require(not root.is_symlink(), "Refusing a redirected install directory.")
    root.mkdir(parents=True, exist_ok=True)
    with contextlib.ExitStack() as stack:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        stack.callback(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="install",
                        choices=["install", "check", "status", "rollback", "uninstall"])
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--source", type=Path, help="Existing trusted full Emberwing source checkout")
    source.add_argument("--package", type=Path, help="Trusted staged Emberwing directory from mach package")
    parser.add_argument("--no-bootstrap", action="store_true", help="Dependencies already installed")
    args = parser.parse_args()
    info = platform.freedesktop_os_release()
    print("Installer host", info["PRETTY_NAME"], platform.machine(), flush=True)
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
    require(data.is_absolute(), "XDG_DATA_HOME must be absolute.")
    app = Installer(home, data)
    if args.action in ("check", "status"):
        state = app.check_links()
        print("Managed browser", state["version"] if state else "not installed")
        print("Destination", app.root)
        print("Free space on home volume", round(shutil.disk_usage(home).free / 2**30, 1), "GiB")
        if args.action == "status":
            return
        if args.package:
            print("Staged version", inspect_package(args.package.absolute()))
        else:
            print("Git", shutil.which("git") or "missing")
    require(info["ID"] == "fedora" and platform.machine() == "x86_64",
            "This installer targets Fedora x86_64. No installation performed.")
    require(os.geteuid() != 0, "Run as your regular user without sudo.")
    if args.action == "check":
        print("Host matches Fedora x86_64. Build dependencies are checked during bootstrap.")
        return
    if args.action == "install" and not args.package:
        print("Preparing a one-job source build. Bootstrap may ask to install system packages.", flush=True)
    with locked(app.root):
        if args.action == "install":
            app.check_links()
            folder = args.package.absolute() if args.package else build(source_tree(args.source), not args.no_bootstrap)
            app.install(folder)
        else:
            getattr(app, args.action)()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, configparser.Error, subprocess.SubprocessError) as exc:
        sys.exit(f"Emberwing installer stopped. {exc}")
