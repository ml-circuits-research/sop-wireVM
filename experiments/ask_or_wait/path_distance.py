"""Post-score ceilings for edits that restore exactly the recorded path after each repair."""
from collections import Counter,defaultdict
import json
from effect_score import q,HERE,prior


def measure(split):
    _,base = prior(split)
    schema,series = q.source(split)
    contracts = {c.name:c for c in q.contracts(schema)}
    first = defaultdict(Counter)
    kinds = Counter()
    distances = Counter()
    single = Counter()
    opportunities = q.load(q.HERE/'opportunity.json')[split]['paths']
    for (n,preds),(uid,turns),row in zip(q.nominations(split),series,base,strict=True):
        assert n==uid==row['dialogue'] and 2*len(preds)==len(turns)
        errors = []
        anchor = None
        for j,pred in enumerate(preds):
            ref = turns[2*j+1][1]
            method = contracts[pred[0]] if pred else None
            ready = bool(method and set(method.required)<=pred[1].keys())
            if ref:
                scope = 'entry' if anchor is None else 'local' if ref[0][0]==anchor else 'switch'
                anchor = ref[0][0]
                if not pred:
                    diff = ['no_nomination']
                elif pred[0]!=ref[0]:
                    diff = ['other_method']
                else:
                    target = ref[1]
                    values = pred[1]
                    diff = ['erase' if k not in target else 'replace' if k in values else
                            'required' if k in method.required else 'optional'
                            for k in sorted(target.keys()|values.keys()) if target.get(k)!=values.get(k)]
            elif ready:
                scope = 'before_entry' if anchor is None else 'between_or_after'
                diff = ['extra_proposal']
            else:
                continue
            if diff:
                cause = diff[0] if len(diff)==1 else 'several_fields'
                if not errors:
                    first[scope][cause] += 1
                    assert int(ready)==row['silence_wrong']
                errors.append((scope,cause))
        assert (len(errors)==0)==row['silence_complete']
        distances[len(errors)] += 1
        types = {'route_or_timing' if cause in ('no_nomination','other_method','extra_proposal')
                 else 'arguments' for _,cause in errors}
        group = 'both' if len(types)==2 else next(iter(types),'exact')
        kinds[group] += 1
        if len(errors)==1:
            single[errors[0][1]] += 1
    assert kinds['exact']==opportunities['exact']
    assert kinds['both']+kinds['route_or_timing']==opportunities['method_or_timing']
    assert all(single[k]==opportunities[k] for k in ('erase','replace','required','optional'))
    assert kinds['arguments']==opportunities['several_fields']+sum(single[k] for k in
                                ('erase','replace','required','optional'))
    return dict(dialogues=len(series),first_difference=first,all_differences=kinds,
                turns_to_replace=dict(sorted(distances.items())),one_turn_only=single)


if __name__=='__main__':
    report = {s:measure(s) for s in ('dev','test')}
    (HERE/'distance.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['test']))
