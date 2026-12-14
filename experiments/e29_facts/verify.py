"""Check the shared batches on CPU without updating any weights."""
from learn import *
torch.set_num_threads(1)
manifest=json.loads((root/'sources.json').read_text())
vocab=json.loads((work/'vocab.json').read_text())
rows=data(manifest,vocab,reading.declared_schema())
print('loaded',len(rows),len(vocab),flush=True)
codec=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
total=0
for n,(ids,batch,t,last) in enumerate(batches(rows,1),1):
    act=batch[3][:,0]
    stop=act==codec.ids[a.TURN]
    assert int(stop.sum())==len(ids) and ((batch[2]+1<batch[0].shape[1])|stop).all()
    assert len(t)==len(ids) and (last%2==1).all()
    total+=int(((act!=codec.ids[a.SENT])&~stop).sum())
print(n,total,flush=True)
assert total==sum(v['targets'] for v in manifest.values())
