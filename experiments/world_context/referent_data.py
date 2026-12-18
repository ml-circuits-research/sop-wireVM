"""Pack the matched prior worlds. Keep role, operation and pointer parity explicit."""
import base64,json
from collections import Counter
from hashlib import sha256
from pathlib import Path
import numpy as np
from context_depth import audit
from referent_source import available,folder,public,inv,data,read,sha
from train import DEST,source


def build():
    base,menu=source('typed')
    _,allowed=available()
    width=len(menu['public'])
    vocab={}
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as original:
        labels=original['gold']
        ends=np.flatnonzero(labels[:,2]==0)+1
        start=0
        features=original['features']
        orig_lens=original['lens']
        starts=orig_lens.cumsum()-orig_lens
        base_types=original['types']
        base_ids=original['wire']
        for kind,size in zip(original['types'][:width+1],original['sizes'][:width+1],strict=True):
            key=bytes([kind])+features[start:start+size].astype('<u4').tobytes()
            vocab[key]=len(vocab)
            start+=size
    assert len(vocab)==width+1
    target={}
    for record in map(json.loads,(folder/'mapped.jsonl').read_bytes().splitlines()):
        for turn,i in record['ids'].items():
            assert i in allowed and i not in target
            r,=[t for t in record['group'] if t['turn']==turn]
            target[i]=(record['digest'],record['kind'],r)
    ids=[];wires=[];gold=[];lens=[];depth=[];seen=set()
    counts=Counter()
    for k in range(5):
        with (folder/f'part-{k}.jsonl').open('rb') as f:
            for line in f:
                r=json.loads(line)
                t,i,p=r['t'],r['i'],r['packed']
                digest,kind,row=target[i]
                assert r['digest']==t['recipe_sha256']==digest
                assert all(row[c]==t[c] for c in ('source','session','turn'))
                assert i not in seen and len(p['wires'])==int(t['positions'])<=menu['positions']
                seen.add(i)
                depth.append([int(t['prior_turns']),int(t['wires'])])
                old=labels[ends[i-1] if i else 0:ends[i]]
                delta=len(p['wires'])-orig_lens[i]
                assert delta>0
                for a,y in zip(p['targets'],old,strict=True):
                    assert y[0]==i and a[1]==y[2] and a[0]==y[1]+delta
                    for pointer,prior in zip(a[2:],y[3:],strict=True):
                        assert pointer<width+a[0]
                        if prior<width:
                            assert prior==pointer
                            continue
                        saved_type=base_types[base_ids[starts[i]+prior-width]]
                        actual_type=base64.b64decode(p['wires'][pointer-width],validate=True)[0]
                        assert saved_type==actual_type
                        # The diagram precedes the memory. Its object pointers
                        # keep their addresses when only memory is extended.
                        before_memory=kind=='inventory' and menu['classes'][saved_type] in ('draw.node','draw.edge','draw.group')
                        assert pointer==prior+(0 if before_memory else delta),(i,kind,prior,pointer,delta,row['calls'])
                    gold.append([len(ids),*a])
                for value in p['wires']:
                    symbol=base64.b64decode(value,validate=True)
                    wires.append(vocab.setdefault(symbol,len(vocab)))
                counts[kind]+=1
                for tag in ('resolve','pick','correct'):
                    if 'tool.dialog-'+tag in row['calls'].split():counts[tag]+=1
                ids.append(i)
                lens.append(len(p['wires']))
    assert seen==target.keys() and len(ids)==4882
    arrays=dict(sizes=np.array([len(x)//12 for x in vocab],np.int32),
                types=np.array([x[0] for x in vocab],np.uint8),wire=np.array(wires,np.int32),
                features=np.frombuffer(b''.join(x[1:] for x in vocab),dtype='<u4').reshape(-1,3),
                lens=np.array(lens,np.int32),gold=np.array(gold,np.int32),ids=np.array(ids,np.int32))
    measured=audit(arrays,menu,per_row=True)
    assert np.all(measured['clock']>=10) and np.all(measured['state']>100)
    assert np.array_equal(measured['clock'],np.array(depth)[:,0])
    assert np.array_equal(measured['state'],np.array(depth)[:,1])
    counts.update(matched=len(ids),texts=len({' '.join(row['text'].casefold().split()) for _,_,row in target.values()}),
                  decisions=len(gold),max_positions=max(lens),long=len(ids),max_wires=max(w for _,w in depth))
    report=dict(split='train',variant='twice',base=base['arrays']['wire.npz'],
        sources={p.name:sha(p/'edition.json') for p in (public,inv,data/'editor-board-histories-v1')},
        code={k:sha(Path(__file__).with_name(k)) for k in ('referent_source.py','referent_replay.mjs',
            'referent_data.py','growth_source.py','pair.mjs')},
        counts=counts,arrays={k:sha256(a.tobytes()).hexdigest() for k,a in arrays.items()})
    np.savez(folder/'supplement.npz',**arrays)
    (folder/'supplements.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts)


if __name__=='__main__':build()
