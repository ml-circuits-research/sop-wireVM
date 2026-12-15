"""Post hoc: which trials make the `door-sense` arm give a statement after its source was removed?

Refits one arm and seed (the fit is deterministic) and lists, for the runs with the source removed that ended on a
statement, the asked role and the other role of the session, with the evidence between the asked word and each.

    python -m experiments.doors.ledger door-sense 0      writes runs-posthoc/ledger-door-sense-s0.json
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from . import data
from .run import fit, play

STATEMENT = re.compile(r'^(?:(?:My|Your) (\w+) is \w+|\w+ is (?:my|your) (\w+))\.$')


def main():
    arm, seed = sys.argv[1], int(sys.argv[2])
    model, _ = fit(arm, seed)
    tally = Counter()
    for full, absent in data.trials():
        if play(model, absent) != 'wrong':
            continue
        roles = {m.group(1) or m.group(2) for m in map(STATEMENT.match, full['earlier'])} - {full['field']}
        other, = roles
        word = data.asked_word(full)
        tally[f"{full['field']} asked as {word}; other role {other}: {data.related(word, other) or 'no evidence'}"] += 1
    out = Path(__file__).resolve().parent / 'runs-posthoc'
    out.mkdir(exist_ok=True)
    result = dict(arm=arm, seed=seed, statements_given_after_removal=sum(tally.values()), by_roles=dict(sorted(tally.items())))
    (out / f'ledger-{arm}-s{seed}.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
