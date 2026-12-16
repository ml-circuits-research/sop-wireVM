"""Post hoc audits. Reuse complete verified inputs, report both interventions."""
import csv,io,json
from collections import Counter
import numpy as np
from issue_data import BASE,WORK,FIELDS,load,syntax,published,textdata,save,digest
from measure_issues import run_arm
from fit_issues import pack,DELTA,policy
from intervals import compare
from wirevm.tools.choice_reference import candidates,tokens
from wirevm.toolvss import ToolChat
from wirevm.reading import Readings
from measure_issues import session,controls


def symbols():
    gs=syntax()
    data=json.loads((BASE/'natural.json').read_text())['outputs']
    targets=list(published(data['domain'],data['sha']))
    counts=Counter()
    pairs=[]
    checks=[]
    errors=[]
    for r,t in zip(load('test'),targets,strict=True):
        assert all(r[k]==t[k] for k in ('dialogue','turn','slot','service'))
        label=int(r['target'])
        choices=r['choices'].split('|')
        sop=[gs[s] for s in textdata.sentences(r['utterance'])]
        options=candidates(sop,choices,r['previous'].split('+'))
        literal=(label>=0 and tokens(choices[label])==tokens(r['utterance']))
        counts['standalone_labels']+=int(literal)
        predicted=next((j for j,(_,_,licensed) in enumerate(options) if licensed),-1) if options else -2
        learned=int(t['learned'])
        counts['correct' if predicted==label and label>=0 else 'abstained' if predicted==label else
               'miss' if predicted==-1 else 'unread' if predicted==-2 else
               'false' if label<0 else 'wrong']+=1
        pairs.append((r['dialogue'],predicted==label,learned==label))
        checks.append([r['dialogue'],r['turn'],r['service'],r['slot'],label,predicted,learned])
    return dict(mentions=counts,learned_vs_mentions=compare(pairs,77001),
                outputs=save('mentions','dialogue turn service slot expected mention learned',checks))


def diagnostic():
    with np.load(DELTA,allow_pickle=False) as archive:
        raw=pack({**dict(archive),**policy('without_net'),'issue_require_available':np.array(True)},'E77-audit')
    (WORK/'audit.zip').write_bytes(raw)
    reader=Readings('rvss')
    reader.known=syntax()
    bot=ToolChat(io.BytesIO(raw),reader=reader)
    cat={r['key']:{k:r[k] for k in ('name','city','address')} for r in load('catalog')}
    rows=load('panel')
    observed=[session(bot,cat,r) for r in rows]
    checks=controls(bot,cat,rows)
    assert reader.fresh==0
    for arm in ['parent','learned','available']:
        path=WORK/(arm+'-traces.json')
        assert digest(path.read_bytes())==json.loads((BASE/'execution.json').read_text())[arm]['sha']
    a=json.loads((WORK/'available-traces.json').read_text())
    p=json.loads((WORK/'parent-traces.json').read_text())
    primary=json.loads((WORK/'learned-traces.json').read_text())
    with (BASE/'examples.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['case','kind','input','parent','learned','available','no_network_available','calls','source'])
        for i in [0,1,2,3,16,17,42,43]:
            for s in range(4):
                x,y,z,v=[rs[i]['trace'][s] for rs in [p['primary'],primary['primary'],a['primary'],observed]]
                writer.writerow([rows[i]['case'],rows[i]['kind'],x['input'],x['output'],y['output'],
                                 z['output'],v['output'],' '.join(v['calls']),' '.join(v['origin'] or [])])
        for j,r in enumerate(checks):
            if r['case']=='0':
                x,y,z,v=[rs[j]['trace'][-1] for rs in [p['controls'],primary['controls'],a['controls'],checks]]
                writer.writerow([r['case'],r['mode'],x['input'],x['output'],y['output'],
                                 z['output'],v['output'],' '.join(v['calls']),' '.join(v['origin'] or [])])
    return dict(bytes=len(raw),sha=digest(raw),strict=sum(r['strict'] for r in observed),
                n=len(rows),n_control=len(checks),failed_controls=Counter(r['mode'] for r in checks if not r['passed']),
                empty=sum(not t['output'] for r in observed+checks for t in r['trace']),
                controls=sum(r['mode']!='aside' for r in checks),aside=sum(r['mode']=='aside' for r in checks))


if __name__=='__main__':
    result=symbols()
    print(result,flush=True)
    result['execution']=diagnostic()
    (BASE/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['execution'])
