"""Publish the exact client test inputs. Replay does not require a running model."""
from collections import Counter
import json
import re

from client import MODEL, LEVELS, phrases, render, respond, spoken, visible, wording, jobs
from world import build, STORE, FIELDS, HERE, SERVICE, digest
from prefixes import files, verify
from experiments.e37_planning.export import publish
from wirevm.tools.intervention import Act
from wirevm.tools.dialogue_space import pieces

BASE = 'service-dialogues'
FORM = ('goal','level','seed','attempt','retry','reason','retry_reason','form','opening','novel')
GOAL = ('goal','source','method',*FIELDS,'hidden')


def save(group, header, rows):
    return publish('toolVSS/'+BASE+'-'+group+'-v1',header,rows)


def load(group, sha):
    from outcomes import fetch
    return list(fetch(BASE+'-'+group,sha))


def training():
    seen = set()
    for _, name, batch in files(('train',)):
        if name == 'schema.json':
            assert not any(x['service_name'] == SERVICE for x in batch)
        else:
            for dialog in batch:
                assert SERVICE not in dialog['services']
                for t in dialog['turns'][::2]:
                    seen.add(tuple(pieces(t['utterance'])))
    return seen


def fidelity():
    """Independent historical check. Future call is a private reconstruction for this check only."""
    checks = []
    for _, name, batch in files(('test',)):
        if name == 'schema.json':
            continue
        for dialog in batch:
            future = None
            turns = dialog['turns']
            for i in reversed(range(1,len(turns),2)):
                f = next((f for f in turns[i]['frames'] if f['service']==SERVICE),None)
                if not f:
                    future = None
                    continue
                if f.get('service_call'):
                    future = f['service_call']['parameters']
                    continue
                asked = {a['slot'] for a in f['actions'] if a['act']=='REQUEST'}
                if not future or not asked or not asked <= set(FIELDS) or not asked <= future.keys():
                    continue
                act = Act.ask(SERVICE,asked)
                response, sent = respond(act,future)
                truth = {(a['slot'],v) for g in turns[i+1]['frames'] if g['service']==SERVICE
                         for a in g['actions'] if a['act']=='INFORM' for v in a['canonical_values']}
                predicted = set(sent.items())
                checks.append((dialog['dialogue_id'], i, '|'.join(act.fields), response,
                               len(truth), int(predicted <= truth), int(predicted == truth)))
    return checks


def check(goal,level,row):
    parts = phrases(goal,level)
    form, text, reason, issue = wording(row['attempt'], row['retry'], parts)
    assert (form,text,reason,issue)==tuple(row[k] for k in ('form','opening','reason','retry_reason'))
    for key, phrase in parts.items():
        assert text.casefold().count(phrase.casefold()) == 1
    for key,value in goal[3].items():
        if key not in visible(goal,level):
            assert not re.search(r'\b'+re.escape(spoken(value))+r'\b',text,re.I)
    assert row['goal']==goal[0] and row['level']==level
    return text


def fresh(goals):
    known = training()
    for i, goal, level in jobs(goals):
        path = STORE/f'{goal[0]}-{level}.json'
        second = path.with_suffix('.retry.json')
        original = json.loads(path.read_text())
        first = original['form']
        assert original['input']['seed']==1379+i and original['input']['model']==MODEL
        retry = json.loads(second.read_text())['form'] if second.exists() else ''
        form, text, reason, issue = wording(first,retry,phrases(goal,level))
        assert (bool(reason) and reason != 'duplicate')==second.exists()
        item = (goal[0],level,i+1379,first,retry,reason,issue,form,text,int(tuple(pieces(text)) not in known))
        check(goal,level,dict(zip(FORM,item)))
        yield item


def freeze():
    world, goals, counts, audit = build()
    forms = list(fresh(goals))
    checks = fidelity()
    meta = {'archive':verify(),'service':counts,'model':MODEL,'keys':digest(goals),
            'protocol':digest((HERE/'protocol.md').read_text()),'fidelity':{
                'requested':sum(x[-2] for x in checks),'all':sum(x[-1] for x in checks),'n':len(checks)},
            'rejections':dict(Counter(x[5] or 'passed' for x in forms)),
            'retries':dict(Counter(x[6] or 'passed' for x in forms if x[5]))}
    for level in LEVELS:
        rows = [x for x in forms if x[1]==level]
        meta[level] = dict(n=len(rows),novel=sum(x[-1] for x in rows),
                           fallback=sum(bool(x[6]) for x in rows),
                           frames=len({tuple(pieces(re.sub(r'\[TRIP\]( \[\w+\])*', '[ROUTE]', x[7]))) for x in rows}))
    print(json.dumps(meta,indent=2))
    targets = [(uid,source,name[1],*(req.get(k,'') for k in FIELDS),'|'.join(hidden))
               for uid,source,name,req,hidden in goals]
    meta['manifests'] = {
        'client':save('client',FORM,forms),'goals':save('goals',GOAL,targets),
        'service':save('service',('source','method','expected','actual','missing','extra'),audit),
        'fidelity':save('fidelity',('dialogue','turn','fields','reply','recorded_pairs',
                                    'all_requested','exact'),checks)}
    (HERE/'frozen.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    freeze()
