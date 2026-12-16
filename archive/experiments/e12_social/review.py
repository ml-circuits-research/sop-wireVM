"""Single-reviewer small-talk judgments. No reference continuation is provided to the reviewer."""
from collections import Counter
from pathlib import Path
import hashlib
import csv
import json
import statistics
from wirevm.sop import parse,REF

root=Path(__file__).parent


def canonical(s):
    wires=parse(s)
    order={w.id:i for i,w in enumerate(wires)}
    return [(w.type,[(k,t,order[v]-i if t==REF else v) for k,t,v in w.slots]) for i,w in enumerate(wires)]


def review(name,plausible,awkward,reference):
    volume=name.startswith('volume-')
    path=root/name/'social.json' if volume else root/(name+'.json')
    data=json.loads(path.read_text())
    rows=data['replies'] if volume else data
    stats=Counter()
    assert not set(plausible)&set(awkward)
    with (root/(name+'-review.csv')).open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['session','turn','verdict','sha256'])
        for i,(r,ref) in enumerate(zip(rows,reference,strict=True),1):
            assert r['user']==ref['user']
            verdict='natural' if i in plausible else 'awkward' if i in awkward else 'off-topic'
            stats[verdict]+=1
            stats['exact_text_vs_spacy']=stats.get('exact_text_vs_spacy',0)+int(r['reply']==ref['reply'])
            stats['equivalent_input']+=[canonical(s) for s in r['input']]==[canonical(s) for s in ref['input']]
            stats['unbind_drift']+=r['drift']
            stats['generated_wires']+=r['wires']
            digest=hashlib.sha256((r['user']+'\n'+r['reply']).encode()).hexdigest()
            writer.writerow([r['session'],r['turn'],verdict,digest])
    if volume:
        train=json.loads((root/name/'train.json').read_text())
        for k in ('target_wires','target_circuits','circuits','wires','epochs'):stats[k]=train[k]
    else:
        stats['warm_node_median_ms']=statistics.median(r['readingMs']+r['generationMs'] for r in rows)
    return stats


if __name__=='__main__':
    reference=json.loads((root/'volume-17316'/'social.json').read_text())['replies']
    full=[1,2,5,6,9,10,11,13,14,15,16,17,18,20,21,22,23,24,25,27]
    reviews={
        'volume-1000':([1,2,6,15,18,21,22,23,24,25,27],[8,20]),
        'volume-4000':([1,2,6,10,11,14,15,17,18,20,21,22,23,24,25,27,30],[8,9,16,26]),
        'volume-17316':(full,[8,26]),
        'rvss':([i for i in full if i!=16]+[8,12],[7,16,26]),
        'brainvss':([i for i in full if i not in [13,14]]+[12],[7,8,14,26])
    }
    report={k:review(k,*v,reference) for k,v in reviews.items()}
    (root/'results.json').write_text(json.dumps(report,indent=2)+'\n')
