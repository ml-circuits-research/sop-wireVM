"""Join both encodings to the published SOP transition digests before any fit."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import base64,csv,gzip,json
import numpy as np
from metrics import sha,read
from context_depth import audit
from train import source,DEST
from detour_source import folder,module,base

interleaved=module.parent/'editor-interleaved-v1'
slots=6027+2698+6011


def table(path,name):
    data=gzip.decompress((path/name).read_bytes())
    assert sha256(data).hexdigest()==read(path/'edition.json')['uncompressed_sha256'][name]
    return csv.DictReader(data.decode().splitlines())


def expected():
    edits=(base/'edits.jsonl').read_bytes().splitlines()
    records={}
    for t in table(module,'edits.csv.gz'):
        if int(t['wires'])<=100:continue
        key='edit',int(t['board']),int(t['ordinal'])
        line=edits[int(t['donor'])]
        assert sha256(line).hexdigest()==t['row_sha256']
        donor=json.loads(line)
        # The board manifest pins the whole donor row, including its turn.
        records[key]=(dict(t,turn=donor['turn']),donor)
    assert len(records)==2698
    assert read(interleaved/'edition.json')['source']==sha(folder/'sources.jsonl')
    cases={g['key']:g for g in map(json.loads,(folder/'sources.jsonl').open())}
    first=set()
    for t in table(interleaved,'turns.csv.gz'):
        if t['step']=='0':
            r=cases[t['recipe_sha256']]['group'][0]
            k=t['public_before_sha256'],r['text'],r['syntax']
            if k not in first:
                first.add(k)
                records['open',t['recipe_sha256']]=(t,r)
        if t['resume']!='1':continue
        key='resume',t['recipe_sha256']
        rec=cases[key[1]]
        assert int(t['origin'])==rec['point']
        records[key]=(t,rec['group'][rec['point']])
    assert len(records)==slots
    return records


class Pack:
    def __init__(self,catalog):
        self.vocab=catalog.copy()
        self.labels=[];self.wires=[];self.depths=[];self.lengths=[]
        self.unique=set()
        self.by_op=Counter()
    def append(self,row,menu):
        chains=row['wires']
        prior,wires,length=row['metrics'][:3]
        assert len(chains)==length<=menu['positions']
        self.depths.append((prior,wires))
        table=[]
        for sig in chains:
            symbol=base64.b64decode(sig,validate=True)
            assert (len(symbol)-1)%12==0
            table.append(self.vocab.setdefault(symbol,len(self.vocab)))
        choices=row['targets']
        assert len(choices)>=2 and choices[-1][:2]==[length-1,0]
        self.unique.add(tuple(table[:choices[0][0]+1]))
        self.by_op[menu['ops'][choices[0][1]]]+=1
        self.wires.extend(table)
        for decision in choices:
            assert max(decision[2:])<len(menu['public'])+decision[0]
            self.labels.append([len(self.lengths),*decision])
        self.lengths.append(length)
    def save(self,kind,menu,original,cohort):
        assert len(self.depths)==slots
        a=dict(sizes=np.array([len(x)//12 for x in self.vocab],np.int32),
            types=np.array([x[0] for x in self.vocab],np.uint8),wire=np.array(self.wires,np.int32),
            features=np.frombuffer(b''.join(x[1:] for x in self.vocab),dtype='<u4').reshape(-1,3),
            lens=np.array(self.lengths,np.int32),gold=np.array(self.labels,np.int32))
        m=audit(a,menu,per_row=True)
        assert np.array_equal(m['state'],np.array(self.depths)[:,1])
        assert np.array_equal(m['clock'],np.array(self.depths)[:,0])
        size=int(((m['clock']>=10)&(m['state']>100)).sum())
        assert size==(slots if kind=='mixed' else 0)
        spec=dict(arm=kind,split='train',base=original,cohort=cohort,
            source={p.name:sha(p/'edition.json') for p in (module,interleaved)},
            code={n:sha(Path(__file__).with_name(n)) for n in ('detour_bank.py','detours.mjs','detour_pack.mjs',
                'detour_source.py','detour_data.py','detour_openers.mjs','pair.mjs')},
            slots=slots,long=size,unique_inputs=len(self.unique),max_positions=max(self.lengths),
            decisions=len(self.labels),first_operation=self.by_op,
            arrays={k:sha256(x.tobytes()).hexdigest() for k,x in a.items()})
        dest=folder/kind
        dest.mkdir(exist_ok=True)
        np.savez(dest/'supplement.npz',**a)
        (dest/'supplements.json').write_text(json.dumps(spec,indent=2)+'\n')
        print(kind,slots,size,len(self.unique),self.by_op)


def main():
    info,menu=source('typed')
    vocab={}
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as data:
        start=0
        width=len(menu['public'])+1
        features=data['features']
        for kind,n in zip(data['types'][:width],data['sizes'][:width],strict=True):
            symbol=bytes([kind])+features[start:start+n].astype('<u4').tobytes()
            vocab[symbol]=len(vocab)
            start+=n
    assert len(vocab)==width
    enc={k:Pack(vocab) for k in ('old','mixed')}
    assignments=expected()
    cohort=sha256()
    paths=[folder/f'{kind}-{k}.jsonl' for kind in ('bank','open') for k in range(6)]
    for path in paths:
        part=int(path.stem.split('-')[-1])
        with path.open() as f:
            for line in f:
                row=json.loads(line)
                t,r=assignments.pop(tuple(row['key']))
                assert r['split']=='train' and int(t['board'])%6==part
                assert all(r[k]==row[k]==t[k] for k in ('source','session','turn'))
                assert all(sha256(r[k].encode()).hexdigest()==row[k] for k in ('text','syntax'))
                m=row['mixed']['metrics']
                assert m[:3]==[int(t[k]) for k in ('prior_turns','wires','positions')]
                assert m[3:5]==[t[k] for k in ('public_before_sha256','public_after_sha256')]
                if t.get('response_sha256'):assert m[5]==t['response_sha256']==row['old']['metrics'][5]
                for a,b in zip(row['old']['targets'],row['mixed']['targets'],strict=True):
                    assert a[1]==b[1] and a[0]-row['old']['metrics'][2]==b[0]-m[2]
                for k,v in enc.items():v.append(row[k],menu)
                cohort.update(json.dumps(row['key']).encode()+b'\n')
    assert not assignments
    for k,v in enc.items():v.save(k,menu,info['arrays']['wire.npz'],cohort.hexdigest())


if __name__=='__main__':main()
