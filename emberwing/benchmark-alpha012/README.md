# Emberwing Alpha012 · Fedora comparison kit

**Status: benchmark harness and synthetic reporting tests only. No live browser performance results have been measured by this kit's author.** The earlier **67.1%** memory reduction was a Node.js text-file experiment (Alpha005), not a browsing result. Do not reuse it as a live-browser claim.

## What this adapts

- Original protocol: [Alpha006.md](https://github.com/HenricHuntsman/Emberwing/blob/main/emberwing/Alpha006.md); [live_fedora.py at the Alpha012 source revision](https://github.com/HenricHuntsman/Emberwing/blob/a3442a5b223894baa2e9e29e3742698ff0c5364e/emberwing/live_fedora.py).
- Target source changes: [a3442a5b223894baa2e9e29e3742698ff0c5364e](https://github.com/HenricHuntsman/Emberwing/commit/a3442a5b223894baa2e9e29e3742698ff0c5364e).
- At that revision, the add-on manifest changes to 0.0.12. The popup and file reader identify Alpha012; pages.js adds batched search and passage selection, and text-view.js adds a local, editable prompt (up to 8 terms, 5 excerpts). The revision also changes Fedora branding and menu checks. Its README explicitly leaves a fresh build and live performance unverified.
- The live content script matches ChatGPT conversation-turn nodes. Default mode uses CSS content-visibility; recent mode hides older eligible siblings beyond the newest 20 but does **not** delete JavaScript/DOM data. Its popup confirms only a detected eligible hidden older turn, not completeness of the server response. The test retains Alpha006's isolated systemd scopes and ten-sample anon+shmem measurement. It adds timings, independent mode profiles, numeric turn matching for stock Firefox too, failure accounting, and a separate reader workload. There is no rebuild, download, install, account access or repository write.

## 1. Local setup

Run as your normal Fedora desktop user, inside a terminal with systemd user session and cgroup v2. Python 3.11+ is sufficient (tested here on Python 3.12, compatible with normal Fedora Python 3). No pip, sudo or Node.js needed for this kit. Stock Firefox and Emberwing must already be installed, and each must accept Firefox-style -no-remote and -profile arguments. Flatpak/wrapper/sandbox launches that escape the scope should not be used.

Unzip, then run:

```bash
cd ~/Downloads
unzip Emberwing-Alpha012-Fedora-Kit.zip
cd Emberwing-Alpha012-Fedora-Kit
python3 -m unittest -v test_report.py
command -v firefox
command -v emberwing
```

Use the actual local Emberwing binary if it is not on PATH. The source helper uses obj-emberwing/dist/bin/emberwing under its checkout. For example, **adjust the checkout path to your own**:

```bash
EW="$HOME/DragonHub/Emberwing/obj-emberwing/dist/bin/emberwing"
test -x "$EW" && "$EW" --version
firefox --version
```

If Emberwing is already on PATH, instead use EW="$(command -v emberwing)". A launcher/icon matching Alpha012 is not proof of the binary revision. Verify the popup identifies Alpha012 and the extension version 0.0.12 where visible. The kit records executable SHA-256 and version strings, not a complete build manifest or proof that the binary corresponds to the target commit. If you have the exact checkout, the optional source audit is:

```bash
cd /path/to/Emberwing
python3 emberwing/Emberwing-Alpha012.py audit --src .
```

Do not run the build or menu actions merely to benchmark. Return to the kit directory.

## 2. Execute

Start with a one-round trial:

```bash
python3 benchmark.py --firefox "$(command -v firefox)" --emberwing "$EW" --rounds 1
```

For a live-only run with better order balance (three modes rotate through all three positions):

```bash
python3 benchmark.py --firefox "$(command -v firefox)" --emberwing "$EW" --only live --rounds 3
```

Six rounds also reverse each rotated order. Start a separate experiment for offline-only measurements:

```bash
python3 benchmark.py --emberwing "$EW" --only offline --rounds 3 --lines 200000
```

For a larger fixture, `--lines 1000000` produces approximately 150 MiB of synthetic text. Keep the same fixture within each experiment. With --only both (default), each round runs the three live modes then the offline reader. --timeout 180 is the default per timed action (15–900 seconds allowed); both browser stage failures and timeout exclusions remain visible. Setup/sign-in/confirmation dialogs are not timed or deadline-limited.

## 3. Matched live workload

Pick one saved long conversation, preferably a non-sensitive test conversation with more than 20 detected turns and enough text to scroll. Do not send messages during testing. Use the same account, same target conversation, same first/last loaded turns and final reply, same monitor, maximised window, zoom, compositor and power state. Close unrelated workloads (especially games and AI inference), leave ordinary profiles untouched, and do not sync or install extensions in test profiles. Avoid changes in network/VPN and browser settings. You can sign in directly in each dedicated browser profile; sign-in time is not part of the benchmark.

Every live mode starts in a **separate process scope and profile** on the empty signed-in ChatGPT home tab:

1. Firefox: native installed stock build, no temporary Emberwing extension.
2. Emberwing default: no pause or recent mode; popup must show “Offscreen rendering enabled · N turns detected.”
3. Emberwing recent: on home before navigation, choose “Show newest 20 turns” with Alt+Shift+Y, verify the toggle says “Restore all turns”, then open the same chat via sidebar, without full reload. Verify “Recent mode applied · N turns detected.” If this is unavailable, fail the run instead of enabling it after timing. Reload resets recent mode.

At the timed load GO, switch focus to the browser, select target via sidebar, wait for final reply and bottom, return to terminal and enter yes. Allow the same stable completion criterion for every mode. Confirm same loaded range and final reply, close menus/console before the memory sample. In Firefox, open the page Web Console (Ctrl+Shift+K), type this **read-only count expression** yourself, and close it:

```js
document.querySelectorAll('main :is(article, section):is([data-testid^="conversation-turn-"], [data-turn-id])').length
```

This is the same selector as the add-on; neither the script nor the kit extracts messages. If a browser blocks console entry, type manually; do not disable console security or paste unfamiliar code. If the count is unavailable or differs from the other modes, that pair is excluded. Count does not prove identical content; manually verify the same first/last loaded turns (when possible before timing, using default or restored view in a preliminary unmeasured check). Recent mode hides older turns; do not restore them during a measured session. If the loaded range cannot be confirmed, mark skip/fail.

After loading, the kit samples idle memory then times three identical interaction cycles: Page Up, wait for text to visibly settle, Page Down, wait for the final reply to settle, return to the terminal. Start each cycle at bottom with page focus (not composer or sidebar). If scroll doesn't work, content is incomplete or mode no longer confirmed, report fail. Verify the count again afterwards. Keep any terminal focus switching consistent. Terminal polling expires a timed action after the configured deadline; a late success must not be submitted as a new action. Wait for the next explicit prompt.

For each memory window, switch focus immediately, keep the selected tab visible for 15 seconds (5-second settle, ten 1-second samples). When asked to close, close only the test browser. Cleanup stops the uniquely generated benchmark scope if it does not close promptly; normal browser sessions are never killed by name. If scope attribution fails, mark the run invalid. A run with separate profiles has first-visit cache differences, while subsequent rounds reuse those profiles and have warm cache/history. Do not label these results fully cold-cache comparisons; do not drop the OS cache. Keep the first round visible rather than hiding it.

## 4. Offline reader (not a live workload)

Use the isolated offline profile on about:blank. Alt+Shift+Y > **Read large text or log**, close the original blank tab, verify EMBERWING / ALPHA012. This is the extension text.html page in the target source. It does not require ChatGPT or a sign-in. For a rigorous network-off run, close other work and disconnect networking manually **before** the offline-only invocation; reconnect when finished. The kit does not modify network settings or guarantee browser background networking is disabled.

The kit creates a deterministic local UTF-8 text fixture with unique end marker and five distinct matching final lines. It stores the file size, line count and SHA-256, not its text, in the report.

- Baseline with reader open but no file.
- Time file selection confirmation to fully indexed Page 1 (20 rows, correct total line count).
- Sample loaded idle memory.
- Time Last button to last page.
- Time Find next for EW012_UNIQUE_END to match on last line. A new query starts a scan at the beginning.
- Time Prepare AI prompt locally for EW012_DRAFT_MARKER until five excerpts and editable field appear. Check all five final line numbers, clear draft, close file. No external model runs; never send the prompt.
- No stock Firefox comparison is inferred from this different task. No private exported chat file is needed. Draft and search timings include operator typing/switching, not just computational time.

## 5. Outputs and interpretation

A new private experiment directory is created under `$XDG_STATE_HOME/emberwing-012-bench` (or `~/.local/state/emberwing-012-bench`). It contains:

- `reports/measurements.json`: raw samples, timings, statuses, environment, order, and calculated paired summary, written incrementally.
- `reports/report.html`: standalone, readable, local report; no remote resources. Open in a browser **after** testing, not in the benchmark tab.
- `PRIVATE-profiles/`: separate directories holding sign-ins, cookies, history and potentially other private browsing data. **Never upload these.** No existing browser profile is copied, read, or altered by the harness. Preserve profiles for repeat sign-in within the experiment. Sign out/remove the experiment's private profile folders yourself only if you choose to after closing sessions.
- Synthetic text fixture (only when offline reader is requested).

Recreate the HTML without starting a browser:

```bash
python3 report.py /path/to/reports/measurements.json
```

Share **only the reviewed report and measurement JSON**, not the parent experiment directory. No URL, title, chat content, credentials, screenshots, local usernames, cookie data, PIDs, browser output logs or profile paths are intentionally recorded in the report. Terminal prompts do display local paths. Do not enter private strings in the terminal. The live site itself is accessed normally in the browser using your account. The harness stores no credentials, but browsers can persist them in the private profiles.

Memory = (cgroup v2 memory.stat anon + shmem) / 1,048,576 (MiB), summed for the isolated systemd scope, not per-tab PSS or JS heap, no GPU VRAM and excluding ordinary file cache. Some processes may escape the scope; use direct native executables. Baseline median and loaded median are independent; increment = loaded minus baseline. Sampled peak is only max of the ten loaded samples (not a launch peak). Timings use monotonic wall clock, not Navigation Timing or automated event-to-paint; operator reactions, focus changes, and network/server latency are included. Small timing differences are not conclusive.

Report shows per-mode medians, per-round pairs and exclusions, attempted/valid/scheduled counts, failures at each stage, and offline medians. Only completed, confirmed trials with ten positive samples, all required timings, and identical turn counts within a round contribute to a live pair. A partial attempt is visible but excluded; report does not substitute zero for missing values. Saved MiB = first loaded median minus second. Saved % = 100 × saved MiB / first loaded median. Incremental savings subtract corresponding home baselines; elapsed savings use first minus second times. Positive saves favour the second mode, negative saves favour the first. Aggregate paired results are medians of round-by-round deltas. If there are no valid pairs, there is no measured saving.

Firefox and Emberwing may differ in Gecko revision, build flags, bundled features, cache state, and extensions; this measures installed products, not a causal proof of the CSS or branding changes. ChatGPT's DOM and content may change. The recent mode deliberately displays fewer turns, so it changes visible functionality while retaining loaded data. Account/network/service variability, user timing and scope limitations constrain conclusions. Benchmark results are descriptive, not significance tests. Run additional rounds before drawing conclusions.

## 6. Included validation

`test_report.py` requires no browsers and tests signed paired deltas (including regressions), mismatched counts, failures/exclusions, empty comparisons, corrupt or missing values, offline isolation, generated fixture markers and SHA, cgroup metric math, HTML escaping and atomic local writes. `TEST-RESULTS.txt` records the actual independent test execution. `example/` is clearly synthetic test data with a sample report, not evidence about browser performance. Live Fedora desktop scope launching, UI interactions and Alpha012 installed binary packaging remain unverified here; run the one-round smoke test first.
