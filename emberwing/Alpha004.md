# Emberwing Alpha004 · Long ChatGPT conversations

## Try it in Fedora Firefox

1. Save any draft first. Open `about:debugging#/runtime/this-firefox` in Firefox.
2. Select **Load Temporary Add-on** and choose `Emberwing-Alpha004.zip` itself, or the extracted `manifest.json` inside it. From a checkout, the manifest is in `browser/extensions/emberwing/extension/`.
3. Open ChatGPT in a new tab and choose the long conversation. Pre-existing tabs need a reload. Press **Alt+Shift+Y** or use **Emberwing · Long chats** from the extensions menu. The popup reports detected turns and the first turn's computed rendering mode. Pause and resume are per document.
4. If text appears, choose **Read loaded messages**. Inspect the first and last messages and search for a known phrase. A live copy can be partial, especially while loading or streaming. Keep the original open until you have verified your copy and saved any draft. **Save text** writes an unencrypted local file. Closing the live tab may release additional memory.

Temporary installation ends when Firefox restarts. To remove it immediately use **Remove** on the debugging page and reload the chat after preserving drafts. No Firefox security preference changes are required.

## If the conversation cannot load

Use **Open exported JSON** or open the separate offline reader in a browser. Choose an extracted ChatGPT conversations JSON file, not the ZIP. Select the conversation by title and local last-update date, which may be later than the day you wrote it. Try each part if the export is split. The reader cannot retrieve an unavailable chat from the server.

The reader scans object boundaries in chunks, reads one conversation at a time to index titles and skips individual objects over 64 MiB. It expects a mapping and current node and follows the selected branch. Only user and assistant text is shown. Images, attached files, alternate branches and hidden entries are excluded. The live copy uses the page's loaded message text and may contain interface labels. Neither copy is an account backup. Keep exports and saved text private.

## What changes in the live tab

At document start a stylesheet targets ChatGPT article and section elements marked as conversation turns under main. It asks Gecko to skip offscreen layout and painting using content-visibility and estimates unmeasured heights at 360px. Scrolling may shift as actual heights become available. Pause if selection, scrolling or site controls misbehave. The content script does not remove nodes or continuously scan mutations. It reads message text only on a reader request. There is no remote service, persistent extension storage or background script.

This can reduce rendering work. The site still owns its DOM, images, JavaScript heap and network requests. No savings are guaranteed, especially if ChatGPT already applies similar styles or changes its markup. The reader keeps the text in memory but mounts at most 20 messages. Keeping both tabs open can use more RAM.

## Build from source

Run `bash emberwing/build-linux.sh --bootstrap` in the updated checkout. The desktop build includes the long-chat add-on in its built-in add-on manifest. Use a development profile. The existing `about:emberwing` page remains available. Do not load the temporary ZIP on top of the built-in copy.

Run `node emberwing/test-alpha004.cjs` for simulated page, search, copy and export checks. They do not measure Firefox RAM. For a manual comparison use the same conversation, profile settings, window size and scroll position in separate cold starts with and without the temporary add-on. Record memory after settling and repeat with the text reader alone. Do not share private URLs or memory dumps. The Alpha003 synthetic tests are separate.
