"""Compressed client-only text, decisions, terminal runs and deterministic replay."""
import csv,sys,json,io,gzip,hashlib
from dataclasses import asdict
from pathlib import Path
from collections import defaultdict
from experiments.e37_planning.export import publish
from archive import BASE as OLD
from wording_fit import paths,ROOT
from wording_test import Task,DEST,test,HERE,STYLE
from wording_data import additional
from wirevm.tools.drawing_policy import Policy,lexical
from wirevm.tools.terminal_choice import Model
from course import run
from scenarios import WORK

SPACE='toolVSS/diagram-wording-v1/'
BASE=OLD.parent/'diagram-wording-v1'


def store(name,keys,items):
    print(name,len(items),publish(SPACE+name,keys.split(),items),flush=True)


def items(name):
    manifest=(ROOT/'dataset'/SPACE/name/'manifest.csv').read_text()
    for block in csv.DictReader(io.StringIO(manifest)):
        raw=gzip.decompress((BASE/name/block['part']).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==block['sha256_uncompressed']
        rows=list(csv.DictReader(io.StringIO(raw.decode())))
        assert len(rows)==int(block['records'])<=999
        yield from rows


def save():
    with (DEST/'client.csv').open() as f:
        rows=list(csv.reader(f))
        store('client',' '.join(rows[0]),rows[1:])
    extra,inputs=additional()
    with (HERE/STYLE).open() as f:
        rows=list(csv.reader(f))
        store('test',' '.join(rows[0]),rows[1:])
    for name,readings in [('client-syntax',inputs),('test-syntax',json.loads((DEST/'inputs.json').read_text()))]:
        store(name,'text sop',[[k,(v or '').replace('\n','\\n')] for k,v in sorted(readings.items())])
    goals=[]
    positive=[]
    for t,path,reason in paths('varied'):
        for i,s in enumerate(t.turns):
            goals.append([t.uid,t.family,t.style,'|'.join('='.join(n) for n in t.nodes),i,s['text'],
                          '|'.join(s['change']),s.get('question',''),s.get('reply',''),s.get('selector',''),
                          int(s.get('correction',False)),'' if reason is None else reason])
        for f,keys in path:
            positive.append([t.uid,len(f.history),'|'.join(x for x,_ in f.messages),f.question,
                             'pending' if f.found is None else '|'.join(f.found),
                             '|'.join(h[1] for h in f.history),'|'.join(keys)])
    store('extra-goals','uid family style nodes turn text change question reply selector correction excluded_at',goals)
    store('extra-decisions','uid turn public_messages asked search_results previous_edits winning_options',positive)
    runs=json.loads((DEST/'wording-runs.json').read_text())
    events=[]
    ends=[]
    for name,results in runs.items():
        for r in results:
            for i,s in enumerate(r['turns']):
                events.append([name,r['uid'],i,s['turn'],s['user'],s['action'],s['status'],s['response'],
                               s['error'],'|'.join(s['calls']),s['arguments'].get('property','')])
            ends.append([name,r['uid'],r['success'],r['first'],r['svg']])
    store('runs','policy uid decision turn user action status response error calls property',events)
    store('runs-svg','policy uid success first svg',ends)


def restore():
    for name,file in [('client-syntax','training-inputs'),('test-syntax','inputs')]:
        readings={s['text']:(s['sop'].replace('\\n','\n') or None) for s in items(name)}
        (DEST/(file+'.json')).write_text(json.dumps(readings))
    tasks={}
    for s in items('extra-goals'):
        t=tasks.setdefault(s['uid'],Task(s['uid'],s['family'],s['style'],
            [p.split('=') for p in s['nodes'].split('|')],[]))
        step=dict(text=s['text'],change=s['change'].split('|'))
        step.update({k:s[k] for k in ('question','reply','selector') if s[k]})
        if int(s['correction']):
            step['correction']=True
        t.turns.append(step)
    (DEST/'variations.json').write_text(json.dumps([asdict(t) for t in tasks.values()]))
    audit=json.loads((HERE/'wording-audit.json').read_text())
    (DEST/'generation.json').write_text(json.dumps(audit['client']))
    rows={s['uid']:dict(uid=s['uid'],first=s['first'],success=int(s['success']),svg=s['svg'],turns=[])
          for s in items('runs-svg') if s['policy']=='qwen'}
    for s in items('runs'):
        if s['policy']=='qwen':
            step={k:s[k] for k in ('action','user','status','response','error')}
            step.update(turn=int(s['turn']),op=s['action'].split('(')[0],arguments=dict(property=s['property']),
                        calls=s['calls'].split('|') if s['calls'] else [])
            rows[s['uid']]['turns'].append(step)
    for task in test():
        rows[task.uid].update(style=task.style,family=task.family)
    (DEST/'reference.json').write_text(json.dumps(list(rows.values())))


def verify():
    ref={(s['policy'],s['uid']):s for s in items('runs-svg')}
    inputs=json.loads((DEST/'inputs.json').read_text())
    for name,file in [('simple',None),('roles','drawing-roles.zip'),('expanded','drawing-wording.zip')]:
        actor=lexical if not file else Policy(Model.load(ROOT/'models/toolVSS'/file))
        for t in test():
            row=run(t,inputs,actor)
            r=ref[name,t.uid]
            assert row['svg']==r['svg'] and row['success']==int(r['success']),t.uid
        print(name,len(test()),'identical final SVGs and results')


if __name__=='__main__':
    {'publish':save,'restore':restore,'verify':verify}[sys.argv[1]]()
