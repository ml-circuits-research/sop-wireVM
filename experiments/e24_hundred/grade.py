"""Literal adherence diagnostics, not a conversational quality score."""
from suite import work,root,catalogue,terms
from collections import Counter,defaultdict
import json,re,csv
def norm(s):return ' '.join(re.findall('[a-z0-9]+',s.lower()))
def grade(gold,answers):
    groups=defaultdict(Counter)
    for t,r in zip(gold,answers,strict=True):
        y=norm(t['answer'])
        pred=norm(r['text'])
        out=r.get('output',r.get('circuits',[]))
        bag=lambda cs:Counter(norm(v) for v in terms(dict(circuits=cs)))
        right=int(pred==y)
        lexical=int(bag(out)==bag(t['circuits']))
        for k in (str(t['i']),'all'):
            groups[k,t['split']].update(n=1,exact=right,literals=lexical,only_decode=int(lexical and not right),missing=int(not pred))
    return groups
def run():
    gold=json.loads((work/'gold.json').read_text())
    tasks=catalogue()
    summary={}
    for path in sorted((work/'runs').glob('*/*.json')):
        tag=path.parent.name+'-'+path.stem
        scores=grade(gold,json.loads(path.read_text()))
        with (root/(tag+'.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['id','family','task','train_4','cal_4','test_8','test_preserved_values_8'])
            for t in tasks:
                i=t['id']
                w.writerow([i,t['domain'],t['problem'],*[scores[i,s]['exact'] for s in ('train','cal','test')],scores[i,'test']['literals']])
        summary[tag]={s:scores['all',s] for s in ('train','cal','test')}
        print(tag,*[x['exact'] for x in summary[tag].values()],scores['all','test']['literals'])
    (root/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':run()
