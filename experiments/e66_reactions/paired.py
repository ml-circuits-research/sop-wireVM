"""Run E66 decisions at the same frozen positions. Discard reference labels until scoring."""
import csv,gzip,io,hashlib,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from assemble_reactions import ROOT,WORK,build
from wirevm.toolvss import ToolChat
from compare import score,panel,catalog,soda
from compare_frames import long
from data import WORK as SOURCE,ROOT as PREVIOUS

PARENTS=['e63','e65']


def worker():
    global bots
    bots=[ToolChat(io.BytesIO(build(name))) for name in PARENTS]


def choose(circuits):
    actions=[]
    for bot in bots:
        bot.reset()
        reply=bot.respond(dict(circuits=circuits))
        if not reply['text']:
            raise ValueError('blank action')
        actions.append(bot.explanation['act'])
    return actions


def decisions():
    dataset=gzip.decompress((SOURCE/'held.jsonl.gz').read_bytes())
    assert hashlib.sha256(dataset).hexdigest()==json.loads((PREVIOUS/'held.json').read_text())['sha256']
    samples=list(map(json.loads,dataset.splitlines()))
    before=[]
    for name in sorted(PREVIOUS.glob('decisions-*.csv')):
        with name.open() as f:
            before.extend(csv.DictReader(f))
    with ProcessPoolExecutor(10,initializer=worker) as pool:
        choices=list(pool.map(choose,[row[-1] for row in samples],chunksize=120))
    worker()
    classes=dict(bots[0].policy['tone_families'])
    counts=Counter()
    summary={k:Counter() for k in PARENTS}
    changes=[]
    for (i,uid,j,target,_),old,new in zip(samples,before,choices,strict=True):
        assert (i,uid,j,target)==(int(old['module']),old['uid'],int(old['turn']),old['label'])
        for parent,act in zip(PARENTS,new):
            s=summary[parent]
            s['total']+=1
            s['before']+=int(old[parent]==target)
            s['after']+=int(act==target)
            counts[parent,target,'total']+=1
            counts[parent,target,'before']+=int(old[parent]==target)
            counts[parent,target,'after']+=int(act==target)
            if target in classes:
                s['polar']+=1
                s['polar_before']+=int(old[parent]==target)
                s['polar_after']+=int(act==target)
            if old[parent]!=act:
                s['changes']+=1
                s['other_sign']+=int(classes.get(old[parent])!=classes.get(act))
                changes.append([parent,i,uid,j,target,old[parent],act])
    print(summary,flush=True)
    with (ROOT/'families.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['parent','reference','sign','cases','before','after'])
        for parent in PARENTS:
            for label,sign in sorted(classes.items()):
                w.writerow([parent,label,sign,*[counts[parent,label,k] for k in ('total','before','after')]])
    for n in range(0,len(changes),999):
        with (ROOT/f'changed-{n//999:02}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['parent','module','uid','turn','reference','before','after'])
            w.writerows(changes[n:n+999])
    (ROOT/'selection.json').write_text(json.dumps(summary,indent=2)+'\n')


def replays():
    previous=json.loads((PREVIOUS/'replay.json').read_text())
    report={}
    worker()
    for topic,fn in [('scripts',panel),('soda',soda),('long',long)]:
        examples=list(fn())
        for tag,bot in zip(PARENTS,bots):
            result,rows=score(bot,examples)
            report.setdefault(tag,{})[topic]=dict(before=previous[topic][tag],after=result,actions=Counter(r[-1] for r in rows))
            print(topic,tag,result,flush=True)
    for tag,bot in zip(PARENTS,bots):
        report[tag]['catalog']=catalog(bot)
    (ROOT/'replay.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    decisions()
    replays()
