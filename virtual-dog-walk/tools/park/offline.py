"""Portable desktop build. Ship no model or library requests to external hosts."""
import base64
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'build'/'park'/'site'
html=(p/'index.html').read_text()
js=(p/'park.js').read_text()
assert '</script' not in js.lower()
data=''.join('<script type="application/octet-stream" id="embedded-'+item.stem+'">'+base64.b64encode(item.read_bytes()).decode()+'</script>' for item in sorted((p/'assets').glob('*.glb')))
html=html.replace('<script src="park.js"></script>',data+'<script>/*'+(p/'three-license.txt').read_text()+'\n'+(p/'mp4-license.txt').read_text()+'*/\n'+js+'</script>')
(p.parent/'shiba-park.html').write_text(html)
