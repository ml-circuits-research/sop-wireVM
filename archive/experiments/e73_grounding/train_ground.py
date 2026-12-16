"""One E73 fit, with identity attributes learned from matched question pairs."""
from collections import Counter,defaultdict
from pathlib import Path
import io,json,sys,zipfile
import numpy as np
from ground_data import HERE,OUT,graphs,read_data,readings,PROPS,save
from fit_support import ROOT,digest,fit,calibrate,records,pairs,build
from wirevm import parse
from wirevm.tools import source_match,session,dialogue,toolvss,chat,routing
from wirevm.toolvss import ToolChat

DELTA = HERE/'grounding.npz'
BUNDLE = OUT/'toolVSS-e73.zip'


def pack(p,experiment='E73'):
    parent = build('e63')
    with zipfile.ZipFile(io.BytesIO(parent)) as z:
        files = {name:z.read(name) for name in z.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as old:
        params = dict(old)
    params.update(p)
    blob = io.BytesIO()
    np.savez_compressed(blob,**params)
    files['acts.npz'] = blob.getvalue()
    meta = json.loads(files['manifest.json'])
    meta['source_experiment'] = experiment
    meta['sha256']['acts.npz'] = digest(files['acts.npz'])
    files['manifest.json'] = json.dumps(meta,sort_keys=True).encode()
    result = io.BytesIO()
    with zipfile.ZipFile(result,'w') as z:
        for n,b in files.items():
            z.writestr(zipfile.ZipInfo(n),b,compress_type=zipfile.ZIP_DEFLATED)
    return result.getvalue()


def calibrated(weights,examples):
    y = [(source_match.score(weights,x),tag) for x,tag in examples]
    high = max(v for v,tag in y if not tag)
    above = [v for v,tag in y if tag and v>high]
    cut = (high+min(above))/2 if above else high+1
    return dict(cut=cut,positive=sum(int(t) for _,t in y),negative=sum(int(not t) for _,t in y),
                true_accept=len(above),false_accept=sum(int(not t and v>=cut) for v,t in y))


def fit_votes(p,inputs,gs,all_fields,facts):
    # Execute consult on real clauses. A vote for uncertainty requires both the
    # simulated lack of evidence and the machine's own observed unresolved state.
    bot = ToolChat(io.BytesIO(pack(p)))
    policy = bot.policy
    options = {int(k):v.copy() for k,v in zip(policy['contexts'],policy['votes'],strict=True)}
    scope = list(policy['names']).index('scope')
    trace = []
    seen = set()
    for r in inputs:
        field = r['field']
        # Same owner, different property on identity queries, same property otherwise.
        idx = all_fields.index(field)
        stored = all_fields[(idx+1)%len(all_fields)] if r['identity']=='1' else field
        source = facts[stored,r['owner']]
        question = r['text']
        history = {w.id:w for w in dialogue.turn(gs[source],0,'user')}
        vm = toolvss.begin(bot.kb,gs[question],2,history,machine=chat.ChatVM)
        head = next(iter(vm.wmem.values()))
        state = session.lookup(vm,head)
        if not state or not state.get('unresolved'):
            continue
        _,key = routing.evidence(vm)
        assert key>=0
        ref, = chat.take(vm,'consult',head.id)
        assert vm.wmem[ref].type=='dialog.missing'
        seen.add(key)
        if key not in options:
            options[key] = np.zeros_like(policy['votes'][0])
        options[key][scope] += 1
        trace.append([question,source,state['status'],key,'scope'])
    assert not seen.intersection(policy['contexts'].tolist())
    p['contexts'] = np.array(sorted(options),dtype=policy['contexts'].dtype)
    p['votes'] = np.stack([options[k] for k in sorted(options)])
    return save('votes','question source status context action'.split(),trace)


def train():
    from scenarios import data,roles
    all_fields = [role for role,_ in roles('train')]
    facts = {(r['field'],r['owner']):r['text'] for r in data('train') if r['kind']=='direct'}
    gs = {**readings(),**graphs()}
    inputs = {s:list(read_data(s)) for s in PROPS}
    with np.load(ROOT/'source.npz',allow_pickle=False) as original:
        p = {k:original[k] for k in original.files if k!='source_points'}
    p['source_points'] = np.empty((len(p['source_words']),0),np.float16)
    support = defaultdict(Counter)
    rows = {}
    metrics = {}
    for split in PROPS:
        queries,claims,_ = records(split,gs)
        items = {q:(feats,label) for q,_,_,feats,label in queries}
        for r in inputs[split]:
            wires = parse(gs[r['text']])
            head = dialogue.turn(wires,0,'user')[0]
            candidate = source_match.request_candidate(wires,head)
            if candidate:
                good = bool(int(r['identity']))
                sample = (candidate[1],good)
                assert items.setdefault(r['text'],sample)==sample
                if split=='train':
                    for key in source_match.projection(wires,head):
                        support[key][good] += 1
        if split=='train':
            p['source_projection'] = np.asarray(sorted(k for k,v in support.items() if v[True] and not v[False]))
        matches,trace = pairs(queries,claims,source_match.GroundedSupport(p))
        ref = json.loads((ROOT/'fit.json').read_text())[split]
        from bootstrap import published
        assert list(published(ref['domain'],ref['sha']))==[dict(zip(['question','statement','label'],r)) for r in trace]
        rows[split] = dict(request=list(items.values()),match=matches)
        metrics[split] = dict(questions=len(items),evidence=len(matches),sha=ref['sha'])
    metrics['projection'] = p['source_projection'].tolist()
    for key in ('request','match'):
        weights = fit(rows['train'][key])
        result = (calibrated if key=='match' else calibrate)(weights,rows['calibration'][key])
        prefix = 'source_'+key+'_'
        p[prefix+'weights'] = np.array(list(weights.values()))
        p[prefix+'keys'] = np.array(list(weights))
        p[prefix+'cut'] = np.asarray([result['cut']])
        metrics[key] = dict(result,weights=weights)
    metrics['votes'] = fit_votes(p,inputs['train'],gs,all_fields,facts)
    np.savez_compressed(DELTA,**p)
    model = pack(p)
    metrics['archive'] = dict(bytes=len(model),sha=digest(model),delta=DELTA.stat().st_size,
                              delta_sha=digest(DELTA.read_bytes()))
    result = HERE/'training.json'
    if result.exists():
        assert metrics==json.loads(result.read_text())
    result.write_text(json.dumps(metrics,indent=2)+'\n')
    print({k:{t:v for t,v in r.items() if t!='weights'} if isinstance(r,dict) else r for k,r in metrics.items()})


def restore():
    record = json.loads((HERE/'training.json').read_text())['archive']
    assert digest(DELTA.read_bytes())==record['delta_sha']
    with np.load(DELTA,allow_pickle=False) as p:
        b = pack(p)
    assert digest(b)==record['sha']
    OUT.mkdir(exist_ok=True,parents=True)
    BUNDLE.write_bytes(b)
    return b


if __name__=='__main__':
    if '--fit' in sys.argv:
        train()
    restore()
