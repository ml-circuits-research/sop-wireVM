"""Check the matching assumption against training turns, without the runtime restrictions."""
import csv,gzip,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import followup,event_key
from survey import ROOT,WORK


def scan(i):
    c=Counter()
    with gzip.open(WORK/f'reuse-scale-soda-{i:04}.csv.gz','rt') as f:
        for *_,noun,verb in csv.reader(f):
            c['shared_predicate_or_noun']+=1
            c['shared_predicate']+=bool(verb)
            c['shared_noun']+=bool(noun)
            c['both']+=bool(noun and verb)
    with gzip.open(WORK/f'scale-soda-{i:04}.csv.gz','rt') as f:
        for uid,j,n,t,g,q,h,_ in csv.reader(f):
            c['questions']+=1
            a=followup.argument(parse(multiline(g)))
            if not a:
                continue
            c['single_actor']+=1
            wires=parse(multiline(h))
            if not any(event_key.lemma(v)==event_key.lemma(a['verb']) for w in wires
                       for v in w.all('verb')):
                continue
            c['same_lemma']+=1
            for w in wires:
                v=w.get('verb')
                if v and event_key.lemma(v)==event_key.lemma(a['verb']) and followup.linked_question(wires,v):
                    c['same_lemma_and_addressee']+=1
                    break
    return c


if __name__=='__main__':
    event_key.wordnet()
    totals=Counter()
    with ProcessPoolExecutor(10) as pool:
        for c in pool.map(scan,range(120)):
            totals.update(c)
    print(totals)
    (ROOT/'overlap.json').write_text(json.dumps(totals,indent=2)+'\n')
