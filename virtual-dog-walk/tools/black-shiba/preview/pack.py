"""Build a portable offline preview. Dependencies: npm three@0.185.1, esbuild@0.28.2."""
import argparse, base64, os, subprocess
from pathlib import Path
parser=argparse.ArgumentParser()
variants=parser.add_mutually_exclusive_group()
variants.add_argument('--e2',action='store_true')
variants.add_argument('--chin',action='store_true')
variants.add_argument('--neck',action='store_true')
args=parser.parse_args()
here = Path(__file__).resolve().parent
model = here.parents[2] / 'models' / 'black-shiba'
modules = Path(os.getenv('NODE_PATH', str(here / 'node_modules'))).resolve()
esbuild = os.getenv('ESBUILD', str(modules / '.bin' / 'esbuild'))
js = subprocess.check_output([esbuild, str(here/'viewer.js'), '--bundle', '--minify',
                               '--format=iife', '--target=es2020', '--legal-comments=inline'],
                              env={**os.environ, 'NODE_PATH': str(modules)},text=True)
assert '</script' not in js.lower()
html = (here/'page.html').read_text()
html = html.replace('__LICENSE__',(modules/'three'/'LICENSE').read_text()).replace('__SCRIPT__', js)
def embed(path):
    return base64.b64encode(path.read_bytes()).decode()
out = model/'preview'/'index.html'
if args.chin or args.neck:
    out=model/('e2-neck' if args.neck else 'e2-chin')/'preview.html'
    previous=model/'e2'/'shiba-e2.glb'
    current=model/'e2-chin'/'shiba-chin.glb'
    html=html.replace('黑柴 · 3D','黑柴 E2 · 下巴精修 · 3D').replace('SHIBA INU &nbsp; / &nbsp; 3D','SHIBA INU / E2')
    html=html.replace('data-view="eyes">眼睛','data-view="chin">下巴').replace('data-view="tail">卷尾','data-view="under">仰视')
    html=html.replace('<footer>','''<div class="versions">
      <div class="panel" role="group" aria-label="版本对照">
        <button data-variant="original">E2 原版</button>
        <button data-variant="glb">下巴精修</button>
      </div>
      <label class="panel gape" for="jaw">开合<input type="range" id="jaw" aria-label="下颌张开角度" min="0" max="14" step="1" value="9"><output id="degrees" for="jaw">9°</output></label>
    </div><footer>''').replace('</style>','''
    .versions{position:absolute;z-index:1;left:26px;top:max(calc(env(safe-area-inset-top) + 60px),85px);display:flex;gap:10px;align-items:center}
    .versions button{height:30px;font-size:13px;padding:0 13px}
    .gape{height:42px;padding:0 13px;gap:9px;font-size:13px;white-space:nowrap}
    #jaw{accent-color:#35685f;width:108px;cursor:pointer;margin:0}
    #degrees{width:25px;text-align:right;font-variant-numeric:tabular-nums}
    @media(max-width:650px){
      .versions{top:max(calc(env(safe-area-inset-top) + 52px),65px);left:12px;right:12px;justify-content:space-between;gap:5px}
      .versions button{padding:0 10px}.gape{height:40px;padding:0 10px;gap:6px}#jaw{width:clamp(52px,19vw,104px)}
    }
    @media(max-width:365px){.versions button{font-size:12px;padding:0 7px}.gape{font-size:12px;padding:0 6px;gap:4px}}
    @media(max-height:530px){.versions{top:57px;left:12px;right:auto;flex-direction:column;align-items:flex-start;gap:5px}.gape{height:34px}#jaw{width:65px}}
    </style>''')
    if args.neck:
        previous=current
        current=model/'e2-neck'/'shiba-neck.glb'
        html=html.replace('黑柴 E2 · 下巴精修','黑柴 E2 · 颈部精修')
        html=html.replace('data-variant="original">E2 原版','data-variant="original">调整前')
        html=html.replace('data-variant="glb">下巴精修','data-variant="glb">颈部精修')
        html=html.replace('data-view="chin">下巴','data-view="neck">颈部')
        html=html.replace('data-view="under">仰视','data-view="reverse">另一侧')
        html=html.replace('value="9"','value="0"').replace('for="jaw">9°','for="jaw">0°')
    html=html.replace('<script id="glb"', '<script id="original" type="application/octet-stream">'+embed(previous)+'</script><script id="glb"')
    html=html.replace('__MODEL__',embed(current))
elif args.e2:
    out=model/'e2'/'preview.html'
    html=html.replace('黑柴 · 3D','黑柴 E2 · 3D').replace('SHIBA INU &nbsp; / &nbsp; 3D','SHIBA INU / E2')
    html=html.replace('<footer>','''<div class="panel compare">
      <button data-variant="glb">E2 融合</button><button data-variant="original">原版</button>
    </div><footer>''').replace('</style>','''.compare{position:absolute;top:85px;left:24px;z-index:1}.compare button{height:30px;font-size:13px}
    @media(max-width:650px){.compare{top:65px;left:12px}}@media(max-height:530px){.compare{top:50px;left:8px}}
    </style>''')
    html=html.replace('<script id="glb"', '<script id="original" type="application/octet-stream">'+embed(model/'black-shiba.glb')+'</script><script id="glb"')
    html=html.replace('__MODEL__',embed(model/'e2'/'shiba-e2.glb'))
else:
    html=html.replace('__MODEL__',embed(model/'black-shiba.glb'))
out.parent.mkdir(exist_ok=True)
out.write_text(html)
print(out, out.stat().st_size)
