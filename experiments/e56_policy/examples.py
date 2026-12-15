"""Replay speech moves using archived turns, with previous response context and no answer-side text features."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv,gzip,hashlib,json,os,random,re
from itertools import islice
from wirevm import VM,serialize,parse,Refused
from wirevm.corpus import multiline
from wirevm.tools import chat,toolvss,utterance,session,dialogue,focus
from wirevm.converse import open_chat
from archive import records,fixtures

ROOT=Path(__file__).parent
WORK=Path(os.environ.get('E56_WORK','../external-data/wirevm/e56'))
BANK=ROOT.parent/'e53_chat/bank.csv'
SOURCE=WORK.parent/'e51'
HEADER=['source','id','turn','act','previous','input','calls','rendered','result_sha256']
PRACTICE={'practice-continuity','paired-social','social-practice','paired-polarity'}


def norm(x):
    return ' '.join(re.findall(r"[a-z0-9]+(?:'[a-z]+)?",x.lower()))


def exclude():
    raw=(ROOT/'scripts.txt').read_text().splitlines()
    blocked={norm(t.split('|')[-1]) for t in raw if t}
    for filename in ('e17_review/holdout.csv','e13_dialogue/cases.csv','e14_pairs/cases.csv','e16_transfer/cases.csv','e30_review/scenarios.csv'):
        for r in csv.DictReader((ROOT.parent/filename).open()):
            blocked.add(norm(r.get('opening') or r['user']))
    return blocked


def joined(circuits):
    graph={}
    for i,sop in enumerate(circuits):
        VM(ctxt=graph,name=f's{i}').remember(sop)
    return serialize(graph.values())


def flat(s):
    return s.replace('\n',' ').replace('\r',' ')


def candidates():
    blocked=exclude()
    counts=Counter()
    seen=set()
    groups={r['group'] for r in csv.DictReader(BANK.open())}
    order=[WORK.parent/'e53'/f'scale-soda-{i:04}.csv.gz' for i in range(120)]+[SOURCE/'train.csv.gz']
    for path in order:
        for row in csv.reader(gzip.open(path,'rt')):
            mod,uid,n,a,t,prev,response,sops=row
            a={'identity':'self-identity','abilities':'self-abilities'}.get(a,a)
            key=norm(t)
            if not key or key in blocked or (key,a) in seen:
                continue
            if a not in groups and not a.startswith('join:'):
                continue
            if counts[a]>=6500:
                continue
            seen.add((key,a))
            counts[a]+=1
            yield mod,uid,n,a,t,prev,response,sops


def batches():
    rows=iter(candidates())
    while batch:=list(islice(rows,512)):
        yield batch


def setup():
    global bot
    bot=open_chat('models/toolVSS-e48.zip',strategy='toolVSS')
    chat.install(bot.kb,BANK.read_bytes())


def example(vm,ident,act,prev,current):
    text=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
    rendered=vm.kb['certified'][text]['output']
    sop=serialize([vm.wmem[k] for k in vm.proof['output']])
    assert vm.halted and rendered and parse(sop)
    return [*ident,act,flat(prev),flat(current),flat(serialize(vm.trace)),rendered,hashlib.sha256(sop.encode()).hexdigest()]


def batch_run(batch):
    results=[]
    for mod,uid,n,act,text,prev,ref,sops in batch:
        current=joined(json.loads(sops))
        vm=toolvss.begin(bot.kb,current,index=0,machine=chat.ChatVM)
        options=chat.take(vm,'listen','u0')
        src=next((k for k in options if vm.wmem[k].get('group')==act),None)
        if not src:
            continue
        try:
            chat.perform(vm,act,src)
        except Refused:
            continue
        results.append(example(vm,[mod,uid,n],act,prev,current))
    return results


def choose(rows):
    rng=random.Random(5601)
    buckets=defaultdict(list)
    for row in rows:
        buckets[row[3]].append(row)
    yes,no=[],[]
    for act,group in sorted(buckets.items()):
        rng.shuffle(group)
        for row in group[:4000]:
            (yes if '?' in row[7] else no).append(row)
    rng.shuffle(no)
    # Downsample within each declarative family, preserving rare actions.
    target=round(len(yes)*.662/.338)
    if len(no)>target:
        hist=Counter(r[3] for r in no)
        cap=max(k for k in range(4001) if sum(min(n,k) for n in hist.values())<=target)
        wanted={a:min(n,cap) for a,n in hist.items()}
        chosen=[]
        remaining=[]
        for row in no:
            if wanted[row[3]]:
                chosen.append(row)
                wanted[row[3]]-=1
            else:
                remaining.append(row)
        no=chosen+remaining[:target-len(chosen)]
    selected=yes+no
    rng.shuffle(selected)
    return selected


def main():
    WORK.mkdir(parents=True,exist_ok=True)
    rows=[]
    with ProcessPoolExecutor(11,initializer=setup) as pool:
        for i,result in enumerate(pool.map(batch_run,batches())):
            rows.extend(result)
            if i%25==0:
                print('batch',i,len(rows),flush=True)
    selected=choose(rows)
    with gzip.open(WORK/'social.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(HEADER)
        w.writerows(selected)
    report=dict(successful_before_sampling=len(rows),selected=len(selected),questions=sum('?' in r[7] for r in selected),
                groups=Counter(r[3] for r in selected),soda=sum(r[0].startswith('scale-soda') for r in selected))
    (ROOT/'sampling.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    main()
