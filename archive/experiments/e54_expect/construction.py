"""Count licensed forms and the independent turn-frequency comparator on construction only."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from build_table import ROOT
from stage_three import table_data
from verify import rows
from wirevm import corpus, parse
from wirevm.toolvss import ToolChat
from wirevm.tools.event_questions import question
from wirevm.tools.expectations import reply_evidence, ordered


def scan(i):
    assert 0 <= i < 120
    counts = Counter()
    sources = {}
    totals = Counter()
    first = None
    for uid, _, turns in corpus.load(f'scale-soda-{i:04}'):
        order = hashlib.sha256(f'{i}/{uid}'.encode()).hexdigest()
        first = min(first or (order, uid), (order, uid))
        if uid not in people[i]:
            continue
        seen = set()
        for j, x in enumerate(turns):
            for k, (t, g) in enumerate(zip(x['texts'], x['circuits'], strict=True)):
                if t in inventory and g:
                    key = ('phrase', inventory[t], t)
                    if key not in seen:
                        seen.add(key)
                        counts[key] += 1
                        sources.setdefault(key, (i, uid, j, k))
            if not j or x['role'] == turns[j-1]['role']:
                continue
            rel, status = reply_evidence(x['texts'], x['circuits'], lexicon)
            if not rel:
                continue
            totals[rel] += 1
            before = turns[j-1]
            if sum('?' in t for t in before['texts']) != 1:
                continue
            text, graph = before['texts'][-1], before['circuits'][-1]
            if not graph or not text.endswith('?'):
                continue
            form = question(text, parse(graph))
            if form and not form['need']:
                key = ('question', rel, text)
                if key not in seen:
                    seen.add(key)
                    counts[key] += 1
                    sources.setdefault(key, (i, uid, j-1, len(before['texts'])-1))
    return counts, sources, totals, first


def main():
    global people, lexicon, inventory
    assert json.loads((ROOT/'stage3-bootstrap.json').read_text())['passed']
    people = defaultdict(set)
    for r in rows('construction'):
        if r['usable'] == '1':
            people[int(r['module'])].add(r['uid'])
    lexicon = {r['tail']: set(r['relations'].split()) for r in table_data('lexicon')}
    bot = ToolChat('models/toolVSS-e60.zip')
    inventory = {t: act for act in ('ack','positive','support','greet','bye','clarify')
                 for t in bot.kb['bank'][act] if len(bot.surfaces[t]['sentences']) == 1}
    totals = Counter()
    counts = Counter()
    sources = {}
    sample = []
    with ProcessPoolExecutor(10) as pool:
        for i, (n, refs, freq, first) in enumerate(pool.map(scan, range(120))):
            counts.update(n)
            totals.update(freq)
            sample.append([i, *first])
            for key, ref in refs.items():
                sources.setdefault(key, ref)
    assert sum(totals.values()) == json.loads((ROOT/'table.json').read_text())['dialogue']['assigned']
    data = [[*k, counts[k], *sources[k]] for k in sorted(counts) if counts[k] >= 2]
    assert 0 < len(data) < 1000
    with (ROOT/'forms.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['kind','label','text','conversations','module','uid','turn','sentence'])
        w.writerows(data)
    with (ROOT/'stage4-panel.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['module','hash','uid'])
        w.writerows(sample)
    report = dict(training_relations=totals, mode=ordered(totals,1)[0])
    report['forms'] = Counter(kind+'/'+label for kind,label,*_ in data)
    (ROOT/'construction.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report, flush=True)


if __name__ == '__main__':
    main()
