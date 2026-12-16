"""Durable, content-addressed batch calls. A registered Pworker job and its local proxy are required."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib import request,error
import gzip,json,os,time

MODELS={'qwen':'qwen4-35b-a3b','devin-flash':'flash','anthropic-haiku':'claude-haiku-5-5','openai-luna':'gpt-6-luna'}
HOME=Path(os.environ['A']).resolve()
PURPOSE='sop:editor-wording'
def pack(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

def key(data):
    return sha256(pack(data)).hexdigest()

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.partial')
    tmp.write_bytes(gzip.compress(pack(data),compresslevel=4,mtime=0))
    tmp.replace(path)

def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def call(engine,prompt,limit,temperature=.74):
    job=os.environ['PWORKER_JOB']
    body=dict(model=MODELS[engine],messages=[dict(role='user',content=prompt)],
              max_tokens=limit,temperature=temperature,stream=False)
    if engine=='anthropic-haiku':
        body.update(reasoning_effort='low')
    if engine=='qwen':
        body.update(chat_template_kwargs={'enable_thinking':False})
    identity=key([engine,body])
    path=HOME/'raw'/engine/(identity+'.json.gz')
    if path.exists():
        return read(path)
    headers={'Content-Type':'application/json','x-pworker-job':job,'x-pworker-purpose':PURPOSE,
             'x-pworker-cache':'use','x-pworker-priority':'normal'}
    req=request.Request('http://127.0.0.1:18080/u/'+engine+'/v1/chat/completions',data=pack(body),headers=headers)
    t=time.time()
    result=dict(id=identity,job=job,engine=engine,request=body,start=t)
    try:
        with request.urlopen(req,timeout=480) as f:
            result.update(upstream=f.headers.get('x-pworker-upstream'),status=f.status,
                          response=json.load(f))
    except error.HTTPError as e:
        result.update(status=e.code,error=e.read().decode(errors='replace')[:1200])
    except (OSError,ValueError) as e:
        result.update(status=0,error=str(e)[:240])
    result.update(seconds=round(time.time()-t,3))
    if not result.get('response',{}).get('choices'):
        path=HOME/'errors'/engine/(identity+'-'+str(time.time_ns())+'.json.gz')
    save(path,result)
    return result

def content(result):
    return result['response']['choices'][0]['message']['content'] or ''

if __name__=='__main__':
    prompt="""Give 10 distinct natural English paraphrases of each input as spoken by a diagram editor user. Do not answer or execute. Keep the exact meaning, direction, roles and scope. Preserve placeholders verbatim. Return JSON only, an array of arrays of strings in input order.
["Arrange all nodes in a grid.", "Set the font of XNODE to XNUM pixels.", "Connect XNODE to YNODE."]"""
    def test(engine):
        x=call(engine,prompt,1200)
        print(engine,x['status'],x.get('upstream'),x['seconds'],x['id'],
              x.get('response',{}).get('usage'),content(x)[:70] if 'response' in x else 'failed',flush=True)
    with ThreadPoolExecutor(4) as pool:list(pool.map(test,MODELS))
