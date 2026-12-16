"""Describe message length, action count and conversation length independently."""
from shared import *
from collections import defaultdict
from statistics import median

# Count actual editing operations separately from reference resolution and UI messages.
MUTATIONS=set('arrow at bar bend clear clear-chart copy delete dimensions group layout move node place reconnect redirect redo remove rename reset reverse scale set shape shift stretch swap undo ungroup'.split())


def length(text):
    return len(re.findall(r"\w+(?:['’\-]\w+)*",text))


def describe(items):
    values=sorted(items)
    if not values:return {'n':0}
    return dict(n=len(values),median=median(values),p95=values[(len(values)-1)*95//100],
                maximum=values[-1],at_least={i:sum(n>=i for n in values) for i in (10,15,20,30,40,60)})


def summarize():
    assert VARIED
    samples=defaultdict(list)
    sessions=defaultdict(Counter)
    distinct=defaultdict(set)
    actions=defaultdict(Counter)
    frequent=defaultdict(Counter)
    long=[]
    for ep in episodes(('train','test')):
        split=ep[0]['split']
        n=0
        for r in ep:
            if r.get('example')=='context':continue
            ops=re.findall(r'@\S+ tool\.draw-([\w-]+)',r['calls'])
            size=length(r['text'])
            k=split+'.'+('editor' if ops else 'dialogue')
            samples[k].append(size)
            if not ops:continue
            n+=1
            distinct[k].add(normalized(r['text']))
            if r['source'].startswith('webmeet'):
                samples[split+'.webmeet'].append(size)
            edits=sum(o in MUTATIONS for o in ops)
            actions[k][edits]+=1
            if edits>=2:samples[split+'.multiple_edits'].append(size)
            if size>=20:
                frequent[k][ops[0]]+=1
                if edits>=2:long.append((split,r['source'],size,r['text']))
        # Variants share the original context. Measure base dialogue lengths only.
        if n and ep[0].get('example','base')=='base':
            sessions[split+'.editor_turns'][n]+=1
            sessions[split+'.all_turns_with_editor'][len(ep)]+=1
    print('long commands with multiple edits',len(long))
    for row in sorted(long,key=lambda x:digest(x[-1]))[:4]:print(row)
    for group in ('diagram','drawing'):
        src=Path('../webmeet-dataset/syntax/train')/group
        for file in sorted(src.rglob('*.csv')):
            for row in csv.DictReader(file.open()):
                samples['source.'+group].append(length(row['text']))
    info=dict(data=fingerprint(),words={k:describe(v) for k,v in samples.items()},
              sessions=sessions,mutations=actions,long_first_call=frequent,
              distinct={k:len(v) for k,v in distinct.items()})
    (SPEC.parent/'comparison'/'lengths.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info['words'])


if __name__=='__main__':summarize()
