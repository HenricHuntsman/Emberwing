# Emberwing Alpha003 · Fedora memory comparison

Alpha003 adds a built-in conversation reader at `about:emberwing`. It opens local UTF-8 text, one non-empty line per message, up to 8 MiB and 50,000 messages. The sample contains 10,000 messages. Text is inserted as text, never as markup. Open a transcript only on a device you trust.

The reader is opt-in. It cannot recover a remote conversation that never loaded, automatically optimise live ChatGPT tabs or change how Gecko lays out arbitrary websites. All strings remain in memory. Only the visible rows plus up to eight rows on either side are mounted in visible-range mode. Use the reader's search for distant text and full mode for native Find, printing or long selections. Long messages scroll within fixed-height rows.

## Build and run on Fedora

Use a full source checkout on a Fedora desktop with the distribution's Firefox installed, a working systemd user session, cgroup v2 memory accounting, Git and Python 3 with venv. Keep the machine on AC power and close unrelated heavy workloads. Run as your regular user.

```bash
bash emberwing/alpha003-fedora.sh
```

The launcher creates a cached Python environment, installs Selenium 4 if absent, runs Mozilla's full browser bootstrap, builds at reduced priority with one job and checks the executable version. Bootstrap can request system packages. Internet access is needed for prerequisites. If geckodriver is missing, Selenium Manager may download a driver. To specify an existing driver, append `--driver /absolute/path/to/geckodriver`. The build and automation have not yet been verified on Fedora.

For a quick functionality check use `--rounds 1`. For results use the default four rounds. To rerun without building, from the checkout run the following.

```bash
"${XDG_CACHE_HOME:-$HOME/.cache}/emberwing/alpha003-venv/bin/python" emberwing/benchmark.py
```

## What the comparison means

Each round runs four sequential headless sessions with new profiles. Trial order rotates to balance position. Firefox opens a temporary local copy of the same reader code, with asset paths and content policy adjusted for local files. Emberwing opens its packaged reader. Both load the same synthetic data and jump to the last and first message. The harness checks the selected message, row count and browser process membership before accepting a run.

| Comparison | Question |
| --- | --- |
| Firefox full minus Emberwing visible | What is the combined difference in this workload? |
| Emberwing full minus Emberwing visible | What is the effect of changing only the render mode? |
| Firefox visible minus Emberwing visible | What remains with both using the optimisation? |
| Firefox full minus Emberwing full | How do the builds compare without windowing? |

The report records each dedicated systemd scope's anonymous memory plus shared memory from `memory.stat`, in MiB. It includes the browser, driver and Python worker in that scope. It excludes other file-backed cache, GPU VRAM and processes moved outside the scope. This is a working estimate, not process PSS or total system RAM. After a four-second pause each stage samples seven times at half-second intervals. The stages are initial blank, loaded and a second blank navigation. The last reading reflects short-term retention, including any back/forward cache.

The output `alpha003-YYYYMMDD-HHMMSS.json` includes raw samples, browser versions, viewport dimensions, source commit and medians. Positive savings indicate less memory in the second case. A negative result means it used more. Percentage savings are the difference divided by the first case's median loaded memory. Incremental savings compare the median within-trial changes from blank. Check raw spread and viewport sizes before interpreting small differences. Fedora Firefox and a local development build can differ in build options, versions and page origin. Do not generalise this result to live sites.

## Verification

```bash
node emberwing/test-alpha003.cjs
python3 emberwing/test_benchmark.py
```

These tests exercise simulated DOM logic, fixture creation, accounting and arithmetic. They do not launch Gecko. The automated Fedora run should stop on a missing reader, incorrect message count or missing accounting data. A failed run is not a zero-memory result.
