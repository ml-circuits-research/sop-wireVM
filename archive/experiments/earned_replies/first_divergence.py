"""Post-hoc attribution. Never use a later request to change a decision or release a message."""
from collections import Counter
from multiprocessing import get_context
import json
import torch

import replay_replies as replay
from trace_access import HEADER as OLD,PARENT,episodes,q
from score_changes import rows_from
from wirevm.tools.intervention import Interventions
from wirevm.tools.conditional_reads import ConditionalReads


def coordinates(action):
    return {(action.service,k) for k in action.fields}


def compare(given,wanted):
    if not given:
        return 'stop'
    first=coordinates(wanted[0])
    asked=coordinates(given)
    if asked==first:
        return 'as_recorded'
    if given.service!=wanted[0].service:
        return 'other_service'
    later=[coordinates(a) for a in wanted[1:]]
    all_fields=first.union(*later)
    if asked==all_fields and first!=all_fields:
        return 'whole_remainder'
    if asked in later:
        return 'later_question'
    if asked<=all_fields:
        return 'other_subset'
    return 'outside_remainder'


@torch.inference_mode()
def attribution(uid):
    steps=records[uid]
    messages,asked=[],[]
    stages={m:[] for m in replay.ARMS[1:]}
    # Feed every demonstrator prefix to localize failures even behind an earlier mismatch.
    for j,question in enumerate(steps):
        text=q.ds[uid][2*j][0]
        messages.append((text,q.syntax[text]))
        read,requests=replay.choose(messages,asked,stages)
        assert read is None  # the frozen package made it to the correct first read
        for mode,labels in stages.items():
            labels.append(compare(requests.get(mode),steps[j:]))
        asked.append(question)
    ret={}
    for mode,labels in stages.items():
        first=next((i for i,s in enumerate(labels) if s!='as_recorded'),len(labels))
        step=results[uid]
        assert step[mode+'_obtained']==first
        assert (step[mode+'_end']==replay.CORRECT)==(first==len(labels))
        ret[mode]=dict(first=labels[0],after_prefix=labels[1],
                       success=first==len(labels),matched=first)
    return ret


def report(split):
    global records,results
    replay.names.setup(split)
    replay.view=Interventions(q.source(split)[0],q.policy,3)
    bundle=replay.HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(bundle.read_bytes())==q.load(PARENT)['file']['sha256']
    replay.actor=ConditionalReads.load(bundle,q.policy,replay.names.syntax.__getitem__)
    previous=q.load(PARENT)[split]
    ok={r['dialogue'] for r in rows_from('conditional-reads-'+split,previous['manifest'],OLD) if r['exact_calls']}
    meta=q.load(replay.HERE/'results.json')[split]
    results={r['dialogue']:r for r in rows_from('earned-replies-'+split,meta['manifest'],replay.HEADER)}
    records={uid:[s.action for s in steps[:results[uid]['depth']]] for uid,steps in episodes(split)
             if uid in ok and results[uid]['depth']>=2 and results[uid]['uninterrupted']}
    assert len(records)==meta['possible_long']
    with get_context('fork').Pool(12) as pool:
        rows=pool.map(attribution,records,chunksize=4)
    data=dict(n=len(records),ids=q.sha(json.dumps(list(records)).encode()))
    for mode in replay.ARMS[1:]:
        group=[r[mode] for r in rows]
        data[mode]=dict(opening=Counter(r['first'] for r in group),
                        second_given_first=Counter(r['after_prefix'] for r in group),
                        matched=Counter(r['matched'] for r in group),done=sum(r['success'] for r in group))
    return data


if __name__=='__main__':
    torch.set_num_threads(1)
    replay.prior=tuple(replay.earlier())[1]
    replay.trained=replay.models()
    out={key:report(key) for key in ('dev','test')}
    (replay.HERE/'divergence.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)
