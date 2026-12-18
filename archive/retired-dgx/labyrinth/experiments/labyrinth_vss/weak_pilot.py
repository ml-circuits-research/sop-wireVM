"""Exploratory audit of an OFFLINE labeler on already examined SGD populations, never a deployed predictor."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,json,hashlib
from .clarification_bound import corpus, samples, key, half, stream, strip_annotations, revealed
from wirevm.tools.labyrinth.weak_labels import BooleanTeacher


def test_corpus(folder):
    files=sorted(folder.glob('*.json'))
    if len(files)!=35 or hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()!='f76a0920426710d44505df4ae118f6818043e86491e4ea748ec951769509d036':
        raise ValueError('expected pinned SGD test')
    axes={s['service_name']:tuple(k['name'] for k in s['slots'])
          for s in json.loads((folder/'schema.json').read_bytes())}
    for file in files:
        if file.name.startswith('dialogues_'):
            for d in json.loads(file.read_bytes()):
                yield axes,d


def run(dev,split='dev'):
    dataset=corpus if split=='dev' else test_corpus
    schemas={s['service_name']:{a['name']:a['description'] for a in s['slots']}
             for s in json.loads((dev/'schema.json').read_bytes())}
    teacher=BooleanTeacher(schemas)
    scored=[]
    n=0
    for axes,d in dataset(dev):
        cleaned=strip_annotations(d)
        for r,before,reply in stream(cleaned,True):
            o=r['obs']
            o['visible']=revealed(o['rows'],axes[o['service']],before)
            if half(r):
                scored.append((key(r),o,reply))
            else:
                teacher.observe(o,reply)
                n+=1
    # Freeze extracted labels before separately reading scoring annotations.
    proposals={k:teacher.propose(o,y) for k,o,y in scored}
    checksum=hashlib.sha256(json.dumps([[k,{a:sorted(v) for a,v in sorted(d.items())}]
                                      for k,d in sorted(proposals.items())]).encode()).hexdigest()
    refs={key(r):set(r['requested']) for _,d in dataset(dev) for r in samples(d) if half(r)}
    if set(refs)!=set(proposals):
        raise ValueError('unmatched observations')
    results=defaultdict(lambda:defaultdict(Counter))
    for key_,pred in proposals.items():
        truth=refs[key_]
        group=('empty','single','multiple')[min(2,len(truth))]
        for arm,p in pred.items():
            extra=p-pred['base']
            results[arm][group].update(n=1,exact=int(truth==p),omitted=int(bool(truth-p)),
                        added=int(bool(p-truth)),extra_true=len(extra&truth),extra_false=len(extra-truth),
                        gains=int(pred['base']!=truth and p==truth),losses=int(pred['base']==truth and p!=truth))
    if [results['base'][x]['exact'] for x in ('empty','single','multiple')]!=([2663,463,200] if split=='dev' else [4491,740,310]):
        raise ValueError('unexpected population')
    return dict(split=split, scope='Exploratory SGD, observed replies only for training-label extraction. No end-to-end model trained.',
                support=n,scored=len(refs),negative_positive_anchor_counts=teacher.total,proposal_sha256=checksum,
                results=results)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--folder',type=Path,required=True)
    ap.add_argument('--split',choices=['dev','test'],required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    obj=run(args.folder,args.split)
    with args.out.open('x') as f:
        json.dump(obj,f,indent=2)
        f.write('\n')
    for arm,groups in obj['results'].items():
        print(arm,[groups[g]['exact'] for g in ('single','multiple','empty')],sum(v['extra_true'] for v in groups.values()),sum(v['extra_false'] for v in groups.values()))
