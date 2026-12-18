"""Use only the train CSV in each released language module. Verify every prefix and binding."""
import csv,gzip,json,sys
from hashlib import sha256
from pathlib import Path
from collections import Counter
import numpy as np
from metrics import ROOT,read,sha
from train import source,DEST
from detour_bank import Pack,folder as paired
from return_edition import destination as singles
from joint_edition import destination as joint
from context_depth import audit

here=Path(__file__).parent
folder=ROOT/'language'
modules={'single':(singles,'turns.csv.gz'),'joint':(joint,'train.csv.gz')}


def inputs():
    grouped={}
    for family,(base,name) in modules.items():
        data=gzip.decompress((base/name).read_bytes())
        assert sha256(data).hexdigest()==read(base/'edition.json')['uncompressed_sha256'][name]
        for t in csv.DictReader(data.decode().splitlines(keepends=True)):
            assert t['split']=='train'
            if t['disposition']!='candidate':continue
            assert t['verdict']=='yes' and t['replay']=='verified' and t['syntax'] and t['calls']
            assert int(t['prior_turns'])>=10 and int(t['wires'])>100
            key=t['recipe_sha256']
            items=grouped.setdefault(key,{})
            assert family not in items
            items[family]=t
    return [json.dumps(dict(key=k,items=v),separators=(',',':')) for k,v in sorted(grouped.items())]


def freeze():
    folder.mkdir(exist_ok=False)
    lines=inputs()
    (folder/'train.jsonl').write_text(''.join(s+'\n' for s in lines))
    print(len(lines),sha(folder/'train.jsonl'))


def original_indices():
    order={};n=0
    for kind in ['bank','open']:
        for i in range(6):
            with (paired/f'{kind}-{i}.jsonl').open() as f:
                for row in map(json.loads,f):
                    k=row['key']
                    if k[0]=='resume':order[k[1]]=n
                    n+=1
    assert n==14736 and len(order)==6027
    return order


def build(shards):
    info,menu=source('typed')
    vocab={}
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as data:
        start=0
        features=data['features']
        width=len(menu['public'])+1
        for kind,n in zip(data['types'][:width],data['sizes'][:width],strict=True):
            symbol=bytes([kind])+features[start:start+n].astype('<u4').tobytes()
            vocab[symbol]=len(vocab)
            start+=n
    assert len(vocab)==width
    bank=Pack(vocab)
    expected=inputs()
    assert expected==(folder/'train.jsonl').read_text().splitlines()
    data={}
    for i in range(shards):
        with (folder/f'bank-{i}.jsonl').open() as f:
            for line,r in zip(expected[i::shards],map(json.loads,f),strict=True):
                original=json.loads(line)
                assert original['key']==r['key'] and r['key'] not in data
                assert r['input']==sha256(line.encode()).hexdigest()
                assert r['encoded'].keys()==original['items'].keys()
                for family,t in original['items'].items():
                    item=r['encoded'][family]
                    assert item['metrics']==[int(t[k]) for k in ('prior_turns','wires','positions')]
                data[r['key']]=r['encoded']
    assert len(data)==len(expected)
    old=original_indices()
    controls=[];counts=Counter()
    for kind in ('single','joint'):
        for key in sorted(data):
            if kind not in data[key]:continue
            bank.append(data[key][kind],menu)
            controls.append(old[key])
            counts[kind]+=1
    assert len(bank.unique)==len(controls)
    a=dict(sizes=np.array([len(x)//12 for x in bank.vocab],np.int32),
        types=np.array([x[0] for x in bank.vocab],np.uint8),wire=np.array(bank.wires,np.int32),
        features=np.frombuffer(b''.join(x[1:] for x in bank.vocab),dtype='<u4').reshape(-1,3),
        lens=np.array(bank.lengths,np.int32),gold=np.array(bank.labels,np.int32),ids=np.asarray(controls,np.int32))
    m=audit(a,menu,per_row=True)
    assert np.array_equal(m['state'],np.array(bank.depths)[:,1])
    assert np.array_equal(m['clock'],np.array(bank.depths)[:,0])
    assert (m['clock']>=10).all() and (m['state']>100).all()
    spec=dict(split='train',base=info['arrays']['wire.npz'],source={p.name:sha(p/'edition.json') for p,_ in modules.values()},
        inputs=sha(folder/'train.jsonl'),old=sha(paired/'mixed/supplements.json'),
        code={n:sha(here/n) for n in ('language_bank.py','language_pack.mjs','detour_bank.py')},
        counts=counts,max_positions=max(bank.lengths),distinct=len(bank.unique),
        decisions=len(bank.labels),first_operation=bank.by_op,
        arrays={k:sha256(x.tobytes()).hexdigest() for k,x in a.items()})
    np.savez(folder/'supplement.npz',**a)
    (folder/'supplements.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(counts,spec['distinct'],spec['decisions'],spec['max_positions'])


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['--freeze']:freeze()
    else:build(int(sys.argv[1]))
