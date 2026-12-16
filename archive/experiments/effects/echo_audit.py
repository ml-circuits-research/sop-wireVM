"""Post-score breakdown by public type. Never examine a scored continuation."""
from collections import Counter
import json
from source import files
from streams import ROOT, key, read
from verify import ledger
from score_automatic import ECHO, predictions
from wirevm.tools.effects import distinctive_terms, echo_coordinates, new_coordinates


def boolean_fields(split):
    for _, filename, group in files((split,)):
        if filename == 'schema.json':
            return {s['service_name']: {k['name'] for k in s['slots']
                                       if {t.casefold() for t in k['possible_values']} == {'true', 'false'}}
                    for s in group}
    raise ValueError(split)


def training():
    boolean = boolean_fields('train')
    data, replies, _ = read('train')
    owners = {s: distinctive_terms(fields) for s, fields in data['schema'].items()}
    counts = Counter()
    for r in data['rows']:
        o = r['obs']
        s = o['service']
        reply = replies[key(r)]
        schema = data['schema'][s]
        new = echo_coordinates(o, schema, reply, owners[s])-new_coordinates(o, schema, reply)
        counts['total'] += len(new)
        counts['boolean'] += len(new & boolean[s])
        counts['other'] += len(new - boolean[s])
    assert counts['total'] == json.loads((ROOT/'echo-fit.json').read_text())['added']
    return counts


def evaluate(split):
    boolean = boolean_fields(split)
    frozen = predictions(split+'-echo')
    _, rows = ledger('effects-'+split+'-echo-auto-v1', split+'-echo-results.json', ECHO)
    cases = {}
    for _, filename, group in files((split,)):
        if filename == 'schema.json':
            continue
        for d in group:
            for i, t in enumerate(d['turns']):
                if i and t['speaker']=='USER':
                    observed = [f['service'] for f in d['turns'][i-1]['frames'] if f.get('service_results')]
                    if len(observed) == 1:
                        s, = observed
                        goals = {k for f in t['frames'] if f['service']==s for k in f['state']['requested_slots']}
                        cases[d['dialogue_id'], i] = (boolean[s], goals)
    result = {}
    for i, r in enumerate(rows):
        assert list(key(r)) == frozen['keys'][i]
        flags, gold = cases[key(r)]
        assert len(gold) == r['count']
        group = 'no_request' if not gold else ('with_boolean' if flags & gold else 'other')
        c = result.setdefault(group, Counter())
        c['n'] += 1
        c['boolean_targets'] += len(flags & gold)
        for arm in ('combined', 'echo'):
            selected = set(frozen['predictions'][arm][i])
            c[arm+'_boolean_recovered'] += len(flags & gold & selected)
            c[arm+'_boolean_extra'] += len((flags & selected)-gold)
            for m in ('correct', 'wrong', 'values', 'axes'):
                c[arm+'_'+m] += r[arm+'_'+m]
    return result


if __name__ == '__main__':
    audit = {'training': training(), 'dev': evaluate('dev'), 'test': evaluate('test')}
    (ROOT/'echo-audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print(audit['training'])
