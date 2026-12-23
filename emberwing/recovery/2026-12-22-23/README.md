# Emberwing Alpha010–012 recovery — 22–23 December 2026 (AEDT)

Archive earlier Fedora build, diagnostic and iteration helpers without replacing the current browser source, upstream licenses or working Alpha012. The Alpha012 saved Python artifact is byte-identical to emberwing/Emberwing-Alpha012.py at main commit a3442a5b223894baa2e9e29e3742698ff0c5364e (Git blob e6856a39055544ddaa5cc0a7391c2973a7237c9f).

Historical Fedora observations:
- Alpha010 launched as DragonHub Emberwing 164.0a1; incremental build 8.50 s, zero compiler warnings. A two-round five-local-tab comparison reported average PSS 659.41 vs Firefox 781.81 MiB (15.7% lower), RSS 1777.82 vs 1973.66 MiB (9.9% lower), and VRAM 140.50 vs 131.00 MiB (higher). These are limited workloads and distinct browser versions, not general performance claims.
- Alpha011 launcher checks found an unexpected Alpha010 policy string; Fix1 was prepared. Later logged local reader edits and launch smoke are not a complete regression run.
- Alpha012 is present on main with paged reader, desktop checks and tests. The recovered older helpers parsed successfully as Python, but no browser build or runtime regression was executed here.

Next: replay like-for-like workloads, collect raw samples, validate local-file reader, launcher/menu, long chat performance, test and preserve Mozilla license/credits. No personal browser profile, cache, history, cookies, sessions, or generated browser binary is included.
