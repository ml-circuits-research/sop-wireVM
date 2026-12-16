"""Repeat E20's exact normalized social formula count on E29 wireVSS."""
from collections import Counter
from pathlib import Path
import json
import os
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'e20_generalize'))
from audit import replies, norm


def main():
    brief = Counter(replies())
    assert (brief.total(), len(brief)) == (146565, 131)
    path = Path(os.environ.get('WIREVM_DATA', '../external-data/wirevm'))/'e29/reader-panel'
    result = {}
    for reader in ('rvss', 'brainvss', 'spacy-direct'):
        turns = json.loads((path/(reader+'.json')).read_text())
        out = Counter(norm(t['text']) for t in turns if t['group'] == 'social')
        assert out.total() == 131
        result[reader] = dict(n=out.total(), distinct=len(out), in_brief=sum(out[k] for k in brief))
    (root/'formulas.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result)


if __name__ == '__main__':
    main()
