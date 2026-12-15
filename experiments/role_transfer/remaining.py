"""Post-score attribution: can a correct new witness unlock a complete proposal?"""
from collections import Counter
import json

from freeze_transfer import load_json, HERE, OUT, CACHE, SPLITS, PLAN, source
from report_transfer import REFERENCE, read
from wirevm.tools.value_frames import kind


def diagnose(split):
    ref = load_json(REFERENCE/'frozen.json')['held'][split]
    lock = load_json(HERE/'frozen.json')['held'][split]
    old = read(CACHE/(split+'-scores.json'), ref['sha256'])
    new = read(OUT/(split+'.json'), lock['sha256'])
    assert old.keys() == new.keys()
    _, rows = source(split)
    dialogues = dict(rows)
    counts = Counter()
    failures = Counter()
    by_type = Counter()
    for (name,i),q in new.items():
        p = old[name,i]
        call = dialogues[name][i+1][1]
        match = call and call[0] == tuple(q['method'])
        gold = call[1] if match else {}
        changed = {k for k in q['sources'] if q['values'][k] != p['values'].get(k)}
        counts['source_only'] += len(q['sources']) - len(changed)
        fixed = {k for k in changed if q['values'][k] == gold.get(k)}
        for k in changed:
            counts['added_correct' if k in fixed else 'added_wrong' if k in gold else 'added_unasked'] += 1
        by_type.update(kind(gold[k]) for k in fixed)
        if not fixed:
            continue
        counts['improved_argument_steps'] += 1
        if q['complete'] and q['values'] == gold:
            counts['exact_after'] += 1
            continue
        counts['still_complete_wrong' if q['complete'] else 'still_blocked'] += 1
        missing = {k for k in set(gold)|set(q['values']) if gold.get(k) != q['values'].get(k)}
        assert missing
        failures.update(missing)
    return dict(decisions=counts, corrected_formats=by_type, other_mismatches=failures.most_common())


if __name__ == '__main__':
    results = {s:diagnose(s) for s in SPLITS[1:]}
    print(results,flush=True)
    (HERE/'remaining.json').write_text(json.dumps(dict(protocol=PLAN, results=results), indent=2)+'\n')
