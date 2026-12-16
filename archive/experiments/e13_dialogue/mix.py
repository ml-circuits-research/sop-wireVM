"""Rehearse existing SODA conversations with short, diverse answers during E13 specialization."""
import csv
import json
from pathlib import Path
import sys
from wirevm import assistant, corpus
from wirevm.stream import convert
from fit import examples,fit,root
from audit_practice import norm


def rehearsal(codec,limit):
    with (root/'cases.csv').open() as f:
        avoid={norm(t['user']) for t in csv.DictReader(f)}
    with (root/'contrast.csv').open() as f:
        avoid.update(norm(t[k]) for t in csv.DictReader(f) for k in ['lead','left','right'])
    answers=set()
    seen=set()
    sources={}
    picked=[]
    for i in range(32):
        domain=f'scale-soda-{i:04d}'
        for uid,split,raw in corpus.load(domain):
            if split!='train' or uid in seen or len(raw)<4 or not all(all(t['circuits']) for t in raw):continue
            turns=convert(raw)
            selected=[]
            for j in range(0,min(len(turns)-1,10),2):
                u,a=turns[j:j+2]
                if u['role']!='user' or a['role']!='assistant' or norm(u['text']) in avoid:break
                if len(u['text'].split())>28 or len(a['circuits'])>2 or len(a['text'].split())>16:break
                if norm(a['text']) in answers or len(a['text'].split())<3:break
                selected.extend((u,a))
            if len(selected)<4:continue
            if any(x==codec.ids[assistant.UNKNOWN] for _,labels in codec.chunks(selected)
                   for _,ids,_ in labels for x in ids):continue
            seen.add(uid)
            answers.update(norm(t['text']) for t in selected[1::2])
            sources[domain]=sources.get(domain,0)+1
            picked.append((uid+'-'+str(len(selected)), 'train', selected))
            if len(picked)==limit:
                print('rehearsal',len(picked),len(answers),sources,flush=True)
                return picked,dict(sources=sources,distinct_normalized_replies=len(answers))
    raise ValueError(len(picked))


if __name__=='__main__':
    models=Path(sys.argv[1])
    codec,_,_=assistant.load(models/'control/vsa-scale-10')
    count=int(sys.argv[2])
    tag=f'rehearsal-{count}'
    folder=root/tag
    folder.mkdir(exist_ok=True)
    picked,stats=rehearsal(codec,count)
    (folder/'selection.json').write_text(json.dumps(stats,indent=2)+'\n')
    sets={n:examples(codec,n,True) for n in ('social-practice','practice-values','practice-continuity')}
    sets['soda-replay']=examples(codec,'soda-replay',False,picked)
    fit(models,codec,sets,tag,3,True)
