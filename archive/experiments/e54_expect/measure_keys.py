"""Apply the fixed second gate to all sentences in modules 120–144 and all E45 pairs."""
import csv,gzip,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from read_sides import ROOT,WORK
from verify import sides,rows as archive_rows
from wirevm import corpus,parse
from wirevm.tools.event_key import keys,wordnet
from experiments.e45_meaning.panel import panel,read

ORDER=('exact','class','verb','affect')


def active_passive():
    cases=list(panel())
    sops=read(cases)
    stats=Counter()
    for _,_,forms in cases:
        projected={k:keys(parse(sops[t])).get('exact') if sops[t] else None for k,t in forms.items()}
        gold=projected['reference']
        stats['pairs']+=1
        stats['exact_reference']+=bool(gold)
        stats['equal']+=bool(gold and projected['passive']==gold)
        for k in ('reversed','actor','negated','relation'):
            stats[k+'_collision']+=bool(gold and projected[k]==gold)
            stats[k+'_missing']+=not projected[k]
    return stats


def count(c,sop):
    w=parse(sop) if sop else []
    one=keys(w)
    two=keys(parse(sop)) if sop else {}
    c['total']+=1
    c['different']+=one!=two
    c['with_key']+=bool(one)
    c['with_predicate']+='verb' in one
    c['with_class']+='class' in one
    c['unread']+=not sop
    level=next((name for name in ORDER if name in one),'none')
    c[level]+=1
    return one


def scan(i):
    rows=Counter()
    declaratives=Counter()
    heads=Counter()
    failed=Counter()
    misses=Counter()
    examples={}
    for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
        for turn in ts:
            for t,sop in zip(turn['texts'],turn['circuits'],strict=True):
                k=count(rows,sop)
                if sop and 'form=declarative' in sop:
                    declaratives['total']+=1
                    declaratives['with_key']+=bool(k)
                if not k:
                    if not sop:
                        misses['unread']+=1
                    elif 'verb=' not in sop:
                        misses['no_verb']+=1
                    elif sop.count(' verb=')>1:
                        misses['multiple_verbs']+=1
                    else:
                        misses['one_verb']+=1
                    failed[t]+=1
                    examples.setdefault(t,sop or '')
    for idx in head_ids[i]:
        count(heads,readings[idx])
    with gzip.open(WORK/f'missing-{i}.csv.gz','wt') as f:
        csv.writer(f,lineterminator='\n').writerows(failed.items())
    return rows,declaratives,heads,misses,[(t,n,examples[t]) for t,n in failed.most_common(1000)]


def run():
    global readings,head_ids
    assert json.loads((ROOT/'stage1.json').read_text())['passed']
    wordnet()
    WORK.mkdir(parents=True,exist_ok=True)
    readings=[sop for _,sop in sides()]
    head_ids={i:[] for i in range(120,145)}
    for r in archive_rows('test'):
        if r['usable']=='1':
            head_ids[int(r['module'])].append(int(r['head_id']))
    scores=active_passive()
    print('E45',scores,flush=True)
    rows,decl,heads,missing=Counter(),Counter(),Counter(),Counter()
    samples={}
    bound=0
    with ProcessPoolExecutor(13) as pool:
        for a,b,c,reasons,top in pool.map(scan,range(120,145)):
            rows.update(a)
            decl.update(b)
            heads.update(c)
            missing.update(reasons)
            for t,n,sop in top:
                samples.setdefault(t,sop)
            if len(top)==1000:
                bound+=top[-1][1]
            print(rows['total'],flush=True)
    all_missing=Counter()
    for i in range(120,145):
        for t,n in csv.reader(gzip.open(WORK/f'missing-{i}.csv.gz','rt')):
            all_missing[t]+=int(n)
    assert sum(all_missing.values())==rows['none']
    with (ROOT/'no-key.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['count','text','sop'])
        for t,n in all_missing.most_common(20):
            assert n>bound
            w.writerow([n,t,samples[t].replace('\n',' ')])
    assert sum(missing.values())==rows['none']
    (ROOT/'misses.json').write_text(json.dumps(missing,indent=2)+'\n')
    passed=not rows['different'] and 100*scores['equal']>=95*scores['pairs'] and 10*rows['with_key']>=8*rows['total']
    report=dict(passive=scores,test_sentences=rows,declaratives=decl,valid_test_heads=heads,passed=passed)
    (ROOT/'stage2.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    run()
