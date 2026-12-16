"""Replay original turns, interventions and removals with optional source separators."""
from collections import Counter
import json

from linked_live import make
from live import attach
from measure import compare
from score_automatic import reference
from source import files, text
from streams import ROOT, PATH, key, sha
from positions import paired
from wirevm.tools.effects import lookup


def outcome(values, truth):
    if not values:
        return 'silent'
    if not truth:
        return 'unsolicited'
    if values == truth:
        return 'complete'
    if values.items() < truth.items():
        return 'incomplete'
    if truth.items() < values.items():
        return 'extra'
    return 'other'


def replay(split):
    before = {(d['dialogue_id'],i+1):text(t) for _,name,group in files((split,)) if name!='schema.json'
              for d in group for i,t in enumerate(d['turns']) if t['speaker']=='SYSTEM'}
    previous = json.loads((ROOT/'links.json').read_text())
    raw = (PATH/'links'/(split+'.json')).read_bytes()
    assert sha(raw)==previous['hashes'][split]
    decisions = json.loads(raw)['decisions'][str(previous['seeds'][0])]['linked']
    normal, profiles, rows = make(split)
    quoted, maps, repeats = make(split,quote=True)
    assert rows==repeats
    _, refs = reference(split)
    ledger = []

    def ask(s, r, visible, ordered):
        msg = attach(s, maps if s is quoted else profiles, r)
        s.attach(ordered, visible)
        answer = s.ask(msg)
        if not answer['grounded']:
            assert not s.calls and not s.bot.history
            return {}
        assert s.bot.evidence==(s.source,s.proposed)
        assert answer['values']==lookup(s.index.axes,ordered,visible,s.proposed)
        assert len(s.calls)==4*len(s.proposed)
        return answer['values']

    for r, goals in zip(rows,decisions,strict=True):
        o = r['obs']
        truth = refs[key(r)]
        item = dict(dialogue=r['dialogue'],turn=r['turn'],count=len(truth))
        pair = paired(o,before[key(r)],maps[o['service']].axes,truth) if truth else None
        for policy,s in [('normal',normal),('quoted',quoted)]:
            response = ask(s,r,o['visible'],o['rows'])
            assert list(s.proposed)==goals
            item[policy] = outcome(response,truth)
            item[policy+'_success'] = int(response==truth and bool(truth))
            if not pair:
                continue
            checks = []
            for visible, target in (*pair[:2], (pair[2],None)):
                answer = ask(s,r,visible,o['rows'])
                assert ask(s,r,visible,o['rows'][::-1])==answer
                if target is None:
                    item[policy+'_removed'] = int(bool(answer))
                else:
                    checks.append(answer==target)
            item[policy+'_pair'] = int(all(checks))
        assert item['normal']=='silent' or item['normal']==item['quoted']
        ledger.append(item)
    raw = json.dumps(ledger,separators=(',',':')).encode()
    (PATH/'links'/(split+'-literal.json')).write_bytes(raw)
    requests = [r for r in ledger if r['count']]
    pairs = [r for r in ledger if 'normal_pair' in r]
    result = dict(sha256=sha(raw),total=len(ledger),requests=len(requests),pairs=len(pairs))
    for metric,items in [('success',requests),('pair',pairs)]:
        result[metric+'_delta'] = compare(items,metric,'quoted','normal')
    for policy in ['normal','quoted']:
        result[policy] = dict(
            requests=Counter(r[policy] for r in requests),
            multiple=Counter(r[policy] for r in requests if r['count']>1),
            unsolicited=sum(r[policy]=='unsolicited' for r in ledger),
            pairs=sum(r[policy+'_pair'] for r in pairs),
            removed=sum(r[policy+'_removed'] for r in pairs))
    assert result['normal']['requests']['complete']==previous['results'][split]['requests']['correct']['counts']['linked'][0]
    assert result['normal']['pairs']==json.loads((ROOT/'positions.json').read_text())['results'][split]['all']['correct'][1]
    print(split,result,flush=True)
    return result


if __name__=='__main__':
    results = dict(protocol=sha((ROOT/'literals.md').read_bytes()),
                   results={s:replay(s) for s in ('dev','test')})
    (ROOT/'literals.json').write_text(json.dumps(results,indent=2)+'\n')
