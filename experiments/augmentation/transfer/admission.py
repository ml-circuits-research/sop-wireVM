"""Admission checks for two separately frozen selections of reviewed simulations."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from intervals import TAGS

HERE = Path(__file__).resolve().parent
# experiments/editor also has a freeze.py on the usual training PYTHONPATH.
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1]/'simulated_conversation')]
from bank import require, selected, sha
from curate import Edition, EXECUTOR_FORMAT
from archive import string


def read(path):
    return json.loads(path.read_bytes())


def key(row):
    return row['session'],row['turn']


def tags(path, report):
    known = {key(r) for r in report['turns']}
    required = {key(r) for r in report['turns'] if r['example']=='target'}
    labels = defaultdict(set)
    with path.open(newline='',encoding='utf8') as f:
        data = csv.DictReader(f)
        require(data.fieldnames==['session','turn','category'],'Expected session,turn,category')
        for row in data:
            k = row['session'],int(row['turn'])
            tag = row['category']
            require(None not in row and k in known and tag in TAGS,'Unknown review turn or category')
            require(tag not in labels[k],f'Duplicate category at {k}')
            labels[k].add(tag)
            require('other' not in labels[k] or len(labels[k])==1,
                    f'Exclusive category other at {k}')
    require(required<=labels.keys(),f'Missing tags for {len(required-labels.keys())} targets')
    return {k:sorted(v) for k,v in labels.items()}


def join(report,groups,transfer=False):
    """Join compressed clock to original author/reviewer turn, including earlier skips."""
    split = 'transfer' if transfer else 'train'
    if transfer:
        require(report['format']=='simulated-evaluation-v1' and report['judges'],
                'Expected an independent reviewed selection')
        require(not any(r.get('step_review') for r in report['turns']),
                'Transfer requires whole approved requests')
        eligible = {}
        for r in report['turns']:
            if r['example']=='skip':
                continue
            k = r['source'],r['session'],r['committed_turn']
            require(k not in eligible and r['example'] in ('target','context'),'Ambiguous or invalid clock')
            votes = r['judges']
            allowed = {'accept'} if r['example']=='target' else {'accept','context'}
            require(votes.keys()>=set(report['judges']) and all(v['verdict'] in allowed for v in votes.values()),
                    'Missing or invalid review')
            eligible[k] = r
    else:
        eligible = selected(report)
    require(len({key(r) for r in report['turns']})==len(report['turns']),'Duplicate source turn')
    mapped = {}
    for group in groups:
        sid = group[0]['session']
        source = group[0]['source']
        require(any(r['example']=='target' for r in group),'Empty selection')
        for i,r in enumerate(group):
            require((r['source'],r['session'],r['turn'])==(source,sid,i)
                    and r['module']=='simulated' and r['split']==split,'Unexpected recipe')
            status = eligible.pop((source,sid,i),None)
            require(status and status['example']==r['example'] and key(r) not in mapped,
                    'Unreviewed or repeated recipe')
            mapped[key(r)] = key(status)
    require(not any(r['example']=='target' for r in eligible.values()),'Missing accepted target')
    return mapped


def objectives(rows):
    items = defaultdict(list)
    for row in rows:
        items[row['session']].append(tuple(sorted((k,string(v)) for k,v in row.items() if k!='session')))
    return {k:tuple(sorted(v)) for k,v in items.items()}


def goal_digest(obj, design=None):
    if design == 'open':
        # A free conversation has attribution only. Domain-separate it from
        # objectives, keeping the independent public-input overlap test below.
        require(len(obj)==1, 'Expected one open conversation brief')
        row = dict(obj[0])
        require(row['kind']=='brief' and row['field']=='style' and row['item']=='human'
                and row['value'].strip(), 'Invalid open conversation brief')
        return sha256(b'open-brief\0'+row['value'].casefold().encode()).hexdigest()
    # A change in style alone is not a new goal.
    content = [row for row in obj if dict(row)['kind']!='brief']
    require(content,'No objectives')
    return sha256(json.dumps(content,ensure_ascii=False).casefold().encode()).hexdigest()


def bind_goals(info, goals, sessions):
    from transfer_goals import generate,manifest,digest
    require(info.get('design')=='transfer' and info.get('purpose')=='evaluation',
            'Evaluation requires a transfer edition')
    seed,count = info['seed'],info['attempted']['sessions']
    expected = manifest(seed,count)
    plans = list(generate(seed,count))
    require(not expected['overlap'] and expected['goals_sha256']==digest(plans)
            and dict(expected['families'])=={k:v['attempted'] for k,v in info['families'].items()},
            'Changed goal generator')
    encoded = subprocess.check_output(['node',str(HERE/'serialize-goals.mjs')],
                                      input=json.dumps(plans).encode())
    reference = objectives(json.loads(encoded))
    by_goal = { (plans[int(k)]['family'],v): int(k) for k,v in reference.items() }
    require(len(by_goal)==count,'Duplicate private goals')
    mapping = {}
    for sid,obj in goals.items():
        index = by_goal.pop((sessions[sid]['family'],obj),None)
        require(index is not None,'Unknown or repeated transfer objective')
        mapping[sid] = expected['sessions'][index]
    return dict(manifest_sha256=digest(expected),goals_sha256=expected['goals_sha256'],
                configuration_sha256=expected['configuration_sha256'],attempts=count,retained=mapping)


class Cohort:
    def __init__(self, folder, repo, transfer=False):
        self.inputs = read(folder/'inputs.json')
        self.report = read(folder/'report.json')
        info = self.inputs
        require(info['variant']=='twice' and info['totals']==self.report['totals'],'Selection mismatch')
        purpose = 'evaluation' if transfer else 'training'
        require(info.get('purpose')==purpose and ('encoder' in info)!=transfer
                and list(info[purpose+'_sources'])==info['modules'],'Wrong frozen selection')
        require(('training_sources' in info)!=transfer and ('evaluation_sources' in info)==transfer,
                'Mixed training and evaluation inputs')
        for name,field in [('groups.jsonl','stream'),('report.json','selection')]:
            require(sha(folder/name)==info[name],f'Changed {name}')
            if 'encoder' in info:
                require(info[name]==info['encoder'][field],'Different encoder selection')
        require(self.report['stream_sha256']==info['groups.jsonl'],'Unexpected recipe stream')
        self.groups = []
        with (folder/'groups.jsonl').open() as f:
            for line in f:
                group, = json.loads(line)
                self.groups.append(group)
        self.original = join(self.report,self.groups,transfer)
        executor = self.report["format"] == EXECUTOR_FORMAT
        if executor:
            require(self.report["training_sources"] == info["training_sources"], "Different executor sources")
        require(self.groups and len(self.groups)==info['totals'][purpose+'_sessions']
                and len(self.targets())==info['totals']['target']
                and ('encoder' not in info or info['totals']['target']==info['encoder']['requests']),
                'Invalid frozen counts')
        self.sessions,self.goals,self.actors,self.seeds = set(),set(),set(),set()
        self.metadata = dict(freeze_sha256=sha(folder/'inputs.json'),revision=info['revision'],modules=[])
        require(info['modules']==[m['source'] for m in self.report['modules']],'Source list mismatch')
        for entry in self.report['modules']:
            name = entry['source']
            require(Path(name).name==name and name.startswith('simulated-conversation-'),'Invalid edition')
            edition = Edition(repo/'dataset/assistant'/name)
            require(edition.stamp==entry,'Edition changed since freeze')
            actor,seed = edition.info['human']['model'],edition.info['seed']
            require(actor and seed,'Missing simulated actor or seed')
            sessions = {r['session']:r for r in edition.rows('sessions')}
            goals = objectives(edition.rows('objectives'))
            require(goals.keys()==sessions.keys()=={r['session'] for r in self.report['turns'] if r['source']==name}
                    and all(s['human']==actor for s in sessions.values()),'Unbound human or session')
            require(self.sessions.isdisjoint(sessions),'Repeated session across editions')
            self.sessions.update(sessions)
            self.actors.add(actor.casefold())
            self.seeds.add(seed)
            design = edition.info['design'] if executor else None
            self.goals.update(goal_digest(obj,design) for obj in goals.values())
            item = dict(source=name,actor=actor,seed=seed,manifest=entry['manifest'])
            if transfer:
                require(info['evaluation_sources'][name]==dict(seed=seed,design='transfer',purpose='evaluation'),
                        'Different transfer source')
                item.update(bind_goals(edition.info,goals,sessions))
            else:
                from freeze import training_source
                require(training_source(edition.info,executor)==info['training_sources'][name],
                        'Transfer set in training selection')
            self.metadata['modules'].append(item)

    def targets(self):
        return [r for g in self.groups for r in g if r['example']=='target']


def disjoint(train,panel):
    for check in ('sessions','actors','seeds','goals'):
        require(not getattr(train,check).intersection(getattr(panel,check)),f'Overlap in {check}')
    require(not set(train.inputs['modules']).intersection(panel.inputs['modules']),'Shared edition')
    stamps = {tuple(m['stamps'][k] for k in ('schema','menu','catalog','library','readerModel'))
              for source in (train,panel) for m in source.report['modules']}
    require(len(stamps)==1,'Different schema, menu, library or reader')


def select(train,training_keys,panel,eval_keys,labels):
    """Compute and record exclusions before loading either policy."""
    seen = set(training_keys.values())
    normalize = lambda r: ' '.join(r['text'].casefold().split())
    texts = {normalize(r) for g in train.groups for r in g}
    retained,excluded,unique = {},[],set()
    same_text = 0
    for row in panel.targets():
        k = key(row)
        sid,turn = panel.original[k]
        public = eval_keys[k]
        require(public not in unique,'Duplicate evaluation target')
        unique.add(public)
        if public in seen:
            excluded.append(dict(session=sid,turn=turn,public_sha256=public))
        else:
            same_text += normalize(row) in texts
            retained[k] = dict(session=sid,turn=turn,categories=labels[(sid,turn)])
    return retained,dict(train_public_inputs=len(seen),eval_targets=len(unique),
                         same_text_different_input_kept=same_text,excluded=excluded,
                         scored=len(retained),sessions=len({r['session'] for r in retained.values()}))
