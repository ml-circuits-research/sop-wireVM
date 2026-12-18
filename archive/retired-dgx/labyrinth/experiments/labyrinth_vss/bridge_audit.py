"""Post-hoc capacity of the actual one-step bounded clarification policy on SGD dev."""
from collections import Counter
import argparse
import json
from pathlib import Path

from .clarification_bound import corpus, samples, key, half, stream, strip_annotations, revealed, reference, lookup, compatible
from wirevm.tools.labyrinth.effects_bridge import diagnose


def run(dev):
    from verify import ledger, AUTO
    _,rows=ledger('effects-dev-auto-v1','dev-results.json',AUTO)
    metrics={key(x):x for x in rows}
    by_group={'supplied':Counter(),'combined_exact_axes':Counter(),'combined_exact_axes_multi':Counter()}
    names=Counter()
    analysis=Counter()
    for axes,d in corpus(dev):
        gold={key(r):r for r in samples(d) if half(r)}
        for r,before,reply in stream(strip_annotations(d),False):
            if not half(r):
                continue
            if reply is not None:
                raise ValueError('future leakage')
            row=metrics.pop(key(r))
            labels=gold[key(r)]
            goals=tuple(labels['requested'])
            if len(goals)!=row['count']:
                raise ValueError('incompatible ledger')
            if not goals:
                analysis['empty']+=1
                analysis['false_delivery']+=row['combined_spoken']
                continue
            bucket=('projection' if not row['combined_axes'] else
                    'values' if not row['combined_values'] else
                    'rendering' if not row['combined_correct'] else 'correct')
            analysis[bucket]+=1
            obs=r['obs']
            fields=axes[obs['service']]
            records=obs['rows']
            visible=revealed(records,fields,before)
            start=lookup(fields,records,visible,goals)
            explanation=diagnose(fields,records,visible,goals,fields)
            is_question=explanation['status']=='clarify'
            scores=Counter(requests=1,unavailable=int(not start),clarify=int(is_question))
            if is_question:
                # Evaluate an intervention only after choosing a split using observable information.
                k=explanation['field']
                answers={x:lookup(fields,records,[*visible,(k,(x,))],goals) for x in explanation['options']}
                truth=reference(labels)
                candidates=compatible(records,visible,fields)
                potential=[answers[row[k]] for row in candidates if all(row.get(t)==v for t,v in truth.items())]
                ok=bool(potential) and all(x==truth for x in potential)
                scores.update(ideal_success=int(ok),all_choices_resolve=int(all(answers.values())),
                              options_le_5=int(len(answers)<=5),binary=int(len(answers)==2))
                if row['combined_axes']:
                    names[k]+=1
            by_group['supplied'].update(scores)
            if row['combined_axes']:
                by_group['combined_exact_axes'].update(scores)
                if len(goals)>1:
                    by_group['combined_exact_axes_multi'].update(scores)
    if metrics or [analysis[k] for k in ('projection','values','rendering','correct')]!=[347,38,154,468]:
        raise ValueError('population differs from fcdbc2e release')
    return dict(breakdown=analysis,groups=by_group,ideal_question_fields=names,
                scope='Diagnostic only. The exact-axes subset is known retrospectively. Assume every non-target field public, at most eight choices and a perfect response. Before rendering. No net gain inferred.')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--dev',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    data=run(args.dev)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as f:
        json.dump(data,f,indent=2)
        f.write('\n')
    print(data)


if __name__=='__main__':
    main()
