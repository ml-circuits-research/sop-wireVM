"""Reference labels are joined after choosing on input circuits alone."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv,io,json
from wirevm.toolvss import ToolChat
from wirevm.converse import read_turns
from assemble_evidence import ROOT,build,parent
from baseline import held
from compare import soda,panel
from compare_frames import long
from react_data import TONES


def start():
    global bots
    bots=[ToolChat(io.BytesIO(data)) for data in (parent('e63'),build())]


def decide(circuits):
    actions=[]
    for b in bots:
        b.reset()
        out=b.respond(dict(circuits=circuits))
        assert out['text']
        actions.append(b.explanation['act'])
    return actions


def primary():
    cases=held()
    with ProcessPoolExecutor(9,initializer=start) as p:
        outcomes=list(p.map(decide,[row[-1] for row in cases],chunksize=96))
    totals=Counter()
    families=Counter()
    changes=[]
    for (module,uid,j,label,_),(a,b) in zip(cases,outcomes,strict=True):
        families[label,'cases']+=1
        families[label,'control']+=a==label
        families[label,'candidate']+=b==label
        totals.update(total=1,control=a==label,candidate=b==label,
                      changed=a!=b,gained=a!=label==b,lost=a==label!=b)
        if label in TONES:
            totals.update(polar=1,polar_control=label==a,polar_candidate=label==b,
                          opposite_control=a in TONES and TONES[a]!=TONES[label],
                          opposite_candidate=b in TONES and TONES[b]!=TONES[label])
        if a!=b:
            changes.append([module,uid,j,label,a,b])
    assert totals['control']==3000 and totals['polar_control']==555
    print(totals,flush=True)
    (ROOT/'primary.json').write_text(json.dumps(totals,indent=2)+'\n')
    with (ROOT/'families.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['label','sign','cases','control','candidate'])
        for label in sorted({r[3] for r in cases}):
            w.writerow([label,TONES.get(label,''),*(families[label,k] for k in ['cases','control','candidate'])])
    for i in range(0,len(changes),999):
        with (ROOT/f'held-changes-{i//999:02}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['module','uid','turn','label','e66','e69'])
            w.writerows(changes[i:i+999])


def replay():
    start()
    report={}
    for tag,fn in [('soda',soda),('scripts',panel),('long',long)]:
        totals=Counter()
        actions=[Counter(),Counter()]
        vocab=[set(),set()]
        with (ROOT/f'{tag}-changes.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['session','turn','message','e66_act','e66','e69_act','e69','proposed','p','strongest_evidence'])
            for uid,j,x,_ in fn():
                if j==1:
                    last=[None,None]
                    prior=[set(),set()]
                    for b in bots:
                        b.reset()
                user=read_turns([x],reader=bots[0].reader)[0] if isinstance(x,str) else dict(circuits=x['circuits'])
                result=[]
                for k,b in enumerate(bots):
                    text=b.respond(user)['text']
                    act=b.explanation['act']
                    actions[k][act]+=1
                    name=['e66','e69'][k]
                    totals[name+'_empty']+=not text
                    totals[name+'_same_action']+=last[k]==act
                    totals[name+'_repeat']+=text in prior[k]
                    totals[name+'_questions']+='?' in text
                    prior[k].add(text)
                    last[k]=act
                    vocab[k].add(text)
                    result.append((act,text))
                (a,old),(b,new)=result
                proof=bots[1].explanation.get('reaction',{})
                direct=proof.get('action')==b
                totals.update(turns=1,changed=old!=new,proposed=bool(proof),
                              direct_change=direct and old!=new,carry_over=not direct and old!=new)
                if old!=new or proof:
                    terms=' / '.join(t['feature'] for t in proof.get('terms',[])[:3])
                    w.writerow([uid,j,x if isinstance(x,str) else x['text'],a,old,b,new,
                                proof.get('action'),proof.get('probability'),terms])
        for name,words in zip(['e66','e69'],vocab):
            totals[name+'_distinct']=len(words)
        report[tag]=dict(totals=totals,e66=actions[0],e69=actions[1])
        print(tag,totals,flush=True)
    (ROOT/'replay.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    primary()
    replay()
