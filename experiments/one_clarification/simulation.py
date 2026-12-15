"""Only the simulated user sees its next goal. No access to predicted method or other assignments."""
import json
from freeze_questions import HERE,PREV,DATA,PLAN,SPLITS,load,sha,nominations,contracts,source
from wirevm.tools.discourse import surface

ARMS = ('silence','choice','form')
FIELDS = ('turn','domain','size','public','offered','answered','earlier','productive','premature',
          'wrong','wrong_transaction','matched','complete','strict')
HEAD = ('dialogue','calls','unseen')+tuple(a+'_'+k for a in ARMS for k in FIELDS)


def respond(future,service,role,options):
    """The simulated user supplies only the requested coordinate of its current goal."""
    if not future or future[0][0]!=service:
        return None
    v = future[1].get(role)
    return v if options is None or v in options else None


def mentioned(turns,i,value):
    w = surface(value)
    if w:
        for text,_ in turns[:i+1:2]:
            tokens = surface(text)
            if any(tokens[j:j+len(w)]==w for j in range(len(tokens)-len(w)+1)):
                return True
    return False


def rollout(turns,preds,gaps,methods,domains,arm):
    record = dict.fromkeys(FIELDS,0)
    record.update(turn=-1,domain=-1,complete=1)
    for j,p in enumerate(preds):
        t = 2*j
        c = methods[p[0]] if p else None
        missing = set(c.required)-p[1].keys() if c else set()
        assert (len(missing)==1)==(t in gaps)
        pred = None if missing else p
        reply = False
        if t in gaps and not record['offered'] and arm!='silence':
            k,menu = gaps[t]
            assert missing=={k}
            if arm=='form' or menu:
                options = None if arm=='form' else [o['value'] for o in menu['options']]
                record.update(turn=t,domain=domains[c.service.rsplit('_',1)[0]],offered=1,
                              size=len(options or ()),public=int(bool(options and menu['options'][0]['source']=='public')))
                goal = next((r for _,r in turns[t+1::2] if r),None)
                v = respond(goal,c.service,k,options)
                if v is not None:
                    reply = True
                    record['answered'] = 1
                    record['earlier'] = int(mentioned(turns,t,v))
                    pred = p[0],p[1]|{k:v}
        actual = turns[t+1][1]
        expected = actual[:2] if actual else None
        if pred!=expected:
            record.update(complete=0,wrong=int(bool(pred)),wrong_transaction=int(bool(pred and c.transactional)),
                          premature=int(reply and expected is None))
            break
        if pred:
            record['matched'] += 1
            if reply:
                record['productive'] = 1
    record['strict'] = int(record['complete'] and (not record['offered'] or record['productive']))
    return tuple(record[k] for k in FIELDS)


def run(split,seen):
    blob = (DATA/(split+'.json')).read_bytes()
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and sha(blob)==frozen[split]['sha256']
    assert frozen['parent']==sha((PREV/'frozen.json').read_bytes())
    schema,series = source('test' if split=='soda' else split)
    ds = dict(series)
    methods = {c.name:c for c in contracts(schema)}
    domains = sorted({s['service_name'].rsplit('_',1)[0] for s in schema})
    labels = {k:j for j,k in enumerate(domains)}
    output = []
    for index,((name,preds),(uid,questions)) in enumerate(zip(nominations(split),json.loads(blob),strict=True)):
        assert name==uid
        gaps = {t:(k,q) for t,k,q in questions}
        if split=='soda':
            turns = [('',None),('',None)]
            key = str(index)
        else:
            turns = ds[name]
            key = name
        calls = [r for _,r in turns if r]
        unseen = bool(calls and calls[0][0][0] not in seen)
        scores = [rollout(turns,preds,gaps,methods,labels,a) for a in ARMS]
        output.append((key,len(calls),int(unseen))+sum(scores,()))
    assert len(output)==frozen[split]['dialogues']
    return output,domains
