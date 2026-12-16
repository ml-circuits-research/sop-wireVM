"""Joint Step policy. Replay the immutable E38, E39 and E41 traces under the shared menu."""
from pathlib import Path
from collections import Counter
import os,hashlib,json,csv,gzip,time,random,io,zipfile
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from wirevm.tools.toolvss import begin,attach,NAMES
from wirevm.tools.dialogue import commit
from wirevm.model import Model
from wirevm import parse,serialize
from wirevm.corpus import multiline
from pilot import kb,groups,cert,base,canonical

root=Path(__file__).parent
work=base.parent/'e42'
fixtures=json.loads((base.parent/'e41/fixtures.json').read_text())
catalog={f'k.{i}':r for i,r in enumerate(fixtures['catalog'])}
options=[(g,t) for g,ts in groups.items() for t in ts]
bank=dict(kb,options=options,fields=['address','city'],catalog=catalog,clarify=fixtures['clarify'],
          certified={**cert,**{t:dict(output=t,sop=s) for t,s in fixtures['outputs'].items()}})
model=Model(names=NAMES,seed=1)
archive=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'


def manifest(name):
    pin=(Path('dataset')/name/'manifest.csv').read_bytes()
    if pin!=gzip.decompress((archive/name/'manifest.csv.gz').read_bytes()):
        raise ValueError(f'manifest mismatch for {name}')
    return pin


def records(domain):
    entries=list(csv.DictReader(manifest('toolVSS/v1').decode().splitlines()))
    if sorted(r['domain'] for r in entries)!=['catalog','conversation','memory']:
        raise ValueError('unexpected toolVSS v1 domains')
    entry=next(r for r in entries if r['domain']==domain)
    name=entry['module']
    pin=manifest(name)
    if entry['split']!='train' or hashlib.sha256(pin).hexdigest()!=entry['sha256_manifest']:
        raise ValueError(f'unexpected training module {name}')
    source=selected=0
    for file in csv.DictReader(pin.decode().splitlines()):
        raw=gzip.decompress((archive/name/file['part']).read_bytes())
        if hashlib.sha256(raw).hexdigest()!=file['sha256_uncompressed']:
            raise ValueError(f'corrupted CSV in {name}')
        for row in csv.DictReader(raw.decode().splitlines()):
            source+=1
            if entry['exclude_task'] and row['task']==entry['exclude_task']:
                continue
            selected+=1
            yield row
    if (source,selected)!=(int(entry['source_rows']),int(entry['training_rows'])):
        raise ValueError(f'row count mismatch in {name}')


def replay(vm,calls,expected):
    examples=[]
    for call in parse(multiline(calls)):
        choices=vm.candidates(NAMES)
        wanted=(call.type,dict(call.refs()))
        assert wanted in choices,(wanted,choices[:5])
        if len(choices)>1:
            menu,C,S=model.enc.encode(vm,NAMES)
            examples.append((C.astype(np.float16),S,menu.index(wanted)))
        vm.step(call)
    assert vm.halted
    answer=serialize([vm.wmem[k] for k in vm.proof['output']])
    assert canonical(answer)==canonical(expected)
    return examples


def social(pair):
    r,row=pair
    i,uid,n,hist,text,cur,target,group=row
    assert (str(i),uid,str(n),target)==(r['module'],r['item'],r['prompt_turn'],r['source_reply'])
    variants=options.copy()
    random.Random(f'{i}/{uid}/{n}').shuffle(variants)
    return replay(begin(dict(bank,options=variants),cur,previous=hist),r['calls'],cert[target]['sop'])


def prepare():
    examples=[]
    counts=Counter()
    last=None
    for r in records('memory'):
        if last!=r['session']:
            history={}
            previous=[]
            last=r['session']
        vm=begin(bank,multiline(r['syntax']),int(r['turn']),history,previous=previous)
        examples.extend(replay(vm,r['calls'],multiline(r['output'])))
        counts[r['task']]+=1
        if r['task']=='note':
            output=commit(vm,history)
            previous=[multiline(r['syntax']),output]
    for r in records('catalog'):
        visible=[pair.split('/') for pair in r['visible_fields'].split()]
        vm=begin(bank,fixtures['query'][r['prompt']],entries=attach(catalog,visible))
        wanted='address' if 'address' in r['prompt'] else 'city'
        key=catalog[visible[0][0]][wanted]+'.' if len(visible)==1 else bank['clarify']
        examples.extend(replay(vm,r['plan'],fixtures['outputs'][key]))
        counts['catalog']+=1
    print('memory and catalog',counts,flush=True)
    rows=[x for l in (base.parent/'e39/pairs.jsonl').read_text().splitlines() if (x:=json.loads(l))[0]<120]
    with ProcessPoolExecutor(6) as pool:
        for pairs in pool.map(social,zip(records('conversation'),rows,strict=True),chunksize=20):
            examples.extend(pairs)
            counts['options']+=1
    print('all',counts,len(examples),flush=True)
    return examples,counts


def save():
    buf=io.BytesIO()
    np.savez_compressed(buf,W=model.W,c=model.c,v=model.v,pi=model.pi,names=np.array(NAMES),
                        settings=np.array([model.enc.dim,model.W.shape[1],0,model.positions]))
    with zipfile.ZipFile('models/dialogue-e38.zip') as src,zipfile.ZipFile('models/toolVSS.tmp','w') as out:
        files={name:src.read(name) for name in src.namelist() if name!='step.npz'}
        files['step.npz']=buf.getvalue()
        files['clarify.txt']=fixtures['clarify'].encode()
        files['clarify.sop']=fixtures['outputs'][bank['clarify']].encode()
        files['decodeNL.zip']=(base.parent/'models/e29/wire12/8/decodeNL.zip').read_bytes()
        assert hashlib.sha256(files['decodeNL.zip']).hexdigest()==json.loads(files['validation.json'])['decoder_sha256']
        info=dict(strategy='toolVSS',planner='Step',format=1,sha256={k:hashlib.sha256(v).hexdigest() for k,v in files.items()})
        files['manifest.json']=json.dumps(info,sort_keys=True).encode()
        for key,data in files.items():
            out.writestr(zipfile.ZipInfo(key),data,compress_type=zipfile.ZIP_DEFLATED)


if __name__=='__main__':
    start=time.monotonic()
    examples,counts=prepare()
    for n in range(5):
        model.fit(examples,epochs=1)
        print(n+1,round(time.monotonic()-start,1),flush=True)
    model.save(work/'trained.npz')
    save()
    Path('models/toolVSS.tmp').replace('models/toolVSS.zip')
    (root/'training.json').write_text(json.dumps(dict(rows=counts,decisions=len(examples),epochs=5,
        updates=model.t,sha256=hashlib.sha256(Path('models/toolVSS.zip').read_bytes()).hexdigest()),indent=2)+'\n')
