"""Join both frozen runs to next-call targets. Publish only numeric, dialogue-keyed ledgers."""
import argparse
import json
import numpy as np

from partition import HERE, OUT, PLAN, sha, load, source, TEXT, TEXT_META
from prefixes import SPLITS
from freeze_transfer import HERE as ROLES, OUT as TRANSFER
from report_transfer import HEAD as PRIOR, read
from compare_addresses import HEAD as ADDRESS
from frame_score import rows_from
from score import stats
from experiments.e37_planning.export import publish
from wirevm.tools.discourse import contracts

ARMS = ('raw_parent','raw_auto','raw_choice','old_check','no_edits','choice')
PAIRS = ((5,4),(5,3),(2,0),(2,1))
FIELDS = tuple(f'{kind}_{result}' for kind in ('required','optional')
               for result in ('right','wrong_value','unsolicited','other_method'))
HEAD = tuple(('dialogue turn goal move transaction expanded retained matched auto_full auto_exact '
              'parent_kept chosen_full chosen_kept chosen_exact possible incompatible').split()) + FIELDS


def ledger(split):
    schema, rows = source(split)
    dialogs = dict(rows)
    methods = {c.name:c for c in contracts(schema)}
    previous = load(ROLES/'results.json')['results'][split]
    history = rows_from('role-transfer-'+split,previous['manifest'],PRIOR)
    direct = load(TEXT_META/'results.json')['results'][split]
    auto = rows_from('text-witnesses-'+split,direct['manifest'],ADDRESS)
    parent = read(TRANSFER/(split+'.json'),load(ROLES/'frozen.json')['held'][split]['sha256'])
    data = (TEXT/(split+'-addresses.json')).read_bytes()
    assert sha(data)==load(TEXT_META/'frozen.json')['held'][split]['sha256']
    quotes = {(n,i):qs for n,i,qs in json.loads(data)}
    frozen = {(n,i):(p,q,a) for n,i,p,q,a in load(OUT/(split+'.json'))}
    assert frozen.keys()==quotes.keys()==parent.keys()
    result = []
    for item,pointer in zip(history,auto,strict=True):
        assert all(item[k]==pointer[k] for k in HEAD[:5])
        assert item['expanded']==pointer['full'] and item['matched']==pointer['exact']
        row = dict.fromkeys(HEAD,0)
        row.update({k:item[k] for k in HEAD[:8]})
        row.update(auto_full=pointer['pf'],auto_exact=pointer['px'])
        result.append(row)
        n,i = key = item['dialogue'],item['turn']
        if key not in frozen:
            assert row['move']<2
            continue
        p = parent[key]
        c = methods[tuple(p['method'])]
        base,score,edits = frozen.pop(key)
        assert (base is not None)==bool(row['expanded'])==p['complete']
        assert edits is not None or score==0.
        row.update(parent_kept=int(base is not None and base>=.5),
                   chosen_full=int(edits is not None),chosen_kept=int(score>=.5))
        turns = dialogs[n]
        call = turns[i+1][1]
        same = bool(call and call[0]==c.name)
        assert same==(row['move']==row['goal'])
        expected = call[1] if same else {}
        values = p['values']
        assert row['matched']==int(same and p['complete'] and expected==values)
        # Diagnostic ceiling. An exact variant requires retaining every inherited value
        # and quoting each absent assignment. This test is never exposed to the model.
        compatible = same and values.items()<=expected.items()
        row['incompatible'] = int(same and not compatible)
        row['possible'] = int(compatible and set(p['holes'])<=expected.keys() and
                              all(quotes[key].get(k) and quotes[key][k][-1]==expected[k]
                                  for k in expected.keys()-values.keys()))
        if edits is None:
            continue
        assert not (values.keys() & edits.keys()) and set(p['holes'])<=edits.keys()
        assert set(c.required)<=values.keys()|edits.keys()<=set(c.required+c.optional)
        for k,ev in edits.items():
            assert ev==quotes[key][k]
            step,lo,hi,v = ev
            assert 0<=step<=i and 0<=lo<hi<=len(turns[step][0]) and turns[step][0][lo:hi]==v
            kind = 'required' if k in c.required else 'optional'
            outcome = ('other_method' if not same else 'unsolicited' if k not in expected
                       else 'wrong_value' if expected[k]!=v else 'right')
            row[kind+'_'+outcome] += 1
        combined = {**values, **{k:ev[-1] for k,ev in edits.items()}}
        row['chosen_exact'] = int(same and expected==combined)
    assert not frozen
    return result


def outcomes(data):
    x = {k:np.array([row[k] for row in data]) for k in HEAD}
    names, goal, move = x['dialogue'],x['goal'],x['move']
    local = goal>=2
    all_ = goal>=0
    use = np.column_stack([x[k] for k in ('expanded','auto_full','chosen_full','retained',
                                          'parent_kept','chosen_kept')]).astype(bool)
    match = np.column_stack([x[k] for k in ('matched','auto_exact','chosen_exact')]).astype(bool)
    assert np.all(~match | use[:,:3]) and np.all(~match | x['possible'][:,None].astype(bool))
    assert np.all(~use[:,3:5] | use[:,0,None]) and np.all(~use[:,5] | use[:,2])
    good = use & match[:,[0,1,2,0,0,2]]
    wrong = use & ~good
    assert np.all(~good | local[:,None])
    measures = dict(net=(all_,good.astype(int)-wrong), exact=(local,good), offered=(all_,use),
                    wrong=(all_,wrong),wrong_transaction=(all_,wrong & x['transaction'][:,None].astype(bool)),
                    stay=(goal==0,wrong),departure=(goal==1,wrong))
    out = stats(names,{k:(mask,a[:,:,None]) for k,(mask,a) in measures.items()},ARMS,PAIRS)
    ds,ix = np.unique(names,return_inverse=True)
    relevant = np.bincount(ix,weights=local)>0
    sequence = np.ones((len(ds),len(ARMS)),bool)
    np.logical_and.at(sequence,ix,np.where(local[:,None],good,(goal==move)[:,None]))
    out.update(stats(ds,dict(sequence=(relevant,sequence[:,:,None])),ARMS,PAIRS))
    for label,a in [('exact',good),('wrong',wrong),('sequence',sequence[relevant])]:
        out[label]['changes'] = {ARMS[j]+'-'+ARMS[k]:dict(gained=int((a[:,j]&~a[:,k]).sum()),
                                                           lost=int((a[:,k]&~a[:,j]).sum()))
                                 for j,k in PAIRS}
    edited = sum(x[k] for k in FIELDS)>0
    for j in (2,5):
        mask = edited & use[:,j]
        out[ARMS[j]] = dict(calls=int(mask.sum()),exact=int(good[mask,j].sum()),
                            fields={k:int(x[k][mask].sum()) for k in FIELDS})
    out['ceiling'] = dict(right_method=int((local & (goal==move)).sum()),
                          incompatible=int(x['incompatible'].sum()), possible=int(x['possible'].sum()))
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify = parser.parse_args().verify
    lock = load(HERE/'frozen.json')
    assert lock['protocol']==PLAN and lock['weights']==load(HERE/'fit.json')['weights']
    path = HERE/'results.json'
    if not verify:
        for split in SPLITS[1:]:
            assert sha((OUT/(split+'.json')).read_bytes())==lock['held'][split]['sha256']
    info = dict(protocol=PLAN,arms=list(ARMS),results={})
    for split in SPLITS[1:]:
        tag = 'operation-choice-'+split
        if verify:
            digest = load(path)['results'][split]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            rows = ledger(split)
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(row[k] for k in HEAD) for row in rows])
            assert rows_from(tag,digest,HEAD)==rows
        report = outcomes(rows)
        report['manifest'] = digest
        info['results'][split] = report
        print(split,report['net'],report['choice'],report['ceiling'],flush=True)
    if verify:
        assert info==load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
