# Emberwing Alpha007 · Fedora x86_64 installer

This is a per-user source installer for experimental desktop builds. It does not contain a compiled browser. The standalone installer downloads the Alpha006 browser source at [52613fc](https://github.com/HenricHuntsman/Emberwing/commit/52613fc1b92016124451d4ad908991e717b1c723). Alpha007 adds the installer and tests. To build a different trusted checkout use `--source`.

## Install from a checkout

Run from the root of a full Emberwing checkout in a normal Fedora desktop session.

```bash
python3 emberwing/Emberwing-Alpha007.py check
python3 emberwing/Emberwing-Alpha007.py install --source .
```

## Install from the downloaded script

Save the installer in Downloads. Use Python 3 and Git. Run as your regular user, without sudo.

```bash
cd ~/Downloads
python3 Emberwing-Alpha007.py check
python3 Emberwing-Alpha007.py install
```

The first command reports the OS and architecture of the computer running the script. It shows free space on the home volume and checks for launcher conflicts. It does not install software. A container reports its own OS, so run the installer in a Fedora host terminal.

The second command can download several GiB. It caches the checkout under `$XDG_CACHE_HOME/emberwing` or `~/.cache/emberwing`. Browser bootstrap can request system packages and administrator authentication. The installer runs the project's reduced-priority single-job build, then runs `./mach package`. If bootstrap already succeeded, use `--no-bootstrap` to skip it. For an existing trusted staged package, run `python3 Emberwing-Alpha007.py install --package /path/to/obj-emberwing/dist/emberwing`. The installer checks application identity, required files and version output. These checks do not authenticate third-party builds.

## Launch and maintain

Open **Emberwing** from Applications or run `~/.local/bin/emberwing`. Visit `about:emberwing` to check the reader. The installer uses `~/.local/opt/emberwing` and a launcher in the user applications directory. It leaves Firefox, browser defaults and existing profiles alone. Avoid pointing experimental builds at an existing Firefox profile.

Close Emberwing before replacing or removing it. Use these commands individually from the directory containing the installer.

| Command | Effect |
| --- | --- |
| `python3 Emberwing-Alpha007.py status` | Report the managed version and destination |
| `python3 Emberwing-Alpha007.py rollback` | Switch to the preceding managed build if available |
| `python3 Emberwing-Alpha007.py uninstall` | Remove managed releases and launcher links, retaining profiles, build cache and system dependencies |

Every successful install keeps the previous release for rollback. The pinned standalone build does not automatically track upstream releases. Rebuild from an updated trusted checkout to change browser revisions.

## Verification

Run `python3 emberwing/test_installer.py` in a checkout. The tests use temporary directories and mock build outputs. They cover host rejection, single-job build and packaging commands, install, upgrade, rollback, removal, conflicting paths, failed activation and invalid packages. The native Fedora build and desktop launch remain to be verified. This installer is separate from the inherited Windows stub.
