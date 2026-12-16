"""Grading-only join. No model access and no synthesis of attribute values."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path

from necessity import Node, requirement
from streams import read, half, key, sha
from score_automatic import reference
from wirevm.tools.destinations import compatible
from wirevm.tools.effects import revealed

OUT = Path(os.environ['ND'])
HERE = Path(__file__).parent


def pair(a, b, axes, target):
    """Return None for inadmissible rows, else whether clarification is necessary."""
    if not all(a.get(k) and b.get(k) for k in target):
        return None
    if not any(k not in target and a.get(k) and b.get(k) and a[k] != b[k] for k in axes):
        return None
    return any(a[k] != b[k] for k in target)


def contrast(obs, axes, target):
    rows = obs['rows']
    hits = compatible(rows, obs['visible'], axes)
    a = next((r for r in hits if all(r.get(k) == v for k, v in target.items())), None)
    if a is None:
        return
    options = {}
    for b in rows:
        need = pair(a, b, axes, target)
        if need is not None:
            options.setdefault(need, b)
        if len(options) == 2:
            return [a, options[False], options[True]]


def mentions_change(records, axes, text):
    return any(len({r.get(k) for r in records}) > 1
               for k, _ in revealed(records, axes, text))


def presentations(records):
    for other in (1, 2):
        yield [records[0], records[other]]
        yield [records[other], records[0]]


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'))


def requirements(axes, records, target, efficient):
    """Complete decision tree. All worlds expose identical public menus."""
    def final(a, b):
        conflict = any(a[k] != b[k] for k in target)
        # Two complete rows. A separating field selects a singleton for BOTH choices.
        def valid(k):
            return bool((conflict or not efficient) and k not in target
                        and a.get(k) and b.get(k) and a[k] != b[k])
        actions = [('answer', Node('', accepted=not conflict))]
        actions.extend(('ask:'+k, Node('', accepted=valid(k))) for k in axes)
        return Node(canon(b), tuple(actions))

    def root(a, b):
        # Require both reads as evidence, with either order. No access to row identifiers.
        return Node(canon([sorted(axes), sorted(target)]), (
            ('left', Node(canon(a), (('right', final(a, b)),))),
            ('right', Node(canon(b), (('left', final(b, a)),))),
        ))
    return requirement([root(*p) for p in presentations(records)])


def build(split):
    data, _, _ = read(split)
    seen, refs = reference(split)
    pools = defaultdict(list)
    stats = Counter()
    for r in data['rows']:
        if half(r) and refs[key(r)]:
            stats['requested'] += 1
            if all(refs[key(r)].values()):
                stats['complete_reference'] += 1
                pools[r['obs']['service']].append(r)
    panel = []
    for service, pool in sorted(pools.items()):
        axes = list(data['schema'][service])
        for r in pool:
            o = r['obs']
            q = refs[key(r)]
            records = contrast(o, axes, q)
            if not records:
                continue
            stats['triples'] += 1
            if mentions_change(records, axes, o['utterance']):
                stats['mentioned_change'] += 1
                continue
            facts = [(k, vs) for k, vs in o['visible'] if len(vs)==1 and
                     all(row.get(k)==vs[0] for row in records)]
            questions = []
            for d in [r, *(entry for entry in pool if key(entry)[0] != key(r)[0])]:
                t = sorted(refs[key(d)])
                text = d['obs']['utterance']
                if d is not r:
                    if text == o['utterance']:
                        continue
                    if pair(records[0], records[1], axes, t) is not True:
                        continue
                    if pair(records[0], records[2], axes, t) is not False:
                        continue
                    if mentions_change(records, axes, text):
                        continue
                questions.append(dict(key=key(d), text=text, target=t,
                                      correct=requirements(axes, records, t, False),
                                      efficient=requirements(axes, records, t, True)))
                if len(questions)==2:
                    break
            if len(questions)==2:
                assert questions[0]['key'][0] != questions[1]['key'][0]
                assert questions[0]['text'] != questions[1]['text']
                for i, question in enumerate(questions):
                    assert [pair(records[0], b, axes, question['target']) for b in records[1:]] == [bool(i), not i]
            panel.append(dict(service=service, new=service not in seen, axes=axes,
                              records=records, facts=facts, questions=questions))
    stats.update(groups=len(panel), dialogues=len({g['questions'][0]['key'][0] for g in panel}),
                 services=len({g['service'] for g in panel}), new=sum(g['new'] for g in panel),
                 crossed=sum(len(g['questions'])==2 for g in panel),
                 unique_donors=len({g['questions'][1]['key'] for g in panel if len(g['questions'])==2}))
    raw = json.dumps(panel, separators=(',', ':')).encode()
    (OUT/(split+'.json')).write_bytes(raw)
    return dict(sha256=sha(raw), counts=dict(stats),
                **{k:dict(Counter(g['questions'][0][k] for g in panel)) for k in ('correct','efficient')})


if __name__ == '__main__':
    report = {'protocol':sha((HERE/'protocol.md').read_bytes())}
    for split in ('dev','test'):
        report[split] = build(split)
        print(split, report[split], flush=True)
    (HERE/'worlds.json').write_text(json.dumps(report, indent=2)+'\n')
