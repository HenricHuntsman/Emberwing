import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

path = Path(__file__).with_name("Emberwing-Alpha007.py")
spec = importlib.util.spec_from_file_location("installer", path)
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class TestInstaller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.home = base / "Fedora Test"
        self.app = installer.Installer(self.home, self.home / ".local/share")
        self.pkg = base / "stage"
        self.pkg.mkdir()
        for name in ("libxul.so", "omni.ja", "browser/omni.ja", installer.ICON):
            file = self.pkg / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"test fixture")
        self.binary = self.pkg / "emberwing"
        self.make_version("1.0")
        self.profile = self.home / ".mozilla/firefox/test/profile.txt"
        self.profile.parent.mkdir(parents=True)
        self.profile.write_text("untouched")
        self.firefox = self.home / ".local/bin/firefox"
        self.firefox.parent.mkdir(parents=True)
        self.firefox.write_text("original launcher")

    def make_version(self, version):
        (self.pkg / "application.ini").write_text(
            f"[App]\nName=Emberwing\nVendor=DragonHub\nVersion={version}\n"
        )
        self.binary.write_text(f"#!/bin/sh\necho 'DragonHub Emberwing {version}'\n")
        self.binary.chmod(0o755)

    def test_lifecycle(self):
        app = self.app
        app.install(self.pkg)
        self.assertIn("1.0", subprocess.check_output([app.command, "--version"], text=True))
        self.assertTrue(app.desktop.is_file())
        self.make_version("2.0")
        app.install(self.pkg)
        self.assertEqual(app.check_links()["version"], "2.0")
        app.rollback()
        self.assertEqual(app.check_links()["version"], "1.0")
        other = app.root / "keep"
        other.write_text("mine")
        app.uninstall()
        self.assertTrue(other.exists())
        self.assertFalse(app.command.is_symlink())
        self.assertFalse(app.desktop.is_symlink())
        self.assertEqual(self.firefox.read_text(), "original launcher")
        self.assertEqual(self.profile.read_text(), "untouched")

    def test_reject_foreign(self):
        self.app.command.write_text("owned by somebody else")
        with self.assertRaises(RuntimeError):
            self.app.install(self.pkg)
        self.assertEqual(self.app.command.read_text(), "owned by somebody else")

    def test_broken_update(self):
        self.app.install(self.pkg)
        old = self.app.current.resolve()
        self.binary.write_text("#!/bin/sh\necho Firefox\n")
        with self.assertRaises(RuntimeError):
            self.app.install(self.pkg)
        self.assertEqual(old, self.app.current.resolve())

    def test_reject_wrong_identity(self):
        (self.pkg / "application.ini").write_text("[App]\nName=Firefox\nVendor=Mozilla\n")
        with self.assertRaises(RuntimeError):
            self.app.install(self.pkg)

    def test_missing_runtime(self):
        (self.pkg / "libxul.so").unlink()
        with self.assertRaises(RuntimeError):
            self.app.install(self.pkg)

    def test_external_link(self):
        (self.pkg / "outside").symlink_to(self.profile)
        with self.assertRaises(RuntimeError):
            self.app.install(self.pkg)

    def test_build_fixture(self):
        import shutil

        src = self.pkg.parent / "source fixture"
        (src / "emberwing").mkdir(parents=True)
        (src / "emberwing/linux.mozconfig").touch()
        shutil.copyfile(path.with_name("build-linux.sh"), src / "emberwing/build-linux.sh")
        shutil.copytree(self.pkg, src / "fixture")
        mach = src / "mach"
        mach.write_text("""#!/bin/sh
set -eu
test "$CARGO_BUILD_JOBS" = 1
test -f "$MOZCONFIG"
echo "$@" >> calls
case "$1" in
 bootstrap) exit 0 ;;
 build) mkdir -p obj-emberwing/dist/bin; cp fixture/emberwing obj-emberwing/dist/bin/ ;;
 package) cp -r fixture obj-emberwing/dist/emberwing ;;
 *) exit 1 ;;
esac
""")
        mach.chmod(0o755)
        package = installer.build(installer.source_tree(src), True)
        self.assertEqual((src / "calls").read_text().splitlines(),
                         ["bootstrap --application-choice browser", "build -j1", "package"])
        self.app.install(package)
        self.assertEqual(self.app.check_links()["version"], "1.0")

    def test_os_guard(self):
        with patch.object(installer.platform, "freedesktop_os_release",
                          return_value={"ID": "debian", "PRETTY_NAME": "Debian fixture"}), \
             patch("sys.argv", ["installer", "install"]), patch.object(installer, "build") as build:
            with self.assertRaisesRegex(RuntimeError, "Fedora"):
                installer.main()
            build.assert_not_called()

    def test_lock(self):
        with installer.locked(self.app.root):
            with self.assertRaises(BlockingIOError):
                with installer.locked(self.app.root):
                    pass

    def test_failed_switch(self):
        with patch.object(installer, "link", side_effect=OSError("fault injection")):
            with self.assertRaises(OSError):
                self.app.install(self.pkg)
        self.assertFalse(self.app.desktop.is_symlink())
        self.assertFalse(self.app.command.is_symlink())
        self.assertFalse(self.app.current.exists())


if __name__ == "__main__":
    unittest.main()
