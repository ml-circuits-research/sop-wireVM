"""Check whether the topic-switch effect survives abbreviated follow-up questions."""
from change import topics,examples,words,folder,base,root,work,reading,subprocess,sys,time,json,defaultdict,Counter
folder=work/'abbreviated'
folder.mkdir(exist_ok=True)
def panel():
    keys=topics()[32:]
    article=lambda k: ('an ' if k[0] in 'aeiou' else 'a ')+k
    for j,k in enumerate(keys):
        prev=keys[(j+11)%32]
        for style,text in [('short',f'And {article(k)}?'),('about',f'What about {article(k)}?')]:
            for t,q in enumerate([f'Can you tell me something about {article(prev)}?',text]):
                yield dict(user=q,turn=str(t+1),subject=k,prior=prev,group=style)
def run(tags):
    prompts=list(panel())
    assert reading.reader_name()=='rvss'
    parsed=reading.read([p['user'] for p in prompts],jobs=2)
    assert all(parsed)
    (folder/'rvss-inputs.json').write_text(json.dumps([dict(r,input=[c]) for r,c in zip(prompts,parsed,strict=True)]))
    for tag in tags:
        for i in range(200):
            if (root/tag/'train.json').exists():break
            time.sleep(3)
        model=base/'models/e23'/tag/'browser.zip'
        subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model,'rvss',folder,'greedy',folder/(tag+'.json')],check=True)
def report():
    references=defaultdict(set)
    for d,k,_,ts in examples():
        if d!='humor':references[k].add(words(ts[-1]['text']))
    result={}
    for p in sorted(folder.glob('*64-*.json')):
        counts=defaultdict(Counter)
        for q,r in zip(panel(),json.loads(p.read_text()),strict=True):
            if q['turn']=='1':continue
            reply=words(r['text'])
            counts[q['group']].update(n=1,correct=int(reply in references[q['subject']]),
                subject=int(q['subject'] in reply),previous=int(q['prior'] in reply))
        result[p.stem]=counts
        print(p.stem,*(v['correct'] for v in counts.values()))
    (root/'abbreviated.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:run(sys.argv[1:])
    report()
