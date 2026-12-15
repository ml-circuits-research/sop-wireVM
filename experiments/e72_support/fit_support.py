"""Fit one question and one field-support classifier. Never read test outcomes."""
from collections import Counter
import hashlib,io,json,os,zipfile
from pathlib import Path
import numpy as np
from bootstrap import published
from scenarios import TRAIN_SHA,ROOT,WORK,OWNERS,VALUES,data,readings,multiline
from wirevm import parse
from wirevm.tools import dialogue,source_match
from wirevm.tools.ontology import NounGraph
from experiments.e66_reactions.assemble_reactions import build
from experiments.e37_planning.export import publish


def digest(b):
    return hashlib.sha256(b).hexdigest()


def knowledge():
    graph = NounGraph()
    people = {'wn31.n.00007846'}
    assert graph.labels[next(iter(people))].casefold()=='person'
    while True:
        n = len(people)
        people.update(key for key,edges in graph.links.items() if people.intersection(edges.get('isA',())))
        if n==len(people):
            break
    senses = {w:ids&people for w,ids in graph.senses.items() if w.isalpha() and ids&people}
    folder = Path(os.environ.get('E71','../external-data/wirevm/e71'))/'dist'
    hashes = json.loads((ROOT.parent/'e71_brain_similarity/calibration.json').read_text())['assets']
    for name,h in hashes.items():
        assert digest((folder/name).read_bytes())==h
    table = np.load(folder/'vec128.f16.npy')
    vocab = json.loads((folder/'vocab.json').read_text())
    index = {w:i for i,w in enumerate(vocab)}
    words = sorted(senses)
    vectors = np.zeros((len(words),128),np.float16)
    for j,w in enumerate(words):
        if w in index:
            vectors[j] = table[index[w]]
    return dict(source_words=np.asarray(words),source_points=vectors,
                source_senses=np.asarray([' '.join(sorted(senses[w])) for w in words]))


def fit(samples):
    # Full deterministic Newton steps with backtracking on the penalized likelihood.
    vocab = sorted({k for feats,y in samples for k in feats})
    x = np.array([[feats.get(k,0.) for k in vocab] for feats,_ in samples],float)
    y = np.array([label for _,label in samples],float)
    weight = np.where(y,0.5/y.sum(),0.5/(1-y).sum())*len(y)
    beta = np.zeros(len(vocab))
    loss = lambda b: np.logaddexp(0.,(1.-2*y)*(x@b))@weight+.5*(b@b)
    for _ in range(60):
        prob = 1/(1+np.exp(-np.clip(x@beta,-40,40)))
        hess = (x.T*(prob*(1-prob)*weight))@x+np.eye(len(vocab))
        grad = x.T@(weight*(prob-y))+beta
        step = np.linalg.solve(hess,grad)
        if np.max(abs(step))<1e-8:
            break
        rate = 1.
        while loss(beta-rate*step)>loss(beta) and rate>1e-8:
            rate /= 2
        beta -= rate*step
    return dict(zip(vocab,beta.tolist(),strict=True))


def calibrate(weights,records):
    scores = np.array([source_match.score(weights,feats) for feats,_ in records])
    truth = np.array([bool(y) for _,y in records])
    unique = np.unique(scores)
    # Midpoints make the decision independent of the last floating-point bit.
    cuts = np.r_[unique[0]-1,(unique[:-1]+unique[1:])/2,unique[-1]+1]
    pos = np.sort(scores[truth])
    neg = np.sort(scores[~truth])
    tp = len(pos)-np.searchsorted(pos,cuts)
    fp = len(neg)-np.searchsorted(neg,cuts)
    idx = max(range(len(cuts)),key=lambda i:(tp[i]*len(neg)-fp[i]*len(pos),-fp[i],-abs(cuts[i])))
    return dict(cut=float(cuts[idx]),true_accept=int(tp[idx]),false_accept=int(fp[idx]),
                positive=len(pos),negative=len(neg))


def records(split,graphs):
    questions,claims,seen = [],[],set()
    stats = Counter()
    def add(graph,text,kind,field,who,positive,source):
        if not graph or text in seen:
            return
        seen.add(text)
        wires = parse(graph)
        turn = dialogue.turn(wires,0,'user')[0]
        stats[source+'_'+kind] += 1
        if kind=='question':
            q = source_match.request_candidate(wires,turn)
            if q and q[0][0]==who:
                questions.append((text,field,q[0],q[1],positive))
            else:
                stats['missing_request_candidate'] += 1
        else:
            c = source_match.projected_claim(wires,turn)
            if c and c['positive'] and positive and c['owner']==who and c['field']==field:
                claims.append((text,field,c))
            elif positive:
                stats['missing_positive_claim'] += 1
            elif c and c['positive']:
                stats['unexpected_positive_claim'] += 1
            else:
                stats['excluded_by_contract'] += 1
    for r in data(split):
        good = r['kind'] in ('identity','direct','reverse','correction','aside')
        add(graphs[r['text']],r['text'],r['task'],r['field'],OWNERS[int(r['owner'])],good,'simulator')
    if split=='train':
        for r in published('dialogue-memory-e38-v2',TRAIN_SHA):
            graph = multiline(r['syntax'])
            wires = parse(graph)
            turn = dialogue.turn(wires,0,'user')[0]
            # E38 supplies established properties, outside the new role sets.
            prop = [p for w in wires if (p:=source_match.session.possessive(w,turn))]
            claim = source_match.session.claim(wires,turn)
            if claim and claim['value'] in VALUES['calibration']+VALUES['test']:
                stats['excluded_name_overlap'] += 1
                continue
            if len(prop)==1:
                add(graph,r['prompt'],'question' if r['task']=='question' else 'fact',
                    prop[0][1],prop[0][0],True,'e38')
    return questions,claims,stats


def pairs(questions,claims,matcher):
    # No test labels, property tables or response text go into a feature.
    rng = np.random.default_rng(72001)
    trace = []
    samples = []
    for question,field,query,_,valid in questions:
        if not valid:
            continue
        buckets = [[],[],[]]
        for text,stored,c in claims:
            owner = c['owner']==query[0]
            if field!=stored and not owner:
                continue
            bucket = 0 if field==stored and owner else 1 if owner else 2
            buckets[bucket].append((text,c))
        for b,options in enumerate(buckets):
            indices = rng.choice(len(options),size=min(len(options),12 if b==1 else 4),replace=False)
            for idx in indices:
                statement,c = options[int(idx)]
                features = matcher.features(query,c)
                samples.append((features,b==0))
                trace.append([question,statement,['support','other_field','other_owner'][b]])
    return samples,trace


def pack(params):
    parent = build('e63')
    with zipfile.ZipFile(io.BytesIO(parent)) as src:
        files = {name:src.read(name) for name in src.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as original:
        payload = io.BytesIO()
        np.savez_compressed(payload,**dict(original),**params)
    files['acts.npz'] = payload.getvalue()
    meta = json.loads(files['manifest.json'])
    meta['sha256']['acts.npz'] = digest(files['acts.npz'])
    meta['source_experiment'] = 'E72'
    files['manifest.json'] = json.dumps(meta,sort_keys=True).encode()
    result = io.BytesIO()
    with zipfile.ZipFile(result,'w') as archive:
        for name,b in files.items():
            archive.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_DEFLATED)
    return parent,result.getvalue()


def main():
    values = knowledge()
    for task in ('request','match'):
        values.update({'source_'+task+'_keys':np.array([],dtype=str),
                       'source_'+task+'_weights':np.array([]),'source_'+task+'_cut':np.array([0.])})
    index = source_match.Support(values)
    graphs = readings()
    output = dict(people=len(index.index),neighborhoods=int(index.vectors.any(axis=1).sum()))
    rows = {}
    for split in ['train','calibration']:
        queries,claims,stats = records(split,graphs)
        matches,trace = pairs(queries,claims,index)
        rows[split] = dict(request=[(f,label) for _,_,_,f,label in queries],match=matches)
        domain = 'toolVSS/support-pairs-'+split+('-v2' if split=='train' else '-v1')
        output[split] = dict(questions=len(queries),claims=len(claims),pairs=len(matches),
            counts=stats,domain=domain,sha=publish(domain,['question','statement','label'],trace))
    for task in ('request','match'):
        coefficients = fit(rows['train'][task])
        info = calibrate(coefficients,rows['calibration'][task])
        output[task] = dict(coefficients=coefficients,calibration=info)
        values.update({'source_'+task+'_keys':np.array(list(coefficients)),
                       'source_'+task+'_weights':np.array(list(coefficients.values())),
                       'source_'+task+'_cut':np.array([info['cut']])})
    control,model = pack(values)
    output['archive'] = dict(parent_sha256=digest(control),sha256=digest(model),
                             parent_bytes=len(control),bytes=len(model))
    dest = ROOT/'fit.json'
    if dest.exists():
        assert json.loads(dest.read_text())==output
    else:
        dest.write_text(json.dumps(output,indent=2)+'\n')
    (WORK/'toolVSS-e72.zip').write_bytes(model)
    print(output['train'],output['calibration'],output['archive'])
    for name in ('request','match'):
        print(name,output[name]['calibration'])
    print(output['match']['coefficients'])


if __name__=='__main__':
    main()
