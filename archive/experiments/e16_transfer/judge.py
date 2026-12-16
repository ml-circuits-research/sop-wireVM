"""Session-level display and digest checks for free conversation. Exact requests are checked separately."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import csv,json,re,sys
root=Path(__file__).parent

def words(text):
    return re.findall(r"\w+(?:['’-]\w+)*",text.casefold())

def evaluate(path):
    panel=path.stem.split('-')[0]
    src={'fresh':root,'short':root.parent/'e13_dialogue','long':root.parent/'e14_pairs'}[panel]
    with (src/'cases.csv').open() as f:
        cases=list(csv.DictReader(f))
    outputs=json.loads(path.read_text())
    history=[]
    summaries=[]
    seen=set()
    for u,r in zip(cases,outputs,strict=True):
        if u['turn']=='1':
            history=[]
            seen.clear()
        text=r['text']
        history.append((u['user'],text))
        exact=u['group']=='exact'
        verdict='correct' if exact and words(text)==[u['criterion'].casefold()] else 'wrong' if exact else ''
        key=' '.join(words(text))
        uid=sha256(json.dumps([u['criterion'],history],ensure_ascii=False).encode()).hexdigest()
        row=dict(session=u['session'],turn=u['turn'],group=u['group'],verdict=verdict,digest=uid)
        summary=dict(turns=1,valid=int(r.get('valid',False)),errors=int('error' in r),
                     reuse=int(bool(key) and key in seen),drift=r.get('drift',0),trimmed=int(bool(r.get('trimmed',0))))
        seen.add(key)
        summaries.append((u['user'],text,row,summary))
    return summaries

def load():
    path=root/'judgments.csv'
    if not path.exists():return {}
    with path.open() as f:return {r['digest']:r['verdict'] for r in csv.DictReader(f)}

def compare(paths,grades):
    report={}
    for path in paths:
        totals=Counter()
        results=defaultdict(Counter)
        for _,_,row,stats in evaluate(path):
            totals.update(stats)
            results[row['group']][row['verdict'] or grades.get(row['digest'],'pending')]+=1
        report[str(path.relative_to(root))]=dict(results,generation=totals)
    return report

def unrated(paths,grades):
    sessions={}
    for path in paths:
        for user,text,row,_ in evaluate(path):
            if row['turn']=='1':prior=[]
            prior.append((user,text))
            if not row['verdict'] and row['digest'] not in grades:
                sessions[row['digest']]=(row['session'],int(row['turn']),prior.copy())
    return sorted(sessions.items(),key=lambda r:(r[1][0],r[1][1],r[0]))

def main():
    cmd=sys.argv[1]
    if cmd=='rate':
        labels=''.join(sys.argv[2].split())
        paths=sys.argv[3:]
    else:paths=sys.argv[2:]
    files=[root/(name+'.json') for name in paths]
    grades=load()
    if cmd=='summary':
        print(json.dumps(compare(files,grades),indent=2))
        return
    items=unrated(files,grades)
    if cmd in ('show','compact'):
        for i,(key,(s,n,history)) in enumerate(items,1):
            human,answer=history[-1]
            if cmd=='compact':
                print(i,s,n,human,'|',answer)
            else:
                print(i,s,n,human,'|',answer,'| earlier:', ' / '.join(t for _,t in history[:-1]))
    elif cmd=='rate':
        for label,(digest,_) in zip(labels,items,strict=True):
            grades[digest]={'n':'natural','a':'awkward','x':'wrong'}[label]
        with (root/'judgments.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['digest','verdict'])
            w.writerows(sorted(grades.items()))
        print('Recorded',len(items),'ratings')
    else:raise ValueError(cmd)
if __name__=='__main__':main()
