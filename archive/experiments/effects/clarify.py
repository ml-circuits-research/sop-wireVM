"""Freeze paths through the live toolVSS interface. No scoring imports."""
import json

from live import make, attach
from streams import PATH, ROOT, key, sha
from wirevm.tools.clarification import Clarification, path
from wirevm.tools.destinations import compatible
from wirevm.tools.dialogue import assertion

OUT = PATH/'clarification'
SPLITS = ('dev', 'test')


def frozen(split):
    previous = json.loads((ROOT/'repeats.json').read_text())
    raw = (PATH/'paired'/(split+'.json')).read_bytes()
    assert sha(raw) == previous['hashes'][split]
    choices = json.loads(raw)
    return choices['keys'], choices['decisions'][str(previous['seeds'][0])]['boolean']


def prefetch(session, maps, rows, selected):
    surfaces = set()
    for row, goals in zip(rows, selected, strict=True):
        o = row['obs']
        axes = maps[o['service']].axes
        hits = compatible(o['rows'], o['visible'], axes)
        if path(axes, hits, goals, axes):
            surfaces.update(assertion(r[k]) for r in hits for k in goals)
    session.bot.reader.read(sorted(surfaces), jobs=6, chunk=80)


def replay(s, maps, row, goals, menu, hits):
    output = []
    for leaf in menu.leaves():
        prompt = attach(s, maps, row)
        # The measured envelope allows all schema fields. Real hosts must decide permissions.
        walker = Clarification(s, public=s.index.axes)
        result = walker.ask(prompt)
        assert set(s.proposed) == set(goals)
        source = s.source
        for k, v in leaf:
            assert result['status'] == 'clarify' and result['field'] == k
            assert v in result['options'] and s.source == source and not s.bot.history
            result = walker.choose(result['token'], v)
        assert result['grounded'] and result['choices'] == leaf and result['previous_source'] == source
        assert s.bot.index == 2 and s.bot.evidence == (s.source, s.proposed)
        assert [w.type for w in s.calls] == ['tool.consult', 'tool.remind', 'tool.say', 'tool.halt']*len(goals)
        cells = [j for j, r in enumerate(hits) if all(r[k] == v for k, v in leaf)]
        assert cells and all({k: hits[j][k] for k in goals} == result['values'] for j in cells)
        output.append(dict(cells=cells, steps=leaf, values=result['values']))
    assert sorted(j for branch in output for j in branch['cells']) == list(range(len(hits)))
    return output


def run(split):
    s, maps, rows = make(split, 'boolean')
    keys, selected = frozen(split)
    assert keys == [list(key(r)) for r in rows]
    prefetch(s, maps, rows, selected)
    records = []
    for row, goals in zip(rows, selected, strict=True):
        prompt = attach(s, maps, row)
        hits = compatible(s.records, s.facts, s.index.axes)
        direct = s.ask(prompt)
        assert set(s.proposed) == set(goals)
        item = dict(key=key(row), service=row['obs']['service'], goals=goals,
                    direct=direct.get('values'), reason=direct.get('reason'), branches=[], depth=0)
        if direct.get('reason') == 'unavailable':
            attach(s, maps, row)
            result = Clarification(s, public=s.index.axes).ask(prompt)
            assert not result['grounded'] and not s.bot.history
            if result['status'] == 'clarify':
                menu = path(s.index.axes, hits, goals, s.index.axes)
                assert result['field'] == menu.field
                item.update(branches=replay(s, maps, row, goals, menu, hits), depth=menu.depth, hits=hits)
            else:
                item['failure'] = result['reason']
        records.append(item)
    raw = json.dumps(records, separators=(',', ':'), sort_keys=True).encode()
    (OUT/(split+'.json')).write_bytes(raw)
    print(split, 'frozen', len(rows), sha(raw), flush=True)
    return sha(raw)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    hashes = dict(protocol=sha((ROOT/'clarification.md').read_bytes()))
    hashes.update({s: run(s) for s in SPLITS})
    (OUT/'frozen.json').write_text(json.dumps(hashes, indent=2)+'\n')
