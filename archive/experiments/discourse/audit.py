"""Descriptive check on training support, independent of the learned projection."""
from collections import Counter, defaultdict
import json

from source import files, HERE
from wirevm.tools.dialogue_space import pieces


def phrase(s):
    return ' '+' '.join(pieces(s))+' '


def scan():
    counts = Counter()
    by_text = defaultdict(Counter)
    pairs = defaultdict(Counter)
    for _, name, rows in files(('train',)):
        if not name.startswith('dialogues_'):
            continue
        for d in rows:
            history, last, known = '', '', set()
            for user, machine in zip(d['turns'][::2], d['turns'][1::2], strict=True):
                assert (user['speaker'], machine['speaker']) == ('USER', 'SYSTEM')
                msg, target = phrase(user['utterance']), ()
                observations = set()
                for f in machine['frames']:
                    for action in f['actions']:
                        observations.update(action['canonical_values'])
                    if 'service_call' in f:
                        assert not target
                        call = f['service_call']
                        target = (f['service'], call['method'], tuple(sorted(call['parameters'].items())))
                        vals = set(call['parameters'].values())
                        counts['calls'] += 1
                        counts['raw'] += all(phrase(x) in history+msg for x in vals)
                        counts['with_previous_machine_bindings'] += all(
                            phrase(x) in history+msg or x in known for x in vals)
                        observations.update(vals)
                known.update(observations)
                counts['turns'] += 1
                by_text[msg][target] += 1
                pairs[last, msg][target] += 1
                last = phrase(machine['utterance'])
                history += msg+last
    for name, groups in [('user', by_text), ('last_pair', pairs)]:
        counts[name+'_conflicting_inputs'] = sum(len(c) > 1 for c in groups.values())
        counts[name+'_conflicting_rows'] = sum(c.total() for c in groups.values() if len(c) > 1)
        counts[name+'_minimum_errors'] = sum(c.total()-max(c.values()) for c in groups.values())
    return dict(counts)


if __name__ == '__main__':
    result = scan()
    print(result)
    (HERE/'audit.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
