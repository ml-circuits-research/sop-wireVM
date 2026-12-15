"""Audit text collisions, reply classes, known source records and references inside the test split."""
from collections import Counter,defaultdict
import json,csv,tarfile
from move_data import P,get,source,published,digest,moves
from score_moves import norm


def audit():
    spec = json.loads((P/'test-predictions.json').read_text())
    predictions = published(spec['domain'],spec['sha'])
    examples = defaultdict(list)
    per_act = defaultdict(Counter)
    mistakes = Counter()
    wanted = {}
    with (P/'examples.csv').open() as f:
        for r in csv.DictReader(f):
            wanted[r['dialogue'],int(r['turn'])] = r
    collisions = defaultdict(set)
    for row,pred in zip(get('test'),predictions,strict=True):
        assert row['dialogue']==pred['dialogue'] and row['turn']==pred['turn']
        gold = row['target']
        per_act[gold].update(n=1,current=int(pred['current']==gold),state=int(pred['state']==gold))
        if pred['state']!=gold:
            mistakes[gold,pred['state']]+=1
        examples[row['utterance']].append((row,pred))
        collisions[norm(row),row['previous']].add(gold)
    assert len(wanted)==40
    if source.is_file():
        spec = json.loads((P/'data.json').read_text())
        assert digest(source.read_bytes())==spec['archive']
        seen = set()
        with tarfile.open(source,'r|gz') as archive:
            for m in archive:
                if '/test/dialogues_' not in m.name:
                    continue
                for d in json.load(archive.extractfile(m)):
                    for i,t in enumerate(d['turns']):
                        key = d['dialogue_id'],i
                        if key in wanted:
                            r = wanted[key]
                            assert r['previous']==moves(d['turns'][i-1])
                            assert r['gold']==moves(t)
                            assert r['text']==' '.join(t['utterance'].split())
                            seen.add(key)
        assert len(seen)==len(wanted)
    counts = Counter()
    for text,group in examples.items():
        gold = {r['target'] for r,t in group}
        previous = {r['previous'] for r,t in group}
        if len(gold)<2 or len(previous)<2:
            continue
        assert len({p['current'] for r,p in group})==1
        hits = {r['target'] for r,p in group if r['target']==p['state']}
        counts.update(texts=1,rows=len(group),changed=int(len({p['state'] for r,p in group})>1),
                      multiple_correct=int(len(hits)>1),all_correct=int(all(r['target']==p['state'] for r,p in group)))
    with (P/'classes.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['gold','rows','current_correct','state_correct'])
        for gold,c in sorted(per_act.items(),key=lambda r:-r[1]['n']):
            w.writerow([gold,c['n'],c['current'],c['state']])
    result = dict(exact_text=counts,conflicts=sum(len(v)>1 for v in collisions.values()),
                  errors=[dict(gold=a,predicted=b,n=n) for (a,b),n in mistakes.most_common(15)])
    (P/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(counts,mistakes.most_common(4))


if __name__=='__main__':
    audit()
