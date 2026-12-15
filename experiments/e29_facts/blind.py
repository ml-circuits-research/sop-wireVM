"""A manual review of 30 matched social turns. Keep the randomization key outside Git."""
from pathlib import Path
import csv,json,random,hashlib,sys,os
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e25_point'))
from panel import sessions,base
import itertools


def main():
    place=base/'e29/blend'
    names=['wire12-8','point12-8','circuit6-8']
    panel={(d,uid):ts for d,uid,ts in sessions() if d=='social'}
    candidates=[(uid,j) for (_,uid),ts in panel.items() for j,t in enumerate(ts) if t['group']=='social']
    assert len(candidates)==131
    answers={}
    for tag in names:
        output=json.loads((base/f'e28/{tag}-free.json').read_text())
        answers[tag]={uid:ts for d,uid,ts in output if d=='social'}
        assert set(answers[tag])=={uid for _,uid in panel}
    key=place/'blind-seed'
    if not key.exists():key.write_bytes(os.urandom(32))
    rand=random.Random(key.read_bytes())
    rand.shuffle(candidates)
    pairs=[direction for a,b in itertools.combinations(names,2) for direction in ((a,b),(b,a)) for _ in range(5)]
    rand.shuffle(pairs)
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
