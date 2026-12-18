"""Build a single offline park. Keep only the three runtime models and live controls."""
import base64
import gzip
import json
import os
from pathlib import Path

tools = Path(__file__).resolve().parent
root = tools.parents[1]
out = root / "build/park/share"
assets = root / "app/src/park/assets/park"
html = (tools / "web/share.html").read_text()
script = (out / "play.js").read_text()
inputs = json.loads((out / "modules.json").read_text())["inputs"]
for item in inputs:
    assert Path(item).name not in {"compare.js", "replay.js", "history.js", "video.js"}, item
    assert "mp4-muxer" not in item and not item.endswith((".bin", ".webp")), item
assert "</script" not in script.lower()

def model(name):
    data = (assets / (name + ".glb")).read_bytes()
    assert data[:4] == b"glTF" and int.from_bytes(data[8:12], "little") == len(data)
    manifest = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])
    for key in ("images", "buffers"):
        assert all("uri" not in entry for entry in manifest.get(key, [])), name
    packed = base64.b64encode(gzip.compress(data, compresslevel=6, mtime=0)).decode()
    return f'<script type="application/octet-stream" id="embedded-{name}">{packed}</script>'

three = Path(os.environ["NODE_PATH"].split(os.pathsep)[0]) / "three/LICENSE"
licenses = "\n".join([
    three.read_text(), (tools / "licenses/fflate.txt").read_text(),
    "Kotlin standard library — Copyright JetBrains s.r.o. and Kotlin contributors",
    (tools / "licenses/Apache-2.0.txt").read_text(),
    "CC0 textures by Poly Haven — Leafy Grass, Gravelly Sand, Wood Table 001",
])
assert "*/" not in licenses and html.count("<!--bundle-->") == 1
bundle = "".join(model(name) for name in ("park", "shiba", "ball"))
bundle += "<script>/*\n" + licenses + "\n*/\n" + script + "</script>"
page = html.replace("<!--bundle-->", bundle)
path = root / "demo.html"
path.write_text(page, encoding="utf-8")
site = root / "build/park/site"
site.mkdir(parents=True, exist_ok=True)
(site / path.name).write_bytes(path.read_bytes())
print(f"{path.name}   {path.stat().st_size / 1_000_000:.2f} MB")
