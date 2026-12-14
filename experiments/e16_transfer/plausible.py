"""Contextual small-talk review. A generic but unremarkable reply can pass even if it solves nothing."""
import csv,json,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from judge import root,words

labels=dict(n='natural',g='generic',t='off_topic',c='contradiction',r='loop',b='broken')
acceptable={'natural','generic'}
def read(panel):
    path=root/('plausibility-'+panel+'.csv')
    if not path.exists():return {}
    with path.open() as f:
        rows=list(csv.DictReader(f))
    grades={r['sha256']:r['label'] for r in rows}
    assert len(grades)==len(rows) and set(grades.values())<=set(labels.values())
    return grades

def cases(panel):
    folder={'fresh':root,'long':root.parent/'e14_pairs','short':root.parent/'e13_dialogue'}[panel]
    with (folder/'cases.csv').open() as f:return list(csv.DictReader(f))

def inspect(panel,file,options=False):
    data=json.loads((root/(file+'.json')).read_text())
    for u,r in zip(cases(panel),data,strict=True):
        if u['turn']=='1':history=[]
        human=u['user']
        actual=r['text']
        texts=[actual]
        if options and 'search' in r:
            texts=[o['text'] for o in r['search']['options']]
            assert texts[r['search']['selected']]==actual
        if u['group']=='social':
            entries=[]
            for answer in texts:
                uid=sha256(json.dumps(history+[(human,answer)],ensure_ascii=False).encode()).hexdigest()
                entries.append((uid,answer))
            yield u,history[:],entries
        history.append((human,actual))

def pending(panel,files,grades,options):
    rows={}
    for file in files:
        for u,history,entries in inspect(panel,file,options):
            for uid,text in entries:
                if text and uid not in grades:rows[uid]=(u,history,text)
    return sorted(rows.items(),key=lambda kv:(kv[1][0]['session'],int(kv[1][0]['turn']),kv[0]))

def summarize(panel,files,grades,options):
    total={}
    for file in files:
        counts=Counter()
        sessions=defaultdict(list)
        for u,_,entries in inspect(panel,file,options):
            results={grades.get(key,'pending') if t else 'missing' for key,t in entries}
            best=next((k for k in ['natural','generic','pending'] if k in results),sorted(results)[0])
            if options and best not in ('natural','generic','pending'):best='none'
            counts[best]+=1
            sessions[u['session']].append(best)
        sizes=Counter(u['session'] for u in cases(panel))
        full=[v for k,v in sessions.items() if len(v)==sizes[k]]
        total[file]=dict(counts,turns=sum(counts.values()),plausible=sum(counts[k] for k in acceptable),
                         social_only_sessions=len(full),all_turns_plausible=sum(set(v)<=acceptable for v in full))
    return total

def main(args):
    panel,cmd,*files=args
    if cmd=='rate':codes=''.join(files.pop(0).split())
    options=files[0]=='--options'
    if options:files=files[1:]
    assert all(Path(f).name.startswith(panel+'-') for f in files)
    grades=read(panel)
    if cmd=='summary':
        print(json.dumps(summarize(panel,files,grades,options),indent=2))
        return
    items=pending(panel,files,grades,options)
    if cmd=='rate':
        for (uid,_),label in zip(items,codes,strict=True):grades[uid]=labels[label]
        assert len(grades)<1000
        with (root/('plausibility-'+panel+'.csv')).open('w') as out:
            w=csv.writer(out,lineterminator='\n')
            w.writerow(['sha256','label'])
            w.writerows(sorted(grades.items()))
        print(len(items),'added')
        return
    assert cmd in ('show','full')
    last=None
    for i,(uid,(u,history,text)) in enumerate(items,1):
        if u['user']!=last:
            print(u['session'],u['turn'],u['user'])
            last=u['user']
        prior=[t for _,t in history]
        duplicate=any(words(t)==words(text) for t in prior)
        print(i,'*' if duplicate else '',text,(' / '+str(history)) if cmd=='full' else '')
if __name__=='__main__':main(sys.argv[1:])
