"""Join the unchanged read-only replay with private question and response boundaries."""
from collections import Counter
from pathlib import Path
import json
from prefixes import files
from score_changes import rows_from,q
from experiments.matched_interventions.archive import observed,Kind,contracts

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'alternative_paths/package.json'
HEADER=('dialogue','reached','exact_calls','outcome')


def episodes(split):
    catalog=contracts(q.source(split)[0])
    for _,name,batch in files((split,)):
        if name=='schema.json':
            continue
        for dialog in batch:
            yield dialog['dialogue_id'],[observed(s,catalog) for s in dialog['turns'][1::2]]


def plain(s):
    return s.kind==Kind.REQUEST and s.action is not None and not s.examples


def scores(split):
    old=q.load(PARENT)[split]
    ledger=rows_from('conditional-reads-'+split,old['manifest'],HEADER)
    byid={r['dialogue']:r for r in ledger}
    total=Counter()
    groups={}
    def count(key,steps):
        n=sum(map(plain,steps))
        calls=sum(s.kind==Kind.OPERATION for s in steps)
        other=len(steps)-calls-n
        g=groups.setdefault(key,Counter())
        g['total']+=1
        g['has_request']+=n>0
        g['multiple_requests']+=n>=2
        g['plain_only']+=n>0 and other==0
        g['other_interventions']+=other>0
        g['zero_interventions']+=not n and not other
        g['requests']+=n
    for uid,steps in episodes(split):
        item=byid.pop(uid)
        total['dialogues']+=1
        j=next(i for i,s in enumerate(steps) if s.kind==Kind.OPERATION)
        count('all_first',steps[:j])
        if steps[j].action and not steps[j].action.transactional:
            count('read_first',steps[:j])
        if item['outcome']==0:
            count('complete',steps[:-1])
            count('complete_to_first',steps[:j])
        stop=item['reached']-int(bool(item['outcome']))
        calls=0
        for i,s in enumerate(steps[:stop]):
            if s.kind==Kind.OPERATION:
                count('correct_calls',steps[:i])
                if not calls:
                    count('correct_first',steps[:i])
                calls+=1
        assert calls==item['exact_calls']
    assert total['dialogues']==len(ledger)
    assert groups['complete']['total']==old['hidden']['counts'][1]
    assert groups['correct_calls']['total']==old['hidden_calls']['counts'][1]
    return dict(total,**groups)


if __name__=='__main__':
    report=dict(parent=q.sha(PARENT.read_bytes()))
    for split in ('dev','test'):
        report[split]=scores(split)
        print(split,report[split],flush=True)
    (HERE/'access.json').write_text(json.dumps(report,indent=2)+'\n')
