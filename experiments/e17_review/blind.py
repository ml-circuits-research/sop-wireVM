"""Build de-identified rating packets. Keep the random mapping outside the published questionnaire."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import csv,json,random,secrets,sys
from panels import inputs,panels,root
import os
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e17'
prev=root.parent/'e16_transfer'
def write(path,data):
    tmp=path.with_suffix('.partial')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)

private=base/'blind'

def responses(wave,variant,panel):
    file=(prev/f'wave-{wave}/focused' if variant in ('greedy','search','rerank') else root/f'wave-{wave}')/(panel+'-'+variant+'.json')
    return json.loads(file.read_text())

def examples(wave,variants):
    pool=defaultdict(dict)
    for panel in panels:
        data=inputs(panel)
        for variant in variants:
            for u,r in zip(data,responses(wave,variant,panel),strict=True):
                if u['turn']=='1':history=[]
                history.append([u['user'],r['text']])
                if u['group']=='social':
                    k=(panel,u['session'],u['turn'])
                    pool[k][variant]=list(history)
    assert len(pool)==131
    return pool

def randomizer(label):
    private.mkdir(exist_ok=True,parents=True)
    file=private/(label+'.seed')
    if not file.exists():file.write_text(secrets.token_hex(32))
    return random.Random(file.read_text())

def questionnaire():
    names=['greedy','bpe','search']
    pool=examples(10,names)
    rng=randomizer('reader30')
    keys=list(pool)
    rng.shuffle(keys)
    # One question per session, ten examples of each variant. No outcome-dependent filtering.
    keep=[]
    used=set()
    for key in keys:
        if key[:2] in used:continue
        used.add(key[:2])
        keep.append(key)
        if len(keep)==30:break
    modes=names*10
    rng.shuffle(modes)
    rows=[pool[k][m] for k,m in zip(keep,modes,strict=True)]
    raw=json.dumps(rows,ensure_ascii=False).replace('<','\\u003c')
    token=sha256(raw.encode()).hexdigest()[:16]
    write(private/f'{token}.json',dict(version=token,keys=keep,variants=modes))
    target=root/'review-30.html'
    if target.exists() and token not in target.read_text():raise ValueError('Refusing to change an issued packet')
    target.write_text((root/'form.template').read_text().replace('PACKET_ID',token).replace('PACKET_ROWS',raw))
    print(token,len(rows))

if __name__=='__main__':questionnaire()
