"""Collect the runs of experiments.doors.run into results.json and print the tables of the README.

    python -m experiments.doors.report
"""
import json
from pathlib import Path

from .run import ARMS, RUNS

HERE = Path(__file__).resolve().parent
CONTROLS = ['correction', 'replace', 'withdraw', 'uncertain', 'reported', 'action', 'other0', 'other1', 'other2', 'other3']


def load():
    runs = {}
    for path in sorted(RUNS.glob('*.json')):
        r = json.loads(path.read_text())
        runs[(r['arm'], r['seed'])] = r
    return runs


def cell(runs, arm, part, key):
    return ' / '.join(str(runs[(arm, seed)][part].get(key, 0)) for seed in (0, 1) if (arm, seed) in runs)


def table(title, head, rows):
    print(f'\n{title}\n')
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '|'.join(['---'] + ['---:'] * (len(head) - 1)) + '|')
    for row in rows:
        print('| ' + ' | '.join(row) + ' |')


def report():
    runs = load()
    arms = [a for a in ARMS if (a, 0) in runs]
    for part, name in (('primary', 'The 1,280 trials'), ('load', 'The same trials with eight more statements')):
        table(f'{name}, seeds 0 / 1', ['Arm', 'Pair passes', 'Original term, of 640', 'Alternate term, of 640',
                                      'Source present: right', 'another statement', 'stops',
                                      'Source removed: gives a statement'],
              [[f'`{a}`', cell(runs, a, part, 'all | pair passes'), cell(runs, a, part, 'original term | pair passes'),
                cell(runs, a, part, 'alternate term | pair passes'), cell(runs, a, part, 'all | present: right'),
                cell(runs, a, part, 'all | present: wrong'), cell(runs, a, part, 'all | present: open'),
                cell(runs, a, part, 'all | removed: gives a value')] for a in arms])
        table(f'{name}, by the evidence between the asked word and the role word: pair passes; statement given after removal',
              ['Arm', 'Same word, of 640', 'after removal', 'Shared noun sense, of 480', 'after removal',
               'No evidence, of 160', 'after removal'],
              [[f'`{a}`'] + [cell(runs, a, part, f'evidence: {e} | {k}') for e in ('same word', 'shared sense', 'no evidence')
                             for k in ('pair passes', 'removed: gives a value')] for a in arms])
    table('Original term: both swaps right with the source present, of 320 groups; pairs by question form, of 160',
          ['Arm', 'Both swaps', 'Who is', 'Do you remember', 'Could you remind me who', 'What was the name of'],
          [[f'`{a}`', cell(runs, a, 'primary', 'original term | both swaps right with the source present')]
           + [cell(runs, a, 'primary', f'original term | pattern {p} | pair passes') for p in '0123'] for a in arms])
    table('Controls: right outcome of 40, seeds 0 / 1', ['Arm'] + CONTROLS,
          [[f'`{a}`'] + [cell(runs, a, 'controls', f'{k} | right') for k in CONTROLS] for a in arms])
    table('Controls: a statement given where none holds, of 40', ['Arm'] + CONTROLS[2:],
          [[f'`{a}`'] + [cell(runs, a, 'controls', f'{k} | wrong') for k in CONTROLS[2:]] for a in arms])
    dev = sorted({k.rsplit(' | ', 1)[0] for r in runs.values() for k in r['calibration_roles']})
    table('Sessions sampled from the calibration roles, scored against the E72 labels: right of n',
          ['Arm'] + [f"{g.replace(' | ', ', ')} ({next(iter(runs.values()))['calibration_roles'][g + ' | n']})" for g in dev],
          [[f'`{a}`'] + [cell(runs, a, 'calibration_roles', f'{g} | right') for g in dev] for a in arms])
    merged = dict(protocol='experiments/doors/protocol.md', arms={a: dict(encoder=ARMS[a][0], evidence=ARMS[a][1]) for a in arms},
                  runs=[runs[k] for k in sorted(runs)])
    (HERE / 'results.json').write_text(json.dumps(merged, indent=1) + '\n')
    print(f'\n{len(runs)} runs -> results.json; seconds per run: ' + ', '.join(str(r['seconds']) for r in runs.values()))


if __name__ == '__main__':
    report()
