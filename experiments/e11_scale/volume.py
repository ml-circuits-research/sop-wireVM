"""Count logical SOP wire occurrences and circuits independently of windowing and controls."""
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
from wirevm import corpus
from wirevm.stream import convert

root=Path(__file__).parent


def volume(name):
    c=Counter()
    for _,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts): continue
        turns=convert(ts)
        if not any(t['role']=='assistant' for t in turns): continue
        c['items']+=1
        for t in turns:
            side='input' if t['role']=='user' else 'target'
            n=len(t['circuits'])
            wires=sum(1+s.count('\n') for s in t['circuits'])
            c[side+'_circuits']+=n
            c[side+'_wires']+=wires
            c['wires']+=wires
            c['circuits']+=n
            if side=='target':
                c['turn_ends']+=1
                c['positions']+=wires+n+1
    return name,dict(c)


def totals(data,names):
    return dict(sum((Counter(data[n]) for n in names),Counter()))


if __name__=='__main__':
    plan=json.loads((root/'train.json').read_text())['planned']
    extra=['scale-soda-0030','scale-soda-0031']
    names=plan+[n for n in extra if (corpus.folder(n)/'manifest.csv').exists()]
    with ProcessPoolExecutor(6) as pool:
        data=dict(pool.map(volume,names))
    episodes=json.loads((root/'train.json').read_text())['episodes']
    results={}
    for i,e in enumerate(episodes,1):
        v=totals(data,list(e['sources']))
        assert (v['items'],v['positions'])==(e['items'],e['positions']),(v,e)
        results[str(i)]=totals(data,plan[:i*4])
        print(i,results[str(i)],flush=True)
    report=dict(waves=results,exercises_per_pass=totals(data,plan[-8:]),sources=data)
    if len(names)>len(plan):
        report['pure_10']=totals(data,plan[:38]+extra)
    (root/'volume.json').write_text(json.dumps(report,indent=2)+'\n')
