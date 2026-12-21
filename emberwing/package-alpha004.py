"""Create the temporary Firefox package and a separate self-contained export reader."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys

src = Path(__file__).resolve().parents[1] / "browser/extensions/emberwing/extension"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
out.mkdir(parents=True, exist_ok=True)
with ZipFile(out / "Emberwing-Alpha005.zip", "w", ZIP_DEFLATED) as archive:
    for file in sorted(src.iterdir()):
        if file.suffix in {".css", ".js", ".html", ".png", ".json"}:
            archive.write(file, file.name)


def standalone(template, scripts, output):
    html = (src / template).read_text()
    icon = b64encode((src / "dragon.png").read_bytes()).decode()
    html = html.replace('src="dragon.png"', f'src="data:image/png;base64,{icon}"')
    html = html.replace('<link rel="stylesheet" href="ui.css">',
                        "<style>" + (src / "ui.css").read_text() + "</style>")
    hashes = []
    for name in scripts:
        code = (src / name).read_text()
        if name == "reader.js":
            code = code.split("const source = new URL(location.href)")[0]
        hashes.append("'sha256-" + b64encode(sha256(code.encode()).digest()).decode() + "'")
        html = html.replace(f'<script src="{name}"></script>', "<script>" + code + "</script>")
    policy = ("default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
              "form-action 'none'; script-src " + " ".join(hashes))
    html = html.replace("<title>", '<meta http-equiv="Content-Security-Policy" content="' +
                        policy + '">\n<title>')
    (out / output).write_text(html, encoding="utf-8")


standalone("reader.html", ("export.js", "reader.js"), "Emberwing-Recovery-Alpha005.html")
standalone("text.html", ("pages.js", "text-view.js"), "Emberwing-Reader-Alpha005.html")
