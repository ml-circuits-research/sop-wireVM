"""Matched current utterances in independent source histories, with no goal input to the model."""
import json
import numpy as np
from background import OUT,PLAN,HERE,sha
from acquisition import ORIGIN,ENTRY,corpus,load
from parents import HERE as PREVIOUS


def pair_indices(dialogues,indices):
    by_step = {}
    services = {}
    for n,turns in dialogues:
        at,call = next((j-1,c) for j,(_,c) in enumerate(turns) if c)
        if not at:
            continue
        i = 2*(1+int(sha(('step|'+n).encode()),16)%(at//2))
        services[n] = call[0][0]
        by_step.setdefault(i,[]).append((sha(('pair|'+n).encode()),n,turns[i][0]))
    pairs = []
    for i,items in sorted(by_step.items()):
        used = set()
        items.sort()
        for j,(_,name,text) in enumerate(items):
            if name in used:
                continue
            for k in range(j+1,len(items)):
                _,other,phrase = items[k]
                if (other not in used and text!=phrase and services[name]!=services[other]):
                    pairs.append((indices[name,i],indices[other,i]))
                    used.update((name,other))
                    break
    return np.array(pairs,np.int64)


def change(rows,values):
    result = rows.copy()
    at = np.count_nonzero(rows[:,:,1],axis=1)-1
    result[np.arange(len(rows)),at,1] = values
    return result


def inputs(split):
    meta = load(ENTRY/('social.json' if split=='soda' else split+'.json'))
    raw = ORIGIN/(split+'.npz')
    assert sha(raw.read_bytes())==meta['sha256']
    with np.load(raw,allow_pickle=False) as pack:
        points,series = pack['points'],pack['series']
    return points,series


def panel(split):
    pts,source = inputs(split)
    if split=='soda':
        return pts,dict(native=source[:,:,:2].copy()),dict(population=len(source))
    _,ds = corpus(split)
    keys,ix,steps,final = [],[],[],[]
    for d,(n,turns) in enumerate(ds):
        if not turns[-1][1]:
            final.append((0,source[d,len(turns)//2-1,1]))
        for i in range(0,len(turns),2):
            if source[d,i//2,2]:
                break
            keys.append((n,i))
            ix.append(d)
            steps.append(i//2+1)
    identity = sha(json.dumps(keys).encode())
    assert identity==load(PREVIOUS/(split+'.json'))['keys']
    rows = source[ix,:max(steps),:2].copy()
    rows[np.arange(rows.shape[1])[None,:]>=np.asarray(steps)[:,None]] = 0
    paired = pair_indices(ds,{k:j for j,k in enumerate(keys)})
    selected = paired.flatten()
    assert len(set(selected))==len(selected)
    assert len({keys[j][0] for j in selected})==len(selected)
    last = rows[np.arange(len(rows)),np.array(steps)-1,1]
    exchanged = change(rows[selected],last[paired[:,::-1].flatten()])
    if split=='train':
        name = OUT/'background.npy'
        background = load(HERE/'background.json')
        assert background['protocol']==PLAN and sha(name.read_bytes())==background['sha256']
        other = np.load(name,allow_pickle=False)
        ids = np.arange(len(other))
        assigned = np.arange(len(rows))
    else:
        other,isolated = inputs('soda')
        ids = isolated[:,0,1]
        assigned = selected
    order = sorted(range(len(ids)),key=lambda j:sha(('background|'+str(j)).encode()))
    replacement = ids[order[:len(assigned)]]
    assert len(replacement)==len(assigned)
    interleaved = change(rows[assigned],len(pts)+replacement)
    views = dict(native=rows,exchange=exchanged,background=interleaved)
    if split!='train':
        views['final'] = np.array(final,np.int32)[:,None,:]
    info = dict(population=len(rows),keys=identity,pairs=paired.tolist(),
                other=order[:len(assigned)],sizes={k:len(v) for k,v in views.items()})
    return np.concatenate((pts,other)),views,info
