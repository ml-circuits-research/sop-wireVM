"""Compare the frozen E54 top-five trace against nearest supported construction events."""
import json
from time import perf_counter
import numpy as np
from bootstrap import DOMAIN, published
from verify import rows, sides
from encode import ROOT, vectors
from experiments.e37_planning.export import publish
from intervals import compare
from wirevm import parse
from wirevm.tools.expectations import indices, literal, project, rank_table
from wirevm.tools.semantic import neighbors

E54 = ROOT.parent/'e54_expect'


def main():
    import torch
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    torch.set_float32_matmul_precision('highest')
    raw = list(sides())
    frozen = json.loads((E54/'stage3.json').read_text())
    bootstrap = json.loads((E54/'stage3-bootstrap.json').read_text())
    digest = json.loads((E54/'table.json').read_text())['dataset_manifests']['expectations']
    table = rank_table(published('toolVSS/expect-expectations-v1',digest))
    keys = {}
    for r in rows('construction'):
        if r['usable']!='1':
            continue
        name,g = raw[int(r['head_id'])]
        name = literal(name)
        if name not in keys:
            keys[name] = next((k for k in indices(project(parse(g))[0]) if k in table), None)
    inventory = sorted(k for k,v in keys.items() if v)
    samples = list(published(DOMAIN,bootstrap['manifest_sha256']))
    prompts = sorted({literal(raw[int(r['head_id'])][0]) for r in samples})
    print('index',len(inventory),'distinct prompts',len(prompts),device,flush=True)
    bank = vectors('event')
    index = np.stack([bank[t] for t in inventory])
    query = np.stack([bank[t] for t in prompts])
    start = perf_counter()
    ids, scores = neighbors(index,query,1,device=device)
    print('exact neighbor seconds',perf_counter()-start,flush=True)
    closest = {q:(inventory[i],float(s)) for q,i,s in zip(prompts,ids[:,0],scores[:,0],strict=True)}
    out = []
    for sample, gold in zip(samples,(r for r in rows('test') if r['usable']=='1'),strict=True):
        assert sample['uid']==gold['uid'] and sample['head_id']==gold['head_id']
        prompt = literal(raw[int(sample['head_id'])][0])
        neighbor,cos = closest[prompt]
        key = keys[neighbor]
        tails = table[key][1]
        old = [sample['tail'+str(i)] for i in range(1,6)]
        target = literal(raw[int(gold['tail_id'])][0])
        assert bool(prompt in keys) == (sample['seen']=='seen')
        out.append([gold['uid'],prompt,sample['seen'],neighbor,cos,key[0],
                    int(target in frozen['global_tails']),int(target in old),int(target in tails),
                    *tails,*['']*(5-len(tails))])
    scores = dict(index_events=len(inventory), training_events=len(keys), index_bytes=index.nbytes,
                  distinct_prompts=len(prompts), device=device)
    for group in ['all','seen','unseen']:
        chosen = [r for r in out if group=='all' or r[2]==group]
        expected = frozen['scores'][group]
        assert len(chosen)==expected['events'] and sum(r[7] for r in chosen)==expected['tail']
        assert sum(r[6] for r in chosen)==expected['global_tail']
        c = compare(((r[0],r[7],r[8]) for r in chosen),70003)
        c['identical_text'] = sum(r[1]==r[3] for r in chosen)
        c['head_clusters'] = compare(((r[1],r[7],r[8]) for r in chosen),70003)
        c['global_comparison'] = compare(((r[0],r[6],r[8]) for r in chosen),70003)
        scores[group] = c
        print(group,c['original'],c['vector'],c['delta'],flush=True)
    scores['manifest_sha256'] = publish('toolVSS/semantic-events-v1',
        ['uid','prompt','subset','nearest','cosine','tier','global_hit','original_hit','vector_hit',
         'tail1','tail2','tail3','tail4','tail5'],out)
    (ROOT/'events.json').write_text(json.dumps(scores,indent=2)+'\n')


if __name__=='__main__':
    main()
