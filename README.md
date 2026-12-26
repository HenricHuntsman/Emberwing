<p align="center">
  <img src="./docs/readme/emberwing.png" width="156" height="156" alt="Emberwing dragon with flame-coloured wings">
</p>

<h1 align="center">Emberwing</h1>
<p align="center"><strong>A Linux-first browser from DragonHub, built on Firefox and Gecko.</strong></p>

Emberwing started with a frustrating problem on Fedora. A long conversation could take so much memory that reopening the tab became difficult. Our first engineering goal is to find where that memory goes and keep the browser responsive as the page grows.

**Status · Experimental source build.** The current work covers desktop branding, build identity and a synthetic long-page test. Windows and macOS packaging remain unverified. Do not distribute the upstream Windows stub installer, which still targets Mozilla downloads. Memory and responsiveness improvements still need to be measured.

## Alpha012 · Local reader and desktop identity

[Christmas benchmark checkpoint · 26 December 2026](emberwing/Alpha012-Christmas-benchmark.md) separates the offline reader result from the pending live Fedora comparison.

The reader adds paged search and an editable prompt draft. Review the draft before sharing it. The extension does not send the draft to a model. The Fedora menu check confirmed that the Emberwing 164.0a1 launcher and packaged icon matched. Live browser performance and a fresh build of this revision are still unverified.

Run from the source root with Node.js and Python 3.

```bash
node emberwing/tests/reader-check.cjs
node emberwing/tests/reader-dom.cjs
python3 emberwing/Emberwing-Alpha012.py audit --src .
```

The [Fedora helper](emberwing/Emberwing-Alpha012.py) also supports build, menu and restore. Menu mode expects an existing managed launcher. Keep the report directory for rollback. The browser branding changes and extension have separate revision histories.

## Alpha007 · Install on Fedora x86_64

From this checkout run `python3 emberwing/Emberwing-Alpha007.py install --source .` as a regular user. The [Fedora installer](emberwing/Alpha007.md) builds from source and creates a separate desktop launcher. Native Fedora execution is pending.

## Alpha006 · Live ChatGPT comparison

Use `about:emberwing` for file-backed reading. On ChatGPT press **Alt+Shift+Y → Show newest 20 turns** for an optional compact view. Earlier messages remain in the site's memory.

Run `bash emberwing/alpha006-fedora.sh` to build and compare a signed-in conversation with stock Firefox. [Follow the live test guide](emberwing/Alpha006.md). Live memory results are pending.

## Alpha005 · Large-file reader

[Read large files offline](emberwing/Alpha005.md) from the built-in extension or a portable HTML page. The reader indexes 20-line pages and searches across them. A standalone Node.js benchmark showed lower peak memory and slower full-file searches. Live browser performance remains unmeasured.

## Build on Linux

From a full checkout on Fedora or another supported Linux distribution, run the following command. Bootstrap installs build dependencies and may prompt for system packages. The source build uses one job at reduced priority.

```sh
bash emberwing/build-linux.sh --bootstrap
```

For subsequent builds, omit `--bootstrap`. The [Linux configuration](emberwing/linux.mozconfig) uses a separate `obj-emberwing` directory. After verifying the executable version, the script prints a launch command with a temporary profile. Close the test browser before removing its temporary directory.

The default desktop application name is **Emberwing**, the vendor is **DragonHub** and the Linux executable is `obj-emberwing/dist/bin/emberwing`. The user agent retains Firefox compatibility. Upstream source paths, add-on identifiers and legal notices retain their existing names. Use the [upstream build guide](https://firefox-source-docs.mozilla.org/setup/) for prerequisites.

## Check the desktop experience

- Open **Help → About Emberwing** and check the dragon, wordmark and version.
- Switch between light and dark modes. Check the selected tab and press Ctrl+L to see the address bar focus colour.
- Compare a private window, a third-party theme and high contrast mode. Each should retain its own visual cues.

The [desktop palette](browser/themes/shared/browser-colors.css) pairs a lavender tab strip with a violet focus ring in light mode. Dark mode uses midnight indigo and an amber focus ring.

## Compare two rendering strategies

Open [Conversation lab](emberwing/conversation-lab.html) from a local checkout. Switch between rendering every message and rendering only the visible range plus eight extra rows on each side. Use the lab search for “lighthouse” to jump to messages outside the visible range. Use **Save run data** to download local JSON with row counts and timings.

This is a synthetic web page experiment. It retains the message text in both modes. It does not change the Gecko engine or measure RAM. Before applying the idea to real sites, test native Find, accessibility, text selection, dynamic heights and scroll restoration. Run the logic checks with `node emberwing/test-conversation-lab.cjs`.

## Help measure memory use

Open the local [long-page test](emberwing/long-page.html) from disk in both browsers. Add 1,000 messages per click, up to 10,000. The timer measures elapsed time to the second animation frame after insertion, including message creation. It does not measure memory or typing latency. Keep the tab visible. Use `about:memory` in a separate tab to collect reports, then close the workload tab for the recovery measurement.

Compare the same upstream revision and Emberwing with equivalent clean profiles, identical build settings and the same long page. Record three runs per build.

| Stage | Record |
| --- | --- |
| One blank tab after startup | Total process memory and time to settle |
| Long page loaded | Memory, time until typing responds and scroll delays |
| One minute after closing the tab | Memory still held by the browser |

Include the commit, OS, hardware and reproduction steps with your results. Use a public test page or synthetic text. Remove personal data from any reports before sharing.

## Upstream and licensing

Emberwing is an independent DragonHub project based on [Mozilla Firefox](https://github.com/mozilla-firefox/firefox). Mozilla and upstream contributors maintain the underlying browser. Firefox and Mozilla are trademarks of Mozilla. Emberwing is unaffiliated with Mozilla.

See [LICENSE](LICENSE) for source licensing and retain the notices in individual files. For upstream development, see the [Firefox contributor guide](https://firefox-source-docs.mozilla.org/contributing/contribution_quickref.html).
