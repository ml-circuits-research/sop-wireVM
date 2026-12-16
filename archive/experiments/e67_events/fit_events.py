"""Fit conservative frequencies using only the training conversations and their continuations."""
import csv,json,gzip,math,hashlib
from collections import defaultdict,Counter
from triples import ROOT,WORK
from wirevm.tools import event_questions as eq
from wirevm import parse
from experiments.e37_planning.export import publish


def lower(k,n):
    z=1.96
    return (k+z*z/2-z*math.sqrt(k*(1-k/n)+z*z/4))/(n+z*z)


def estimate():
    total=json.loads((ROOT/'survey.json').read_text())['questions']
    counts=json.loads((WORK/'background.json').read_text())
    with (WORK/'forms.csv').open() as f:
        prior={q:int(n) for q,n in csv.reader(f)}
    forms={q:dict(eq.refine(form,parse(g)),sop=g) for q,form,g in json.loads((WORK/'surfaces.json').read_text())}
    groups=defaultdict(list)
    with gzip.open(WORK/'eligible.csv.gz','rt') as f:
        for i,uid,j,n,text,q,single,*keys in csv.reader(f):
            if q not in forms:
                continue
            for k in keys:
                if k in counts and not k.startswith(('neutral|','other|')) and '|*|modifier|' not in k:
                    groups[k,q].append([i,uid,j,n,text,single])
    rows=[]
    table=defaultdict(list)
    for (k,q),contexts in sorted(groups.items()):
        distinct=len(set(r[4] for r in contexts))
        sources=len(set(r[1] for r in contexts))
        den=counts[k]
        if min(distinct,sources)<4 or distinct/den<max(.01,5*prior[q]/total):
            continue
        support=min(distinct,sources)
        if support>den:
            raise ValueError('support exceeds exposure')
        rank=round(lower(support,den),8)
        table[k].append(dict(question=q,contexts=distinct,sources=sources,exposures=den,
                             score=rank,example=contexts[0][:4]))
        for i,uid,j,n,text,single in contexts:
            rows.append([i,uid,j,n,hashlib.sha256(text.encode()).hexdigest(),k,q,single])
    questions=sorted({r['question'] for family in table.values() for r in family})
    model=dict(forms={q:forms[q] for q in questions},events=dict(table))
    manifest=publish('toolVSS/soda-continuations-v1',
        ['module','uid','turn','question_index','normalized_input_sha256','event','question','single'],rows)
    (ROOT/'table.json').write_text(json.dumps(model,sort_keys=True,indent=1)+'\n')
    info=dict(manifest=manifest,rows=len(rows),turns=len(set(tuple(r[:3]) for r in rows)),
              conversations=len(set(r[1] for r in rows)),keys=len(table),questions=len(questions),
              associations=sum(map(len,table.values())))
    (ROOT/'fit.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info,flush=True)


if __name__=='__main__':
    estimate()
