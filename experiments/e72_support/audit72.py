"""Rejoin published traces to frozen inputs without rerunning or refitting a model."""
from collections import Counter,defaultdict
import csv,json
from support_eval import ROOT,data,ARMS,assess,OWNERS,VALUES,published


def replay(key):
    s = json.loads((ROOT/(key+'.json')).read_text())
    rows = list(published(s['domain'],s['sha']))
    assert len(rows)==s['rows']
    return s,rows


def audit():
    spec,rows = replay('primary')
    assert all(spec[k]==v for k,v in assess(rows).items())
    misses = Counter()
    stats = defaultdict(Counter)
    pairs = defaultdict(list)
    samples = []
    for r,p in zip(rows,data('test'),strict=True):
        assert all(v==r[k] for k,v in p.items() if k in r)
        pairs[r['id'].rsplit('-',1)[0]].append(r)
        for a in ARMS:
            full,absent = a+'_full_',a+'_absent_'
            for side in (full,absent):
                citation = r[side+'evidence'].split('|')
                assert bool(int(r[side+'cited']))==(len(citation)==4)
                if len(citation)==4:
                    h = [p[f's{i}'] for i in range(4) if side==full or str(i)!=p['target']]
                    src = h[int(citation[0][1:])//2]
                    assert citation[2]==OWNERS[int(r['owner'])]
                    assert citation[3] in src.lower().rstrip('.').split() and r[side+'reply'][:-1] in src
                    assert r[side+'calls']=='tool.consult tool.remind tool.say tool.halt'
            success = (r[full+'reply']==r['value']+'.' and
                       r[full+'evidence'].split('|')[::2]==['u'+str(int(p['target'])*2),OWNERS[int(r['owner'])]]
                       and r[full+'evidence'].endswith('|'+p['field']))
            assert success==bool(int(r[full+'answered']))
            wrong = r[absent+'cited']=='1' or r[absent+'reply'].rstrip('!? .') in VALUES['test']
            if a=='learned' and wrong:
                misses[(r['field'],r[absent+'evidence'].split('|')[-1])]+=1
            if p['field']!='doorkeeper':
                stats[a].update(n=1,pair=int(success and bool(r[absent+'reply']) and not wrong),wrong_removed=int(wrong))
        if r['owner']=='0' and r['inverted']=='0' and r['pattern']=='0' and r['renamed']=='1' and r['swap']=='0':
            samples.append([p[k] for k in ('s0','s1','s2','s3','question','value')]+
                           [p['s'+p['target']]]+[r[a+'_'+s+'_reply'] for a in ARMS for s in ('full','absent')])
    for pair in pairs.values():
        assert len(pair)==2 and pair[0]['value']!=pair[1]['value']
        for a in ARMS:
            stats[a]['both_full_swaps']+=int(all(x[a+'_full_answered']=='1' for x in pair))
    for r,p in zip(replay('control-replies')[1],data('controls'),strict=True):
        assert all(p[k]==r[k] for k in ('field','owner','kind','expected'))
    replay('earlier')
    assert len(samples)==20
    with (ROOT/'examples.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('s0 s1 s2 s3 question expected removed base_full base_ablation learned_full learned_ablation'.split())
        w.writerows(samples)
    print('wrong when removed',misses,'without doorkeeper + all swaps',stats)


if __name__=='__main__':
    audit()
