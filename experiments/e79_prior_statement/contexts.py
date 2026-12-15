"""Index original SODA windows, without copying the archived text or SOP graphs."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib,io,os,json,pickle,sys
from pathlib import Path
from wirevm import corpus,parse
from wirevm.tools import reply_context as context
from wirevm.toolvss import ToolChat
from train_ground import restore
from bootstrap import published
from experiments.e37_planning.export import publish

BASE=Path(__file__).resolve().parent
WORK=Path(os.environ.get('E79','../external-data/wirevm/e79'))
WORK.mkdir(parents=True,exist_ok=True)
RANGES={'train':range(100),'dev':range(100,120),'test':range(120,145)}
SEED=79001
ARMS=['pair','triple']


def norm(t):
    return ' '.join(t.casefold().split())


def label(t):
    return norm(t).rstrip('.!')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    bot=ToolChat(io.BytesIO(restore()))
    signs={str(k):str(v) for k,v in bot.policy['tone_families']}
    signs.update(ack='neutral',understand='neutral')
    qs=set()
    allowed=defaultdict(set)
    for family,surfaces in bot.kb['bank'].items():
        for t in surfaces:
            if t.endswith('?'):
                qs.add(norm(t))
                continue
            s=bot.surfaces[t].get('sentences',[])
            if '?' in t or len(s)!=1 or family not in signs:
                continue
            if any(w.get('form') in ('imperative','interrogative') for w in parse(s[0])):
                continue
            allowed[label(t)].add(family)
    return dict(signs=signs,inventory=sorted(qs),labels={k:next(iter(v)) for k,v in allowed.items() if len(v)==1})


def worker(args):
    index,bank=args
    name=f'scale-soda-{index:04}'
    entries=[]
    counts=Counter()
    index_rows=[]
    qs=set(bank['inventory'])
    for uid,_,turns in corpus.load(name):
        for j in range(1,len(turns)-2):
            a,q,b,c=turns[j-1:j+3]
            if any(turns[k]['role']==turns[k+1]['role'] for k in range(j-1,j+2)):
                continue
            counts['alternating']+=1
            if not q['text'].endswith('?'):
                continue
            counts['question']+=1
            y=bank['labels'].get(label(c['texts'][0]))
            if not y:
                continue
            ids=[context.encode(t['circuits']) for t in (a,q,b)]
            last=norm(q['texts'][-1])
            exact=int(last in qs)
            short=int(len(b['text'].split())<=5)
            valid=int(all(ids))
            counts['retained']+=1
            counts['invalid']+=1-valid
            counts['short']+=short
            counts['inventory']+=exact
            # Ordinary hashes for matching input repetitions are never features.
            key=lambda t:digest(norm(t).encode())[:24]
            row=(index,uid,j,y,valid,short,exact,key(q['text']+'\n'+b['text']),key(a['text']),last if exact else '')
            index_rows.append(row)
            entries.append((row,ids))
    packed=pickle.dumps(entries,protocol=5)
    (WORK/f'{index}.bin').write_bytes(packed)
    return counts,index_rows,digest(packed)


def load(s):
    meta=json.loads((BASE/'data.json').read_text())[s]
    ledger=iter(published(meta['domain'],meta['sha']))
    for i in RANGES[s]:
        raw=(WORK/f'{i}.bin').read_bytes()
        if digest(raw)!=meta['encoded'][str(i)]:
            raise ValueError('stale local cache, rebuild with contexts.py')
        for row,ids in pickle.loads(raw):
            assert list(map(str,row))==list(next(ledger).values())
            yield row,ids
    assert next(ledger,None) is None


def main():
    bank=inventory()
    (BASE/'inventory.json').write_text(json.dumps(bank,indent=2,sort_keys=True)+'\n')
    out={}
    with ProcessPoolExecutor(12) as pool:
        for s,modules in RANGES.items():
            rows=[]
            counts=Counter()
            hashes={}
            for i,(tally,rs,sha) in zip(modules,pool.map(worker,[(i,bank) for i in modules]),strict=True):
                counts.update(tally)
                rows.extend(rs)
                hashes[i]=sha
                if i%20==19:
                    print(i,counts['retained'],flush=True)
            domain='toolVSS/response-history-'+s+'-v1'
            header='module uid question_index target valid short known pair prior final_question'.split()
            out[s]=dict(domain=domain,counts=counts,sha=publish(domain,header,rows),encoded=hashes)
            print(s,counts,flush=True)
    (BASE/'data.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    main()
