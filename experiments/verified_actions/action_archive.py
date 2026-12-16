"""Portable ledgers. Check every physical record, manifest and decision count."""
from collections import Counter
import csv
from hashlib import sha256
import json
import pickle
from urllib.parse import urlencode

from experiments.e37_planning.export import publish
from outcomes import fetch
from compare_dialogues import visible
from episodes import HERE, WORK
from verify_dialogues import read
from transfer_metrics import MODEL

BASE='verified-actions-'
INDEX=HERE/'archive.json'


def clean(text):
    return (text or '').replace('\r','').replace('\n','\\n')


def save(name,header,rows):
    value=publish('toolVSS/'+BASE+name+'-v1',header,rows)
    return dict(sha=value,n=len(rows))


def label(arm):
    return 'effects' if arm==MODEL else str(arm)


def build():
    manifests={}
    for group,file in [('choices','action-labels'),('transfer','transfer-opinions'),('pilot','pilot-opinions')]:
        with (WORK/(file+'.csv')).open() as f:
            header,*rows=csv.reader(f)
        manifests[group]=save(group,header,rows)
    for split in ('dev','test'):
        tables,first,noise=read(split)
        _,other,background=read(split,True)
        data,turns,readings=[],[],{}
        with (WORK/(split+'-sop.pkl')).open('rb') as f:
            syntax,_=pickle.load(f)
        for (e,base,b),(f,additional,a) in zip(first,other,strict=True):
            assert e.uid==f.uid
            metrics=base|additional
            for k,r in (b|a).items():
                if isinstance(k,float) and k!=MODEL:
                    continue
                uid=e.uid
                info=metrics[k]
                data.append((uid,label(k),*e.name,e.group,int(e.novel),r['verdict'],*info.values()))
                disclosed=e.visible(0)
                for j,((u,v),row) in enumerate(zip(visible(tables,r),r['track'],strict=True)):
                    q,op=row['ask'],row['op']
                    service,method=op[0] if op else (q.service,'') if q else ('','')
                    fields='|'.join(q.fields) if q and row['feedback'] else ''
                    score='' if k in ('current','required') else row['p']
                    ref=row['source']
                    src='|'.join(s for s in tables[service].sources[ref] if s.partition('@')[0]==uid) if ref else ''
                    assert not ref or src
                    key=sha256(u.encode()).hexdigest()
                    readings[key]=(key,clean(u),clean(syntax[u]))
                    turns.append((uid,label(k),j,clean(u),clean(v),key,urlencode(sorted(disclosed.items())),
                                  service,method,fields,urlencode(sorted(op[1].items())) if op else '',
                                  row['feedback'],score,row['repeat'],row['other'],ref,src))
                    if row['feedback']:
                        from context import respond
                        _,facts,_=respond(e,q)
                        disclosed.update(facts)
        header=('dialogue','policy','target_service','target_method','group','novel','verdict',*info)
        manifests[split+'-scores']=save(split+'-scores',header,data)
        header=('dialogue','policy','step','customer','assistant','reading','visible','service','method',
                'question','arguments','reply_source','score','repeats','other','result','sources')
        manifests[split+'-turns']=save(split+'-turns',header,turns)
        manifests[split+'-readings']=save(split+'-readings',('sha256','text','sop'),list(readings.values()))
        if noise:
            states=[]
            for (u,old),(v,new) in zip(noise,background,strict=True):
                assert u==v
                states.extend((u,label(k),a) for k,a in (old|new).items())
            manifests['social']=save('social',('id','policy','decision'),states)
    INDEX.write_text(json.dumps(manifests,indent=2)+'\n')


def verify():
    info=json.loads(INDEX.read_text())
    totals=Counter()
    for group,meta in info.items():
        n=0
        counts=Counter()
        for row in fetch(BASE+group,meta['sha']):
            n+=1
            if group=='choices':
                counts[row['outcome']]+=1
            if group.endswith('turns') and row['result']:
                assert row['sources'] and all(s.partition('@')[0]==row['dialogue'] for s in row['sources'].split('|'))
            if group.endswith('scores'):
                for field in ('clean','success','wrong','wrong_shown','repeated','stop'):
                    totals[group,row['policy'],field]+=int(row[field])
        assert n==meta['n']
        if group=='choices':
            assert counts==json.loads((HERE/'training.json').read_text())['labels']
        print(group,n)
    for (group,policy,k),v in totals.items():
        if group=='test-scores':
            file='results.json' if policy in ('current','required','effects','guarded') else 'contracts-test.json'
            key='all'
        else:
            file,key='selection.json','dev'
            if policy in ('contracts','permuted'):
                file,key='contracts-dev.json','all'
        stats=json.loads((HERE/file).read_text())[key]
        assert stats[str(MODEL) if policy=='effects' else policy][k]==v


if __name__=='__main__':
    import sys
    if '--verify' not in sys.argv:
        build()
    verify()
