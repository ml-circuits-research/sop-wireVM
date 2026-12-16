"""Refit the same binder with a different reading, then cross over at inference."""
import json
import sys

from prefixes import HERE, OUT, SPLITS
from calendar_frame import framed
from binder import fit, freeze

if __name__ == '__main__':
    mode, label = sys.argv[1:]
    info = OUT if mode == 'direct' else HERE
    if label == 'fit':
        assert mode == 'direct'
        fit(framed, OUT)
    else:
        assert label in ('rvss', 'direct')
        report = {s:freeze(s, framed, info, '-infer-'+label) for s in SPLITS[1:]}
        (OUT/('infer-'+label+'.json')).write_text(json.dumps(report, indent=2)+'\n')
