"""Self-contained localhost service for SpectraAI."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import webbrowser
import traceback
from urllib.parse import urlsplit
from solver import solve, assess

STATIC = Path(__file__).resolve().parent / 'static'
BENCH = STATIC.parent / 'benchmark'
CASES = json.loads((BENCH/'cases.json').read_text(encoding='utf8'))
IMAGES = {f for c in CASES for f in c['files'] if '/' not in f and f.endswith('.png')}
ALLOWED = {'bench.js':'text/javascript','auto.js':'text/javascript','index.html':'text/html', 'app.js':'text/javascript', 'style.css':'text/css',
           'plots.js':'text/javascript','digitize.css':'text/css','digitize.js':'text/javascript','logo.svg':'image/svg+xml'}

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,ctype='application/json'):
        if not isinstance(body,bytes):
            body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',ctype+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def safe(self):
        return self.headers.get('Host') in ['127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port)]

    def do_GET(self):
        name=urlsplit(self.path).path[1:] or 'index.html'
        if not self.safe():
            return self.reply(403,{})
        if name=='cases.json':
            return self.reply(200,CASES)
        if name.startswith('test-image/') and name[11:] in IMAGES:
            target=BENCH/'cache'/name[11:]
            if target.is_file() and not target.is_symlink():
                return self.reply(200,target.read_bytes(),'image/png')
        if name not in ALLOWED or not (STATIC/name).is_file():
            return self.reply(404,{})
        self.reply(200,(STATIC/name).read_bytes(),ALLOWED[name])

    def do_POST(self):
        reading = self.path == '/api/read-text'
        if (not self.safe() or self.path not in ('/api/analyze','/api/read-text')
            or self.headers.get_content_type()!=('image/png' if reading else 'application/json')
            or self.headers.get('Origin','http://'+self.headers['Host'])!='http://'+self.headers['Host']):
            return self.reply(403,{'error':'仅允许本地请求'})
        try:
            length=int(self.headers.get('Content-Length',0))
            if reading:
                if not 0 < length <= 25 * 1024 * 1024: raise ValueError("图像过大，请裁剪。")
                from ocr import recognize
                return self.reply(200, recognize(self.rfile.read(length)))
            if not 0<length<=196608: raise ValueError("数据量超出限制")
            self.reply(200, solve(json.loads(self.rfile.read(length))))
        except (ValueError,ArithmeticError) as exc:
            self.reply(400,{'error':str(exc) or '请检查输入数值'})
        except Exception:
            traceback.print_exc()
            self.reply(500,{'error':'解析失败，请检查谱图格式并重试'})

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--open',action='store_true')
    args=parser.parse_args()
    address=('127.0.0.1',args.port)
    url='http://%s:%s/'%address
    try:
        server=ThreadingHTTPServer(address,Handler)
    except OSError:
        import urllib.request
        with urllib.request.urlopen(url,timeout=2) as existing:
            if b'<title>SpectraAI' not in existing.read(): raise
        if args.open: webbrowser.open(url)
    else:
        print('SpectraAI  '+url+'   按 Control + C 停止服务',flush=True)
        if args.open: threading.Timer(.4,webbrowser.open,args=[url]).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally: server.server_close()
