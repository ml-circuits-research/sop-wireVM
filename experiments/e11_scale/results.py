"""Summarize reviewed free replies. Refuse stale grades and keep diagnostic scores separate."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

root=Path(__file__).parent


def scores(folder,suite):
    trace='stages.json' if suite=='dialogue' else suite+'-stages.json'
    data=json.loads((folder/trace).read_text())
    raw=json.loads((folder/(suite+'.json')).read_text())
    rows=data['replies']
    counts=Counter()
    matches=json.loads((root/'overlap.json').read_text())['train_prompt_matches']
    novel=novel_useful=0
    with (folder/(suite+'-review.csv')).open() as f:
        for i,(row,initial,grade) in enumerate(zip(rows,raw['replies'],csv.DictReader(f),strict=True),1):
            if any(row[k]!=v for k,v in initial.items()):
                raise ValueError('stale circuit trace')
            if (grade['turn'],grade['session'])!=(row['turn'],row['session']):
                raise ValueError('session mismatch')
            key=sha256((row['user']+'\n'+row['reply']).encode()).hexdigest()
            if grade['sha256']!=key:
                raise ValueError('stale grade')
            counts[grade['verdict']]+=1
            if suite in ['short','opening'] and f'{suite}-{i}' not in matches:
                novel+=1
                novel_useful+=grade['verdict']=='useful'
    assert set(counts)<=set(('useful','partial','wrong','abstain'))
    return {**{k:counts[k] for k in ('useful','partial','wrong','abstain')},**data['counts'],
            'unmatched_prompts':novel or '', 'unmatched_useful':novel_useful if novel else ''}


if __name__=='__main__':
    with (root/'results.csv').open('w') as output:
        writer=None
        for point in json.loads((root/'curve.json').read_text()):
            wave=point['wave']
            for mode in ['wave','matched','pure']:
                folder=root/f'{mode}-{wave}'
                base=point
                if wave==10 and mode!='wave' and folder.exists():
                    base=json.loads((root/'pure-10'/'train.json').read_text())['latest']
                for suite in ['short','opening','dialogue','site','follow','transfer']:
                    if not (folder/(suite+'-review.csv')).exists(): continue
                    row=dict(mode=mode,wave=wave,base_words=base['words'],base_items=base['items'],suite=suite,
                             **scores(folder,suite))
                    if not writer:
                        writer=csv.DictWriter(output,fieldnames=list(row),lineterminator='\n')
                        writer.writeheader()
                    writer.writerow(row)
