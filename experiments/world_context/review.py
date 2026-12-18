"""Join the 281 case definitions to actual steps exposures and autonomous results."""
from collections import Counter, defaultdict
import csv
import gzip
import sys
from hashlib import sha256
import numpy as np

from catalog import classify, index_cases, markers, tag_prior, workbook
from context_depth import audit
from exposure import ROOT, HERE, CAT, DATA, DEST, source, read, require, by_case, restore_mix, schedule


def index(folder, stem, stamps, menu):
    with np.load(folder/(stem+'.npz'), allow_pickle=False) as data:
        d = dict(data)
    require({k:sha256(v.tobytes()).hexdigest() for k,v in d.items()}==stamps, 'Changed '+stem)
    state = audit(d, menu, per_row=True)
    targets = d['gold']
    stops = np.flatnonzero(targets[:,2]==0)
    starts = np.r_[0,stops[:-1]+1]
    def get(i):
        return (targets[starts[i]:stops[i],1:].tolist(),
                *(int(state[k][i]) for k in ('clock','state','claims','nodes','gap')))
    return d, get


def review(growth=False):
    variant='growth' if growth else 'steps'
    info, menu = source('typed')
    table = by_case(CAT/'matrix.csv')
    with (CAT.parent/'cases.csv').open() as f:
        cases = {r['id']:r for r in csv.DictReader(f)}
    rules = index_cases(cases.values())
    counts = defaultdict(Counter)
    texts, sources = defaultdict(set), defaultdict(set)
    names = [r['id'] for r in menu['public']]

    def visit(src, text, questions, prior, targets, clock, size, claims, nodes, gap):
        require(len(prior)==clock, 'Wrong history length')
        ops = tuple(menu['ops'][r[1]][5:] for r in targets)
        calls = [{k:(names[i] if 0<=i<len(names) else i)
                  for k,i in zip(menu['slots'][r[1]],r[2:])} for r in targets]
        flags = markers(ops,calls,prior,clock,size,questions,claims,nodes)
        tags = classify(flags,rules) | set(ops) | {f for f in flags if f.startswith('@')} | {'all'}
        norm = ' '.join(text.casefold().split())
        for tag in tags:
            c = counts[tag]
            c['slots'] += 1
            c['ten_prior'] += clock>=10
            c['over_100'] += size>100
            c['both'] += clock>=10 and size>100
            c['facts_and_nodes'] += bool(claims and nodes)
            c['recall_gap'] += gap>=2
            texts[tag].add(norm)
            sources[tag].add(src)

    spec = read(ROOT/f'runs/wireVSS/{variant}/5/training.json')['spec']['data']
    pilot, augmented = index(ROOT/'steps','pilot',spec['history'],menu)
    _, compound = index(ROOT,'compound',spec['compound'],menu)
    _, setup = index(ROOT/'steps','supplement',spec['setup'],menu)
    selection = pilot['selection']
    overlay = {v:i for i,v in enumerate(pilot['ids'])}
    changed = {}
    added = 0
    if growth:
        meta = ROOT/'growth/supplements.json'
        require(sha256(meta.read_bytes()).hexdigest()==spec['growth'], 'Changed history steps')
        bank, growing = index(ROOT/'growth','supplement',read(meta)['arrays'],menu)
        changed = {v:i for i,v in enumerate(bank['ids'])}
        added = read(meta)['counts']['matched_both']
        require(not overlay.keys() & changed.keys(), 'Replaced a long history')
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as f:
        dev, module = f['dev'], f['module']
    short = selection[~np.isin(selection,pilot['ids'])]
    remap, _ = restore_mix(module,dev,short,89893,info['modules'])
    ids = schedule(short[remap[short]==short],1068,len(dev))
    for mapping,k in ((remap,'mapping'),(ids,'setup_mapping')):
        require(sha256(mapping.astype('<i4').tobytes()).hexdigest()==spec[k], 'Wrong '+k)
    active = set(remap[selection[ids[selection]<0]])
    require(len(active)==83835 and overlay.keys()<=active, 'Wrong slot count')
    require(changed.keys()<=active,'Not a presented request')
    for i,(part,row) in enumerate(workbook(ROOT.parent/'coverage',info,())):
        if i==len(dev):
            break
        src,sid,_,clock,n,_,targets,program,_,text,q,gap,claims,nodes,context = row
        if clock==len(context):
            prior = []
        tag_prior(prior,context)
        require(len(prior)==clock and (part=='dev')==dev[i], 'Source misalignment')
        if i in active:
            require(part=='train', 'Evaluation exposure')
            if i in changed:
                args = growing(changed[i])
                require(clock==0 and 0<args[1]<48 and args[2]>n and args[4]==nodes,
                        'Invalid prefix or changed board')
                history = [('other',False)]*args[1]
            elif i in overlay:
                args = augmented(overlay[i])
                require([r[1] for r in args[0]]==[r[1] for r in targets], 'Changed operations')
                # All history donors execute frame-link followed by frame-set.
                require(34<=args[1]-clock<=48, 'Wrong donor depth')
                history = [('other',False)]*(args[1]-clock)+prior
            else:
                args = targets,clock,n,claims,nodes,gap
                history = list(prior)
            visit((src,sid),text,q,history,*args)
        tag_prior(prior,[program])
    require(counts['all']['slots']==len(active),'Missing primary training slot')
    groups = {g[-1]['session']:g for g in read(ROOT/'multi-train.json')}
    for folder,filename,access in [('editor-compound-context-v1','bindings',compound),
                                   ('editor-multipart-steps-v1','prefix-targets',setup)]:
        with gzip.open(DATA/folder/(filename+'.csv.gz'),'rt') as f:
            for i,r in enumerate(csv.DictReader(f)):
                require(int(r['slot'])==i,'Wrong slot order')
                group = groups[r['session']]
                t = int(r.get('turn',len(group)-1))
                row = group[t]
                require(row['split']=='train' and int(row['turn'])==t,'Wrong setup')
                args = access(i)
                require(args[1]>=t,'Missing context')
                history = [('other',False)]*(args[1]-t)
                tag_prior(history,[x['calls'] for x in group[:t]])
                visit((row['source'],r['session']),row['text'],row['syntax'].count('form=interrogative'),
                      history,*args)
    require(counts['all']['slots']==89893 and counts['all']['both']==62931+added, 'Wrong training population')
    results = HERE/'results'
    with (results/'exposure.csv').open() as f:
        for op in csv.DictReader(f):
            c = counts[op['operation'][5:]]
            extra = added if op['operation'] in ('tool.frame-link','tool.frame-set') else 0
            require(c['slots']==int(op['steps_slots']) and c['both']==int(op['steps_long'])+extra,
                    'Independent operation check failed for '+op['operation'])
    scores = {}
    parts = ('dev',) if growth else ('dev','test','supplement')
    for split in (('dev',) if growth else ('dev','test')):
        with (results/f'cases-{variant}-{split}.csv').open() as f:
            for row in csv.DictReader(f):
                k = row['case'],row['split'],row['model']
                require(k not in scores and row['requests']==table[k[0]][k[1]], 'Wrong evaluation row')
                scores[k] = int(row[variant])
    rows = []
    for label,r in table.items():
        rule = cases.get(label,{})
        c = counts[label]
        area = 'total' if label=='all' else 'constant' if label.startswith('@') else 'operation'
        item = dict(case=label,area=rule.get('area',area),
                    question=rule.get('question_for_reviewer',''),base_train=r['train'],
                    slots=c['slots'],distinct_text=len(texts[label]),source_sessions=len(sources[label]),
                    ten_prior=c['ten_prior'],over_100=c['over_100'],both=c['both'],
                    facts_and_nodes=c['facts_and_nodes'],recall_gap=c['recall_gap'])
        for part in parts:
            n = int(r[part])
            item[part] = n
            for m in ('wireVSS','toolVSS'):
                hits = scores[label,part,m]
                require(0<=hits<=n, 'Score outside population')
                item[part+'_'+m+'_ok'] = hits
                item[part+'_'+m+'_pct'] = round(100*hits/n,2) if n else ''
        rows.append(item)
    with (results/('review-growth.csv' if growth else 'review.csv')).open('w') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(rows[0])


if __name__=='__main__':
    review('--growth' in sys.argv)
