# Emberwing Alpha005 · Large-file reader

Emberwing still uses Gecko. The new plain-text reader also runs as a self-contained offline HTML file. It needs no extension API, account or server. In the desktop add-on, press **Alt+Shift+Y → Read large text or log**. Select a local UTF-8 file. Use **Last** to jump to the end or **Find next** to search past the visible page.

For a ChatGPT conversation, use **Read loaded messages → Save text** first. Check that the original messages you need are present. For exported JSON use **Open exported JSON**. That path still uses the [Alpha004 reader](Alpha004.md) and its 64 MiB per-conversation limit. This release makes no changes to the memory used by a live website.

The text reader scans 512 KiB chunks and retains one offset per 20 lines. It reads a page on demand. Search reads batches from disk and wraps at the end. This trades repeated reads for lower peak memory. Use LF or CRLF text with up to five million lines and at most 1 MiB per line including its separator. Markdown and HTML appear as plain text. Close the file before modifying it externally.

## Measured reader performance

Three fresh processes per mode on Debian 13 using Node.js 24.24.0. Both modes use the same 102,400,000-byte synthetic file with 100,000 ASCII lines. Each trial counts lines, reads the first and last pages, and searches for a marker on the last line. Whole-file mode loads and splits the file. Paged mode runs the reader's actual indexing and search functions.

| Median | Whole file | Paged |
| --- | ---: | ---: |
| Peak process RSS | 354.4 MiB | 116.6 MiB |
| Elapsed time | 298 ms | 428 ms |

Peak RSS fell 67.1% and elapsed time increased 43.6%. RSS includes the JavaScript runtime. Timing excludes process startup and file generation. File caches were not flushed. These results apply to this workload only. Browser rendering, live ChatGPT tabs, Firefox and Fedora performance remain unmeasured. See [raw trials](alpha005-results.json).

## Reproduce

Use Node.js 24 on Linux for the tests and Python 3 for packaging. The package script keeps its original filename for existing build commands.

```sh
node emberwing/test-alpha005.cjs
node emberwing/bench-alpha005.cjs
python3 emberwing/package-alpha004.py
```

Open Emberwing-Reader-Alpha005.html locally, or temporarily load Emberwing-Alpha005.zip in Firefox via `about:debugging#/runtime/this-firefox`. Load only one version at a time. Emberwing-Recovery-Alpha005.html is the separate JSON reader.
