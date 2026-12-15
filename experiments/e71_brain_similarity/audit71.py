"""Reconstruct outcomes and paired intervals from published traces, without a neural runtime."""
from collections import defaultdict,Counter
import json
import sys
from bootstrap import published
from encode import panel,ROOT as PRIOR
from inputs import ROOT, traps
from memory_control import fixture,OWNERS
from paired import measure,THRESHOLD,ARMS


def load(name):
    spec = json.loads((ROOT/(name+'.json')).read_text())
    return spec, published(spec['domain'],spec['manifest_sha256'])


def recall():
    info, trace = load('recall')
    frozen = {r['id']:r for r in panel()}
    prior = json.loads((PRIOR/'memory-control.json').read_text())
    old = {(r['id'],r['owner'],r['condition']):r for r in published(
        'toolVSS/semantic-source-controls-v1',prior['manifest_sha256'])
        if r['condition']=='full' or r['query_and_claims']=='1'}
    complete = defaultdict(list)
    outcomes = defaultdict(list)
    accepted = Counter()
    for r in trace:
        sid,owner,mode = key = r['id'],r['owner'],r['condition']
        prev = old.pop(key)
        row = frozen[sid]
        assert r['eligible']==prev['query_and_claims'] and r['omitted']==prev['omitted']
        assert all(r[k]==row[k] for k in ('field','synonym','inverted'))
        assert r['A_text']==prev['original_text'] and r['A_evidence']==prev['original_evidence']
        _,values,target,other = fixture(row,owner)
        kept = [i for i in range(4) if i!={'full':None,'absent':target,'present':other}[mode]]
        hits,near,wrong = [sid],[sid],[sid]
        for a in ARMS:
            text = r[a+'_text']
            evidence = r[a+'_evidence'].split('|')
            cited = len(evidence)==4
            assert cited==(r[a+'_kind']=='session')
            is_accepted = bool(r[a+'_score']) and float(r[a+'_score'])>=THRESHOLD
            assert is_accepted==bool(int(r[a+'_accepted']))
            if is_accepted:
                accepted[a+'_'+mode] += 1
            hit = False
            if cited:
                turn,clause,who,field = evidence
                source = kept[int(turn[1:])//2]
                assert source in (target,other) and who==owner and clause.startswith(turn+'.')
                assert text==values[source].capitalize()+'.' and field==r[a+'_nearest'] and is_accepted
                hit = source==target and field==row['field'] and text==row[owner+'_value']+'.'
            if mode!='absent':
                assert int(hit)==int(r[a+'_success'])
            else:
                assert int(r[a+'_stored'])==int(cited)
            hits.append(cited if mode=='absent' else hit)
            wrong.append(cited and not hit)
            near.append(r[a+'_nearest']==row['field'])
        if mode=='full':
            complete[sid].append(hits[1:])
            outcomes['wrong_citations'].append(wrong)
            if int(r['eligible']):
                outcomes['rank_synonym'+r['synonym']].append(near)
        else:
            outcomes[mode].append(hits)
    assert not old and len(complete)==768
    for sid,pair in complete.items():
        assert len(pair)==len(OWNERS)
        values = list(map(all,zip(*pair,strict=True)))
        outcomes['all'].append([sid,*values])
        outcomes['fields'].append([frozen[sid]['field'],*values])
        for i,s in [('Any',frozen[sid]['synonym']),(frozen[sid]['inverted'],'Any'),
                    (frozen[sid]['inverted'],frozen[sid]['synonym'])]:
            outcomes['inverted'+i+'_synonym'+s].append([sid,*values])
    assert {k:measure(v,70004 if k in ('absent','present') else 70001) for k,v in outcomes.items()}==info['metrics']
    return dict(sessions=len(complete),accepted=accepted)


def actions():
    info, trace = load('actions')
    prior = json.loads((PRIOR/'intents.json').read_text())
    old = published('toolVSS/semantic-intents-v1',prior['manifest_sha256'])
    outcomes = defaultdict(list)
    for r,prev in zip(trace,old,strict=True):
        assert (r['index'],r['label'],r['A'])==(prev['index'],prev['label'],prev['original'])
        if r['label']=='other':
            outcomes['false_activation'].append([r['index'],*(r[a]!='other' for a in ARMS)])
        else:
            outcomes['correct'].append([r['index'],*(r[a]==r['label'] for a in ARMS)])
    assert {k:measure(v,70002) for k,v in outcomes.items()}==info['metrics']
    return {k:len(v) for k,v in outcomes.items()}


def contrasts():
    info, trace = load('traps')
    cases = list(traps())
    scores = defaultdict(dict)
    outcomes = defaultdict(list)
    for r in trace:
        i = int(r['index'])
        group,_,probes = cases[i]
        key = r['kind']
        assert r['group']==group and r['reference']==probes['reference'] and r['comparison']==probes[key]
        assert key not in scores[i]
        values = scores[i][key] = [float(r[a]) for a in ARMS]
        outcome = [group,*(v>=THRESHOLD for v in values)]
        outcomes[key].append(outcome)
        if key!='passive':
            outcomes['false'].append(outcome)
    for i,items in scores.items():
        assert len(items)==5
        passive = items.pop('passive')
        outcomes['strict'].append([cases[i][0],*(p>max(x[j] for x in items.values()) for j,p in enumerate(passive))])
    assert {k:measure(v,71005) for k,v in outcomes.items()}==info['metrics']
    return dict(passive=len(cases),negative=len(outcomes['false']))


def events():
    from consequences import read_index,targets,tails,summarize
    info, trace = load('events')
    inventory = read_index()
    base = {r['text'] for r in inventory}
    changes = Counter()
    results = []
    for r,source in zip(trace,targets(),strict=True):
        uid,head,seen,text,target,a = source
        assert [r[k] for k in ('uid','head_id','seen','text','target')]==list(source[:5])
        assert a==int(r['A'])
        successes = [a]
        for arm in ARMS[1:]:
            idx = int(r[arm+'_index'])
            assert -1<=idx<len(inventory)
            hit = int(idx>=0 and target in tails(inventory[idx]))
            assert hit==int(r[arm])
            successes.append(hit)
            group = 'missing' if idx<0 else ('same' if inventory[idx]['text']==text else 'changed')
            changes[arm+'_'+group] += 1
            if text not in base:
                changes[arm+'_unsupported_delta'] += hit-a
        results.append([uid,head,seen,text,target,*successes])
    assert summarize(results)==info['metrics']
    return dict(cases=len(results),choices=changes)


if __name__=='__main__':
    checks = dict(recall=recall,actions=actions,traps=contrasts,events=events)
    report = {k:checks[k]() for k in (sys.argv[1:] or checks)}
    if not sys.argv[1:]:
        (ROOT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
