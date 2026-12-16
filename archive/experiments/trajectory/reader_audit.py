"""Post-hoc diagnosis of observed syntax, source visibility, field access and proposal errors."""
from collections import Counter
import json
from pathlib import Path
import random
import re

from binder import observations
from prefixes import HERE, OUT, source, read, sha
from frame_score import rows_from
from online import open_session
from sample import choose
from wirevm.tools import discourse as m, value_frames as f


def load(path):
    return json.loads(path.read_text())


def literal_audit(syntax, year):
    counts = Counter()
    for text, sop in syntax.items():
        if not text.strip():
            counts['empty_input'] += 1
            continue
        counts['nonempty'] += 1
        words = m.surface(text)
        counts['no_reading'] += not sop
        wires = m.parse(sop) if sop else []
        literals = Counter(t for w in wires for _,v in w.strings() for t in m.surface(v))
        for (i,j), tag, _ in f.spans(words, year):
            counts[tag+'_matched_in_text'] += 1
            if not sop:
                counts[tag+'_no_reading'] += 1
            elif not Counter(words[i:j]) <= literals:
                counts[tag+'_missing_tokens'] += 1
            else:
                counts[tag+'_tokens_present'] += 1
        # A single free-standing am after a number, without a second am in the message.
        if (words.count('am') == 1 and
                re.search(r'\b(?:[1-9]|1[012])(?::[0-5]\d)?\s+am\b', text, re.I)):
            counts['single_am'] += 1
            counts['am_unread'] += not sop
            counts['am_predicate'] += any(k in ('verb','auxiliary') and v.casefold() == 'am'
                                          for w in wires for k,v in w.strings())
        if re.search(r"n['’]t\b",text,re.I):
            counts['contracted_negative'] += 1
            counts['without_negation'] += not any(w.get('negation') for w in wires)
    return dict(counts)


def panel(year):
    _, ds = choose()
    texts = sorted({s for _, turns in ds for s,_ in turns})
    random.Random(3101).shuffle(texts)
    ref = load(HERE/'sample-frozen.json')
    assert sha(json.dumps(texts).encode()) == ref['order']
    result = {}
    for reader, info in ref['readers'].items():
        path, = (OUT/'sample/cache').glob(reader+'*.jsonl')
        with path.open() as stream:
            syntax = {r['text']:r['sop'] for r in map(json.loads,stream) if r['reader']==reader}
        assert sha(json.dumps([syntax[s] for s in texts]).encode()) == info['digest']
        result[reader] = literal_audit({s:syntax[s] for s in texts}, year)
    return result


def diagnose():
    ref = load(HERE/'readers-results.json')['results']['test']
    ledger = rows_from('readers-test',ref['manifest'],ref['columns'])
    schema, ds = source('test')
    year = load(HERE/'frame-bindings.json')['folds_and_union'][-1]['year']
    path = Path('models/toolVSS/trajectory-transfer.zip')
    assert sha(path.read_bytes()) == load(HERE/'transfer-online.json')['sha256']
    bot = open_session(path,schema,year)
    syntax, info = read(ds)
    assert info == load(HERE/'frame-bindings.json')['framed']['test']['inputs']
    out = dict(inputs=info, archive=sha(path.read_bytes()), full=literal_audit(syntax, year),
               panel=panel(year))
    direct = {}
    with (OUT/'direct-cache/spacy-direct-en_core_web_lg.jsonl').open() as stream:
        for row in map(json.loads,stream):
            if row['text'] in syntax:
                direct[row['text']] = row['sop']
    assert sha(json.dumps([(s,direct[s]) for s in syntax]).encode()) == (
        load(HERE/'readers-frozen.json')['held']['test']['direct']['digest'])
    out['direct'] = literal_audit(direct, year)
    idx = 0
    fields, roles, aliases, missing_types = Counter(), Counter(), Counter(), Counter()
    operations, stages = Counter(), Counter()
    typed = {k for keys in bot.codec.fields.values() for k in keys}
    for name, turns in ds:
        stream = observations(turns, syntax, bot.methods, bot.lexicon, bot.codec)
        for i,menu,state in stream:
            row = ledger[idx]
            idx += 1
            assert (name,i) == (row['dialogue'],row['turn'])
            if row['goal'] < 2:
                continue
            op, values, _ = turns[i+1][1]
            assert op == menu[row['goal']-2].name
            exact = row['direct_rvss_exact_0']
            method = abs(row['direct_rvss_0']) == row['goal']
            operations['local'] += 1
            operations['method'] += method
            operations['exact'] += exact
            unreadable = any(msg.strip() and not syntax[msg] for msg, _ in turns[:i+1])
            operations['any_unreadable_nonempty_prefix'] += unreadable
            operations['missed_with_unreadable_prefix'] += unreadable and not exact
            missing = set()
            for k,v in values.items():
                kind = f.kind(v)
                location = ('role' if v in state.links.get(k,{}) else
                            'other_role' if any(v in opts for opts in state.links.values()) else 'absent')
                roles[kind+'_'+location] += 1
                if location != 'role':
                    missing.add(kind)
                    fields[k] += 1
                    if kind != 'other' and k not in typed:
                        aliases[k] += 1
            if missing:
                assert not exact
                stages['missing'] += 1
                missing_types['+'.join(sorted(missing))] += 1
            elif exact:
                stages['exact'] += 1
            elif not method:
                stages['method'] += 1
            else:
                stages['binding'] += 1
    assert idx == len(ledger)
    out.update(operations=operations, stages=stages, missing_types=missing_types, roles=roles,
               missing_fields=fields, temporal_fields_without_unit=aliases)
    return out


if __name__ == '__main__':
    report = diagnose()
    (HERE/'reader-audit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report)
