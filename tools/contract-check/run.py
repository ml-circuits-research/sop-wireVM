"""Untrained shape check with the actual browser loaders. Nothing is published."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,json,subprocess,threading,shlex
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'experiments/editor')]
from policies import EditorPolicy,torch
from distribute import pack_wire,archive,packed
from gemma_data import tokenizer
from gemma_export import action_contract

def bundle(home):
    c=json.loads(subprocess.check_output(['node','tools/contract-check/catalog.mjs']))
    torch.manual_seed(731)
    torch.set_num_threads(2)
    for name in ['toolVSS','wireVSS']:
        net=EditorPolicy(name,catalog=c).eval()
        index=c['ops'].index('tool.frame-set')
        with torch.no_grad():
            net.op.weight.zero_()
            net.op.bias.zero_()
            net.op.bias[index]=1
            n=len(c['public'])
            ops,args=net(torch.zeros(n+2,192),torch.tensor([[n+1]]),torch.zeros((1,n+1),dtype=torch.long),
                         torch.tensor([0]),torch.tensor([0]))
            assert args.shape[1]==len(c['slots'][index])==4
        files,_=pack_wire(name,net.state_dict(),c)
        archive(home/(name+'.zip'),files)
    archive(home/'catalog.zip',{'catalog.json':packed(c)})
    info=json.loads((ROOT/'models/editor/references/toolLLM/model.json').read_text())
    info['arguments']=action_contract(c)
    example='@t1 tool.frame-set subject=$party.user field=$field.name act=$act.write value=$literal._c3_89mile'
    codec=tokenizer()
    info['example']=codec.decode(codec.encode(example))
    assert info['example']==example
    (home/'language.json').write_bytes(packed(info))

def run(home):
    done=threading.Event()
    response={}
    class Serve(BaseHTTPRequestHandler):
        def log_message(self,fmt,*a):
            if os.getenv('TRACE_TEST') or '404' in str(a):print(fmt%a,flush=True)
        def do_GET(self):
            rel=self.path.split('?')[0].lstrip('/')
            if '..' in rel or rel.startswith('/'):return self.send_error(403)
            kind='application/octet-stream'
            if not rel:
                data=b'''<!doctype html><meta charset="UTF-8"><script type=module>
                import('/tools/contract-check/browser.mjs').catch(e=>fetch('/report',{method:'POST',body:JSON.stringify({error:String(e)})}))
                </script>'''
                kind='text/html'
            else:
                if rel.startswith('parts/toolLLM-') and rel.endswith('.zip'):
                    path=ROOT/'models/editor/references/toolLLM'/Path(rel).name
                elif rel in ['language.json','catalog.zip','wireVSS.zip','toolVSS.zip']:path=home/rel
                elif rel.startswith(('browser/','demo/vendor/gemma/','sopworld/src/','tools/contract-check/')) and rel.endswith(('.mjs','.wasm')) or rel=='tests/js/observations.fixture.json':path=ROOT/rel
                else:return self.send_error(404)
                if not path.is_file():return self.send_error(404)
                data=path.read_bytes()
                kind={'.wasm':'application/wasm','.mjs':'text/javascript'}.get(path.suffix,kind)
            self.send_response(200)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_POST(self):
            if self.path!='/report':return self.send_error(404)
            response.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204)
            self.end_headers()
            done.set()
    with ThreadingHTTPServer(('127.0.0.1',0),Serve) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        with subprocess.Popen(['chromium',*shlex.split(os.getenv('CHROMIUM_FLAGS','')),'--host-resolver-rules=MAP * ~NOTFOUND,EXCLUDE 127.0.0.1','--headless','--disable-gpu','--disable-background-networking',
            '--no-proxy-server','--no-first-run','--user-data-dir='+str(home/'profile'),'http://127.0.0.1:'+str(http.server_port)],
            stderr=(home/'log').open('w'),stdout=subprocess.DEVNULL) as p:
            try:
                for _ in range(120):
                    if done.wait(1) or p.poll() is not None:break
                if not response:raise RuntimeError((home/'log').read_text()[-900:])
            finally:
                p.terminate()
                http.shutdown()
        if 'error' in response:raise RuntimeError(response)
        return response

if __name__=='__main__':
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        home=Path(tmp)
        bundle(home)
        result=run(home)
        print(result)
        Path(sys.argv[1]).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
