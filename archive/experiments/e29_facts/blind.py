"""A manual review of 30 matched social turns. Keep the randomization key outside Git."""
from pathlib import Path
import csv,json,random,hashlib,sys,os
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e25_point'))
from panel import sessions,base
import itertools


def main():
    place=base/'e29/blend'
    names=['circuit6-8','point12-8','wire12-8']
    panel={(d,uid):ts for d,uid,ts in sessions() if d=='social'}
    candidates=[(uid,j) for (_,uid),ts in panel.items() for j,t in enumerate(ts) if t['group']=='social']
    assert len(candidates)==131
    key=place/'blind-seed'
    if not key.exists():key.write_bytes(os.urandom(32))
    rand=random.Random(key.read_bytes())
    rand.shuffle(candidates)
    pairs=[direction for a,b in itertools.combinations(names,2) for direction in ((a,b),(b,a)) for _ in range(5)]
    rand.shuffle(pairs)
    # Selected histories can run independently while the full panel is still being scored.
    answers={}
    for tag in names:
        cache=base/f'e28/{tag}-free.json'
        if cache.exists():
            output=json.loads(cache.read_text())
        else:
            sys.path.insert(0,str(root.parent/'e28_scale'))
            from assess import predict,torch
            assert not torch.cuda.is_available()
            ends={}
            for (uid,j),pair in zip(candidates[:30],pairs,strict=True):
                if tag in pair:ends[uid]=max(ends.get(uid,0),j+1)
            items=[('social',uid,panel['social',uid][:n]) for uid,n in ends.items()]
            output=predict((tag,0,items))
        answers[tag]={uid:ts for d,uid,ts in output if d=='social'}
        print(tag,len(answers[tag]),flush=True)
    def render(uid,turn,tag):
        lines=[]
        for i,t in enumerate(panel['social',uid][:turn+1]):
            text=answers[tag][uid][i]['text'].strip() or '[no reply]'
            lines.extend(['You: '+t['text'],'Bot: '+text])
        return ' / '.join(' '.join(s.split()) for s in lines)
    out=root/'blind-30.csv'
    lookup=[]
    with out.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['id','message','chat_A','chat_B','preference_A_B_tie_neither','notes'])
        for i,((uid,j),(a,b)) in enumerate(zip(candidates[:30],pairs,strict=True),1):
            row=panel['social',uid][j]
            w.writerow([i,row['text'],render(uid,j,a),render(uid,j,b),'',''])
            lookup.append([i,uid,j,a,b])
    (place/'blind-key.json').write_text(json.dumps(dict(rows=lookup,sha256=hashlib.sha256(out.read_bytes()).hexdigest())))


if __name__=='__main__':main()
