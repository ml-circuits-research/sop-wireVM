"""Training-only motivation for comparing frame-wide and mention-specific links."""
from collections import Counter
import json

from data import fields, fold, extract, make_lexicon, readings, replay, split
from reserve import ROOT


def audit():
    cat, rows = split('train')
    syntax = readings('train', cat, rows)
    aliases, _ = extract(rows, fields(cat))
    lexicons = [make_lexicon(cat, x) for x in aliases]
    counts = Counter()
    for d in rows:
        for events, goal, _ in replay(d, syntax, lexicons[1-fold(d)]):
            if not goal:
                continue
            known = {(l.field, l.value) for e in events for l in e.links}
            missing = goal[1]-known
            if not missing:
                continue
            counts['unsupported'] += 1
            if not all(v in {v0 for k0, v0 in known} for k, v in missing):
                continue
            counts['only_role'] += 1
            early = {k for e in events for s, a, k in e.marks}
            counts['all_missing_roles_named'] += all(k in early for k, v in missing)
            visible = ({s for s, a, k in events[-2].marks} | {s for s, _ in events[-2].calls}
                       if len(events) > 1 else set())
            counts['in_recent_frame'] += goal[0][0] in visible
    return dict(counts)


if __name__ == '__main__':
    result = audit()
    print(result)
    (ROOT/'availability.json').write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
