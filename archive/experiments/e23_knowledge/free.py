"""Free dialogue review with concealed model names and distinct histories."""
import csv,json,random,sys,subprocess
from extract import base,work,root
from wirevm import reading
folder=work/'free'
folder.mkdir(exist_ok=True)
with (root/'free.csv').open() as f:turns=list(csv.DictReader(f))
def run(tags):
    assert reading.reader_name()=='rvss'
    cs=reading.read([r['user'] for r in turns],jobs=2)
    assert all(cs)
    (folder/'rvss-inputs.json').write_text(json.dumps([dict(r,input=[s]) for r,s in zip(turns,cs,strict=True)]))
    for t in tags:
        model=base/'models'/('e18/wave-22/brief' if t=='brief' else 'e23/'+t)/'browser.zip'
        subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model,'rvss',folder,'greedy',folder/(t+'.json')],check=True)
def blind(tags):
    data={t:json.loads((folder/(t+'.json')).read_text()) for t in tags}
    rng=random.Random('e23-fresh-dialogue-2' if 'continue64-8' in tags else 'e23-fresh-dialogue-1')
    labels={}
    for j,r in enumerate(turns):
        if r['turn']=='1':
            order=tags.copy()
            rng.shuffle(order)
            labels[r['session']]=order
        print(r['session']+'.'+r['turn'],r['user'])
        print(' | '.join(data[t][j]['text'] or '[empty]' for t in order))
    (folder/'mapping.json').write_text(json.dumps(labels))
def rate(scores):
    keys=json.loads((folder/'mapping.json').read_text())
    from collections import Counter,defaultdict
    counts=defaultdict(Counter)
    assert len(scores)==len(turns)
    for r,x in zip(turns,scores,strict=True):
        for t,c in zip(keys[r['session']],x,strict=True):
            assert c in 'dngx'
            counts[t][c]+=1
    result={}
    for t,count in counts.items():
        rows=json.loads((folder/(t+'.json')).read_text())
        grades=[x[keys[r['session']].index(t)] for r,x in zip(turns,scores)]
        result[t]=dict(counts=count,plausible=len(turns)-count['x'],rows=[dict(text=x['text'],grade=g) for x,g in zip(rows,grades)])
        print(t,count)
    (root/(sys.argv[1]+'.json' if sys.argv[1]=='followup' else 'free.json')).write_text(json.dumps(result,indent=1)+'\n')
def ballot(_):
    pair=['brief','continue64-8']
    data={t:json.loads((folder/(t+'.json')).read_text()) for t in pair}
    rng=random.Random('e23-user-ab')
    mapping={}
    with (root/'ballot.csv').open('w') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['session','turn','user','A','B','preference','comment'])
        for i,q in enumerate(turns):
            if q['turn']=='1':
                rng.shuffle(pair)
                mapping[q['session']]=list(pair)
            writer.writerow([q['session'],q['turn'],q['user'],*(data[t][i]['text'] for t in pair),'',''])
    (folder/'ballot-key.json').write_text(json.dumps(mapping))
if __name__=='__main__':
    {'run':run,'blind':blind,'rate':rate,'followup':rate,'ballot':ballot}[sys.argv[1]](sys.argv[2:])
