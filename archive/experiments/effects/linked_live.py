"""Build the first-seed archive or run it on held-out observations with local support."""
import argparse
import json
import numpy as np

from streams import ROOT, PATH, half, key, read, sha
from measure import parent
from live import attach
from wirevm.tools.effects import boolean_anchors, ResultSession
from wirevm.tools.mention_links import LinkedProjection, LinkedMap

ARCHIVE = ROOT.parents[1]/'models/toolVSS/linked.npz'
RESULT = ROOT/'linked-live.json'


def build():
    summary = json.loads((ROOT/'links.json').read_text())
    seed = summary['seeds'][0]
    report = (PATH/'links/fit.json').read_bytes()
    assert sha(report) == summary['hashes']['fits']
    raw = PATH/'links'/f'linked-{seed}.npz'
    assert sha(raw.read_bytes()) == json.loads(report)['fits'][str(seed)]['linked']['sha256']
    vocab_file = PATH/f'boolean-{seed}.npz'
    assert sha(vocab_file.read_bytes()) == '5f93bfda27eeb51624ffa8461b09bbdc033b1797ca049307bd6bc90b6718304c'
    with np.load(raw,allow_pickle=False) as weights, np.load(vocab_file,allow_pickle=False) as base:
        np.savez_compressed(ARCHIVE,**dict(weights),vocabulary=base['vocabulary'])


def make(split, *, quote=False, weights=ARCHIVE, isolate=False):
    data, replies, syntax = read(split)
    if isolate:
        from streams import attributable
        replies, _ = attributable(split, replies)
    anchors = boolean_anchors(data['schema'])
    maps = {s:LinkedMap(fields,syntax,anchors[s]) for s,fields in data['schema'].items()}
    for row in data['rows']:
        if not half(row):
            o = row['obs']
            maps[o['service']].observe(syntax[o['utterance']],o,replies[key(row)])
    with np.load(weights, allow_pickle=False) as w:
        net = LinkedProjection(w)
    session = ResultSession(parent(),None,net.vocabulary,net)
    if quote:
        from wirevm.tools.quotation import QuotedValues
        session.checked = QuotedValues(session.bot)
    return session, maps, [r for r in data['rows'] if half(r)]


def audit(split):
    reference = json.loads((ROOT/'links.json').read_text())
    raw = (PATH/'links'/(split+'.json')).read_bytes()
    assert sha(raw) == reference['hashes'][split]
    expected = json.loads(raw)
    decisions = expected['decisions'][str(reference['seeds'][0])]['linked']
    s, maps, rows = make(split)
    assert expected['keys'] == [list(key(r)) for r in rows]
    ledger = (PATH/'links'/(split+'-ledger.json')).read_bytes()
    assert sha(ledger) == reference['results'][split]['ledger']
    delivered = calls = 0
    for row, goals, prior in zip(rows, decisions, json.loads(ledger), strict=True):
        msg = attach(s, maps, row)
        answer = s.ask(msg)
        assert list(s.proposed) == goals, (key(row), s.proposed, goals)
        assert answer['grounded'] == bool(prior['linked'][0]['spoken'])
        if answer['grounded']:
            assert s.bot.index == 2 and s.bot.evidence == (s.source,s.proposed)
            assert len(s.calls)==4*len(goals)
            delivered += 1
            calls += len(s.calls)
        else:
            assert not s.bot.history and not s.calls
    print(split,len(rows),delivered,calls,flush=True)
    return dict(checked=len(rows),delivered=delivered,calls=calls)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--build',action='store_true')
    p.add_argument('--check',action='store_true')
    p.add_argument('--split',choices=['dev','test'],default='dev')
    p.add_argument('--index',type=int,default=0)
    p.add_argument('--ask')
    p.add_argument('--quote',action='store_true')
    args = p.parse_args()
    if args.build:
        build()
    if args.check:
        report = dict(sha256=sha(ARCHIVE.read_bytes()),bytes=ARCHIVE.stat().st_size,
                      results={s:audit(s) for s in ('dev','test')})
        RESULT.write_text(json.dumps(report,indent=2)+'\n')
    elif not args.build:
        assert sha(ARCHIVE.read_bytes()) == json.loads(RESULT.read_text())['sha256']
        session, profiles, items = make(args.split, quote=args.quote)
        prompt = attach(session, profiles, items[args.index])
        result = session.ask(args.ask or prompt)
        print(args.ask or prompt)
        print(session.proposed)
        print(result.get('text') or result['reason'])
