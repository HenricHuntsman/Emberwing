<p align="center">
  <img src="./docs/readme/emberwing.png" width="156" height="156" alt="Emberwing dragon with flame-coloured wings">
</p>

<h1 align="center">Emberwing</h1>
<p align="center"><strong>A Linux-first browser from DragonHub, built on Firefox and Gecko.</strong></p>

Emberwing started with a frustrating problem on Fedora. A long conversation could take so much memory that reopening the tab became difficult. Our first engineering goal is to find where that memory goes and keep the browser responsive as the page grows.

**Status · Experimental source build.** The first changes cover desktop branding and colours. Memory and responsiveness improvements still need to be measured.

## Build on Linux

From the root of this checkout, run the following commands. Choose the full desktop browser build when prompted. The first build downloads dependencies and can take considerable time.

```sh
./mach bootstrap
./mach build -j1
./mach run
```

Use a separate development profile. The build defaults to [Emberwing branding](browser/branding/unofficial/). An existing configuration that selects official branding will bypass it. See the [upstream build guide](https://firefox-source-docs.mozilla.org/setup/) for prerequisites.

## Check the desktop experience

- Open **Help → About Emberwing** and check the dragon, wordmark and version.
- Switch between light and dark modes. Check the selected tab and press Ctrl+L to see the address bar focus colour.
- Compare a private window, a third-party theme and high contrast mode. Each should retain its own visual cues.

The [desktop palette](browser/themes/shared/browser-colors.css) pairs a lavender tab strip with a violet focus ring in light mode. Dark mode uses midnight indigo and an amber focus ring.

## Help measure memory use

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
