"""Local, single-user Anviksha pilot. Start with ./anviksha."""
import argparse
import json
import os
import sqlite3
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote
from studio import service,model

ROOT=Path(__file__).resolve().parent
WEB=ROOT/'studio/web'


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,data,mime='application/json',status=200):
        if isinstance(data,dict):
            data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host')!=self.server.host:
            return self.reply({},status=403)
        if self.path=='/favicon.ico':
            return self.reply(b'',status=204)
        types={'/':'text/html','/app.js':'text/javascript','/style.css':'text/css'}
        if self.path not in types:
            return self.reply({},status=404)
        data=(WEB/('index.html' if self.path=='/' else self.path[1:])).read_bytes()
        if self.path=='/':
            data=data.replace(b'__TOKEN__',self.server.token.encode())
        self.reply(data,types[self.path]+'; charset=utf-8')

    def do_POST(self):
        if self.headers.get('Host')!=self.server.host or self.headers.get('X-Anviksha')!=self.server.token:
            return self.reply({},status=403)
        op=self.path.removeprefix('/api/')
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=(52428800 if op=='upload' else 150000):
                raise ValueError('Use PDFs up to 50 MB.')
            raw=self.rfile.read(length)
            a=json.loads(raw) if op!='upload' else dict(name=unquote(self.headers['X-Name']),owner=self.headers['X-Owner'])
            with service.connect(self.server.path) as db:
                result=service.handle(db,self.server.model,op,a,raw)
            self.reply(result,'application/pdf' if op=='pdf' else 'application/json')
        except (KeyError, TypeError, sqlite3.IntegrityError):
            self.reply(dict(error='Check the fields and use a unique profile name.'),status=400)
        except ValueError as exc:
            self.reply(dict(error=str(exc)[:200]),status=400)
        except (BrokenPipeError,ConnectionResetError):
            pass
        except Exception as exc:
            print('Operation failed:',op,type(exc).__name__,flush=True)
            self.reply(dict(error='Could not finish this action. Check your model connection and retry.'),status=500)


if __name__=='__main__':
    os.umask(0o077)
    args=argparse.ArgumentParser()
    args.add_argument('--port',type=int,default=8765)
    args.add_argument('--temporary',action='store_true')
    opts=args.parse_args()
    with HTTPServer(('127.0.0.1',opts.port),Handler) as server:
        server.host='127.0.0.1:'+str(server.server_port)
        server.token=secrets.token_hex(24)
        server.path=ROOT/'students/anviksha'/('test.sqlite' if opts.temporary else 'practice.sqlite')
        service.init(server.path)
        server.model=model.Model()
        print('Anviksha ready at http://'+server.host,server.model.name,flush=True)
        server.serve_forever()
