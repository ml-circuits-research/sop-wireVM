"""Diagnostic bounds from transcripts and operation logs. No labels supplied to a model."""
from collections import Counter
import json

from prefixes import HERE, SPLITS, source, timeline
from wirevm.tools.discourse import surface
from wirevm.tools.value_frames import kind


def distance(turns, i, field, value, witnesses):
    """Ordered relaxations, from existing typed values to literal spans of any role."""
    if (field, value) in witnesses:
        return 0
    if any(v == value for k, v in witnesses):
        return 1
    span = surface(value)
    if span:
        for j in range(i, -1, -1):
            words = surface(turns[j][0])
            if any(words[k:k+len(span)] == span for k in range(len(words)-len(span)+1)):
                return 2 if j >= i-1 else 3
    return 4


def measure(split):
    _, dialogues = source(split)
    kinds = ['typed', 'other_role', 'recent_span', 'older_span', 'absent']
    calls, arguments, missing, recent = Counter(), Counter(), Counter(), Counter()
    formats, arguments_by_type, days = Counter(), Counter(), set()
    for _, turns in dialogues:
        seen = set()
        for i, (_, previous), _, anchor in timeline(turns):
            if previous:
                seen.update(previous[1].items())
                for r in previous[2]:
                    seen.update(r.items())
            call = turns[i+1][1]
            if not anchor or not call or call[0][0] != anchor[0]:
                continue
            ranks = []
            forms = set()
            for k, value in call[1].items():
                rank = distance(turns, i, k, value, seen)
                ranks.append(rank)
                arguments[kinds[rank]] += 1
                if rank == 4:
                    missing[k] += 1
                    tag = kind(value)
                    forms.add(tag)
                    arguments_by_type[tag] += 1
                    if tag == 'day':
                        days.add(value)
            if forms:
                formats['+'.join(sorted(forms))] += 1
            calls[kinds[max(ranks, default=0)]] += 1
            # A lower-information control on the same decision. This only asks about
            # availability of the canonical surface (ignoring capitalization/punctuation).
            last = set()
            if previous:
                last.update(previous[1].items())
                for r in previous[2]:
                    last.update(r.items())
            sub = turns[i-1:i+1]
            ok = all(distance(sub, 1, k, v, last) < 4 for k, v in call[1].items())
            if ok:
                assert max(ranks, default=0) < 4
            recent['recent' if ok else 'needs_earlier' if max(ranks, default=0) < 4 else 'absent'] += 1
    return dict(local=sum(calls.values()), calls=dict(calls), arguments=dict(arguments),
                missing_by_role=missing.most_common(), availability=dict(recent),
                missing_arguments=dict(arguments_by_type), missing_calls=dict(formats), distinct_dates=len(days))


if __name__ == '__main__':
    import sys
    requested = SPLITS if '--all' in sys.argv else ('train',)
    if '--all' in sys.argv:
        from outcomes import frozen
        frozen()
    for name in requested:
        x = measure(name)
        print(name, x['local'], x['calls'], x['availability'], x['missing_by_role'][:6])
        (HERE/(name+'-evidence.json')).write_text(json.dumps(x, indent=2)+'\n')
