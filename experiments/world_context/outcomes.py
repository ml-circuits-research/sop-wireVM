"""Join the frozen case index to predictions by source, session, turn and text."""
from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path
import sys

from catalog import workbook, markers, index_cases, classify, tag_prior
from measure import digest, paired
from bank import require
from train import source

ROOT = Path(os.environ['WORKDIR'])
R = ROOT.parent
OUT = Path(__file__).resolve().parent/'results'
CAT = OUT.parents[1]/'use_cases'


def reference_index(parts):
    info, menu = source('typed')
    with (CAT/'cases.csv').open() as f:
        rules = index_cases(csv.DictReader(f))
    names = [x['id'] for x in menu['public']]
    index = {}
    for part, row in workbook(R/'coverage',info,()):
        if part not in parts:
            continue
        src,sid,turn,clock,n,_,targets,_,_,text,q,_,claims,nodes,context = row
        if clock == len(context):
            session = part,src,sid
            prior = []
        tag_prior(prior,context)
        require(session==(part,src,sid) and len(prior)==clock,'Lost a context turn')
        ops = tuple(menu['ops'][v[1]][5:] for v in targets)
        args = [{k:(names[i] if 0<=i<len(names) else i)
                 for k,i in zip(menu['slots'][v[1]],v[2:])} for v in targets]
        flags = markers(ops,args,prior,clock,n,q,claims,nodes)
        labels = classify(flags,rules) | set(ops) | {f for f in flags if f.startswith('@')} | {'all'}
        k = (src,sid,turn)
        require(k not in index,'Duplicate reference')
        index[k] = part, text, labels
    return index


def scores(path,index):
    seen = set()
    for line in path.open():
        r = json.loads(line)
        if r['domain']=='paired':
            continue
        k = r['source'],r['session'],r['turn']
        part, text, labels = index[k]
        require(text==r['text'] and k not in seen,'Prediction mismatch')
        seen.add(k)
        yield k, part, labels, r['ok']
    require(seen==index.keys(),'Missing predictions')


def audit(split, steps=False, growth=False, referents=False, returns=False, language=False):
    require(sum((steps,growth,referents,returns,language))<=1, 'Choose one comparison')
    comparison = 'referents' if referents else 'growth' if growth else ''
    if returns:comparison = 'returns'
    if language:comparison = 'language'
    prefix = comparison+'-' if comparison else 'steps-' if steps else ''
    names = ('steps',comparison) if comparison else ('retained','steps') if steps else ('parent','retained')
    if returns:names=('short-returns','mixed-returns')
    if language:names=('single-language','joint-language')
    parts = ('dev',) if split=='dev' else ('test','supplement')
    index = reference_index(parts)
    with (CAT/'results/matrix.csv').open() as f:
        matrix = list(csv.DictReader(f))
    rows = []
    for model in ('toolVSS','wireVSS'):
        control = 'steps' if comparison else 'retained'
        if returns or language:control=names[0]
        def job(arm):
            name=comparison if returns or language else arm
            row,=[r for r in json.loads((ROOT/'runs'/(name+'.json')).read_bytes())
                  if r['model']==model and r['arm']==arm]
            return row
        folder = ROOT/'runs'/model/control/'5'
        if split=='dev':
            base = R/'seed-731'/('twice-'+model)/'4/development.jsonl'
            candidate = folder/'development.jsonl'
        else:
            base = R/'final-731'/('twice-'+model+'-test.jsonl')
            candidate = folder/'test.jsonl'
        trial = json.loads((folder/'training.json').read_bytes())
        run = job(control)
        parent,child = run['curve']
        require(child['archive']==trial['archive'] and parent['epoch']==4, 'Starting checkpoint mismatch')
        if steps or comparison:
            base = candidate
            candidate = ROOT/'runs'/model/names[1]/'5'/base.name
            record = json.loads((candidate.parent/'training.json').read_bytes())
            run = job(names[1])
            start,final = run['curve']
            require(start['archive']==parent['archive'] and final['archive']==record['archive'] and
                    all(trial[k]==record[k] for k in ('initial','initial_steps','order','turns','updates')),
                    'Not a paired continuation')
            if returns:
                expected=json.loads((OUT/'detour-input.json').read_bytes())
                for fit in trial,record:
                    require(all(expected[k]==fit[k] for k in ('order','turns','decisions'))
                        and fit['updates']-fit['initial_steps']==expected['batches']
                        and fit['spec']['data']['returns']==expected['inputs'],'Mismatched continuation')
                require(trial['spec']['optimizer']==record['spec']['optimizer'],'AdamW changed')
            if language:
                expected=json.loads((OUT/'language-input.json').read_bytes())
                for arm,fit in zip(names,(trial,record),strict=True):
                    require(all(expected[k]==fit[k] for k in ('order','turns'))
                        and fit['updates']-fit['initial_steps']==expected['batches']
                        and fit['decisions']==expected['decisions'][arm]
                        and fit['spec']['data']['language']==expected['inputs'],'Different language bank')
                require(trial['spec']['optimizer']==record['spec']['optimizer'],'AdamW changed')
            parent,trial = child,record
        for path,archive in ((base,parent['archive']), (candidate,trial['archive'])):
            meta = json.loads(path.with_suffix('.json').read_bytes())
            require(meta['archive']==archive,'Archive changed')
            if 'trace' in meta:
                require(meta['trace']==digest(path),'Trace changed')
        cells = defaultdict(Counter)
        for a,b in zip(scores(base,index),scores(candidate,index),strict=True):
            require(a[:3]==b[:3],'Prediction order mismatch')
            for label in a[2]:
                cells[a[1],label][a[3],b[3]] += 1
        for r in matrix:
            for part in parts:
                label = r['case']
                c = cells[part,label]
                n = sum(c.values())
                require(n==int(r[part]), 'Denominator mismatch '+label)
                both = c[True,True]
                wins, losses = c[False,True], c[True,False]
                rows.append(dict(case=label,split=part,model=model,train=r['train'],
                    train_texts=r['distinct_train_text'],requests=n,
                    **{names[0]:both+losses,names[1]:both+wins},improved=wins,regressed=losses,
                    neither=c[False,False],net_points=round(100*(wins-losses)/n,3) if n else ''))
        stats = paired(base,candidate,split)
        stats.pop('examples')
        (OUT/f'paired-{prefix}{model}-{split}.json').write_text(json.dumps(stats,indent=2)+'\n')
        print(split,model,stats['groups']['all'],flush=True)
    with (OUT/f'cases-{prefix}{split}.csv').open('w') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    assert sys.argv[1] in ('dev','test')
    audit(sys.argv[1], '--steps' in sys.argv, '--growth' in sys.argv, '--referents' in sys.argv, '--returns' in sys.argv, '--language' in sys.argv)
