"""Replay both policies on the same archived messages. Log every changed turn."""
import csv,json,io
from survey import ROOT,WORK
from compare import score,soda,panel,catalog
from wirevm.toolvss import ToolChat
from experiments.e63_support.long_review import select,FROZEN
from experiments.e63_support.assemble import build


def long():
    selected=select()
    with FROZEN.open() as f:
        assert [[str(s) for s in r[:4]] for r in selected]==list(csv.reader(f))[1:]
    for _,_,uid,_,turns in selected:
        for j,t in enumerate(turns,1):
            yield uid,j,t,''


def run():
    old=ToolChat(io.BytesIO(build()))
    bot=ToolChat(WORK/'toolVSS-e64.zip')
    report={}
    changes=[]
    for group,fn in [('scripts',panel),('soda',soda),('long',long)]:
        inputs=list(fn())
        base,before=score(old,inputs)
        new,after=score(bot,inputs)
        bound=sum(t[-1]=='event-bound' for t in after)
        changed=0
        for a,b in zip(before,after,strict=True):
            assert a[:2]==b[:2]
            if a!=b:
                changes.append([group,*a,*b[2:]])
                changed+=1
        report[group]=dict(e63=base,e64=new,changed=changed,event_bound=bound)
        print(group,report[group],flush=True)
    report['catalog']=catalog(bot)
    print(report['catalog'],flush=True)
    (ROOT/'paired.json').write_text(json.dumps(report,indent=2)+'\n')
    with (ROOT/'changes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['panel','uid','turn','previous','action','new','new_action'])
        w.writerows(changes)


if __name__=='__main__':
    run()
