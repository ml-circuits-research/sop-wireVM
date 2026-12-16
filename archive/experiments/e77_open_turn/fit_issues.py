"""Fit a rank-one decision per candidate, apply the same reference contract in both comparisons."""
from collections import Counter
import io,json,sys
import numpy as np
from issue_data import BASE,WORK,load,syntax,textdata,digest
from train_ground import fit,calibrate,restore,pack,DELTA
from score_moves import networks
from wirevm.tools.choice_reference import candidates,Resolver

ARMS = ('parent','literal','learned','without_net','available')


def records(split,graphs,network):
    dataset = load(split)
    frames = load(split+'-frames')
    pairs = []
    # Total fit weight of the two sources is approximately equal.
    # Replication below changes the loss only, never the counts or validation.
    for r in dataset+frames:
        circuits = [graphs[t] for t in textdata.sentences(r['utterance'])]
        names = r.get('choices','Aster|Zinnia').split('|')
        prior = r.get('previous','REQUEST').split('+')
        for idx,(feat,_,_) in enumerate(candidates(circuits,names,prior,network)):
            pairs.append((feat,idx==int(r['target'])))
    return pairs,len(frames)*2


def params(arm,weights=None,cut=0):
    weights = weights or {}
    return dict(issue_features=np.asarray(list(weights),dtype=str),
                issue_weights=np.asarray(list(weights.values())),issue_cut=np.asarray(cut),
                issue_literal=np.asarray(arm=='literal'))


def fit_one(arm,graphs):
    net = networks()[1] if arm=='learned' else None
    rows,n = records('train',graphs,net)
    counts = Counter(k for feats,_ in rows for k in feats)
    repetitions = round((len(rows)-n)/n)
    features = [({k:v for k,v in f.items() if counts[k]>=2},y) for f,y in rows]
    weights = fit(features[:-n]+features[-n:]*repetitions)
    dev = calibrate(weights,records('dev',graphs,net)[0])
    fn = BASE/(arm+'.npz')
    np.savez_compressed(fn,**params(arm,weights,dev['cut']))
    return dict(pairs=len(rows),repetitions=repetitions,positive=sum(t for _,t in rows),features=len(weights),
                calibration=dev,sha=digest(fn.read_bytes()))


def policy(arm):
    if arm=='available':
        return {**policy('learned'),'issue_require_available':np.array(True)}
    if arm=='literal':
        return params(arm)
    file = BASE/(arm+'.npz')
    meta = json.loads((BASE/'training.json').read_text())
    assert digest(file.read_bytes())==meta[arm]['sha']
    with np.load(file,allow_pickle=False) as archive:
        p = dict(archive)
    if arm=='learned':
        p.update({'issue_net_'+k:v for k,v in networks()[1].items()})
    return p


def bundle(arm):
    if arm=='parent':
        return restore()
    with np.load(DELTA,allow_pickle=False) as archive:
        return pack({**dict(archive),**policy(arm)},'E77-'+arm)


def build_all(train=False):
    if train:
        gs=syntax()
        stats={arm:fit_one(arm,gs) for arm in ARMS[2:4]}
        (BASE/'training.json').write_text(json.dumps(stats,indent=2)+'\n')
        print(stats,flush=True)
    builds={}
    for arm in ARMS:
        data=bundle(arm)
        builds[arm]=dict(sha=digest(data),bytes=len(data))
        (WORK/(arm+'.zip')).write_bytes(data)
    if train:
        (BASE/'bundles.json').write_text(json.dumps(builds,indent=2)+'\n')
    assert builds==json.loads((BASE/'bundles.json').read_text())


if __name__=='__main__':
    build_all('--fit' in sys.argv)
