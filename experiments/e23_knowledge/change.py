"""Control the previous topic while retaining a free first reply. Compare with the same question alone."""
from study import topics,examples,base,root,work
from score import words
from collections import defaultdict,Counter
from wirevm import reading
import json,sys,subprocess,time
folder=work/'change'
folder.mkdir(exist_ok=True)
def create():
    keys=topics()
    probes=[]
    for j,k in enumerate(keys):
        prev=keys[(j+11)%32+(j//32)*32]
        a=lambda x:('an ' if x[0] in 'aeiou' else 'a ')+x
        for i,q in enumerate([f'Can you tell me something about {a(prev)}?',f'Can you tell me something about {a(k)}?']):
            probes.append(dict(user=q,turn=str(i+1),subject=k,prior=prev,group='A' if j<32 else 'B'))
    assert reading.reader_name()=='rvss'
    circuits=reading.read([p['user'] for p in probes],jobs=2)
    assert all(circuits)
    (folder/'rvss-inputs.json').write_text(json.dumps([dict(r,input=[c]) for r,c in zip(probes,circuits,strict=True)]))
def test(tags):
    for t in tags:
        for i in range(300):
            if (root/t/'train.json').exists():break
            time.sleep(3)
        model=base/'models/e23'/t/'browser.zip'
        subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model,'rvss',folder,'greedy',folder/(t+'.json')],check=True)
def report():
    facts=defaultdict(set)
    for d,k,_,ts in examples():
        if d!='humor':facts[k].add(words(ts[-1]['text']))
    inputs=json.loads((folder/'rvss-inputs.json').read_text())
    panel=json.loads((work/'rvss-inputs.json').read_text())
    report={}
    for path in sorted(folder.glob('*64-*.json')):
        solo=work/(path.stem+'-rvss.json')
        if not solo.exists():continue
        groups=defaultdict(Counter)
        outputs=json.loads(path.read_text())
        alone={q['subject']:(q,r) for q,r in zip(panel,json.loads(solo.read_text()),strict=True) if q['kind']=='fact'}
        for q,r in zip(inputs,outputs,strict=True):
            if q['turn']=='1':continue
            k=q['subject']
            one,ref=alone[k]
            assert one['input']==q['input']
            out=words(r['text'])
            groups[q['group']].update(n=1,alone=int(words(ref['text']) in facts[k]),correct=int(out in facts[k]),
                previous_word=int(q['prior'] in out),previous_answer=int(out in facts[q['prior']]),current_word=int(k in out))
        report[path.stem]=groups
        print(path.stem,dict(groups['B']))
    (root/'change.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:
        create()
        test(sys.argv[1:])
