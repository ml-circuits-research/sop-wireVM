"""Assemble the three trainers' common stream from immutable training-only overlays."""
import multiprocessing
from training import *
from wirevm.tools.editor import perception

OUT=Path(os.environ['DR'])/'varied'
DEST=HERE/'varied'
COLS=[*HEADER,'input','example']


def batches():
    boards=reordered_connections()
    variants=defaultdict(lambda:defaultdict(dict))
    for alt in alternatives():
        edits=variants[alt['source'],alt['session']][int(alt['variant'])]
        i=int(alt['turn'])
        assert i not in edits
        edits[i]=alt
    batch=[]
    for ep in episodes():
        r=ep[0]
        versions=variants.pop((r['source'],r['session']),{})
        if r['split']=='train':
            if r['source']=='studio-connections':
                for n,changes in versions.items():
                    _,versions[n]=rebind(ep,changes,{r['session']:boards[r['session']]})
                ep,_=rebind(ep,None,boards)
        else:
            assert not versions and r['split']=='dev'
        batch.append((ep,versions))
        if len(batch)>=256:
            yield batch
            batch=[]
    assert not variants and not boards
    if batch:yield batch


def render_batch(batch):
    stream=io.StringIO(newline='')
    writer=csv.writer(stream,lineterminator='\n')
    counts=Counter()
    for ep,variants in batch:
        for row in ep:
            # Expose all constituent evidence before the model sees a new request.
            turn=parse(row['input'])[0].get('index')
            incoming=single(perception(row['syntax'],int(turn),literal_parts=True))
            writer.writerow([*(row[k] for k in HEADER),incoming,'base'])
            counts[row['split']]+=1
        for n,edits in sorted(variants.items()):
            for i,row in enumerate(rerender(ep,edits)):
                label='alternative' if i in edits else 'context'
                writer.writerow([*(row[k] for k in HEADER),row['input'],label])
                counts[label]+=1
    body=stream.getvalue().encode()
    assert body.count(b'\n')==sum(counts.values())
    return counts,body


def build():
    assert V2 and WORK.name=='next'
    DEST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    totals=Counter()
    stamp=sha256()
    tmp=OUT/'stream.partial'
    with gzip.open(tmp,'wb',compresslevel=1) as cache, multiprocessing.get_context('fork').Pool(10) as workers:
        for i,(counts,body) in enumerate(workers.imap(render_batch,batches())):
            totals.update(counts)
            cache.write(body)
            stamp.update(body)
            if i%150==0:print(i,totals,flush=True)
    proof=json.loads(INDEX.with_name('verified.json').read_text())
    assert proof['index']==sha256(INDEX.read_bytes()).hexdigest()
    spec=specification()
    assert totals['train']==spec['counts']['train.turns'] and totals['dev']==spec['counts']['dev.turns']
    assert totals['alternative']==proof['executions']['altered_turns']
    assert totals['alternative']+totals['context']==proof['executions']['all_turns_with_context']
    source=json.loads((SPEC.parent/'comparison'/'connection-order.json').read_text())
    spec['training']={'base_digest':fingerprint(),'wording_index':proof['index'],
                      'connection_manifest':source['manifest'],'literal_parts':True,
                      'rows':dict(totals),'stream':stamp.hexdigest(),'columns':COLS}
    spec['counts']['train.turns']+=totals['alternative']
    tmp.replace(OUT/'stream.csv.gz')
    (DEST/'dataset.json').write_text(json.dumps(spec,indent=2,sort_keys=True)+'\n')
    print('supervised',spec['counts']['train.turns'],spec['training'],flush=True)


if __name__=='__main__':build()
