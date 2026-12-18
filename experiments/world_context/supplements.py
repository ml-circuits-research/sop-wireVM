"""Freeze an equal number of presentations in each arm, using only train sources."""
import base64
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from itertools import islice
from hashlib import sha256
import numpy as np
from train import source,sha
from bank import require,selected

home=Path(os.environ['WORKDIR'])
root=Path(os.environ['R'])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'multipart'))
from preflight import groups


def streams(counts,manifests):
    sessions=set()
    for name in ('open-first','open-second','open-third','open-fourth'):
        folder=root/'augmentation'/name
        meta=json.loads((folder/'inputs.json').read_bytes())
        require(meta['purpose']=='training' and meta['variant']=='twice','Incompatible selection')
        manifests[name]=sha(folder/'inputs.json')
        for f in ('groups.jsonl','report.json'):
            require(meta[f]==sha(folder/f),'Changed simulation inputs')
        allowed=selected(json.loads((folder/'report.json').read_bytes()))
        for raw in (folder/'groups.jsonl').read_bytes().splitlines():
            seq,=json.loads(raw)
            key=seq[0]['session']
            require(key not in sessions,'Duplicate session')
            sessions.add(key)
            for i,r in enumerate(seq):
                check=allowed.pop((r['source'],key,i))
                require(r['example']==check['example'] and not r.get('learn_steps'),'Unexpected supervision')
                counts[name]+=int(r['example']=='target')
            yield seq
        require(not any(r['example']=='target' for r in allowed.values()) and counts[name]==meta['totals']['target'],'Missing targets')
    folder=Path(sys.argv[1])
    edition=json.loads((folder/'edition.json').read_text())
    require(sha(folder/'manifest.csv')==edition['manifest_sha256'],'Multipart archive changed')
    manifests['multipart']=sha(folder/'edition.json')
    for seq in groups(folder,edition,'train'):
        counts['multipart']+=1
        yield seq


def freeze(builder=streams,destination=home):
    counts=Counter()
    manifests={}
    menu=source('typed')[1]
    labels=[]
    lens=[]
    ids=[]
    with subprocess.Popen(['node','experiments/compare/encode.mjs','typed'],text=True,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        def send(rows):
            proc.stdin.write(json.dumps(rows)+'\n')
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())
        config=send(None)
        require(menu==config['catalog'],'Wrong menu')
        bank={bytes(13):0}
        for symbol in config['constants']:
            bank[base64.b64decode(symbol)]=len(bank)
        require(len(bank)==len(menu['public'])+1,'Column collision')
        iterator=builder(counts,manifests)
        while batch:=list(islice(iterator,8)):
            expected=0
            for group in batch:
                for r in group:
                    require(r['split']=='train' and r['example'] in ('target','context'),'Unexpected split')
                    expected+=int(r['example']=='target')
            d=send(batch)
            require(len(d['lens'])==expected and all(row[1]=='train' for row in d['parts']),'Unexpected targets')
            to_global=[bank.setdefault(base64.b64decode(x),len(bank)) for x in d['bank']]
            ids.extend(to_global[t] for t in d['wires'])
            labels.extend([[i+len(lens),*rest] for i,*rest in d['gold']])
            lens.extend(d['lens'])
        proc.stdin.close()
        require(proc.wait()==0,'Replay failed')
    arrays=dict(sizes=np.array([len(x)//12 for x in bank],np.int32),
                types=np.array([x[0] for x in bank],np.uint8),wire=np.array(ids,np.int32),
                features=np.frombuffer(b''.join(x[1:] for x in bank),dtype='<u4').reshape(-1,3),
                lens=np.array(lens,np.int32),gold=np.array(labels,np.int32))
    require(len(lens)==sum(counts.values()) and max(lens)<=menu['positions'],'Incomplete replay')
    np.savez(destination/'supplement.npz',**arrays)
    report=dict(sources=manifests,counts=counts,presentation='once per pass in both arms',
                arrays={k:sha256(v.tobytes()).hexdigest() for k,v in arrays.items()})
    (destination/'supplements.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    freeze()
