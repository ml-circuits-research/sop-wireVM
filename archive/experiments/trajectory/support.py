"""Where does a logged local call first become impossible?

Run after freezing both binding menus and every selector. The reference is
used to diagnose missing support, never to create another available option.
"""
from collections import Counter, defaultdict
import json

import numpy as np

from binder import observations, inference
from calendar_frame import framed
from outcomes import frozen
from prefixes import HERE, OUT, SPLITS, read, sha, source
from wirevm.tools.trajectory import coordinates


def evaluate(split):
    both = frozen()
    extra = json.loads((HERE/'frame-bindings.json').read_text())
    catalog, dialogs = source(split)
    syntax, inputs = read(dialogs)
    menus = coordinates(catalog)
    assert both[split]['inputs'] == inputs
    with np.load(OUT/'binder.npz', allow_pickle=False) as params:
        lex, _ = inference(params, catalog)
        vocabulary = params['aliases'].item()
    with np.load(OUT/'framed.npz', allow_pickle=False) as params:
        assert params['aliases'].item() == vocabulary
    counts = Counter({(tuple(s), k, v): n for s, k, v, n in json.loads(vocabulary)})
    problems = defaultdict(Counter)
    checked = {}
    for mode, codec in [('bindings', None), ('framed', framed(counts, catalog))]:
        by_case = {}
        descriptor = both[split] if not codec else extra[mode][split]
        raw = (OUT/(split+'-'+mode+'.json')).read_bytes()
        assert sha(raw) == descriptor['sha256']
        predicted = json.loads(raw)
        idx = 0
        for name, turns in dialogs:
            for i, methods, state in observations(turns, syntax, menus, lex, codec):
                options = predicted[idx]
                idx += 1
                call = turns[i+1][1]
                if not call or call[0][0] != methods[0].service:
                    continue
                j, = [j for j, c in enumerate(methods) if c.name == call[0]]
                possible = state.possible(methods[j], call[1])
                proposal = options[j]
                bound = bool(proposal and {k: v for k, v, _, _ in proposal[1]} == call[1])
                assert not bound or possible
                by_case[name, i] = (possible, bound)
                if not possible:
                    miss = [(k, v) for k, v in call[1].items() if v not in state.links.get(k, {})]
                    if not miss:
                        problems[mode]['outside_contract'] += 1
                    elif all(any(v in vs for vs in state.links.values()) for _, v in miss):
                        problems[mode]['other_role'] += 1
                    else:
                        problems[mode]['missing_value'] += 1
                elif not bound:
                    problems[mode]['selection'] += 1
                else:
                    problems[mode]['bound'] += 1
        assert idx == len(predicted)
        checked[mode] = by_case
    gain = sum(not a and checked['framed'][k][0] for k, (a, _) in checked['bindings'].items())
    assert all(not a or checked['framed'][k][0] for k, (a, _) in checked['bindings'].items())
    return dict(added_support=gain, waterfall=problems)


if __name__ == '__main__':
    results = {s: evaluate(s) for s in SPLITS[1:]}
    print(results)
    (HERE/'support.json').write_text(json.dumps(results, indent=2)+'\n')
