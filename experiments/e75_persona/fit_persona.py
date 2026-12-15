"""Learn a field-specific eligibility score without modifying the action ranker."""
from collections import Counter
import csv,io,json,sys
import numpy as np
from sample_persona import P,WORK,digest,published,publish
from train_ground import restore,pack,DELTA
from ground_data import read_data,graphs
from experiments.e60_intents.train import rows
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import persona_support as tool, dialogue

PRIOR='53648d246ae219d2eb2700446a1eff954e85c558f02920220ff054ca9c62f6b8'
with (dialogue.ROOT/'worlds/dialogue/persona.csv').open() as f:
    LABELS = ['other']+sorted('self-'+r['field'] for r in csv.DictReader(f))
PATH = P/'persona.npz'


def samples(split,gs):
    for uid,r,label,circuits in rows('train' if split=='train' else 'val'):
        if circuits:
            yield 'clinc',uid,label if label.startswith('self-') else 'other',circuits[-1]
    for r in published('toolVSS/persona-e56-v1',PRIOR):
        if r['act'] not in ('self-body','self-feelings'):
            continue
        s = multiline(r['input'])
        if (int(digest(s.encode())[:8],16)%5==0)==(split=='calibration'):
            yield 'e56',r['id']+'-'+r['turn'],r['act'],s
    for i,r in enumerate(read_data(split)):
        if gs[r['text']]:
            yield 'e73',i,'other',gs[r['text']]


def encode(split,gs,exclude=()):
    batch,source = [],[]
    for name,uid,label,g in samples(split,gs):
        x = tool.encode(parse(g))
        if not len(x) or x.tobytes() in exclude:
            continue
        batch.append((x,LABELS.index(label)))
        source.append([name,uid,label,digest(g.encode())])
    domain = 'toolVSS/persona-e75-'+split+'-v1'
    info = dict(n=len(batch),label=Counter(r[2] for r in source),source=Counter(r[0] for r in source),
                domain=domain,sha=publish(domain,['source','key','target','graph_sha'],source))
    return batch,info


def fit(batch):
    import torch
    torch.manual_seed(75001)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    tokens,count = np.unique(np.concatenate([x for x,_ in batch]),return_counts=True)
    vocab = tokens[count>=2]
    ids,starts,y = [],[],[]
    for x,label in batch:
        idx = np.searchsorted(vocab,x).clip(max=len(vocab)-1)
        starts.append(len(ids))
        ids.extend(idx[vocab[idx]==x].tolist())
        y.append(label)
    ids,starts,y = map(torch.tensor,(ids,starts,y))
    coef = torch.zeros((len(vocab),len(LABELS)),dtype=torch.float64,requires_grad=True)
    bias = torch.zeros(len(LABELS),dtype=torch.float64,requires_grad=True)
    optim = torch.optim.LBFGS([coef,bias],max_iter=100,line_search_fn='strong_wolfe')
    def closure():
        optim.zero_grad()
        z = torch.nn.functional.embedding_bag(ids,coef,starts,mode='sum')+bias
        loss = torch.nn.functional.cross_entropy(z,y,reduction='sum')+0.5*coef.square().sum()
        loss.backward()
        return loss
    optim.step(closure)
    return dict(persona_vocabulary=vocab,persona_coef=coef.detach().numpy().astype(np.float16),
                persona_bias=bias.detach().numpy(),persona_labels=np.asarray(LABELS))


def calibrate(model,dev):
    prob = np.stack([tool.distribution(model,x) for x,_ in dev])
    y = np.array([i for _,i in dev])
    winner = prob[:,1:].argmax(axis=1)+1
    limits,report = [2.],{}
    for i,label in enumerate(LABELS[1:],1):
        at = np.flatnonzero(winner==i)
        at = at[np.argsort(-prob[at,i],kind='stable')]
        n = int((y==i).sum())
        cut = 2.
        if np.any(y[at]==i):
            # F0.5 = 5 TP / (number of true labels + 4 times number selected).
            end = np.flatnonzero(np.r_[np.diff(prob[at,i])!=0,True])
            tp = (y[at]==i).cumsum()[end]
            ix = int((5*tp/(n+4*(end+1))).argmax())
            cut = float(prob[at[end[ix]],i])
        accept = (winner==i)&(prob[:,i]>=cut)
        report[label] = dict(n=n,correct=int((accept&(y==i)).sum()),false=int((accept&(y!=i)).sum()),threshold=cut)
        limits.append(cut)
    model['persona_cut'] = np.array(limits)
    return report


def archive():
    restore()
    receipt = json.loads((P/'training.json').read_text())
    assert receipt['delta_sha']==digest(PATH.read_bytes())
    with np.load(DELTA,allow_pickle=False) as old,np.load(PATH,allow_pickle=False) as params:
        result = pack({**old,**params},'E75')
    assert digest(result)==receipt['sha']
    WORK.mkdir(exist_ok=True,parents=True)
    (WORK/'toolVSS-e75.zip').write_bytes(result)
    return result


def main():
    gs = graphs()
    train,info = encode('train',gs)
    dev,val = encode('calibration',gs,{x.tobytes() for x,_ in train})
    params = fit(train)
    report = calibrate(params,dev)
    np.savez_compressed(PATH,**params)
    with np.load(DELTA,allow_pickle=False) as old:
        result = pack({**old,**params},'E75')
    summary = dict(train=info,calibration=val,fit=report,vocab=len(params['persona_vocabulary']),
                   delta_sha=digest(PATH.read_bytes()),delta=PATH.stat().st_size,bytes=len(result),sha=digest(result))
    dst = P/'training.json'
    if dst.exists():
        assert json.loads(dst.read_text())==summary
    dst.write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    if '--fit' in sys.argv:
        main()
    archive()
