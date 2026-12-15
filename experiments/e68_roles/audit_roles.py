"""Every E68 offer is a constrained E67 offer. Replay the entire old opportunity set."""
import csv,json,gzip,io
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import parse
from wirevm.toolvss import ToolChat
from wirevm.tools import event_questions as eq
from assemble_roles import ROOT,WORK,build,base
from triples import ROOT as PREVIOUS,WORK as PRIOR
from census import assess


def start():
    global bot
    bot=ToolChat(io.BytesIO(build()))


def run(item):
    i,uid,j,x,old,gold=item
    bot.reset()
    sentences=[parse(g) for g in x['circuits']]
    p=eq.suggest(bot.kb['event_questions'],sentences,eq.detail(sentences))
    if not p:
        return '',None,''
    reply=bot.respond(dict(circuits=x['circuits']))['text']
    return p['question'],bot.explanation['act'],reply


def main():
    with gzip.open(PRIOR/'held.jsonl.gz','rt') as f:
        data=list(map(json.loads,f))
    previous=[]
    for path in sorted(PREVIOUS.glob('held-*.csv')):
        with path.open() as f:
            previous.extend(csv.DictReader(f))
    assert len(data)==len(previous)==json.loads((PREVIOUS/'transfer.json').read_text())['offers']['all']['count']
    with ProcessPoolExecutor(9,initializer=start) as pool:
        results=list(pool.map(run,data,chunksize=80))
    offered=[]
    chosen=[]
    diff=[]
    stats={'all':Counter(),'unseen':Counter()}
    for case,row,(q,act,reply) in zip(data,previous,results,strict=True):
        i,uid,j,x,old,gold=case
        assert (i,uid,j,old,int(old in gold))==(int(row['module']),row['uid'],int(row['index']),row['proposal'],int(row['literal_question']))
        assert row['unseen'] in ('True','False')
        unseen=row['unseen']=='True'
        before=row['choice']=='event-evidence'
        after=act=='event-evidence'
        if q:
            offered.append([i,uid,j,unseen,q,act,reply,gold])
            if after:
                assert reply==q
                chosen.append(offered[-1])
        for subset in (['all','unseen'] if unseen else ['all']):
            counts=stats[subset]
            counts['opportunities']+=1
            counts['old_selected']+=before
            counts['retained_same']+=before and after and q==old
            counts['selected_different']+=before and after and q!=old
            counts['removed']+=before and not after
            counts['added']+=after and not before
            counts['matching_both']+=before and old in gold and after and q in gold
            counts['lost_match']+=before and old in gold and not (after and q in gold)
            counts['gained_match']+=after and q in gold and not (before and old in gold)
        if before!=after or (before and after and old!=q):
            diff.append([i,uid,j,int(unseen),old if before else '',q if after else '',
                         int(before and old in gold),int(after and q in gold)])
    report=dict(paired=stats)
    for k,rs in [('offers',offered),('chosen',chosen)]:
        report[k]=dict(all=assess(rs),unseen=assess([r for r in rs if r[3]]))
    (ROOT/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
    for n in range(0,len(diff),999):
        with (ROOT/f'changes-{n//999:02}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['module','uid','turn','unseen','e67_selected','e68_selected','matched67','matched68'])
            w.writerows(diff[n:n+999])
    print(stats,report['chosen'])


if __name__=='__main__':
    main()
