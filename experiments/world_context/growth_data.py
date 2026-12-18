"""Release all replayed introductions. Bind only matched short slots in the trial."""
from collections import Counter
from pathlib import Path
import base64,csv,gzip,io,json
from hashlib import sha256
import numpy as np
from context_depth import audit
from growth_source import ROOT,folder,read,sha,public,source,DEST,available


def write_table(directory,name,header,rows):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(header)
    writer.writerows(rows)
    data=stream.getvalue().encode()
    with gzip.GzipFile(filename=str(directory/name),mode='wb',mtime=0) as f:
        f.write(data)
    return sha256(data).hexdigest()


def build():
    join=read(folder/'join.json')
    assert join['source']==sha(public/'edition.json')
    base,menu=source('typed')
    _,allowed=available()
    width=len(menu['public'])
    vocab={}
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as data:
        labels=data['gold']
        ends=np.flatnonzero(labels[:,2]==0)+1
        start=0
        features=data['features']
        for kind,size in zip(data['types'][:width+1],data['sizes'][:width+1],strict=True):
            key=bytes([kind])+features[start:start+size].astype('<u4').tobytes()
            vocab[key]=len(vocab)
            start+=size
    assert len(vocab)==width+1
    donors={(r['source'],r['session']):r for r in map(json.loads,(ROOT/'donors.jsonl').read_bytes().splitlines())}
    pool={}
    for k in range(12):
        with (folder/f'trace-{k}.jsonl').open() as f:
            for line in f:
                records=json.loads(line)
                h=records[0]['h']
                assert h not in pool and h%12==k
                pool[h]=records
    assert len(pool)==2048
    table=[];bindings=[];unique={};lens=[];gold=[];wire=[];slots=[]
    stats=Counter()
    for h in range(len(pool)):
        group=pool[h]
        for t,(r,(src,sid,end)) in enumerate(zip(group,join['seq'][str(h)],strict=True)):
            assert (h,t,src,sid)==(r['h'],r['t'],r['src'],r['sid'])
            assert t==0 or r['before']==group[t-1]['after']
            key=(src,sid)
            d=donors[key]
            record=(src,sid,d['text'],d['syntax'],r['calls'],r['response'])
            assert unique.setdefault(key,record)==record and d['split']=='train'
            table.append([h,t,src,sid,r['size'],r['before'],r['after']])
            for flag,yes in [('ten_prior',t>=10),('over_100',r['size']>100),('both',t>=10 and r['size']>100)]:
                stats[flag]+=int(yes)
            assigned=join['mapped'].get(str(h),{}).get(str(t))
            if not assigned:
                assert 'slot' not in r
                continue
            i,base_row=assigned
            assert r['slot']==i and i in allowed and r['origin']==[base_row['source'],base_row['session']]
            assert t>0 and r['growth']>r['base'] and r['base']<=100
            old=labels[ends[i-1] if i else 0:ends[i]]
            packed=r['packed']
            length=len(packed['wires'])
            assert length<=menu['positions']
            for a,y in zip(packed['targets'],old,strict=True):
                assert a[1]==y[2] and a[0]==y[1]+r['growth']-r['base']
                for pointer,prior in zip(a[2:],y[3:],strict=True):
                    assert pointer==prior+(0 if prior<width else r['growth']-r['base'])
                    assert pointer<width+a[0]
                gold.append([len(lens),*a])
            for value in packed['wires']:
                symbol=base64.b64decode(value,validate=True)
                wire.append(vocab.setdefault(symbol,len(vocab)))
            bindings.append([len(lens),i,*r['origin'],h,t,r['base'],r['growth'],length])
            slots.append(i)
            lens.append(length)
        assert group[-1]['after']==end
    assert len(set(slots))==len(slots)==sum(map(len,join['mapped'].values()))
    arrays=dict(sizes=np.array([len(x)//12 for x in vocab],np.int32),
                types=np.array([x[0] for x in vocab],np.uint8),wire=np.array(wire,np.int32),
                features=np.frombuffer(b''.join(x[1:] for x in vocab),dtype='<u4').reshape(-1,3),
                lens=np.array(lens,np.int32),gold=np.array(gold,np.int32),ids=np.array(slots,np.int32))
    measured=audit(arrays,menu,per_row=True)
    assert np.array_equal(measured['clock'],[r[5] for r in bindings])
    assert np.array_equal(measured['state'],[r[7] for r in bindings])
    assert np.array_equal(measured['claims'],measured['clock'])
    long=(measured['state']>100)&(measured['clock']>=10)
    stats.update(histories=len(pool),steps=len(table),texts=len(unique),matched=len(slots),
                 matched_histories=len({r[4] for r in bindings}),matched_sources=len({tuple(r[2:4]) for r in bindings}),
                 matched_texts=len({(pool[r[4]][r[5]]['src'],pool[r[4]][r[5]]['sid']) for r in bindings}),
                 matched_ten_prior=int((measured['clock']>=10).sum()),matched_over_100=int((measured['state']>100).sum()),
                 matched_both=int(long.sum()),matched_board=int((measured['nodes']>0).sum()),
                 matched_max_length=max(lens))
    dest=folder/'editor-history-steps-v1'
    dest.mkdir(exist_ok=True)
    index={
        'requests.csv.gz':write_table(dest,'requests.csv.gz',('source','session','text','syntax','calls','response'),unique.values()),
        'histories.csv.gz':write_table(dest,'histories.csv.gz',('history','turn','source','session','wires','before_sha256','after_sha256'),table),
        'matched.csv.gz':write_table(dest,'matched.csv.gz',('index','row','source','session','history','turn','original_wires','growth_wires','positions'),bindings)}
    report=dict(split='train',variant='twice',base=base['arrays']['wire.npz'],
        sources=dict(prefixes=join['source'],donors=join['donors'],steps=sha(public.parent/'editor-multipart-steps-v1/edition.json')),
        code={k:sha(Path(__file__).with_name(k)) for k in ('growth_source.py','growth_replay.mjs','growth_data.py','pair.mjs')},
        counts=stats,uncompressed_sha256=index,arrays={k:sha256(a.tobytes()).hexdigest() for k,a in arrays.items()})
    np.savez(folder/'supplement.npz',**arrays)
    for path in [folder/'supplements.json',dest/'edition.json']:
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(stats)


if __name__=='__main__':
    build()
