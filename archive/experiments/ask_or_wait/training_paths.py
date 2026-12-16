"""Generate training labels by forking the existing policy once, with the same earlier observations."""
from datetime import date
import json
from multiprocessing import get_context
import os
from pathlib import Path
from zipfile import ZipFile
import torch

from binder import side
import freeze_questions as q
from simulation import respond

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ['UDATA'])
PARENTS = DATA.parent
PLAN = q.sha((HERE/'protocol.md').read_bytes())


def build(schema,fold,origin):
    f = q.f
    held = PARENTS/'obligation'/str(fold)
    catalog = PARENTS/'question-value'/str(fold)/'anticipation.npz'
    obligations = HERE.parent/'obligations'
    hashes = {}
    base = DATA/('base-'+str(fold)+'.zip')
    with ZipFile(base,'w') as archive:
        for key,name,ref in [('selector',held/'trajectory-3101.npz',q.load(obligations/'movement.json')['folds'][fold]['training']['sha256']),
                             ('binder',held/'binder.npz',q.load(obligations/'binders.json')['folds'][fold]['model'])]:
            blob = name.read_bytes()
            assert q.sha(blob)==ref
            hashes[key]=ref
            archive.writestr(key+'.npz',blob)
    hashes['catalog'] = q.sha(catalog.read_bytes())
    assert hashes['catalog']==q.load(HERE.parent/'question_value/parents.json')['folds'][fold]['destination']['sha256']
    machine = f.Interpreter(schema,base,*f.networks(),year=origin.year)
    core = f.PathPolicy(schema,f.CatalogModel.load(catalog),f.Dialogue(machine,schema))
    names = f.EntryEvidence(schema,machine.codec,f.MODEL,origin=origin)
    ground = q.GroundedPolicy(core,names,filtered=True)
    return q.ContractPolicy(ground,q.ContractGrounding(schema,q.Votes.load(q.TABLE))),hashes


def setup():
    global policies,offers,ds,syntax
    schema,series = q.source('train')
    ds = dict(series)
    syntax,meta = q.f.read(series)
    prior = q.load(q.f.PREV/'table.json')
    assert prior['reader']==meta and prior['sha256']==q.sha(q.f.MODEL.read_bytes())
    assert q.sha(q.TABLE.read_bytes())==q.load(q.PREV/'residual.json')['sha256']
    origin = date.fromisoformat(prior['origin'])
    offers = q.Offers(schema)
    policies = []
    folds = []
    for fold in (0,1):
        method,hashes = build(schema,fold,origin)
        trained = [n for n in ds if side(n)!=fold]
        digest = q.sha(json.dumps(trained).encode())
        for path in ('binders','movement'):
            assert q.load(HERE.parent/'obligations'/(path+'.json'))['folds'][fold]['sha256']==digest
        assert len(trained)==q.load(HERE.parent/'question_value/parents.json')['folds'][fold]['dialogs']
        folds.append(dict(held=fold,parents=hashes,fit=len(trained),fit_sha256=digest))
        policies.append(method)
    return dict(protocol=PLAN,folds=folds,reader=meta,dialogues=len(ds))


def project(n):
    turns = ds[n]
    history = []
    policy = policies[side(n)]
    session = q.OneChoice(offers)
    active = {0,1}
    errors = [0,0]
    question = None
    for i in range(0,len(turns),2):
        user = turns[i][0]
        history.append((user,syntax[user],None))
        d = policy.propose(history)
        base = (d.projection.contract.name,d.values) if d and d.complete else None
        predictions = [base,base]
        offer = session.ask(history,d)
        if offer:
            assert active=={0,1} and not base
            key,menu = offer
            # Only the simulated interlocutor can read its future goal.
            goal = next((r for _,r in turns[i+1::2] if r),None)
            choice = respond(goal,menu.service,menu.role,[o.value for o in menu.options])
            predictions[1] = session.reply(history,key,choice)
            question = dict(turn=i,public=int(menu.options[0].source=='public'),
                            size=len(menu.options),method=d.projection.contract.name,role=menu.role)
        answer,obs = turns[i+1]
        expected = obs[:2] if obs else None
        if offer:
            question['productive'] = int(bool(predictions[1] and predictions[1]==expected))
        for j in tuple(active):
            if predictions[j]!=expected:
                errors[j] = int(bool(predictions[j]))
                active.remove(j)
        if not active:
            break
        agreed = predictions[min(active)]
        assert all(predictions[a]==agreed for a in active)
        history.append((answer,syntax[answer],(*agreed,obs[2]) if agreed else None))
    if question:
        after = int(1 in active and question['productive'])
        before = int(0 in active)
        question.update(gain=int(after>before),loss=int(before>after),harm=int(errors[1]>errors[0]),
                        before=before,after=after)
        return n,question
    return n,None


if __name__=='__main__':
    torch.set_num_threads(1)
    report = setup()
    rows = []
    with get_context('fork').Pool(12) as pool:
        for j,(n,row) in enumerate(pool.imap(project,ds,chunksize=12),1):
            if row:
                rows.append((n,row))
            if j%2000==0:
                print(j,len(rows),flush=True)
    blob = json.dumps(rows,separators=(',',':'),sort_keys=True).encode()
    (DATA/'pairs.json').write_bytes(blob)
    report.update(sha256=q.sha(blob),opportunities=len(rows),
                  totals={k:sum(r[k] for _,r in rows) for k in ('public','before','after','productive','gain','loss','harm')})
    (HERE/'train.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['totals'])
