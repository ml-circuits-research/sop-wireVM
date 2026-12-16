"""Controlled length, ordering, paraphrase and number of questions. No model output used in selection."""
from articles import articles,root,work,csv,json
from wirevm import reading,textdata
from collections import defaultdict,Counter
from hashlib import sha256
import re

def norm(text):return ' '.join(re.findall('[a-z0-9]+',text.lower()))
def match(text,aliases):
    x=' '+norm(text)+' '
    return any(' '+norm(a)+' ' in x for a in aliases.split('|'))

def run():
    assert reading.reader_name()=='rvss'
    qs=defaultdict(list)
    for r in csv.DictReader((root/'questions.csv').open()):qs[r['topic']].append(r)
    source=articles(qs)
    assert len(qs)==12 and all(len(v)==3 for v in qs.values())
    chunks={t:textdata.sentences(' '.join(r['text'].split()))[:3] for t,r in source.items()}
    records=[]
    for i,(t,items) in enumerate(qs.items()):
        topic=list(qs)
        rest=[s for n in range(1,6) for s in chunks[topic[(i+n)%len(qs)]]]
        def add(kind,parts,indices,variant='question',start=0):
            requests=[items[j][variant] for j in indices]
            evidence=[start+int(items[j]['evidence'])-1 if parts else None for j in indices]
            for k,j in enumerate(indices):
                aliases=items[j]['aliases']
                if parts:assert match(parts[evidence[k]],aliases),(t,parts[evidence[k]],aliases)
                assert not match(requests[k],aliases),(t,requests[k],aliases)
            records.append(dict(kind=kind,topic=t,indices=indices,evidence=evidence,parts=parts,questions=requests,
                                answers=[items[j]['aliases'] for j in indices]))
        for j in range(3):
            add('closed',[],[j])
            add('one',chunks[t],[j])
            add('paraphrase',chunks[t],[j],'reworded')
        add('two',chunks[t],[0,1])
        add('three',chunks[t],[0,1,2])
        add('reverse',chunks[t],[2,1,0])
        add('nine-first',chunks[t]+rest[:6],[0,1,2])
        add('nine-last',rest[:6]+chunks[t],[0,1,2],start=6)
        add('eighteen-first',chunks[t]+rest,[0,1,2])
        add('eighteen-last',rest+chunks[t],[0,1,2],start=15)
    universe=sorted({s for r in records for s in r['parts']+r['questions']})
    parsed=dict(zip(universe,reading.read(universe,jobs=2),strict=True))
    for r in records:
        texts=r['parts']+r['questions']
        r['circuits']=[parsed[s] for s in texts]
        lengths=[len((c or '').splitlines())+1 for c in r['circuits']]
        r['positions']=sum(lengths)+3
        r['retained']=[None if j is None else sum(lengths[j:])+2<=160 for j in r['evidence']]
    work.mkdir(exist_ok=True)
    (work/'cases.json').write_text(json.dumps(records))
    counts=Counter(r['kind'] for r in records)
    report=dict(sources={t:dict(id=r['id'],url=r['url'],sha256=sha256(r['text'].encode()).hexdigest()) for t,r in source.items()},
                conditions=dict(counts),requests=len(records),questions=sum(len(r['indices']) for r in records),
                unavailable=sum(not all(r['circuits']) for r in records),texts=len(parsed),missing=sum(not s for s in parsed.values()))
    (root/'panel.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='sources'})
if __name__=='__main__':run()
