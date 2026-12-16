"""One paired evaluation. Numeric ledgers can be checked without reading any utterance."""
import argparse
import json
from pathlib import Path
import os
import numpy as np
from menu_audit import HERE, OUT, REVISION, source, sha, load
from evaluate import HEAD as PRIOR
from frame_score import rows_from
from score import stats
from outcomes import verified_reads
from prefixes import timeline
from wirevm.tools.argument_sources import LANGUAGE
from experiments.e37_planning.export import publish

ARMS = ('revisable','joint')
PAIRS = ((1,0),)
TYPES = ('answer','summary','implicit','quoted','quantity')
HEAD = tuple(('dialogue turn goal move transaction unseen domain base_full base_exact full exact '
              'possible reachable read routed added right').split())+TYPES


def verified(path,entry):
    raw = path.read_bytes()
    assert sha(raw)==entry['sha256']
    return json.loads(raw)


def ledger(split):
    schema,dialogs = source(split)
    domains = sorted({s['service_name'].rsplit('_',1)[0] for s in schema})
    service = {(n,i):old[0] for n,t in dialogs for i,_,_,old in timeline(t) if old}
    d = dict(dialogs)
    old = load(REVISION/'results.json')['results'][split]
    baseline = rows_from('revisable-state-'+split,old['manifest'],PRIOR)
    before = verified(Path(os.environ['U'])/(split+'.json'),load(REVISION/'frozen.json')['held'][split])
    picks = {tuple(r['key']):r for r in before}
    moves = verified(OUT/(split+'-moves.json'),load(HERE/'frozen.json')[split])
    delivered = verified(OUT/(split+'-deliver.json'),load(HERE/'deliveries.json')[split])
    answer = {(n,i):(free,routed) for n,i,free,routed in delivered}
    checks = verified_reads(split)
    assert checks.keys()==answer.keys()
    data = []
    for a,b in zip(baseline,moves,strict=True):
        key = n,i = tuple(b['key'])
        assert [n,i,b['move']]==[a['dialogue'],a['turn'],a['move']]
        r = dict.fromkeys(HEAD,0)
        r.update({k:a[k] for k in HEAD[:6]})
        r.update(domain=domains.index(service[key].rsplit('_',1)[0]),
                 base_full=a['free_full'],base_exact=a['free_exact'],possible=a['free_possible'],read=-1)
        if key in checks:
            r['read'] = checks.pop(key)
            spoken,routed = answer.pop(key)
            assert spoken==int(r['read']>=2) and routed==int(spoken and b['move']==0)
            r['routed'] = routed
        if b['move']>=2:
            prior = picks.pop(key)
            assert prior['method']==b['method'] and prior['free']==dict(values=b['base'],complete=b['full'])
            assert b['full']==bool(r['base_full'])
            call = d[n][i+1][1]
            correct = bool(call and list(call[0])==b['method'])
            assert correct==(r['move']==r['goal'])
            expected = call[1] if correct else {}
            assigned = {k:v['value'] for k,v in b['extra'].items()}
            assert not assigned.keys() & b['base'].keys()
            r['reachable'] = int(correct and all(v in prior['choices'][k] or assigned.get(k)==v
                                                  for k,v in expected.items()))
            r['full'] = int(b['complete'])
            r['exact'] = int(b['complete'] and correct and (b['base']|assigned)==expected)
            r['added'] = len(assigned)
            r['right'] = sum(v==expected.get(k) for k,v in assigned.items())
            for witness in b['extra'].values():
                assert -1<=witness['step']<=i
                r[witness['kind']]+=1
            assert r['base_exact']==int(b['full'] and correct and b['base']==expected)
        data.append(r)
    assert not checks and not answer and not picks
    return domains,data


def measure(rows,domains):
    x = {k:np.array([r[k] for r in rows]) for k in HEAD}
    ids,goal,move = x['dialogue'],x['goal'],x['move']
    local = goal>=2
    def pairs(first,second):
        return np.column_stack([x[first],x[second]]).astype(bool)
    good = pairs('base_exact','exact')
    full = pairs('base_full','full')
    reach = pairs('possible','reachable')
    assert np.all(~good | (full & reach)) and np.all(~reach | local[:,None])
    assert np.all(~full[:,0] | full[:,1])
    wrong = full & ~good
    all_ = goal>=0
    reports = dict(exact=(local,good),wrong=(all_,wrong),wrong_transaction=(all_,wrong & x['transaction'][:,None].astype(bool)),
                   reachable=(local,reach),net=(all_,good.astype(int)-wrong))
    result = stats(ids,{k:(s,v[:,:,None]) for k,(s,v) in reports.items()},ARMS,PAIRS)
    ds,ix = np.unique(ids,return_inverse=True)
    used = np.bincount(ix,weights=local)>0
    seq = np.ones((len(ds),2),bool)
    np.logical_and.at(seq,ix,np.where(local[:,None],good,(move==goal)[:,None]))
    result.update(stats(ds,dict(sequence=(used,seq[:,:,None])),ARMS,PAIRS))
    for name,z in [('exact',good),('wrong',wrong),('sequence',seq[used])]:
        result[name]['gained'] = int((z[:,1] & ~z[:,0]).sum())
        result[name]['lost'] = int((z[:,0] & ~z[:,1]).sum())
    result['residual'] = dict(movement=int((local & (move!=goal)).sum()),
        unsupported=((local & (move==goal))[:,None] & ~reach).sum(0).tolist(),selection=(reach & ~good).sum(0).tolist())
    def totals(mask):
        return dict(n=int(mask.sum()),exact=good[mask].sum(0).tolist(),wrong=wrong[mask].sum(0).tolist(),
                    added=int(x['added'][mask].sum()),right=int(x['right'][mask].sum()))
    result['sources'] = {k:totals(x[k]>0) for k in (*TYPES,'added')}
    result['domains'] = {k:totals(x['domain']==i) for i,k in enumerate(domains)}
    delivery = {}
    for label,mask in [('correct',x['read']==2),('wrong',x['read']==3),('unsolicited',x['read']==4)]:
        delivery[label] = [int(mask.sum()),int(x['routed'][mask].sum())]
    result['delivery'] = dict(n=int((x['read']>=0).sum()),requested=int(np.isin(x['read'],[1,2,3]).sum()),**delivery)
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==sha((HERE/'protocol.md').read_bytes())
    assert frozen['code']==sha((HERE.parents[1]/'wirevm/tools/argument_sources.py').read_bytes())
    assert frozen['language']==sha(LANGUAGE.read_bytes())==load(HERE/'sources.json')['language']
    report = dict(protocol=frozen['protocol'],arms=list(ARMS))
    for split in ('dev','test'):
        tag = 'argument-sources-'+split
        if check:
            saved = load(path)[split]
            domains = list(saved['domains'])
            digest = saved['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            domains,rows = ledger(split)
        result = measure(rows,domains)
        base = load(REVISION/'results.json')['results'][split]
        for k in ('exact','wrong','sequence'):
            assert result[k]['totals'][0]==base[k]['totals'][-1] and result[k]['n']==base[k]['n']
            print(split,k,result[k],flush=True)
        if not check:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
            assert rows_from(tag,digest,HEAD)==rows
        result['manifest'] = digest
        report[split] = result
    if check:
        assert load(path)==report
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
