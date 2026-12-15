"""One-shot stage 5. Classify the reply only after the user-only forecast has been made."""
import csv
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from bootstrap import paired, published
from build_table import ROOT, STAGE, write
from experiments.e37_planning.export import publish
from resources import table
from stage_three import table_data
from verify import rows
from wirevm import corpus, parse
from wirevm.tools.event_key import wordnet
from wirevm.tools.expectations import last_event, literal, reply_evidence

TARGET = ROOT/'stage5.json'
DOMAIN = 'toolVSS/expect-turn-predictions-v1'
HEADER = ['module','uid','turn','speaker','sentence','tier','relation','outcome_tier','from_reply_table','actual']
DETAIL = ['prompt','reply']


def scan(i):
    assert 120 <= i < 145
    counts = Counter()
    by_tier = Counter()
    from_triples = Counter()
    by_status = Counter()
    scored = []
    uids = []
    def forecasts():
        for uid, _, turns in corpus.load(f'scale-soda-{i:04}'):
            uids.append(uid)
            for j, (x,y) in enumerate(zip(turns, turns[1:])):
                if x['role'] == y['role']:
                    continue
                graphs = [parse(g) if g else [] for g in x['circuits']]
                levels, pos, _ = last_event(graphs)
                tier, pred, outcome, local = model.forecast(levels)
                record = [i,uid,j,x['role'],pos,tier,pred,outcome,int(local)]
                actual, why = reply_evidence(y['texts'], y['circuits'], lexicon)
                counts.update(pairs=1, key=bool(levels), forecast=bool(pred), reply_table=local,
                              triple_fallback=bool(pred) and not local, first_two=tier in ('exact','class'),
                              triple_first_two=outcome in ('exact','class'))
                by_tier[tier] += 1
                from_triples[outcome] += 1
                by_status[why] += 1
                if actual:
                    scored.append([*record,actual,x['text'],y['text']])
                yield [*record,actual,why]
    trace = write(STAGE/'turns',f'module-{i}',[*HEADER,'status'],forecasts())
    return counts, by_tier, from_triples, by_status, scored, uids, trace


def compare(population, labels, mode):
    groups = {uid:[0,0] for uid in population}
    hits = Counter()
    predictions = Counter()
    gold = Counter()
    for r in labels:
        uid, a, b = r['uid'], r['relation'], r['actual']
        groups[uid][0] += 1
        groups[uid][1] += (a==b)-(mode==b)
        hits.update(eligible=1, predictor=a==b, comparator=mode==b, missing=not a,
                    only_predictor=a==b!=mode, only_comparator=mode==b!=a)
        predictions[a or 'none'] += 1
        gold[b] += 1
    report = paired(groups.values(), ['relation'], 540005)
    assert hits['eligible'] == report['eligible']
    report.update(counts=hits, baseline=mode, predictions=predictions, observed=gold,
                  labelled_conversations=sum(c[0]>0 for c in groups.values()))
    return report


def verify():
    report = json.loads(TARGET.read_text())
    population = [r['uid'] for r in rows('test')]
    assert len(set(population)) == len(population)
    check = compare(population, published(DOMAIN,report['manifest_sha256']),report['comparison']['baseline'])
    assert check == report['comparison']
    print('verified',check,flush=True)


def run():
    global model, lexicon
    if TARGET.exists():
        raise FileExistsError('stage 5 has a recorded result')
    assert json.loads((ROOT/'stage4.json').read_text())['passed']
    mode = json.loads((ROOT/'construction.json').read_text())['mode']
    model = table()
    wordnet()
    lexicon = {r['tail']:set(r['relations'].split()) for r in table_data('lexicon')}
    (STAGE/'turns').mkdir(exist_ok=True)
    totals = [Counter() for _ in range(4)]
    population, scored, traces = [], [], {}
    with ProcessPoolExecutor(10) as pool:
        for i, result in enumerate(pool.map(scan,range(120,145)),120):
            for counter, values in zip(totals,result[:4],strict=True):
                counter.update(values)
            scored.extend(result[4])
            population.extend(result[5])
            traces[i] = result[6]
            print(i,totals[0]['pairs'],len(scored),flush=True)
    counts, tiers, outcomes, status = totals
    assert len(population) == len(set(population))
    assert set(population) == {r['uid'] for r in rows('test')}
    assert len(scored) == status['assigned']
    assert sum(status.values()) == sum(tiers.values()) == sum(outcomes.values()) == counts['pairs']
    assert sum(t['rows'] for t in traces.values()) == counts['pairs']
    labels = [row[:-2] for row in scored]
    result = compare(population, (dict(zip(HEADER, r, strict=True)) for r in labels), mode)
    sha = publish(DOMAIN,HEADER,labels)
    misses, first = Counter(), {}
    for row in scored:
        if row[6] != row[9]:
            key = literal(row[-2])
            misses[key] += 1
            first.setdefault(key,row)
    with (ROOT/'stage5-misses.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['misses_for_prompt',*HEADER,*DETAIL])
        used = set()
        for key in sorted(misses,key=lambda k:(-misses[k],k)):
            row = first[key]
            if row[1] not in used:
                w.writerow([misses[key],*row])
                used.add(row[1])
            if len(used)==20:
                break
    report = dict(passed=result['passed'], comparison=result, all_pairs=counts,
                  forecast_tiers=tiers, triple_tiers=outcomes, evidence=status,
                  manifest_sha256=sha, full_traces=traces)
    with TARGET.open('x') as f:
        f.write(json.dumps(report,indent=2)+'\n')
    print(result,counts,tiers,outcomes,status,flush=True)


if __name__=='__main__':
    if '--verify' in sys.argv:
        verify()
    else:
        run()
