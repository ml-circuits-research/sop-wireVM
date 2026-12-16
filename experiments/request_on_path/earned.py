"""Replay the frozen combined actor until its first divergence. Hide all system speech."""
import os
from pathlib import Path
import json
import numpy as np

from streams import files, read, key, half, text, sha
from measure import parent
from inspect_request import ARCHIVE
from fit_effects import continuations
from wirevm.tools.effects import boolean_anchors, ResultSession
from wirevm.tools.mention_links import LinkedMap, LinkedProjection
from wirevm.tools.quotation import QuotedValues

HERE = Path(__file__).parent
OUT = Path(os.environ['A'])/'request-on-path'
BASE = Path(os.environ['A'])/'prefix/observed-history'
SOURCE = HERE.parent/'observed_history'
OUT.mkdir(exist_ok=True)


def cases(split):
    raw = (BASE/(split+'-integration.json')).read_bytes()
    meta = json.loads((SOURCE/'integration-frozen.json').read_bytes())
    assert sha(raw)==meta[split]['sha256'] and meta['arms'][-1]=='together'
    dialogs, tx = {}, {}
    for _,name,group in files((split,)):
        if name=='schema.json':
            tx = {(s['service_name'],m['name']):m['is_transactional'] for s in group for m in s['intents']}
        else:
            for d in group:
                dialogs[d['dialogue_id']]=d['turns']
    assert sha(json.dumps(sorted(dialogs)).encode())==meta[split]['order']
    for uid,series in zip(sorted(dialogs),json.loads(raw),strict=True):
        turns = dialogs[uid]
        earned = None
        for i,(_,hidden) in enumerate(series):
            assert hidden is not None
            action = hidden[-1][0]
            # The combined actor's action is fixed before the response is opened.
            yielding = bool(action and earned)
            calls = [f for f in turns[2*i+1]['frames'] if f.get('service_call')]
            assert len(calls)<=1
            target = None
            if calls:
                f, = calls
                c = f['service_call']
                target = [[f['service'],c['method']],c['parameters']]
            yield dict(dialogue=uid,turn=2*i,question=text(turns[2*i]),
                       observation=earned if yielding else None,
                       proposed=bool(action),transaction=bool(action and tx[tuple(action[0])]),
                       due=bool(target),match=action==target,after=bool(earned))
            if action!=target:
                break
            earned = None
            if action and f.get('service_results'):
                earned = (action[0][0], f['service_results'])


def profiles(split):
    data,_,syntax = read(split)
    next_reply = continuations(split)
    anchors = boolean_anchors(data['schema'])
    profiles = [{s:LinkedMap(fields,syntax,anchors[s]) for s,fields in data['schema'].items()}
                for _ in range(2)]
    for r in data['rows']:
        o = r['obs']
        profiles[half(r)][o['service']].observe(syntax[o['utterance']],o,next_reply[key(r)])
    return profiles


def intervene(session, index, utterance, rows):
    session.bot.reset()
    session.index = index
    session.attach(rows, ())
    result = session.ask(utterance)
    assert not session.facts
    if result['grounded']:
        assert session.bot.evidence==(session.source,session.proposed)
        assert len(session.calls)==4*len(session.proposed)
    return session.proposed, result.get('values',{})


def replay(split):
    maps = profiles(split)
    with np.load(ARCHIVE,allow_pickle=False) as w:
        net = LinkedProjection(w)
    s = ResultSession(parent(),None,net.vocabulary,net)
    s.checked = QuotedValues(s.bot)
    rows = []
    for r in cases(split):
        observation = r.pop('observation')
        question = r.pop('question')
        r.update(selected=[],delivered={})
        if observation:
            service, records = observation
            index = maps[1-half(r)][service]
            r['selected'], r['delivered'] = intervene(s,index,question,records)
        rows.append(r)
    raw = json.dumps(rows, separators=(',',':')).encode()
    (OUT/(split+'.json')).write_bytes(raw)
    print(split,len(rows),sha(raw),flush=True)
    return sha(raw)


if __name__=='__main__':
    digest = sha(ARCHIVE.read_bytes())
    assert digest==json.loads((HERE.parent/'request_effects/direction-manifests.json').read_bytes())['archive']['sha256']
    info = dict(plan=sha((HERE/'protocol.md').read_bytes()),model=digest,
                integration=sha((SOURCE/'integration-frozen.json').read_bytes()))
    info.update({s:replay(s) for s in ('dev','test')})
    (HERE/'frozen.json').write_text(json.dumps(info,indent=2)+'\n')
