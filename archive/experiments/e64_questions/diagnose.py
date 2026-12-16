"""Post-evaluation diagnostics. Keep all action choices separate from availability."""
import csv,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus,parse
from wirevm.tools import followup,focus
from wirevm.toolvss import ToolChat
from survey import WORK,ROOT
from examples import norm
from transfer import FRAMES


def scan(i):
    counts=Counter()
    found=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for j,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role']:
                continue
            sop=x['circuits'][-1]
            if not sop or 'form=declarative' not in sop or 'form=interrogative' in sop or '?' in x['texts'][-1]:
                continue
            if not any(token in sop for token in ('head="I"','head="We"','head="we"','head="i"')):
                continue
            counts['first_person_literal']+=1
            wires=parse(sop)
            a=followup.argument(wires)
            if not a or 'questions' in focus.boundaries([wires]):
                continue
            counts['last_event']+=1
            p=followup.propose(FRAMES,a,wires)
            if not p:
                continue
            counts['last_offer']+=1
            if len(x['circuits'])==1:
                found.append([i,uid,j,x['text'],sop,p])
    return counts,found


if __name__=='__main__':
    found=[]
    totals=Counter()
    with ProcessPoolExecutor(10) as pool:
        for counts,rows in pool.map(scan,range(120,145)):
            totals.update(counts)
            found.extend(rows)
    bot=ToolChat(WORK/'toolVSS-e64.zip')
    rvss=bot.reader.read([r[3] for r in found],jobs=8)
    audit=[]
    totals['distinct_normalized']=len({norm(r[3]) for r in found})
    actions=Counter()
    with (ROOT/'census-0.csv').open() as f:
        for case,s,original in zip(found,rvss,csv.DictReader(f),strict=True):
            i,uid,j,text,sop,p=case
            assert (i,uid,j)==(int(original['module']),original['uid'],int(original['turn']))
            row=[i,uid,j]
            for group,val in [('archived',sop),('rvss',s)]:
                bot.reset()
                output=bot.respond(dict(circuits=[val]))['text']
                act=bot.explanation['act']
                selected=act=='event-bound'
                totals[group+'_empty']+=not output
                totals[group+'_selected']+=selected
                totals[group+'_new']+=selected and bot.explanation['followup']['novel']
                totals[group+'_same_question']+=selected and output==p['text']
                row.extend([act,output])
            totals['changed_action']+=row[3]!=row[5]
            actions[row[3]]+=1
            audit.append(row)
    with (ROOT/'isolated.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['module','uid','turn','archived_act','archived_reply','rvss_act','rvss_reply'])
        w.writerows(audit)
    totals['isolated_inputs']=len(audit)
    totals['archived_actions']=actions
    print(totals)
    (ROOT/'diagnosis.json').write_text(json.dumps(totals,indent=2)+'\n')
