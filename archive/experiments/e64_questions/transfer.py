"""Census of available bindings. No candidate is chosen using any reference answer."""
import csv,hashlib,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus,parse
from wirevm.tools import followup,focus
from wirevm.toolvss import ToolChat
from survey import WORK,ROOT

FRAMES=json.loads((ROOT/'frames.json').read_text())


def scan(i):
    counts=Counter()
    matches=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for j,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role']:
                continue
            counts['pairs']+=1
            sop=x['circuits'][-1]
            if not sop or 'form=declarative' not in sop or 'form=interrogative' in sop or '?' in x['texts'][-1]:
                continue
            counts['statements']+=1
            if len(x['circuits'])!=1:
                continue
            counts['single']+=1
            if 'head="I"' not in sop and 'head="We"' not in sop and 'head="we"' not in sop and 'head="i"' not in sop:
                continue
            wires=parse(sop)
            a=followup.argument(wires)
            if not a or 'questions' in focus.boundaries([wires]):
                continue
            counts['eligible']+=1
            if a['key'] not in FRAMES:
                continue
            counts['predicate']+=1
            p=followup.propose(FRAMES,a,wires)
            if not p:
                continue
            counts['offers']+=1
            matches.append((i,uid,j,x['text'],p,p['text'] in y['texts']))
    return counts,matches


def run():
    counts=Counter()
    matches=[]
    with ProcessPoolExecutor(10) as pool:
        for c,rows in pool.map(scan,range(120,145)):
            counts.update(c)
            matches.extend(rows)
            print(counts,flush=True)
    bot=ToolChat(WORK/'toolVSS-e64.zip')
    texts=sorted({p['text'] for *_,p,_ in matches})
    bot.reader.read(texts,jobs=6)
    per=Counter()
    audit=[]
    examples=[]
    for i,uid,j,t,p,exact in matches:
        ok=followup.certified(bot.surfaces.get(p['text']),p)
        counts['certified']+=ok
        counts['new_binding']+=p['novel']
        counts['certified_new']+=ok and p['novel']
        counts['named']+=ok and bool(p['bound'])
        counts['literal_sentence']+=ok and exact
        if ok:
            per[p['text']]+=1
        audit.append([i,uid,j,p['key'],p['text'],int(ok),int(p['novel']),int(exact)])
        examples.append([t,p['text'],ok,p['novel']])
    counts['eligible_abstain']=counts['eligible']-counts['certified']
    counts['unique_certified']=len(per)
    print(counts,per,flush=True)
    with (WORK/'inspect.csv').open('w') as f:
        csv.writer(f).writerows(examples)
    for n in range(0,len(audit),999):
        with (ROOT/f'census-{n//999}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['module','uid','turn','key','question','certified','new','literal_sentence'])
            w.writerows(audit[n:n+999])
    (ROOT/'transfer.json').write_text(json.dumps(dict(counts=counts,questions=per),indent=2)+'\n')


if __name__=='__main__':
    run()
