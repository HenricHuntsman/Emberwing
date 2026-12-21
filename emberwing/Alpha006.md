# Alpha006 · Live ChatGPT memory test on Fedora

**Status** — Source and temporary add-on packaged. Fedora compilation, browser interaction and live memory results are pending. The 67.1% result from Alpha005 came from a Node.js text-file experiment and does not predict the result of this test.

## Use the browser

Open `about:emberwing` to read a UTF-8 text file directly from disk. The browser packages the same indexing and page scripts as the Alpha005 reader. It stores page offsets, searches the file in batches and displays up to 20 lines. The previous sample lab starts only when expanded. File limits are five million lines, 1 MiB per line including its terminator, LF or CRLF. Opening the sample lab or importing a small file into that lab still allocates its own in-memory data.

For a live ChatGPT conversation, press **Alt+Shift+Y** or open Emberwing from the extensions menu. The normal mode defers offscreen rendering. **Show newest 20 turns** hides older matching siblings under the same parent in screen layout. The rule excludes focused turns. **Restore all turns** brings them back. Pause also turns recent mode off. The choice lasts for this document, including navigation within the same page, until disabled or reloaded.

If a chat stalls on opening, activate recent mode on the ChatGPT home page before navigating via the sidebar. A full reload clears this mode. If the popup cannot confirm older turns were hidden, do not count that as a successful run. ChatGPT can change its page structure or load only part of a conversation. Restore all before Find, copying, editing or using assistive navigation. The rule leaves the site's nodes and JavaScript data in memory. It cannot fix a failed server response or guarantee a lower memory footprint.

For a text-only copy, choose **Read loaded messages**, verify both ends and save the text before closing the original. Only the content already loaded is available. Open the saved file in `about:emberwing`. This is a separate workload and is excluded from live results.

## Build and compare

Use a full, updated checkout in a regular Fedora desktop session with the native Firefox package, Python 3 and a systemd user session with cgroup v2 accounting. Run this from the root of the repository.

```bash
bash emberwing/alpha006-fedora.sh
```

This runs browser bootstrap, builds one job at a time at lower priority and launches the comparison. Bootstrap can install dependencies. For one quick round append `--rounds 1`. To repeat without rebuilding use `python3 emberwing/live_fedora.py --rounds 2`.

1. Sign in directly in each browser. The script opens separate test profiles. Do not enter credentials, chat text or URLs into the terminal. Run stock Firefox without the temporary add-on.
2. Use one maximised tab, the same monitor and zoom. Dismiss onboarding and close unrelated tabs in the test window. Wait for the empty signed-in ChatGPT home page, press Enter in the terminal and return to the browser.
3. Open the same saved conversation. Wait until it finishes loading and confirm the same final reply. Scroll to the bottom. Follow each prompt and return focus to the browser for sampling. Enter only the requested confirmation or detected count. Skip stalled, incomplete or unconfirmed states. Do not send a new message.
4. Close the test browser when prompted. The default two rounds reverse browser order and the order of normal and recent modes. The two Emberwing modes share a session, so memory retained after switching can affect results. A failed load is recorded separately.

The local report is written under `$XDG_STATE_HOME/emberwing-006` or `~/.local/state/emberwing-006`. The profiles in that directory retain sign-ins, cookies and browsing history. Keep them private. The report contains versions, timing-independent memory samples, turn counts, confirmation status and paired comparisons. It does not store URLs or conversation text.

## Interpret results

Each session runs in its own systemd scope. The script waits five seconds and takes ten one-second samples of anonymous plus shared memory in MiB. The measurement covers processes in the scope, excluding other file cache, VRAM and processes moved outside it. It is not per-tab PSS. The baseline is the empty signed-in home page. A positive saving means the second case used less memory. The percentage uses the first case's median loaded memory as denominator. Incremental savings subtract each session's baseline first.

Only completed pairs contribute. The within-Emberwing pair also requires identical detected counts. The stock Firefox comparison relies on the operator's check of the final reply. Account state, page changes, browser versions, caches and background tasks can affect the results. If the first tab cannot load, report that failure alongside the valid pair count. Do not substitute a synthetic percentage.

## Local checks

```bash
node emberwing/test-alpha006.cjs
python3 -m unittest discover -s emberwing -p 'test*.py'
```

These check the file reader, build manifest wiring, simulated controls, group accounting and report calculations. They do not launch Firefox.
