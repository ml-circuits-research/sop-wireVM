"""Train text and diagram decisions in the same public scene. No evaluation turns."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import csv,gzip,hashlib,io,json,os,random

from wirevm.corpus import multiline
from wirevm.tools.drawing import Frame,Scene,menu,ROOT
from wirevm.tools.drawing_policy import context
from wirevm.tools.terminal_choice import Alternative,Decision
from wirevm.tools.focus import operation
from wirevm.reading import Readings
from wording_fit import paths
from scenarios import WORK,HERE

DATA=Path(os.environ.get('SOP_LLM_DATASET',ROOT.parent/'sop-llm-dataset'))
OUT=WORK/'mixed'
MODEL=ROOT/'models/toolVSS/drawing-chat.zip'
REPORT=HERE/'drawing-chat.json'
BANK=ROOT/'experiments/e53_chat/bank.csv'
DOMAINS=('social-e56-v1','persona-e56-v1','clinc-e60-train-v1')
STATS=Counter()


def records(name):
    directory=Path('dataset/toolVSS')/name
    with (ROOT/directory/'manifest.csv').open() as f:
        for p in csv.DictReader(f):
            raw=gzip.decompress((DATA/directory/p['part']).read_bytes())
            assert hashlib.sha256(raw).hexdigest()==p['sha256_uncompressed']
            yield from csv.DictReader(io.StringIO(raw.decode()))


def speech():
    for name in DOMAINS[:2]:
        for r in records(name):
            if r['source'].startswith('scale-soda-'):
                assert int(r['source'].split('-')[-1])<120
            if r['act'].startswith('join:'):
                continue  # This version offers single speech acts.
            yield name,r['act'],multiline(r['input'])
    with (ROOT/'experiments/e60_intents/intents.csv').open() as f:
        target={r['intent']:r['action'] for r in csv.DictReader(f)}
    for r in records(DOMAINS[2]):
        if r['intent'] in target and r['status']=='ok':
            assert r['split']=='train'
            yield DOMAINS[2],target[r['intent']],multiline(r['circuits'].split(' || ')[0])


def bank():
    with BANK.open() as f:
        entries=list(csv.DictReader(f))
    with (ROOT/'worlds/dialogue/board-persona.csv').open() as f:
        override={r['field']:r['utterance'] for r in csv.DictReader(f)}
    # Use certified single readings in the distribution. No user utterance or training trace is stored.
    texts=[override.get(r['group'],r['text']) for r in entries]
    readings=Readings('rvss').read(texts,jobs=4)
    data={}
    for r,text,sop in zip(entries,texts,readings,strict=True):
        if not sop:
            continue
        act=r['group']
        item=data.setdefault('chat.'+act,dict(tool='tool.'+operation(act),forms=[]))
        item['forms'].append(dict(text=text,sop=sop,source='board-persona' if act in override else r['source']))
    assert {r['group'] for r in entries}=={k[5:] for k in data}
    return data


def training(acts):
    choices=tuple(Alternative(k,(),0.) for k in sorted(acts))
    index={c.action:i for i,c in enumerate(choices)}
    scenes=[]
    outstanding=[]
    for part in ('original','varied'):
        for task,path,reason in paths(part):
            for state,winners in path:
                options=menu(state)
                positive={i for i,c in enumerate(options) if c.key in winners}
                assert len(positive)==len(winners)>0
                row=context(state,options)
                STATS['drawing.'+part]+=1
                yield replace(row,options=row.options+choices),positive
                scenes.append(state.scene)
                if state.question:
                    outstanding.append(replace(state,messages=state.messages[:1]))
    # A conversation can start, interrupt a clarification, or follow edits.
    # Even for text targets every applicable edit competes in the loss.
    randomizer=random.Random(731)
    for source,act,sop in speech():
        kind=randomizer.randrange(10)
        if kind==0:
            frame=randomizer.choice(outstanding).answer('',sop)
            STATS['interruptions']+=1
        else:
            scene=Scene() if kind==1 else randomizer.choice(scenes)
            frame=Frame(scene,(('',sop),))
        options=menu(frame)
        row=context(frame,options)
        STATS[source]+=1
        yield Decision(row.context,row.syntax,row.options+choices),{len(options)+index['chat.'+act]}


def extras(acts):
    names=('schemas/tools/drawing.sop','schemas/tools/chat.sop','worlds/drawing/catalog.csv')
    return {**{name:(ROOT/name).read_bytes() for name in names},
            'speech.json':json.dumps(acts,separators=(',',':'),sort_keys=True).encode()}
