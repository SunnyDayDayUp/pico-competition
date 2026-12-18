"""Local editorial desk for diorama books. Python 3.9+, no external dependencies."""
import argparse
import visual_library
import errno
import hashlib
import json
import math
import re
import shutil
import struct
import threading
import time
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryFile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
STORIES = ROOT.parent / 'stories'
WEB = ROOT / 'web'
LOCK = threading.RLock()
META = ('title', 'edition', 'source', 'style')
FIELDS = ('title', 'text', 'voice', 'scene', 'sound', 'panorama', 'note')
IDENT = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
MEDIA = re.compile(r'media/[a-f0-9]{64}\.(png|jpg|webp|glb)')
SAMPLE = re.compile(r'ref-[a-z0-9]{1,36}')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def slots(book):
    for p in book['pages']:
        yield p['id'] + '-mini'
        if p['panorama'].strip():
            yield p['id'] + '-pano'


def normalize(data, final=False):
    book = {k: data[k] for k in META}
    book['pages'] = []
    ids = set()
    for p in data['pages']:
        pid = p['id']
        require(IDENT.fullmatch(pid) and pid not in ids, '页标识重复或不合法')
        ids.add(pid)
        page = {k: p[k] for k in FIELDS}
        require(all(isinstance(x, str) for x in page.values()), '字段格式有误')
        require(type(p['seconds']) is int and 1 <= p['seconds'] <= 900, '时长须为 1 至 900 秒的整数')
        if final:
            require(page['title'].strip() and page['scene'].strip(), '每页都要有标题和微缩画面')
        book['pages'].append(dict(page, id=pid, seconds=p['seconds']))
    require(ids and all(isinstance(book[k], str) for k in META), '请至少保留一页')
    count = sum(bool(p['panorama'].strip()) for p in book['pages'])
    require(count <= 2, '每个故事最多两个全景')
    if final:
        require(count and book['title'].strip(), '确认前请填写书名和至少一个全景')
    return book


def stage(book):
    if not book['approved']:
        return 1
    if not book.get('artChoice'):
        return 2
    for key in slots(book):
        if not book['assets'].get(key, {}).get('approved'):
            return 3
    if any(not book['assets'][k].get('model') for k in slots(book)):
        return 4
    return 5


def image_entry(book, key):
    if key.endswith('-pano-study'):
        source = key[:-6]
        require(source in slots(book), '不存在这个全景')
        return book['assets'].get(source, {}).get('study', {})
    if SAMPLE.fullmatch(key):
        return book.get('samples', {}).get(key, {})
    require(key in slots(book), '无效的画面')
    return book['assets'].get(key, {})


def change_mark(book, data):
    key, image = data['key'], data['image']
    require(image and image_entry(book, key).get('image') == image, '图片已更换，请重新打开圈注')
    group = book.setdefault('annotations', {}).setdefault(key, {}).setdefault(
        image, {'nextId': 1, 'marks': []})
    marks = group['marks']
    mid = data.get('id')
    current = next((m for m in marks if m['id'] == mid), None)
    if mid is not None:
        require(current is not None, '未找到批注')
    if data.get('remove'):
        require(current is not None, '请选择批注')
        marks.remove(current)
        return
    shape, bounds, text = data['shape'], data['bounds'], data['text'].strip()
    require(0 < len(text) <= 4000, '请填写 1 至 4000 字的批注')
    require(shape in ('whole', 'point', 'ellipse', 'rect'), '未知的圈注类型')
    require(isinstance(bounds, list) and len(bounds) == 4 and
            all(type(n) in (int, float) and 0 <= n <= 1 for n in bounds), '坐标必须在原图内')
    x, y, w, h = bounds
    require(x+w <= 1.0000001 and y+h <= 1.0000001, '选区超出图片')
    if shape == 'whole':
        require(bounds == [0, 0, 1, 1], '整图范围有误')
    elif shape == 'point':
        require(w == h == 0, '点选大小有误')
    else:
        require(w > 0 and h > 0, '请拖动圈选区域')
    if not current:
        current = {'id': group['nextId']}
        group['nextId'] += 1
        marks.append(current)
    current.update(shape=shape, bounds=bounds, text=text)


def page_signature(book, page):
    return digest([book['style'], {k: v for k, v in page.items() if k != 'note'}])


def model_note(book, data):
    key, model = data['key'], data['model']
    if key.startswith('collection:'):
        item=book.get('collection',{}).get(key.split(':',1)[1])
        require(item and model and model==item['model'], '资产已更换，请重新打开')
    else:
        a=book['assets'].get(key,{})
        archived=data.get('archive') is True and not data.get('remove') and any(
            v.get('model')==model for v in a.get('prototypeHistory',{}).values())
        require(stage(book)>=4 and key in slots(book) and model and
                (model==(a.get('model') or a.get('prototype')) or archived), '模型已更换，请重新打开')
    group=book.setdefault('modelNotes', {}).setdefault(key, {}).setdefault(model, [])
    if data.get('remove'):
        require(any(n['id']==data['remove'] for n in group), '未找到批注')
        group[:] = [n for n in group if n['id']!=data['remove']]
        return
    msg=data['text'].strip()
    require(0<len(msg)<=4000 and 0<len(data['part'])<=240,'请选中物件并填写批注')
    for k in ('position','camera','target'):
        v=data[k]
        require(isinstance(v,list) and len(v)==3 and all(type(n) in (float,int) and math.isfinite(n) for n in v),'无效的空间坐标')
    at = data.get('time')
    require(at is None or (type(at) in (int,float) and math.isfinite(at) and 0<=at<=86400), '无效的动画时间')
    group.append(dict(id=str(time.time_ns()), text=msg, part=data['part'], time=at,
                      position=data['position'], camera=data['camera'],target=data['target'],
                      solo=data.get('solo') is True))


def todo(book, data):
    items = book.setdefault('todos', [])
    item_id = data.get('id')
    old = next((x for x in items if x['id']==item_id), None)
    require(old is not None or item_id is None, '找不到这条待办')
    item = dict(old or {'id':str(time.time_ns())})
    item.update({k:data[k] for k in ('page','title','text','state','at') if k in data})
    item.setdefault('state','open')
    item.setdefault('page','')
    item.setdefault('text','')
    item.setdefault('at',None)
    require(item['state'] in ('discuss','open','done'), '状态不正确')
    require(isinstance(item.get('title'),str) and 0<len(item['title'].strip())<=100, '请填写待办标题，最多 100 字')
    require(isinstance(item['text'],str) and len(item['text'])<=4000, '说明最多 4000 字')
    page = next((p for p in book['pages'] if p['id']==item['page']),None)
    require(page or item['page']=='', '场景已移除，请改选场景')
    at=item['at']
    require(at is None or (page and type(at) in (int,float) and math.isfinite(at) and
                           0<=at<=page['seconds']), '时间请填入本页范围内的秒数')
    item['title']=item['title'].strip()
    item['text']=item['text'].strip()
    if old and old['state']!='done' and item['state']=='done':
        item['previousState']=old['state']
    if old:old.update(item)
    else:items.append(item)

def update(book, action, data):
    if action in ('collection-review','prototype-review'):
        key=data['key']
        if action=='collection-review':
            item=book.get('collection',{}).get(key)
            require(item is not None, '请重新选择三维资产')
            if data['approved'] is True:
                require(all(book['assets'].get(pid+'-mini',{}).get('prototype')==model
                            for pid,model in item['origins'].items()),'相关场景已更新，请先同步资产')
        else:
            a=book['assets'].get(key,{})
            item=a.get('prototypeHistory',{}).get(a.get('prototypeVersion'))
            require(stage(book)>=4 and key in slots(book) and item and not a.get('model')
                    and item['model']==a.get('prototype'), '请打开当前样板')
        require(item['model']==data['model'] and type(data['approved']) is bool, '版本已变化，请重新打开')
        item['approved']=data['approved']
        return book
    if action == 'reference-review':
        ref = book.get('samples', {}).get(data['key'], {})
        require(ref.get('kind') in ('cast', 'setting'), '请选择角色或场景设定')
        require(ref.get('image') and data['image'] == ref['image'], '设定图已更换，请刷新')
        require(type(data['approved']) is bool, '请指定确认状态')
        ref['approved'] = data['approved']
        return book
    if action=='study-review':
        key=data['key']
        require(key.endswith('-pano-study'), '请选择全景样图')
        study=image_entry(book,key)
        require(study.get('image') and study['image']==data['image'], '样图已更换，请刷新')
        require(type(data['approved']) is bool, '请指定确认状态')
        study['approved']=data['approved']
        return book
    if action=='todo':
        todo(book,data)
        return book
    if action=='model-note':
        model_note(book,data)
        return book
    if action == 'mark':
        change_mark(book, data)
    elif action == 'direction':
        key = data['key']
        sample = book.get('samples', {}).get(key)
        require(sample and sample.get('kind') not in ('cast','setting') and sample.get('image') == data['image'], '请先加入风格样图')
        brief = data['brief'].strip()
        require(0 < len(brief) <= 4000, '请填写美术方向')
        choice = dict(key=key, image=sample['image'], brief=brief)
        if choice != book.get('artChoice'):
            for a in book['assets'].values():
                a['approved'] = False
                a.pop('model', None)
                for prop in ('prototype','prototypeVersion','prototypeHistory','prototypePreview','direction','study'):
                    a.pop(prop,None)
        book['artChoice'] = choice
        book['style'] = brief
    elif action == 'reopen':
        book['approved'] = False
    elif action in ('draft', 'approve'):
        require(not book['approved'], '请先重新打开分页编辑')
        new = normalize(data, action == 'approve')
        if new['style'] != book['style']:
            book.pop('artChoice', None)
        if action == 'approve':
            require(new == normalize(book) and set(book.get('checked', [])) == {p['id'] for p in new['pages']},
                    '请保存草稿并逐页审阅后再确认')
            require(all(p['panorama'].strip() != '待填写全景视点与构图' for p in new['pages']), '请补充全景说明')
        before = {p['id']: page_signature(book, p) for p in book['pages']}
        for p in new['pages']:
            if before.get(p['id']) != page_signature(new, p):
                for suffix in ('-mini', '-pano'):
                    book['assets'].pop(p['id'] + suffix, None)
        book['checked'] = [p['id'] for p in new['pages']
                           if action == 'approve' or p['id'] in data.get('checked', [])]
        book.update(new, approved=action == 'approve')
    else:
        key = data['key']
        require(stage(book) >= 3 and key in slots(book), '请先确认分页和美术方向')
        asset = book['assets'].setdefault(key, {})
        if action == 'review':
            require(asset.get('image'), '请先加入概念图')
            asset.update(approved=data['approved'] is True, note=str(data['note']))
        elif action == 'note':
            asset['note'] = str(data['note'])
        else:
            raise ValueError('未知操作')
    return book


def upload(folder, book, key, kind, raw):
    sample = SAMPLE.fullmatch(key)
    if sample:
        require(kind == 'image' and key not in book.get('samples', {}), '每张样图需要独立编号')
        a = {}
    else:
        require(stage(book) >= 3 and key in slots(book), '请先确认分页和美术方向')
        a = book['assets'].setdefault(key, {})
    if kind == 'image':
        if raw.startswith(b'\x89PNG\r\n\x1a\n'):
            ext = 'png'
        elif raw.startswith(b'\xff\xd8\xff'):
            ext = 'jpg'
        elif raw.startswith(b'RIFF') and raw[8:12] == b'WEBP':
            ext = 'webp'
        else:
            raise ValueError('请使用 PNG、JPEG 或 WebP')
    else:
        require(kind == 'model' and stage(book) >= 4, '请先确认所有概念图')
        require(len(raw) >= 20 and struct.unpack('<4sII', raw[:12]) == (b'glTF', 2, len(raw)), '请使用 GLB 2.0')
        size, typ = struct.unpack('<I4s', raw[12:20])
        require(typ == b'JSON' and size <= len(raw)-20, 'GLB 缺少 JSON 块')
        meta = json.loads(raw[20:20+size])
        require(meta.get('meshes') and not any('uri' in x and not x['uri'].startswith('data:')
                for x in meta.get('buffers', []) + meta.get('images', [])), 'GLB 需包含网格和内嵌资源')
        ext = 'glb'
    path = 'media/' + hashlib.sha256(raw).hexdigest() + '.' + ext
    (folder / 'media').mkdir(exist_ok=True)
    (folder / path).write_bytes(raw)
    if kind == 'image' and path != a.get('image'):
        a.update(approved=False)
        a.pop('model', None)
        a.pop('note', None)
        for prop in ('prototype','prototypeVersion','prototypeHistory','prototypePreview','direction','study'):
            a.pop(prop,None)
    a[kind] = path
    if sample:
        book.setdefault('samples', {})[key] = {'image': path, 'title': key}


def package(folder, book, output):
    require(stage(book) == 5, '模型还未齐备')
    story = {k: book[k] for k in META}
    story.update(version=1, pages=[])
    with zipfile.ZipFile(output, 'w') as z:
        for p in book['pages']:
            page = {k: v for k, v in p.items() if k != 'note'}
            page['advance'] = 'manual'
            for suffix, field in [('-mini', 'diorama'), ('-pano', 'immersive')]:
                if suffix == '-pano' and not p['panorama'].strip():
                    continue
                model = book['assets'][p['id'] + suffix]['model']
                require(MEDIA.fullmatch(model), '资源路径异常')
                page[field] = 'pages/' + p['id'] + '/' + field + '.glb'
                z.write(folder / model, page[field])
            story['pages'].append(page)
        z.writestr('story.json', json.dumps(story, ensure_ascii=False, indent=2))


def write(folder, book):
    history = folder / '.history'
    history.mkdir(exist_ok=True)
    path = folder / 'book.json'
    if path.exists():
        shutil.copyfile(path, history / f'{time.time_ns()}.json')
        for old in sorted(history.glob('*.json'))[:-80]:
            old.unlink()
    tmp = folder / 'book.tmp'
    tmp.write_text(json.dumps(book, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(path)


class Handler(BaseHTTPRequestHandler):
    def send(self, payload, typ='application/json', code=200, *, embedded=False):
        if typ == 'application/json':
            payload = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', typ)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' blob: data:; connect-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors " + ("'self'" if embedded else "'none'"))
        if isinstance(payload, bytes):
            self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        if isinstance(payload, bytes):
            self.wfile.write(payload)
        else:
            shutil.copyfileobj(payload, self.wfile)

    def handle_request(self):
        host = self.headers.get('Host')
        port = self.server.server_port
        require(host in (f'127.0.0.1:{port}', f'localhost:{port}'), '请从本机访问')
        path = urlsplit(self.path).path
        post = self.command == 'POST'
        if not post:
            web = {'/viewer.bundle.js':('viewer.bundle.js','text/javascript'), '/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/art.js': ('art.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css')}
            if path in web:
                name, typ = web[path]
                return self.send((WEB / name).read_bytes(), typ)
            # Independent read-only players, with explicit asset allowlists.
            if path.startswith('/eastbound/'):
                name = path[len('/eastbound/'):]
                types = {'index.html':'text/html; charset=utf-8', 'player.js':'text/javascript',
                         'eastbound.glb':'model/gltf-binary'}
                if name not in types:
                    return self.send({}, code=404)
                return self.send((WEB / 'eastbound' / name).read_bytes(), types[name], embedded=name == 'index.html')
            if path.startswith('/unsent/'):
                name = path[len('/unsent/'):]
                types = {'index.html':'text/html; charset=utf-8', 'player.js':'text/javascript',
                         'fine_grained_wood.jpg':'image/jpeg', 'unsent.glb':'model/gltf-binary'}
                if name not in types:
                    return self.send({}, code=404)
                return self.send((WEB / 'unsent' / name).read_bytes(), types[name], embedded=name == 'index.html')
            if path.startswith('/night-road/'):
                name = path[len('/night-road/'):]
                types = {'index.html':'text/html; charset=utf-8', 'player.js':'text/javascript',
                         'reference.png':'image/png'}
                if name not in types:
                    return self.send({}, code=404)
                return self.send((WEB / 'night-road' / name).read_bytes(), types[name], embedded=name == 'index.html')
            if path.startswith('/four-scenes/'):
                name = path[len('/four-scenes/'):]
                types = {'index.html':'text/html; charset=utf-8', 'player.js':'text/javascript',
                         'cast.glb':'model/gltf-binary', 'chang-an.glb':'model/gltf-binary',
                         'clean.png':'image/png', 'reference.png':'image/png'}
                if name not in types:
                    return self.send({}, code=404)
                with (WEB / 'four-scenes' / name).open('rb') as fp:
                    return self.send(fp, types[name], embedded=name == 'index.html')
            if path == '/books':
                books = []
                for f in sorted(STORIES.glob('*/book.json')):
                    if not IDENT.fullmatch(f.parent.name):
                        continue
                    meta = json.loads(f.read_text(encoding='utf-8'))
                    books.append(dict(id=f.parent.name, title=meta['title'],
                                      edition=meta.get('edition',''), pages=len(meta['pages'])))
                return self.send(books)
        parts = path.strip('/').split('/')
        if len(parts) < 3 or parts[0] != 'api' or not IDENT.fullmatch(parts[1]):
            return self.send({}, code=404)
        folder = STORIES / parts[1]
        action = parts[2]
        if not post and MEDIA.fullmatch('/'.join(parts[2:])):
            with (folder / parts[2] / parts[3]).open('rb') as fp:
                return self.send(fp, {'jpg':'image/jpeg','png':'image/png','webp':'image/webp','glb':'model/gltf-binary'}[parts[3].split('.')[-1]])
        if post:
            require(self.headers.get('Origin', 'http://' + host) == 'http://' + host and self.headers.get('X-Revision'), '来源错误')
            length = int(self.headers['Content-Length'])
            require(0 < length <= (128 if action == 'upload' else 2)*1024*1024, '数据为空或文件过大')
            raw = self.rfile.read(length)
        with LOCK:
            if action == 'visual-library':
                if post:
                    settings = visual_library.save(STORIES,json.loads(raw),self.headers['X-Revision'],digest)
                    if settings is None:
                        return self.send({'error':'其他窗口已更新外观，请关闭编辑并刷新'},code=409)
                else:
                    settings = visual_library.read(STORIES)
                return self.send(dict(settings=settings,version=digest(settings),scenes=visual_library.catalog(STORIES,IDENT)))
            book = json.loads((folder / 'book.json').read_text(encoding='utf-8'))
            if post:
                if self.headers['X-Revision'] != digest(book):
                    return self.send({'error':'另一窗口或文件已有新修改，请复制未保存的文字后刷新。'}, code=409)
                if action == 'upload':
                    upload(folder, book, parts[3], parts[4], raw)
                    if SAMPLE.fullmatch(parts[3]):
                        label = unquote(self.headers.get('X-Label', '')).strip()
                        book['samples'][parts[3]]['title'] = label[:100] or parts[3]
                        if len(parts) == 6:
                            require(parts[5] in ('cast', 'setting'), '未知设定类型')
                            book['samples'][parts[3]].update(kind=parts[5], approved=False)
                else:
                    update(book, action, json.loads(raw))
                write(folder, book)
            elif action == 'story.zip':
                with TemporaryFile() as output:
                    package(folder, book, output)
                    output.seek(0)
                    return self.send(output, 'application/zip')
            else:
                require(action == 'book', '路径错误')
            settings = visual_library.read(STORIES)
            response = dict(book=book, revision=digest(book), stage=stage(book), settings=settings, visualVersion=digest(settings))
        self.send(response)

    def do_GET(self):
        try:
            self.handle_request()
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError) as exc:
            self.send({'error': str(exc)}, code=400)

    do_POST = do_GET


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8740)
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    url = f'http://127.0.0.1:{args.port}/'
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        if args.open:
            webbrowser.open(url)
        raise SystemExit(f'端口已占用。若非绘本工作台，请用 --port 指定其他端口。{url}')
    print('绘本工作台', url, flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
