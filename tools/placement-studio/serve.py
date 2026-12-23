"""Loopback-only calibrated preview with bounded, per-Mod JSON saves."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlsplit,unquote
import json,math,os
ROOT=Path(__file__).resolve().parents[2];WEB=Path(__file__).parent;PORT=8768
MODS={'mounted':'马上武器安放','meditation':'冥想功能'}
OLD=ROOT/'mods/马上武器安放/preview'
class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path=unquote(urlsplit(self.path).path);bits=path.strip('/').split('/');file=None
        if path=='/':self.send_response(302);self.send_header('Location','/meditation/');self.end_headers();return
        if path in ('/app.js','/style.css'):file=WEB/path[1:]
        elif path.startswith('/vendor/') and len(bits)==2:file=OLD/'vendor'/bits[1]
        elif bits[0] in MODS:
            out=ROOT/'mods'/MODS[bits[0]]/'preview-calibrated'
            if len(bits)==1:file=WEB/'index.html'
            elif len(bits)==2 and bits[1] in ('scene.json','selection.json'):file=out/bits[1]
            elif len(bits)==3 and bits[1]=='assets' and bits[2].endswith('.bin'):file=out/'assets'/bits[2]
        if file is None or '..' in bits:self.send_error(404);return
        if file.name=='selection.json' and not file.exists():data=b'null'
        elif file.is_file():data=file.read_bytes()
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',self.guess_type(str(file)));self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        bits=self.path.strip('/').split('/')
        if len(bits)!=2 or bits[0] not in MODS or bits[1]!='save' or self.headers.get('Origin')!=f'http://127.0.0.1:{PORT}':self.send_error(403);return
        out=ROOT/'mods'/MODS[bits[0]]/'preview-calibrated'
        try:
            size=int(self.headers.get('Content-Length','0'));assert 0<size<=32768
            data=json.loads(self.rfile.read(size));base=json.loads((out/'scene.json').read_text('utf8'))
            assert data['schema']=='calibrated-placement-v1' and data['capture_sha256']==base['capture_sha256'] and data['mode']==bits[0]
            def bounded(value):
                if isinstance(value,dict):return all(bounded(v) for v in value.values())
                if isinstance(value,list):return len(value)<=32 and all(bounded(v) for v in value)
                if type(value) in (float,int):return math.isfinite(value) and abs(value)<=10000
                return type(value) is str and len(value)<=256
            assert bounded(data) and data['baseVersion']==base['baseVersion']
            keys={'mounted'} if bits[0]=='mounted' else {'primary','secondary'}
            assert set(data['values'])==keys
            for values in data['values'].values():assert set(values)=={'x','y','z','rx','ry','rz'} and all(type(v) in (float,int) and abs(v)<=300 for v in values.values())
            assert all(len(t)==16 and all(type(v) in (float,int) for v in t) for t in data['matrices'].values())
            temporary=out/'selection.tmp';temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8');os.replace(temporary,out/'selection.json')
        except (ValueError,KeyError,AssertionError,TypeError):self.send_error(400);return
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"saved":true}')
    def log_message(self,*args):pass
if __name__=='__main__':
    print(f'http://127.0.0.1:{PORT}/',flush=True);ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
