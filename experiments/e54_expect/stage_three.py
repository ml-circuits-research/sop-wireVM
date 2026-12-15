"""Frozen gate. Answers depend on the head graph and the construction table only."""
import csv,gzip,hashlib,json,sys
from collections import Counter,defaultdict
from build_table import ROOT,STAGE,digest
from verify import rows,sides
from wirevm import parse
from wirevm.tools.expectations import literal,ordered,project,rank_table,predict

TARGET=ROOT/'stage3.json'


def table_data(name):
    path=STAGE/'a'/(name+'.csv.gz')
    expected=json.loads((ROOT/'table.json').read_text())['files'][name]
    assert digest(path)==expected['sha256']
    with gzip.open(path,'rt') as f:
        yield from csv.DictReader(f)


def frozen():
    meta=json.loads((ROOT/'table.json').read_text())
    assert meta['identical_reconstructions']
    index=rank_table(table_data('expectations'))
    seen={r['normalized'] for r in table_data('heads')}
    global_counts=defaultdict(Counter)
    for r in table_data('global'):
        global_counts[r['kind']][r['item']]=int(r['count'])
    assert all(sum(table.values())==meta['total'] for table in global_counts.values())
    mode=ordered(global_counts['relation'],1)[0]
    common=ordered(global_counts['tail'],5)
    return index,seen,mode,common


def results(counter):
    n=counter['events']
    scores=dict(counter)
    for field in ('relation','tail'):
        delta=counter[field]-counter['global_'+field]
        scores[field+'_gain_pp']=100*delta/n if n else None
        scores[field+'_pass']=bool(n and 10*delta>=n)
    return scores


def gate():
    if TARGET.exists():
        raise FileExistsError('stage 3 has a recorded result')
    index,seen,mode,common=frozen()
    lookup=list(sides())
    groups={k:Counter() for k in ['all','seen','unseen']}
    tier=defaultdict(Counter)
    memo={}
    misses=Counter()
    first={}
    trace=hashlib.sha256()
    with gzip.open(STAGE/'predictions.csv.gz','wt') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['module','uid','head_id','seen','tier','top_relation','tail1','tail2','tail3','tail4','tail5'])
        for row in rows('test'):
            assert 120<=int(row['module'])<145
            if row['usable']!='1':
                continue
            hid=int(row['head_id'])
            text,graph=lookup[hid]
            normalized=literal(text)
            subset='seen' if normalized in seen else 'unseen'
            if hid not in memo:
                memo[hid]=predict(index,project(parse(graph))[0])
            level,relation,tails=memo[hid]
            record=[row['module'],row['uid'],hid,subset,level,relation,*tails,*['']*(5-len(tails))]
            trace.update(json.dumps(record,separators=(',',':')).encode()+b'\n')
            w.writerow(record)
            gold=row['relation']
            target=literal(lookup[int(row['tail_id'])][0])
            for c in (groups['all'],groups[subset],tier[level]):
                c.update(events=1,relation=bool(relation) and relation==gold,tail=target in tails,
                         global_relation=mode==gold,global_tail=target in common,
                         no_output=not relation,under_five=len(tails)<5)
            if relation!=gold and target not in tails:
                misses[normalized]+=1
                first.setdefault(normalized,[row['module'],row['uid'],row['person_x'],text,
                         subset,level,gold,relation,target,*tails,*['']*(5-len(tails))])
    assert groups['all']['events']==json.loads((ROOT/'stage1.json').read_text())['groups']['test']['valid']
    assert groups['all']==groups['seen']+groups['unseen']
    scores={k:results(v) for k,v in groups.items()}
    all_scores=scores['all']
    passed=all_scores['relation_pass'] or all_scores['tail_pass']
    with (ROOT/'stage3-misses.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['both_missed_for_head','module','uid','person_x','head','subset','tier','actual_relation',
                    'top_relation','actual_tail','tail1','tail2','tail3','tail4','tail5'])
        for h in ordered(misses,20):
            w.writerow([misses[h],*first[h]])
    report=dict(passed=passed,threshold_pp=10,identical_reconstructions=True,global_relation=mode,
                global_tails=common,prediction_sha256=trace.hexdigest(),scores=scores,
                tiers={k:results(v) for k,v in sorted(tier.items())},
                both_missed=sum(misses.values()),distinct_missed_heads=len(misses))
    with TARGET.open('x') as f:
        f.write(json.dumps(report,indent=2)+'\n')
    print('stage3',passed,all_scores,flush=True)


if __name__=='__main__':
    if '--construction-only' in sys.argv:
        index,heads,mode,top=frozen()
        print('construction only',len(index),len(heads),mode,top)
    else:
        gate()
