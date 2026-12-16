"""Rescore public traces without MiniLM, training, inference or a second search."""
from collections import Counter, defaultdict
import json
from bootstrap import DOMAIN, published
from encode import ROOT, panel
from intervals import compare
from verify import rows, sides
from wirevm.tools.expectations import literal

def predictions(name,kind):
    result = json.loads((ROOT/(name+'.json')).read_text())
    return result,published('toolVSS/semantic-'+kind+'-v1',result['manifest_sha256'])


def memory():
    frozen = {r['id']:r for r in panel()}
    result, cases = predictions('memory','recall')
    comparison = defaultdict(dict)
    patterns = defaultdict(Counter)
    errors = Counter()
    for r in cases:
        owner, sid = r['owner'], r['id']
        q = frozen[sid]
        assert owner not in comparison[sid]
        def exact(kind):
            e = r[kind+'_evidence'].split('|')
            turn = 'u'+str(int(q[owner+'_turn'])*2)
            answer = r[kind] == q[owner+'_value']+'.'
            hit = answer and len(e)==4 and e[0]==turn and e[1].startswith(turn+'.') and e[2:]==[owner,q['field']]
            assert hit == bool(int(r[kind+'_exact']))
            if not hit and r[kind+'_evidence']:
                errors[kind+('_persona' if e[0]=='persona' else '_wrong_memory')] += 1
            return hit
        comparison[sid][owner] = (exact('original'),exact('vector'))
        patterns[q['pattern']].update(questions=1, request=int(r['request']),claim=int(r['claim']),
                                      original=int(r['original_exact']),vector=int(r['vector_exact']))
    assert comparison.keys()==frozen.keys() and all(len(items)==2 for items in comparison.values())
    counts = [(sid,all(x[0] for x in items.values()),all(x[1] for x in items.values()))
              for sid,items in comparison.items()]
    assert compare(counts,70001)==result['all']
    assert compare(((frozen[sid]['field'],a,b) for sid,a,b in counts),70001)==result['fields']
    for arm in ('original','vector'):
        assert errors[arm+'_persona']+errors[arm+'_wrong_memory']==result['counts'][arm+'_nonmatching_evidence']
    return dict(patterns=patterns,errors=errors)


def intents():
    result, cases = predictions('intents','intents')
    comparison = defaultdict(list)
    actions = defaultdict(Counter)
    for r in cases:
        label = r['label']
        old,new = r['original'],r['vector']
        target = label!='other'
        a,b = (old==label,new==label) if target else (old!='other',new!='other')
        comparison['correct' if target else 'false_activation'].append((r['index'],a,b))
        actions[label].update(inputs=1,original=a,vector=b)
    for name,rows in comparison.items():
        assert compare(rows,70002)==result['final'][name]
    return actions


def events():
    result,cases = predictions('events','events')
    earlier = ROOT.parent/'e54_expect'
    digest = json.loads((earlier/'stage3-bootstrap.json').read_text())['manifest_sha256']
    traces = published(DOMAIN,digest)
    labels = (r for r in rows('test') if r['usable']=='1')
    vocab = [literal(t) for t,_ in sides()]
    splits = defaultdict(list)
    by_key = defaultdict(Counter)
    for r,old,label in zip(cases,traces,labels,strict=True):
        assert r['uid']==old['uid']==label['uid'] and r['subset']==old['seen']
        assert r['prompt']==vocab[int(label['head_id'])]
        target = vocab[int(label['tail_id'])]
        a,b = [target in [item[f'tail{i}'] for i in range(1,6)] for item in (old,r)]
        assert (int(a),int(b))==(int(r['original_hit']),int(r['vector_hit']))
        group = 'original_missing' if old['tier']=='none' else 'original_supported'
        by_key[group].update(total=1,original=a,vector=b,old_only=a and not b,new_only=b and not a)
        for group in ('all',r['subset']):
            splits[group].append((r['uid'],r['prompt'],a,b))
    for name,data in splits.items():
        for key, value in compare(((uid,a,b) for uid,t,a,b in data),70003).items():
            assert result[name][key] == value
        assert result[name]['head_clusters']==compare(((t,a,b) for uid,t,a,b in data),70003)
    return by_key


if __name__=='__main__':
    report = dict(memory_by_pattern=memory(),intent_by_label=intents(),events_by_availability=events())
    print(report)
    (ROOT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
