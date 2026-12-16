"""Pair the change logs (same E58 reference) without a second model run."""
import csv,json
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).parent
BASE=ROOT.parent/'e62_context'


def changes(folder,name):
    rows={}
    for path in sorted(folder.glob(name+'-changes-*.csv')):
        with path.open() as f:
            for r in csv.DictReader(f):
                idx=int(r['index'])
                assert idx not in rows
                rows[idx]=(r['gold'],(r['old_act'],r['old_text']),(r['new_act'],r['new_text']))
    return rows


def comparison(folder,tag):
    controls=changes(BASE,'toolVSS-e62')
    trial=changes(folder,tag)
    with (ROOT.parent/'e60_intents/intents.csv').open() as f:
        acts={r['action'] for r in csv.DictReader(f)}
    rows=[]
    gains=Counter()
    for idx in sorted(controls.keys()|trial.keys()):
        gold,old,_=controls.get(idx) or trial[idx]
        for data in (controls,trial):
            if idx in data:
                assert data[idx][:2]==(gold,old)
        left=controls[idx][2] if idx in controls else old
        right=trial[idx][2] if idx in trial else old
        if left==right:
            continue
        if gold=='other':
            key='removed' if left[0] in acts and right[0] not in acts else (
                'added' if right[0] in acts and left[0] not in acts else 'changed')
        else:
            key='gain' if right[0]==gold else 'loss' if left[0]==gold else 'changed'
        gains[key]+=1
        rows.append([idx,gold,*left,*right,key])
    with (folder/'paired-actions.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['index','class','e62_action','e62_output','trial_action','trial_output','difference'])
        w.writerows(rows)
    with (BASE/'toolVSS-e62-results.json').open() as f:
        base=json.load(f)['toolVSS-e62']['held']['all']
    with (folder/(tag+'-results.json')).open() as f:
        new=json.load(f)[tag]['held']['all']
    assert gains['gain']-gains['loss']==new['correct_target']-base['correct_target']
    assert gains['added']-gains['removed']==new['false_activation']-base['false_activation']
    print(tag,gains,Counter(row[4] for row in rows if row[-1]=='removed'))


if __name__=='__main__':
    for directory,tag in [('', 'e63'),('main_clause','e63b'),('nonfinite','e63c')]:
        comparison(ROOT/directory,'toolVSS-'+tag)
