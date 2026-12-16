"""Check reuse of event predicates and arguments separately, prior to admitting any new form."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,re
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import feeling,session,focus,event_key
from survey import WORK,ROOT

IGNORE=feeling.SCOPE['pronouns']|feeling.SCOPE['speaker']|session.FORMS['pronoun']|focus.WORDS['listener']
TERM=re.compile(r"[a-zA-Z]+")


def scan(i):
    path=WORK/f'scale-soda-{i:04}.csv.gz'
    counts=Counter()
    forms=Counter()
    with gzip.open(path,'rt') as data,gzip.open(WORK/('reuse-'+path.name),'wt') as out:
        writer=csv.writer(out,lineterminator='\n')
        for uid,j,n,t,g,q,h,head in csv.reader(data):
            if 'negation=' in g or 'negation=' in h:
                continue
            a,b=parse(multiline(g)),parse(multiline(h))
            obj={w.get('head','').lower() for w in a if w.type=='syntax.nominal'}-IGNORE-{''}
            shared=obj&{w.get('head','').lower() for w in b}
            v={event_key.lemma(w.get('verb','').lower()) for w in a} - {'','be','do','have'}
            verbs={w.get('verb','').lower() for w in b if event_key.lemma(w.get('verb','').lower()) in v}
            if not shared and not verbs:
                continue
            counts['nominal']+=bool(shared)
            counts['predicate']+=bool(verbs)
            counts['both']+=bool(verbs and shared)
            counts['total']+=1
            pat=TERM.sub(lambda m:'{x}' if m[0].lower() in shared else '{v}' if m[0].lower() in verbs else m[0],q)
            forms[pat]+=1
            writer.writerow([uid,j,n,t,g,q,h,pat,' '.join(sorted(shared)),' '.join(sorted(verbs))])
    return counts,forms


if __name__=='__main__':
    event_key.wordnet()
    totals=Counter()
    forms=Counter()
    with ProcessPoolExecutor(10) as p:
        for i,(c,f) in enumerate(p.map(scan,range(120))):
            totals.update(c)
            forms.update(f)
    print(totals,len(forms))
    with (WORK/'templates.csv').open('w') as out:
        csv.writer(out,lineterminator='\n').writerows(forms.most_common())
