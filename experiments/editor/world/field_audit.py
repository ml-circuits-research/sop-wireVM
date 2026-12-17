"""Separate evidence, referent and requested property. Never change predictions using this audit."""
import json
import sys
from collections import Counter, defaultdict

from shared import SPEC, WORK, episodes, fingerprint, parse


def training():
    counts = defaultdict(Counter)
    presentations = 0
    for group in episodes(('train',)):
        for row in group:
            if row['example'] == 'context':
                continue
            presentations += 1
            program = row['calls']
            if 'tool.dialog-resolve ' not in program or 'tool.dialog-report ' not in program:
                continue
            mention = None
            for w in parse(program):
                if w.type == 'tool.dialog-resolve':
                    mention = w.get('mention').removeprefix('literal.').casefold()
                if w.type == 'tool.dialog-field' and mention:
                    counts[mention][w.get('field')] += 1
                    mention = None
    assert presentations == json.loads(SPEC.read_text())['counts']['train.turns']
    return dict(dataset=fingerprint(), presentations=presentations, reads_by_pronoun=counts)


def panel(rows, summary):
    groups = defaultdict(Counter)
    for r in rows:
        m = r['metrics']
        if r['source'] != 'single' or 'resolve_grounded' not in m:
            continue
        assert 'field=$field.name' in r['target']
        if m['resolve_grounded']:
            cause = 'grounded'
        elif not m['source_available']:
            cause = 'absent_source'
        elif not m['resolve_entity']:
            cause = 'referent_not_confirmed'
        elif m['tool_sequence'] and 'field=$field.city ' in r['program']:
            cause = 'city_instead_of_name'
        else:
            cause = 'other'
        groups[r['text']][cause] += 1
    total = sum(groups.values(), Counter())
    assert [total['grounded'],sum(total.values())] == summary['counts']['single']['resolve_grounded']
    return dict(total=total, questions=groups)


def audit(model):
    folder = SPEC.parent / 'comparison'
    summary = json.loads((folder / (model+'-boards.json')).read_text())
    assert summary['dataset'] == fingerprint() and summary['model'] == model
    boards = {}
    for name, previous in summary['boards'].items():
        rows = json.loads((WORK / (model+'-board-'+name+'.json')).read_text())
        boards[name] = panel(rows, previous)
    counts = json.loads((folder / (model+'-total.json')).read_text())['counts']
    n = counts['source_available'][1]
    misses = counts['miss_despite_source'][0] + counts['miss_without_source'][0]
    print(model, boards['demo']['total'], 'main test misses', misses, '/', n)
    return dict(dataset=fingerprint(), model=model, single_person=boards,
                main_test=dict(known_non_parent=n, misses=misses, source_absent=counts['miss_without_source'][0],
                               source_available=counts['miss_despite_source'][0]))


if __name__ == '__main__':
    for mode in sys.argv[1:]:
        report = training() if mode == 'training' else audit(mode)
        path = SPEC.parent / 'comparison' / (mode+'-fields.json')
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
