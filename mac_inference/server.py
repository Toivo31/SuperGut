"""Local JSON service. Bundle selection is restricted to the configured directory."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,re
from pathlib import Path


def bundle_path(root,name):
    root=Path(root).resolve()
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',name):raise ValueError('Invalid model name')
    path=(root/name).resolve()
    if not path.is_relative_to(root) or not (path/'bundle.json').is_file():raise ValueError('Unknown model bundle')
    return path


def make_handler(engine,bundles_directory):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,format,*args):pass
        def send_json(self,value,status=200):
            payload=json.dumps(value,allow_nan=False).encode();self.send_response(status)
            self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_GET(self):
            if self.path=='/health':return self.send_json(dict(status='ok',**engine.info()))
            if self.path=='/models':
                names=sorted(path.parent.name for path in Path(bundles_directory).glob('*/bundle.json') if not (path.parent/'IMPORT_FAILED').exists())
                return self.send_json(dict(models=names,active=engine.info()))
            self.send_json(dict(error='Unknown endpoint'),404)
        def do_POST(self):
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=4*1024*1024:raise ValueError('Expected a JSON body up to 4 MiB')
                request=json.loads(self.rfile.read(size))
                if not isinstance(request,dict):raise ValueError('Expected a JSON object')
                if self.path=='/predict':response=engine.predict(request.get('context',''),request['questions'])
                elif self.path=='/rank':response=engine.rank(request['state'],request['choices'],request.get('question',''))
                elif self.path=='/switch':response=engine.switch(bundle_path(bundles_directory,request['model']))
                elif self.path=='/clear-cache':engine.clear_cache();response=engine.info()
                else:return self.send_json(dict(error='Unknown endpoint'),404)
                self.send_json(response)
            except (ValueError,KeyError,TypeError,OSError) as error:self.send_json(dict(error=str(error)),400)
            except Exception as error:self.send_json(dict(error=type(error).__name__+': '+str(error)),500)
    return Handler


def serve(engine,bundles_directory,host='127.0.0.1',port=8765):
    server=ThreadingHTTPServer((host,port),make_handler(engine,bundles_directory));server.daemon_threads=True
    print(json.dumps(dict(listening=f'http://{host}:{server.server_port}',model=engine.info())),flush=True)
    try:server.serve_forever()
    finally:server.server_close()
