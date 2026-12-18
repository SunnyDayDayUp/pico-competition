"""One local binary request from Electron. No HTTP listener or remote service."""
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


class DesktopRequest:
    # Reuse validation, revision checks, media and package semantics from the editor.
    def __init__(self, req):
        self.server = SimpleNamespace(server_port=0)
        self.command = req['method']
        self.path = req['path']
        self.rfile = sys.stdin.buffer
        self.headers = {'Host':'localhost:0', 'Content-Length':str(req['size']),
                        'X-Label':req['label'], 'X-Revision':req['revision']}

    def send(self, payload, typ='application/json', code=200):
        out = sys.stdout.buffer
        out.write((json.dumps([code, typ])+'\n').encode())
        if typ == 'application/json':
            out.write(json.dumps(payload, ensure_ascii=False).encode())
        elif isinstance(payload,bytes):
            out.write(payload)
        else:
            shutil.copyfileobj(payload,out)

    handle_request = server.Handler.handle_request


if __name__ == '__main__':
    request = DesktopRequest(json.loads(sys.stdin.buffer.readline()))
    server.Handler.do_GET(request)
