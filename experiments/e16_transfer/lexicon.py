"""Sparse, smoothed associations across adjacent speaker turns. No answer strings are stored."""
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json,math,re
from wirevm import corpus
from wirevm.sop import parse
from mine import root,base,panels,norm

def terms(t):
    return {token for c in t['circuits'] for w in parse(c) for _,s in w.strings() for token in re.findall('[a-z0-9]+',s.lower())}

def examples():
    for name in ('social-practice','practice-continuity','paired-social','paired-polarity','paired-recall','practice-values','everyday-spacy-v1'):
        for uid,sp,ts in corpus.load(name):
            if sp!='train' or not all(all(t['circuits']) for t in ts):continue
            for u,a in zip(ts,ts[1:]):
                if u['role']=='user' and a['role']=='assistant':yield name,u,a
    path=base/'selected.jsonl'
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/'selection.json').read_text())['sha256']
    with path.open() as f:
        for line in f:
            _,_,_,u,a=json.loads(line)
            yield 'selected-soda',u,a

def main():
    blocked=panels()
    input_df=Counter()
    output_df=Counter()
    links=defaultdict(Counter)
    totals=Counter()
    seen=set()
    for source,u,a in examples():
        key=norm(u['text']),norm(a['text'])
        if key[0] in blocked or key in seen:continue
        seen.add(key)
        left,right=terms(u),terms(a)
        if not left or not right:continue
        input_df.update(left)
        output_df.update(right)
        totals[source]+=1
        for w in left:links[w].update(right)
    n=sum(totals.values())
    graph={}
    for w,df in input_df.items():
        if df<5:continue
        edge={}
        for y,c in links[w].items():
            if c<4 or output_df[y]<8:continue
            expected=df*output_df[y]/n
            weight=math.log((c+3)/(expected+3))*c/(c+5)
            if weight>.3:edge[y]=min(127,round(24*weight))
        graph[w]=[round(10*math.log(n/df)),dict(sorted(edge.items(),key=lambda it:(-it[1],it[0]))[:48])]
    out=base/'associations.json.gz'
    out.write_bytes(gzip.compress(json.dumps(graph,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    results=dict(sources=totals,items=n,words=len(graph),links=sum(len(edge) for _,edge in graph.values()),
                 bytes=out.stat().st_size,sha256=sha256(out.read_bytes()).hexdigest())
    (root/'lexicon.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)
if __name__=='__main__':main()
