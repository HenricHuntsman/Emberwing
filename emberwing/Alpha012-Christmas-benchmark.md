# Emberwing — Alpha012 Christmas benchmark checkpoint

26 December 2026 (AEDT). The [Alpha012 source change](https://github.com/HenricHuntsman/Emberwing/commit/a3442a5b223894baa2e9e29e3742698ff0c5364e) implements the paged reader, desktop checks and branding. [Recovery commit](https://github.com/HenricHuntsman/Emberwing/commit/f32b4acb4fc3f43183ed2c0bd0e732433cb629bf) preserves December 22–23 helpers. The Fedora benchmark kit is now preserved as [benchmark-alpha012](benchmark-alpha012/README.md), including the exact recovered source, test script and synthetic examples. On 26 December the 10 reporting tests were independently rerun successfully in an isolated Linux workspace. No live browser measurements were performed by that rerun.

## Measurement contract

- Compare installed stock Firefox and Emberwing on the same Fedora host, using equivalent conversation workloads, account/session conditions and cold/warm run definitions. Do not overwrite private browser profiles or record message bodies, tokens or cookies.
- Record version, process-tree memory, loading time, responsiveness, failures, trial counts and conditions. Keep failed runs in the report.
- Compare the offline reader in a separate experiment with suitable synthetic or user-approved file inputs. The earlier 67.1% saving was a Node.js file experiment, not a live browser benchmark.
- Run reporting tests independently of browser measurements; a reporting test pass is not a benchmark result.

## Current status

Desktop launcher and icon matching were recorded in the Alpha012 README. No fresh full browser build, live conversation memory improvement or speed advantage is verified here. Follow the existing [Alpha006 live test guide](Alpha006.md) and the Alpha012 source checks; attach anonymized aggregate results only after actual matched runs. Keep stock Firefox and Emberwing separate.
