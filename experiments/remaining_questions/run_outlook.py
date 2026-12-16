"""Predict from a public position. Run the independent live comparison only after sealing."""
from multiprocessing import get_context
import json
import torch

from forecast_inputs import PLAN, HERE, STORE, c, q, encode
from learn_outlook import restore, BOOK, ARMS
from fit_actions import SPLITS
from wirevm.tools.intervention import Kind
from wirevm.tools.remaining_questions import frame, propose

SEALED = HERE/'sealed.json'


def select_fields(values):
    return sum(1<<i for i,p in enumerate(values) if p>.5)


def position(messages,own):
    view = c.views[0]
    options = view.project(messages)
    menu = view.menu(messages,own,options)
    pos = frame(options,menu,own)
    choices,method,now,later = propose(menu,pos,*models)
    aims = [select_fields(pos.requested[k]) for k in choices]
    obs = (pos.methods,pos.fields,int(method.argmax()),select_fields(now),select_fields(later),aims)
    return menu,choices,obs


def freeze(uid):
    messages,own,records = [],[],[]
    while True:
        j = len(own)
        text = c.p.ds[uid][2*j][0]
        messages.append((text,c.p.syntax[text]))
        menu,decisions,obs = position(messages,own)
        # For this pass the evaluator can select the demonstration if it exists.
        step = c.records[uid][j] if c.records else None
        goal = c.match(menu.choices,step) if step else 0
        records.append((goal,decisions,obs))
        if not goal or step.kind==Kind.OPERATION:
            return records
        own.append(menu.choices[goal])


def live(uid):
    messages,own,path = [],[],[]
    active = [True]*len(ARMS)
    while any(active):
        i = len(own)
        text = c.p.ds[uid][2*i][0]
        messages.append((text,c.p.syntax[text]))
        menu,decisions,_ = position(messages,own)
        step = c.records[uid][i] if c.records else None
        goal = c.match(menu.choices,step) if step else 0
        path.append([goal,*[k if valid else -1 for valid,k in zip(active,decisions,strict=True)]])
        active = [valid and k>0 and k==goal for valid,k in zip(active,decisions,strict=True)]
        if any(active):
            selected = menu.choices[decisions[active.index(True)]]
            assert selected==step.action and not step.examples
            if selected.kind==Kind.OPERATION:
                assert selected.follows(own[-1] if own else None)
                break
            own.append(selected)
    return path


def through(positions):
    active = [True]*len(ARMS)
    trace = []
    for goal,decisions in positions:
        if not any(active):
            break
        trace.append([goal,*[k if valid else -1 for valid,k in zip(active,decisions,strict=True)]])
        active = [valid and k>0 and k==goal for valid,k in zip(active,decisions,strict=True)]
    return trace


def binary(data):
    return json.dumps(data,separators=(',',':')).encode()


if __name__=='__main__':
    torch.set_num_threads(1)
    models = restore()
    result = dict(design=PLAN,fit=q.sha(BOOK.read_bytes()),arms=list(ARMS))
    for split in SPLITS:
        c.init(split)
        with get_context('fork').Pool(14) as pool:
            records = pool.map(freeze,c.p.ds,chunksize=7)
        blob = binary(records)
        (STORE/(split+'-choices.json')).write_bytes(blob)
        print(split,'sealed',q.sha(blob),flush=True)
        with get_context('fork').Pool(14) as pool:
            paths = pool.map(live,c.p.ds,chunksize=7)
        assert paths==[through((k,d) for k,d,_ in seq) for seq in records]
        result[split] = dict(sealed=q.sha(blob),live=q.sha(binary(paths)),positions=sum(map(len,paths)),
                             order=q.sha(binary(list(c.p.ds))))
        print(split,'replayed',result[split],flush=True)
    SEALED.write_text(json.dumps(result,indent=2)+'\n')
