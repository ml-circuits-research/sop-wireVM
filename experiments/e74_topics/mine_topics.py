"""Count opportunities for a topic-bearing observation in SODA construction dialogues."""
from collections import Counter,defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import os,json,re,csv,gzip,sys,hashlib
from wirevm import corpus
from wirevm.tools import session,focus,dialogue

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ.get('E74','../external-data/wirevm/e74'))
NOM = re.compile(r'syntax\.nominal [^\n@]*?head="([a-zA-Z]+)"')
WORDS = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?|[.,!?]")
SKIP = set().union(*(session.FORMS[k] for k in ('pronoun','possessor','interrogative','discourse','copula')),
                   focus.WORDS['time'],dialogue.KB['speaker'],dialogue.KB['listener'])


def heads(graph):
    return {w.lower() for w in NOM.findall(graph) if len(w)>2 and w.lower() not in SKIP}


def scan(i):
    matches = []
    c = Counter()
    nouns = Counter()
    for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
        for n,(t,answer) in enumerate(zip(turns,turns[1:])):
            if t['role']==answer['role']:
                continue
            c['turns']+=1
            topics = set().union(*(heads(g) for g in t['circuits'] if g))
            nouns.update(topics)
            if not topics:
                continue
            c['with_nominal']+=1
            matched = set()
            for j,(s,g) in enumerate(zip(answer['texts'],answer['circuits'])):
                if not g or '?' in s or 'form=interrogative' in g:
                    continue
                shared = topics&heads(g)
                if not shared:
                    continue
                matched.add('shared')
                tokens = WORDS.findall(s.lower())
                if not 3<=len(tokens)<=17 or len(shared)!=1:
                    continue
                head = next(iter(shared))
                if tokens.count(head)!=1 or tokens[-1] not in ('.','!'):
                    continue
                clean = re.sub(r"\s+|(?<!\w)'(?!\w)",'',s.lower())
                if ''.join(tokens)!=clean:
                    continue
                tokens[tokens.index(head)] = '{}'
                template = ' '.join(tokens)
                matched.add('short')
                matches.append((uid,n,j,head,template))
            c.update(matched)
    dest = STORE/f'links-{i:04}.csv.gz'
    with gzip.open(dest,'wt') as f:
        csv.writer(f,lineterminator='\n').writerows(matches)
    (STORE/f'counts-{i:04}.json').write_text(json.dumps([c,nouns]))
    return i,len(matches)


def pooled(a,b):
    counts = Counter()
    terms = Counter()
    patterns = Counter()
    values = defaultdict(set)
    for i in range(a,b):
        c,v = json.loads((STORE/f'counts-{i:04}.json').read_text())
        counts.update(c)
        terms.update(v)
        with gzip.open(STORE/f'links-{i:04}.csv.gz','rt') as f:
            for uid,n,j,head,template in csv.reader(f):
                patterns[template]+=1
                if head:
                    values[template].add(head)
    print(counts,'distinct forms',len(patterns),'values',len(terms))
    with (STORE/f'forms-{a}-{b}.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        for t,n in patterns.most_common():
            w.writerow([t,n,len(values[t]),' '.join(sorted(values[t])[:12])])
    print(terms.most_common(20))


if __name__=='__main__':
    a,b = map(int,sys.argv[1:3])
    if '--scan' in sys.argv:
        with ProcessPoolExecutor(14) as pool:
            for r in pool.map(scan,range(a,b)):
                print(*r,flush=True)
    pooled(a,b)
