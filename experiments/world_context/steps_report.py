"""Matched supervision of prior requests, scored on development only."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path

root=Path(os.environ['WORKDIR'])
out=Path(__file__).parent/'results'


def read(p):
    return json.loads(p.read_bytes())


def main():
    cohort=read(Path('../sop-llm-dataset/dataset/assistant/editor-multipart-steps-v1/edition.json'))
    dataset=sha256((root/'multi-dev.json').read_bytes()).hexdigest()
    rows=[]
    runs=read(root/'runs/steps.json')
    for m in ('toolVSS','wireVSS'):
        common=None
        episode,=[r for r in runs if r['model']==m]
        for arm in ('retained','steps'):
            path=root/'runs'/m/arm/'5'
            context=read(root/f'multipart-dev-{m}-{arm}.json')
            trial=read(path/'training.json')
            stats=read(path/'development.json')
            assert context['inputs']==dataset
            assert context['archive']==trial['archive']==stats['archive']==sha256((path/'model.zip').read_bytes()).hexdigest()
            assert context['model']==m and context['arm']==arm
            shared=[trial[k] for k in ('initial','initial_steps','order','turns','updates')]
            if arm=='steps':
                assert shared==common and trial['spec']['data']['setup']==cohort['arrays']
                assert trial['spec']['data']['setup_sources']==cohort['sources']
                assert episode['curve'][-1]['archive']==trial['archive']
            common=shared
            full=stats['groups']
            assert full['all']['total']==20604
            assert context['scores']['all']['total']==53
            assert sum(r['total'] for k,r in context['scores'].items() if k!='all')==53
            for k,r in context['scores'].items():
                rows.append(dict(model=m,arm=arm,category=k,**r,**{
                    key:full[key]['success'] if k=='all' else '' for key in ('draw','dialog','supplement','all')
                },archive=trial['archive'],inputs=dataset))
    with (out/'setup-dev.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (out/'steps-inputs.json').write_text(json.dumps(runs,indent=2)+'\n')


if __name__=='__main__':
    main()
