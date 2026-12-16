"""Extract positive links and background examples from separate SODA modules."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv,os,sys,gzip,json,re,hashlib
from mine_topics import STORE,HERE,corpus
from harvest import PIVOT,TOKENS
from wirevm.tools import focus,session
from wirevm import parse
from wirevm.corpus import multiline

with (HERE/'prefixes.csv').open() as f:
    LABEL = {r['prefix']:r['family'] for r in csv.DictReader(f)}
SIGN = ['other','positive','negative','neutral']
HEADER = 'module uid turn slot slots label prefix evidence syntax'.split()
FIRST = re.compile(r"^I(?:\s|'m |'ve |'ll |'d )",re.I)
SPEECH = re.compile(r'form=declarative\b')
BLOCK = focus.WORDS['listener']|session.FORMS['uncertain']|session.KB['negation']


def key(s):
    return hashlib.sha256(s.encode()).hexdigest()


def candidates(t):
    for k,(text,g) in enumerate(zip(t['texts'],t['circuits'])):
        if not (g and FIRST.match(text) and SPEECH.search(g) and 3<=len(TOKENS.findall(text))<=16):
            continue
        yield k,text,g


def linkage(source,words):
    # Only a weak alignment target, never an inference feature.
    forms = {w.casefold() for w in TOKENS.findall(source) if len(w)>=4}
    return len(forms & words)


def collect(i):
    counts = Counter()
    with gzip.open(STORE/f'signals-{i:04}.csv.gz','wt') as f:
        out = csv.writer(f,lineterminator='\n')
        for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
            for j,(t,r) in enumerate(zip(turns,turns[1:])):
                if t['role']==r['role']:
                    continue
                counts['transitions']+=1
                srcs = list(candidates(t))
                if not srcs:
                    continue
                counts['possible']+=1
                linked = {}
                for e,(s,g) in enumerate(zip(r['texts'],r['circuits'])):
                    if not g or '?' in s or 'form=interrogative' in g:
                        continue
                    pos = PIVOT.search(s)
                    if not pos:
                        continue
                    intro = s[:pos.start()].strip()
                    if intro not in LABEL:
                        continue
                    words = set(TOKENS.findall(s[pos.start():].lower()))
                    scores = [linkage(text,words) for _,text,_ in srcs]
                    best = max(scores)
                    if best and scores.count(best)==1:
                        linked.setdefault(srcs[scores.index(best)][0],(LABEL[intro],intro,e))
                for k,text,g in srcs:
                    label,intro,e = linked.get(k,('other','',-1))
                    counts[label]+=1
                    # Fixed case-control sample for training. The candidate itself cannot see this hash.
                    keep = i>=100 or label!='other' or int(key(f'{uid}-{j}-{k}')[:6],16)%12==0
                    if keep:
                        counts['stored_'+label]+=1
                        out.writerow([i,uid,j,k,len(t['texts']),label,intro,e,g.replace('\n',' ')])
    (STORE/f'signals-{i:04}.json').write_text(json.dumps(counts))
    return i,counts


def extract(a,b):
    with ProcessPoolExecutor(14) as pool:
        for i,counts in pool.map(collect,range(a,b)):
            print(i,dict(counts),flush=True)


def freeze():
    with (HERE.parent/'e66_reactions/long-sources.csv').open() as f:
        old = {r['uid'] for r in csv.DictReader(f)}
    candidates = []
    for i in range(120,145):
        for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
            users = [t for t in ts if t['role']==ts[0]['role']][:10]
            if uid not in old and len(users)==10 and all(all(t['circuits']) for t in users):
                candidates.append((key('E74|'+uid),i,uid,key(json.dumps(users,sort_keys=True))))
    chosen = sorted(candidates)[:20]
    assert len(set(c[2] for c in chosen))==20
    with (HERE/'panel.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('draw module uid sha256_first_ten'.split())
        w.writerows(chosen)


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        freeze()
    else:
        extract(int(sys.argv[1]),int(sys.argv[2]))
