"""Post-hoc decomposition of missing evidence. This inspects failures after scoring."""
from collections import Counter
import json
from panel import HERE,OUT,MODES,load,sha,corpus
from score_catalog import literal
from wirevm.tools.discourse import surface
from wirevm.tools.open_catalog import Catalog
from wirevm.tools.value_frames import kind


def audit(split):
    public,ds = corpus(split)
    lib = Catalog(public)
    slots = {(s['service_name'],v['name']):v for s in public for v in s['slots']}
    defaults = {(s['service_name'],m['name']):m['optional_slots'] for s in public for m in s['intents']}
    reference = load(HERE/'frozen.json')
    cfg = OUT/(split+'-moves.json')
    fn = OUT/(split+'-ground.json')
    assert sha(cfg.read_bytes())==reference['moves'][split]
    assert sha(fn.read_bytes())==reference['ground'][split]['sha256']
    moves = iter(load(cfg))
    ground = {(n,i):g for n,i,g in load(fn)}
    report = {}
    for mode in MODES:
        report[mode] = {k:Counter() for k in ['loss','missing','fields','causes','types','visibility']}
    for n,turns in ds:
        batch = [next(moves) for _ in range(0,len(turns),2)]
        t = next((i for i in range(0,len(turns),2) if turns[i+1][1]),None)
        if t is None:
            continue
        method,args,_ = turns[t+1][1]
        for m,(j,ready) in zip(MODES,batch[t//2],strict=True):
            d = report[m]
            if lib.indices[method]!=j:
                d['loss']['direction']+=1
                continue
            if not ready:
                d['loss']['wait']+=1
                continue
            record = ground[n,t][str(j)]
            available = record['available']
            absent = [(k,v) for k,v in args.items() if v not in available[k]]
            if not absent:
                d['loss']['success' if record['values']==args else 'selection']+=1
                continue
            d['loss']['unavailable']+=1
            d['missing'][str(len(absent))]+=1
            causes = set()
            for k,v in absent:
                slot = slots[method[0],k]
                group = ('same_tokens' if any(surface(a)==surface(v) for a in available[k]) else
                         'other_role' if any(v in values for values in available.values()) else
                         'literal' if literal(v,turns[:t+1]) else
                         'default' if defaults[method].get(k)==v else
                         'enumerated' if v in slot['possible_values'] else
                         'unresolved')
                causes.add(group)
                d['fields'][group]+=1
                d['types']['categorical' if slot['is_categorical'] else kind(v)]+=1
                d['visibility']['literal' if literal(v,turns[:t+1]) else 'nonliteral']+=1
            d['causes']['+'.join(sorted(causes))]+=1
    return report


if __name__=='__main__':
    result = {s:audit(s) for s in ('dev','test')}
    (HERE/'bottleneck.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    for s,d in result.items():
        print(s,d['anticipation'])
