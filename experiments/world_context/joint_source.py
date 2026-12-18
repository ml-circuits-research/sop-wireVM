"""Balanced new two-part follow-ups to existing train and dev conversations.
Keep whole source sessions on their original side and store every origin.
"""
import json,gzip
from hashlib import sha256
from collections import Counter
from metrics import ROOT,read,sha
from pathlib import Path

folder=ROOT/'joint-language'
families=['speaker','revisit','update','correction']


def build():
    folder.mkdir(exist_ok=False)
    edition=read(Path('../sop-llm-dataset/dataset/assistant/editor-interleaved-v1/edition.json'))
    assert sha(ROOT/'detours/sources.jsonl')==edition['source']
    pool={(s,f):[] for s in ('train','dev') for f in families}
    def record(split,family,key,g,point,gap):
        assert all(t['split']==split and t['session']==g[0]['session'] for t in g)
        assert g[point]['calls'].split()[1]=='tool.dialog-resolve'
        pool[split,family].append(dict(key=key,split=split,family=family,group=g,point=point,gap=gap))
    with (ROOT/'detours/sources.jsonl').open() as f:
        for i,r in enumerate(map(json.loads,f)):
            if i>=1536:break
            if r['family'] not in families:continue
            proof=ROOT/'return-language/prefix'/(r['key']+'.gz')
            with gzip.open(proof,'rt') as stream:
                assert json.load(stream)['key']==r['key']
            record('train',r['family'],r['key'],r['group'],r['point'],r['gap'])
    with (ROOT/'dev.jsonl').open('rb') as f:
        for line in f:
            g=json.loads(line)
            family=g[0]['source'].removeprefix('talk-reference-')
            if family not in families or g[0]['source']!='talk-reference-'+family:continue
            point=next(i for i,x in enumerate(g) if x['calls'].split()[1]=='tool.dialog-resolve')
            record('dev',family,sha256(line.rstrip(b'\n')).hexdigest(),g,point,0)
    used=set()
    with (folder/'input.jsonl').open('x') as out:
        for split,n in [('train',200),('dev',60)]:
            for f in families:
                pool[split,f].sort(key=lambda x:sha256(('joint-731'+x['key']).encode()).hexdigest())
                assert len(pool[split,f])>=n
            for j in range(n):
                for f in families:
                    row=pool[split,f][j]
                    g=row['group']
                    sid=g[0]['source'],g[0]['session']
                    assert sid not in used
                    used.add(sid)
                    row['reverse']=bool(j%2)
                    out.write(json.dumps(row,separators=(',',':'))+'\n')
    print(len(used),sha(folder/'input.jsonl'))


if __name__=='__main__':build()
