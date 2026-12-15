"""Score the frozen span choices. Only this stage can compare them with held-out answers."""
import argparse
import json

import numpy as np
from pack_sources import HERE, OUT, PLAN, sha, load, source, read, w
from prefixes import SPLITS
from freeze_transfer import HERE as ROLES, OUT as PREDICTIONS
from frame_score import rows_from
from report_transfer import HEAD as OLD, read as frozen
from experiments.e37_planning.export import publish
from score import stats


ARMS = ('parent','shifted','pointer')
HEAD = tuple(('dialogue turn goal move transaction full exact sf sx pf px queries selected wrong_method '
              'unsolicited wrong_value right copyable novel novel_copyable novel_hit contrast '
              'normal shifted same_utterance').split())


def sources(turns,syntax,i):
    for j,(s,_) in enumerate(turns[:i+1]):
        if not syntax[s]:
            continue
        offsets = tuple(m.span() for m in w.space.WORDS.finditer(s))
        yield w.Passage(j,s,offsets,0)


def ledger(split, known, lock):
    schema,rows = source(split)
    syntax,_ = read(rows)
    menus,_ = w.coordinates(schema)
    reference = load(ROLES/'results.json')['results'][split]
    history = rows_from('role-transfer-'+split,reference['manifest'],OLD)
    prior = frozen(PREDICTIONS/(split+'.json'),load(ROLES/'frozen.json')['held'][split]['sha256'])
    raw = (OUT/(split+'-addresses.json')).read_bytes()
    assert sha(raw) == lock['sha256']
    quotes = {(n,i):qs for n,i,qs in json.loads(raw)}
    assert prior.keys()==quotes.keys()
    dialogs = dict(rows)
    data = []
    for item in history:
        n,i = item['dialogue'],item['turn']
        entry = dict.fromkeys(HEAD,0)
        entry.update({k:item[k] for k in HEAD[:5]})
        entry.update(full=item['expanded'],exact=item['matched'])
        data.append(entry)
        if (n,i) not in quotes:
            assert entry['move'] < 2
            continue
        turns = dialogs[n]
        p = prior.pop((n,i))
        method = tuple(p['method'])
        choices = quotes.pop((n,i))
        assert list(choices)==list(menus[method])
        call = turns[i+1][1]
        same = bool(call and call[0]==method)
        expected = call[1] if same else {}
        assert entry['exact']==int(same and p['complete'] and p['values']==expected)
        for evidence in choices.values():
            if evidence:
                step,start,end,value = evidence
                assert 0<=step<=i and syntax[turns[step][0]] and turns[step][0][start:end]==value
        actual, shifted = dict(p['values']), dict(p['values'])
        keys = list(choices)
        passages = list(sources(turns,syntax,i))
        for j,k in enumerate(keys):
            if k in p['values']:
                continue
            entry['queries']+=1
            alternate = keys[(j+1)%len(keys)]
            use, other = choices[k], choices[alternate]
            if use:
                actual[k] = use[-1]
                entry['selected']+=1
                if not same:
                    entry['wrong_method']+=1
                elif k not in expected:
                    entry['unsolicited']+=1
                elif actual[k]!=expected[k]:
                    entry['wrong_value']+=1
                else:
                    entry['right']+=1
            if other:
                shifted[k] = other[-1]
            if k not in expected:
                continue
            value = expected[k]
            possible = any(any(part.matches(value)) for part in passages)
            novel = value not in known
            hit = actual.get(k)==value
            assert not hit or possible
            entry['copyable']+=int(possible)
            entry['novel']+=int(novel)
            entry['novel_copyable']+=int(novel and possible)
            entry['novel_hit']+=int(novel and hit)
            if alternate in expected and value!=expected[alternate]:
                entry['contrast']+=1
                entry['normal']+=int(hit)
                entry['shifted']+=int(shifted.get(k)==value)
                entry['same_utterance']+=int(bool(use and other and use[0]==other[0]))
        for tag,values in (('p',actual),('s',shifted)):
            complete = all(role in values for role in p['holes'])
            entry[tag+'f']=int(complete)
            entry[tag+'x']=int(same and complete and expected==values)
    assert not prior and not quotes
    return data


def outcomes(data):
    x = {k:np.array([row[k] for row in data]) for k in HEAD}
    names, goal = x['dialogue'],x['goal']
    full = np.column_stack([x[k] for k in ('full','sf','pf')]).astype(bool)
    exact = np.column_stack([x[k] for k in ('exact','sx','px')]).astype(bool)
    assert np.all(~exact | full)
    wrong = full & ~exact
    local = goal>=2
    yes = goal>=0
    groups,ids = np.unique(names,return_inverse=True)
    use = np.bincount(ids,weights=local)>0
    sequence = np.ones((len(groups),len(ARMS)),bool)
    np.logical_and.at(sequence,ids,np.where(local[:,None],exact,(x['move']==goal)[:,None]))
    measures = dict(exact=(local,exact), offered=(yes,full), wrong=(yes,wrong),
                    wrong_transaction=(yes,wrong & x['transaction'][:,None].astype(bool)),
                    unsolicited=(goal==0,wrong),departure=(goal==1,wrong))
    delta = ((2,0),(2,1))
    report = stats(names,{k:(s,v[:,:,None]) for k,(s,v) in measures.items()},ARMS,delta)
    report.update(stats(groups,{'sequence':(use,sequence[:,:,None])},ARMS,delta))
    for key,v in [('exact',exact),('wrong',wrong),('sequence',sequence)]:
        report[key].update(gained=int((~v[:,0]&v[:,2]).sum()), lost=int((v[:,0]&~v[:,2]).sum()))
    totals = {k:int(x[k].sum()) for k in HEAD[11:]}
    assert totals['selected']==sum(totals[k] for k in ('right','wrong_method','wrong_value','unsolicited'))
    report['arguments'] = totals
    report['proposals_with_quotes'] = int((x['selected']>0).sum())
    report['exposed_with_quotes'] = int(((x['selected']>0)&full[:,2]).sum())
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    path = HERE/'results.json'
    lock = load(HERE/'frozen.json')
    assert lock['protocol']==PLAN
    for split in SPLITS[1:]:
        if not verify:
            assert sha((OUT/(split+'-addresses.json')).read_bytes())==lock['held'][split]['sha256']
    if not verify:
        known = {v for _,turns in source('train')[1] for _,call in turns if call for v in call[1].values()}
    info = dict(protocol=PLAN,arms=list(ARMS),results={})
    for split in SPLITS[1:]:
        tag = 'text-witnesses-'+split
        if verify:
            digest = load(path)['results'][split]['manifest']
            data = rows_from(tag,digest,HEAD)
        else:
            data=ledger(split,known,lock['held'][split])
            digest=publish('toolVSS/'+tag+'-v1',HEAD,[tuple(row[k] for k in HEAD) for row in data])
            assert rows_from(tag,digest,HEAD)==data
        result = outcomes(data)
        result.update(manifest=digest)
        info['results'][split]=result
        print(split,result['arguments'])
        print({k:v['totals'] for k,v in result.items() if isinstance(v,dict) and 'totals' in v})
        print(result['exact'],result['sequence'],flush=True)
    if verify:
        assert info==load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
