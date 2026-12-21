"""Create the temporary Firefox package and a separate self-contained export reader."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys

src = Path(__file__).resolve().parents[1] / "browser/extensions/emberwing/extension"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
out.mkdir(parents=True, exist_ok=True)
with ZipFile(out / "Emberwing-Alpha004.zip", "w", ZIP_DEFLATED) as archive:
    for file in sorted(src.iterdir()):
        if file.suffix in {".css", ".js", ".html", ".png", ".json"}:
            archive.write(file, file.name)

html = (src / "reader.html").read_text()
html = html.replace('src="dragon.png"', 'src="data:image/png;base64,' +
                    b64encode((src / "dragon.png").read_bytes()).decode() + '"')
html = html.replace('<link rel="stylesheet" href="ui.css">',
                    "<style>" + (src / "ui.css").read_text() + "</style>")
hashes = []
for file in ("export.js", "reader.js"):
    js = (src / file).read_text()
    if file == "reader.js":
        js = js.split("const source = new URL(location.href)")[0]
    hashes.append("'sha256-" + b64encode(sha256(js.encode()).digest()).decode() + "'")
    html = html.replace(f'<script src="{file}"></script>', "<script>" + js + "</script>")
policy = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'none'; script-src " + " ".join(hashes)
html = html.replace("<title>", '<meta http-equiv="Content-Security-Policy" content="' + policy + '">\n<title>')
(out / "Emberwing-Recovery.html").write_text(html)
