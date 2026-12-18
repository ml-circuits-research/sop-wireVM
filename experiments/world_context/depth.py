"""Compute world sizes on new open continuations. No dialogue-level success filter."""
from collections import Counter
from pathlib import Path
import json,subprocess,sys
from curate import Edition,held_concepts,held_text,require

def measure(root,worker):
    edition=Edition(root)
    stamp=edition.info
    counts=Counter()
    sessions=[]
    for meta,batch in edition.sessions():
        require(stamp['purpose']=='training' and stamp['seed'].startswith('continue-'),'Unexpected source')
        rows=[u['row'] for u in batch['turns']]
        held=any(held_concepts(dict(calls=r['program'])) or held_text(r['text']) for r in rows)
        sizes=[]
        total=0
        for i,r in enumerate(rows):
            counts['attempts']+=1
            if i:require(r['before']==rows[i-1]['after'],'Discontinuous world')
            if r['error']:
                counts['reader' if r['reader_error'] else 'rollback']+=1
                require(r['before']==r['after'] and not r['program'],'Partial commit')
                continue
            counts['committed']+=1
            print(json.dumps(r['before']),file=worker.stdin,flush=True)
            x=json.loads(worker.stdout.readline())
            sizes.append(x['wires'])
            counts['committed_intersection']+=x['prior']>=10 and x['wires']>100
            counts['committed_prior10']+=x['prior']>=10
            counts['committed_wires101']+=x['wires']>100
            counts['committed_mixed']+=x['mixed']
            if held:counts['held']+=1
            elif int(r['positions'])>stamp['positions']:counts['overflow']+=1
            elif not r['response'].strip():counts['empty']+=1
            else:
                counts['candidates']+=1
                total+=1
                counts['prior10']+=x['prior']>=10
                counts['wires101']+=x['wires']>100
                counts['intersection']+=x['prior']>=10 and x['wires']>100
                counts['mixed']+=x['mixed']
        sessions.append(dict(id=meta['session'],attempted=len(rows),candidates=total,
                             wires=[min(sizes),max(sizes)],held=held))
    return dict(stamp=edition.stamp,counts=counts,sessions=sessions)

if __name__=='__main__':
    with subprocess.Popen(['node',Path(__file__).with_suffix('.mjs')],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,text=True) as worker:
        stats=[measure(Path(name),worker) for name in sys.argv[1:]]
        worker.stdin.close()
        require(worker.wait()==0,'Unable to restore session')
    print(json.dumps(stats,indent=2))
