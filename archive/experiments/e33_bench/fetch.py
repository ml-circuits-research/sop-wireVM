"""Pin the public evaluation splits. Keep all third-party text outside Git."""
import hashlib,json,os,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
base=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
work=base/'e33'
data=work/'original'
arc='allenai/ai2_arc','210d026faf9955653af8916fad021475a3f00453'
valid='/validation-00000-of-00001.parquet'
test='/test-00000-of-00001.parquet'
sources={
'ARC-Easy':(*arc,'ARC-Easy'+test),
'ARC-Challenge':(*arc,'ARC-Challenge'+test),
'OpenBookQA':('allenai/openbookqa','388097ea7776314e93a529163e0fea805b8a6454','main'+test),
'HellaSwag':('Rowan/hellaswag','218ec52e09a7e7462a5400043bb9a69a41d06b76','data'+valid),
'BoolQ':('google/boolq','35b264d03638db9f4ce671b711558bf7ff0f80d5','data'+valid),
'WinoGrande':('allenai/winogrande','01e74176c63542e6b0bcb004dcdea22d94fb67b5','winogrande_xl'+valid),
'LAMBADA':('EleutherAI/lambada_openai','900124bf3b8235c6daf21033af9948b3f07346c4','data/lambada_test_en.jsonl')}
def path(name):
    return data/(name+Path(sources[name][2]).suffix)
def get(name):
    repo,pin,file=sources[name]
    url=f'https://huggingface.co/datasets/{repo}/resolve/{pin}/{file}'
    out=path(name)
    if not out.exists():
        tmp=out.with_suffix('.tmp')
        subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fsSL','--retry','3','--max-time','180',url,'-o',str(tmp)],check=True)
        tmp.replace(out)
    result=dict(url=url,sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    print(name,out.stat().st_size,flush=True)
    return name,result
if __name__=='__main__':
    data.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(5) as p:receipts=dict(p.map(get,sources))
    dest=root/'sources.json'
    if dest.exists():assert json.loads(dest.read_text())==receipts
    else:dest.write_text(json.dumps(receipts,indent=2)+'\n')
