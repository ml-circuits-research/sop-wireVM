"""Discover word operators by counting prefix/log agreement in two training halves."""
from collections import Counter,defaultdict
from datetime import date
import json
from binder import side
from hidden import q,HERE,PARENT
from interventions import original,PLAN
from wirevm.tools.discourse import contracts,surface
from wirevm.tools.destinations import terms
from wirevm.tools.entry_lexicon import reliable,parts
from wirevm.tools.value_frames import kind
from wirevm.tools.language_core import inventory


class Votes:
    def __init__(self):
        self.groups = defaultdict(lambda:defaultdict(set))
        self.prior = defaultdict(set)

    def add(self,n,tokens,label):
        self.prior[n].add(label)
        for token in tokens:
            self.groups[token][n].add(label)

    def learn(self):
        result = {}
        for token,rows in sorted(self.groups.items()):
            if len(rows)<10:
                continue
            totals = Counter(side(n) for n in rows)
            if min(totals[0],totals[1])<5:
                continue
            hits = Counter((next(iter(v)),side(n)) for n,v in rows.items() if len(v)==1)
            for label in sorted({k for k,h in hits if k is not None}):
                wins = [hits[label,h] for h in (0,1)]
                if all(wins[h]*2>totals[h] for h in (0,1)):
                    prior = sum(v=={label} for v in self.prior.values())/len(self.prior)
                    if reliable(sum(wins),len(rows),prior):
                        result[token] = [label,*wins,totals[0],totals[1]]
        return result


def phrases(text,sop):
    words = surface(text)
    alive = Counter(terms(sop)[0])
    return {' '.join(p) for _,_,p in parts(words) if all(w.isalpha() for w in p) and Counter(p)<=alive}


def induce():
    schema,ds = q.source('train')
    syntax,info = q.f.read(ds)
    assert info==q.load(PARENT.parent/'first_operation/train.json')['readings']
    origin = date.fromisoformat(q.load(PARENT.parent/'grounded_entry/table.json')['origin'])
    methods = {c.name:c for c in contracts(schema)}
    definitions = {f['name']:f['description'] for s in schema for f in s['slots']}
    def key(k):
        return set(surface(k.replace('_',' ')))
    freq = Counter(w for k,d in definitions.items() for w in key(k)|set(surface(d)))
    counts = {k:Votes() for k in ('day','integer','order','quantitative','polarity','question','reply')}
    calls = 0
    for n,turns in ds:
        uttered,seen = set(),set()
        for j,(text,obs) in enumerate(turns):
            if not j%2:
                uttered.update(phrases(text,syntax[text]))
                seen.update(surface(text))
            if not obs:
                continue
            calls += 1
            name,values,_ = obs
            dates = sorted((v,k) for k,v in values.items() if kind(v)=='day')
            if len({v for v,k in dates})==1:
                offset = (date.fromisoformat(dates[0][0])-origin).days
                counts['day'].add(n,uttered,offset)
            if len(dates)==2 and dates[0][0]!=dates[1][0]:
                a,b = [key(k) for _,k in dates]
                counts['order'].add(n,a-b,'lower')
                counts['order'].add(n,b-a,'upper')
            integers = {v for v in values.values() if v.isdecimal() and int(v)<100}
            if len(integers)==1:
                v, = integers
                counts['integer'].add(n,{w for w in uttered if ' ' not in w},None if v in seen else int(v))
            for k,v in values.items():
                counts['quantitative'].add(n,key(k),v.isdecimal())
            if j>=3 and '?' in turns[j-2][0]:
                query,reply = turns[j-2][0],turns[j-1][0]
                question = set(terms(syntax[query])[0]) & set(surface(query))
                response = surface(reply)
                tx = methods[name].transactional
                counts['question'].add(n,question,tx)
                if response and response[0] in terms(syntax[reply])[0]:
                    if len(response)<=3:
                        counts['reply'].add(n,{response[0]},tx)
                    for k,v in values.items():
                        if v in ('True','False') and key(k)&question:
                            counts['polarity'].add(n,{response[0]},v=='True')
            seen.clear()
            uttered.clear()
    learned = {k:b.learn() for k,b in counts.items()}
    result = inventory(scopes=set())
    for w,(v,*_) in learned['day'].items():
        if ' ' not in w and -1<=v<=1:
            result[('before','reference','next')[v+1]].append(w)
    pairs = [(a+b,w) for w,(v,a,b,*_) in learned['day'].items() if ' ' in w and v==2]
    if pairs:
        result['after'] = max(pairs)[1].split()
    digits = {w:v for w,(v,*_) in learned['integer'].items() if v<20 or v%10==0}
    for w,v in digits.items():
        result['units' if v<20 else 'tens'].append(w)
    for w,(label,*_) in learned['order'].items():
        result[label].append(w)
    for w,(label,*_) in learned['question'].items():
        result['confirm' if label else 'offer'].append(w)
    for w,(label,*_) in learned['polarity'].items():
        result['yes' if label else 'no'].append(w)
    for dest,src in [('quantity','quantitative'),('accept','reply')]:
        result[dest] = [w for w,(v,*_) in learned[src].items() if v]
    result['generic'] = sorted(w for w,c in freq.items() if c*5>=len(definitions))
    closed = original(inventory(scopes={'closed'}))
    combined = {k:list(dict.fromkeys(v+result[k])) if k!='after' else v for k,v in closed['terms'].items()}
    directions = {k:result[k] for k in ('lower','upper')}
    no_service = inventory(scopes={'closed','open'})
    restored = {k:list(dict.fromkeys(no_service[k]+v)) for k,v in directions.items()}
    profiles = dict(learned=dict(terms=result,digits=digits),
                    combined=dict(terms=combined,digits=digits | closed['digits']),
                    learned_order=original(inventory()|directions),
                    replace_service=original(no_service|restored))
    report = dict(protocol=PLAN,design=q.sha((HERE/'induction.md').read_bytes()),reader=info,dialogues=len(ds),
                  calls=calls,clock=origin.isoformat(),profiles=profiles,counts=learned)
    (HERE/'learned.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(ds),calls,result,digits)


if __name__=='__main__':
    induce()
