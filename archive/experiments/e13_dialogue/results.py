"""Summarize free responses and verify that each qualitative assessment still matches its input and output."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from review import check

root=Path(__file__).parent


def normalized(s):
    return ' '.join(re.findall(r'\w+',s.casefold()))


def loops(rows):
    def repeated(r):
        keys=[normalized(s) for s in r.get('sentences',[])]
        return len(set(keys))<len(keys)
    return dict(turns=len(rows),errors=sum('error' in r for r in rows),
                internal=sum(map(repeated,rows)),stops=sum(r.get('status')=='repeat-stop' for r in rows),
                adjacent=sum(bool(r.get('text')) and normalized(r['text'])==normalized(p.get('text','')) for p,r in zip(rows,rows[1:])),
                drift=sum(r.get('drift',0) for r in rows))


def score(path):
    with (root/'cases.csv').open() as f:
        items=list(csv.DictReader(f))
    rows=json.loads(path.read_text())
    answers=check(items,rows)
    social=[r for r,c in zip(rows,items) if c['group']=='social']
    out=dict(prior_history=sum(r.get('historyTurns',0)>0 for r in rows),
             context_shortened=sum(bool(r.get('trimmed')) for r in rows),
             drift=sum(r.get('drift',0) for r in rows),
             social_turns=len(social),distinct_replies=len(set(normalized(r['text']) for r in social if r['text'])),
             valid=sum(bool(r.get('valid')) for r in rows),correct_exact=sum(a[3]=='correct' for a in answers))
    review=path.with_name(path.stem+'-review.csv')
    if review.exists():
        with review.open() as f:
            grades=list(csv.DictReader(f))
        for (_,t,a,v),g in zip(answers,grades,strict=True):
            assert g['sha256']==sha256((t['user']+'\n'+a).encode()).hexdigest()
            assert g['session']==t['session'] and g['turn']==t['turn'] and g['group']==t['group']
            assert v is None or g['verdict']==v
        out['social']=Counter(g['verdict'] for g in grades if g['group']=='social')
        out['acknowledgments']=Counter(g['verdict'] for g in grades if g['group']=='memory')
    return out


if __name__=='__main__':
    if len(sys.argv)>1:
        # Keep only aggregate counts from locally supplied sessions.
        print(json.dumps({Path(name).stem:loops(json.loads(Path(name).read_text())) for name in sys.argv[1:]},indent=2))
    else:
        paths=[root/'current.json',root/'current-brainvss.json',*sorted(root.glob('*/rvss.json')),*sorted(root.glob('*/brainvss.json'))]
        panels={str(p.relative_to(root)):score(p) for p in paths}
        contrast={}
        for p in [root/'current-contrast.json',*sorted(root.glob('*/contrast.json'))]:
            pairs=json.loads(p.read_text())
            contrast[str(p.relative_to(root))]=dict(pairs=len(pairs),same=sum(r['same'] for r in pairs),errors=sum('error' in r for r in pairs))
        guards={}
        for p in (root/'current.json',root/'continuity-all/rvss.json'):
            original=json.loads(p.read_text())
            changed=json.loads(p.with_name(p.stem+'-guard.json').read_text())
            guards[str(p.relative_to(root))]=dict(turns=len(original),
                changed_replies=sum(x['text']!=y['text'] for x,y in zip(original,changed,strict=True)))
        print(json.dumps(dict(panels=panels,contrast=contrast,guard_check=guards),indent=2))
