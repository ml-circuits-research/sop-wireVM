"""Read only the frozen input columns for inference. Score realized actions independently."""
from collections import Counter,defaultdict
import csv,hashlib,json,re,sys
from pathlib import Path
from wirevm.converse import open_chat
from wirevm.corpus import multiline
from train import ROOT,WORK,rows,NAMES
from fit import archive_examples,records
from compare import score,soda,panel,catalog
from evaluate import evaluate,blind


def signature(lines):
    return tuple(sorted(re.findall(r'="([^"]+)"',' '.join(lines).casefold())))


def prior():
    seen=set()
    for name in ['social','persona']:
        for row in archive_examples(name):
            seen.add(signature([row['input']]))
    for row in records('memory'):
        seen.add(signature([row['syntax']]))
    for row in records('reason'):
        seen.add(signature([row['input']]))
    for row in records('social'):
        if row['family'].startswith('mood-'):
            seen.add(signature([row['input']]))
    return seen


def assess(bot,cases,seen,log):
    report=defaultdict(Counter)
    for seq,meta,label,circuits in cases:
        bot.reset()
        result=bot.respond(dict(circuits=circuits))
        decision=bot.explanation.get('act','')
        got=decision if decision in NAMES and result['text'] else 'other'
        proposal=bot.explanation.get('intent',{}).get('action','other')
        overlap=bool(circuits) and signature(circuits) in seen
        groups=[label,'earlier' if overlap else 'unmatched','all']
        if meta['split']=='oos_test':
            groups.append('out_of_scope')
        for group in groups:
            c=report[group]
            c['inputs']+=1
            c['target']+=label!='other'
            c['correct_target']+=int(got==label!='other')
            c['other']+=label=='other'
            c['false_activation']+=int(label=='other' and got!='other')
            c['proposed']+=proposal!='other'
            c['proposal_correct_target']+=int(proposal==label!='other')
            c['proposal_false_activation']+=int(label=='other' and proposal!='other')
            c['empty']+=int(not result['text'])
        log.append([seq,label,int(overlap),proposal,decision,result['text']])
    return report


def write_changes(output,name,header,rows):
    """Keep even the audit logs below 1,000 lines including the header."""
    for pos in range(0,max(1,len(rows)),999):
        suffix=f'-{pos//999:03}' if len(rows)>999 else ''
        with (output/(name+'-changes'+suffix+'.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header)
            w.writerows(rows[pos:pos+999])


def run(model,output=ROOT):
    name=model.stem
    base=WORK.parent/'e58/toolVSS-e58.zip'
    seen=prior()
    cases=list(rows('test'))
    report={}
    paired=[]
    for path in [base,model]:
        bot=open_chat(path,strategy='toolVSS')
        outcomes=[]
        counts=assess(bot,cases,seen,outcomes)
        paired.append(outcomes)
        print(path.name,counts['all'],flush=True)
        panel_scores,_=score(bot,panel())
        replay,_=score(bot,soda())
        cat=catalog(bot)
        print(panel_scores,replay,flush=True)
        report[path.stem]=dict(held=counts,scripts=panel_scores,soda=replay,catalog=cat)
    changes=Counter()
    header=['index','gold','seen_literals','old_act','old_text','proposal','new_act','new_text']
    changed=[]
    for left,right in zip(*paired,strict=True):
        assert left[:3]==right[:3]
        if left[4:]!=right[4:]:
            changed.append(left[:3]+left[4:]+right[3:])
            changes['changed']+=1
            if left[1]!='other':
                changes['gain']+=right[4]==left[1]
                changes['loss']+=left[4]==left[1]
    write_changes(output,name,header,changed)
    report['changes']=changes
    (output/(name+'-results.json')).write_text(json.dumps(report,indent=2)+'\n')
    evaluate(model,name,output)


if __name__=='__main__':
    run(Path(sys.argv[1]))
