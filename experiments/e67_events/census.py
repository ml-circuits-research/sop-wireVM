"""Unconditional coverage, realized choices and exact overlap controls by conversation."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter,defaultdict
import io,json,csv,gzip,hashlib
from triples import ROOT,WORK,norm
from wirevm import parse,corpus
from wirevm.toolvss import ToolChat
from wirevm.tools import event_questions as eq,focus
from assemble_events import build

TABLE=json.loads((ROOT/'table.json').read_text())


def key(text):
    return hashlib.blake2b(norm(text).encode(),digest_size=16).digest()


def inputs(i):
    tokens={key(x['text']) for uid,split,ts in corpus.load(f'scale-soda-{i:04}') if split=='train'
            for x,y in zip(ts,ts[1:]) if x['role']!=y['role']}
    return b''.join(sorted(tokens))


def inspect(i):
    counts=Counter()
    matches=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for j,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role']:
                continue
            counts['pairs']+=1
            if not all(x['circuits']) or 'form=declarative' not in x['circuits'][-1]:
                continue
            sentences=[parse(g) for g in x['circuits']]
            if 'questions' in focus.boundaries(sentences):
                continue
            counts['declarative']+=1
            proposal=eq.suggest(TABLE,sentences,eq.detail(sentences))
            if proposal:
                matches.append([i,uid,j,x,proposal['question'],y['texts']])
    return counts,matches


def startup():
    global bot
    bot=ToolChat(io.BytesIO(build()))


def play(row):
    i,uid,j,x,q,gold=row
    bot.reset()
    reply=bot.respond(dict(circuits=x['circuits']))['text']
    action=bot.explanation['act']
    if action=='event-evidence' and reply!=q:
        raise ValueError('choice is not the licensed question')
    return [i,uid,j,key(x['text']) not in seen,q,action,reply,gold]


def assess(rows):
    if not rows:
        return dict(count=0)
    total=Counter()
    by_id=defaultdict(Counter)
    sizes=Counter()
    for i,uid,j,novel,q,act,reply,gold in rows:
        total.update(set(gold))
        by_id[uid].update(set(gold))
        sizes[uid]+=1
    expected=sum((total[q]-by_id[uid][q])/(len(rows)-sizes[uid])
                 for _,uid,_,_,q,*_ in rows if sizes[uid]<len(rows))
    return dict(count=len(rows),unique_questions=len({r[4] for r in rows}),unique_conversations=len(sizes),
                literal=sum(r[4] in r[7] for r in rows),elsewhere_expected=expected,empty=sum(not r[6] for r in rows))


if __name__=='__main__':
    seen=set()
    with ProcessPoolExecutor(10) as pool:
        for i,chunk in enumerate(pool.map(inputs,range(120))):
            seen.update(chunk[j:j+16] for j in range(0,len(chunk),16))
            if i%30==29:
                print('training',i+1,len(seen),flush=True)
    totals=Counter()
    found=[]
    with ProcessPoolExecutor(10) as pool:
        for counts,rows in pool.map(inspect,range(120,145)):
            totals.update(counts)
            found.extend(rows)
    print(totals,len(found),flush=True)
    with gzip.open(WORK/'held.jsonl.gz','wt') as f:
        for row in found:
            f.write(json.dumps(row)+'\n')
    with ProcessPoolExecutor(8,initializer=startup) as pool:
        scored=list(pool.map(play,found,chunksize=50))
    report=dict(counts=totals,training_prompts=len(seen))
    for name,rs in [('offers',scored),('chosen',[r for r in scored if r[5]=='event-evidence'])]:
        report[name]=dict(all=assess(rs),unseen=assess([r for r in rs if r[3]]))
    print(report,flush=True)
    (ROOT/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
    for n in range(0,len(scored),999):
        with (ROOT/f'held-{n//999:02}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['module','uid','index','unseen','proposal','choice','output','literal_question'])
            w.writerows([*r[:7],int(r[4] in r[7])] for r in scored[n:n+999])
