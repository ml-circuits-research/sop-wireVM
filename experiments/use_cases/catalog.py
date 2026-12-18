"""Review index over reference actions. This audit never trains or selects a policy."""
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from hashlib import sha256

from train import source, sha
from recipes import DEST, MODULES
from training_cache import require

HERE=Path(__file__).resolve().parent
PARTS=('train','dev','test','supplement','simulation')


def workbook(cache,manifest,extras):
    check=[manifest['menu'],manifest['dataset']]
    for name in ('base',*extras):
        with gzip.open(cache/(name+'.gz'),'rt') as f:
            header=json.loads(next(f))
            require(header[:2]==check,'Wrong menu in '+name)
            if name=='base':require(header[2]==manifest['arrays']['wire.npz'],'Wrong base arrays')
            for line in f:
                r=json.loads(line)
                yield (r[8] if name=='base' else 'simulation'),r
    with (cache/'test.jsonl').open() as f:
        require(json.loads(next(f))==check,'Wrong test menu')
        for line in f:
            for r in json.loads(line):
                yield ('supplement' if r[0] in MODULES[1:] else 'test'),r


def markers(ops,calls,prior,turn,count,questions,claims,nodes):
    bag=Counter(ops)
    flags=set(ops)
    flags.update(op+'*2' for op,n in bag.items() if n>=2)
    draw=any(op.startswith('draw-') for op in ops)
    other=any(not op.startswith('draw-') for op in ops)
    if draw:flags.add('draw')
    if other:flags.add('nondraw')
    if claims:flags.add('has-facts')
    if nodes:flags.add('has-nodes')
    if turn>=10:flags.add('deep')
    if count>100:flags.add('large')
    if questions:flags.add('question')
    if questions>=2:flags.add('questions2')
    if ops==('dialog-reply',):flags.add('only-reply')
    if len(ops)>4:flags.add('more4')
    writes=bag['frame-set']+bag['frame-update']
    reports=bag['dialog-report']
    if writes:flags.add('writes')
    if writes>=2:flags.add('writes2')
    if bag['frame-lookup']+bag['frame-get']>=2:flags.add('reads2')
    creates=bag['draw-node']+bag['draw-shape']
    if creates>=2:flags.add('creates2')
    if creates>=5:flags.add('creates5')
    if (draw and other) or writes+reports+bag['dialog-reply']>=2 or creates>=2 or bag['draw-arrow']>=2:
        flags.add('compound')
    for op,args in zip(ops,calls,strict=True):
        for key,arg in args.items():
            if isinstance(arg,str):
                flags.add('@'+arg)
                if arg.startswith('fresh.'):flags.add('fresh')
    if bag['draw-set']>=2:
        sets=[(a['target'],a['property']) for op,a in zip(ops,calls) if op=='draw-set']
        if len(set(t for t,_ in sets))>1:flags.add('many-set')
        if len(set(sets))>len(set(t for t,_ in sets)):flags.add('same-set')
    for k in ('shift','stretch'):
        if bag['draw-'+k]>=2:
            ids=[a['target'] for op,a in zip(ops,calls) if op=='draw-'+k]
            if len(ids)>len(set(ids)):flags.add('repeat-'+k)
    if bag['draw-arrow']>=2:
        edges=[(a['from'],a['to']) for op,a in zip(ops,calls) if op=='draw-arrow']
        if len(set(edges))>len({a for a,b in edges}):flags.add('fan-out')
        if len(set(edges))>len({b for a,b in edges}):flags.add('fan-in')
        for (a,b),(c,d),(e,f) in zip(edges,edges[1:],edges[2:]):
            if b==c and d==e and len({a,b,d,f})==4:flags.add('chain')
    domain='draw' if draw and not other else 'other' if other and not draw else 'both'
    if prior and prior[-1][0]!=domain:flags.add('switch')
    if len(prior)>=2 and prior[-2][0]==domain!=prior[-1][0]:flags.add('return')
    if 'draw-complete-link' in flags:
        for k in range(len(prior)-1,-1,-1):
            if prior[k][1]:
                if k<len(prior)-1:
                    flags.add('link-gap')
                    if any(d!='other' for d,_ in prior[k+1:]):flags.add('edit-gap')
                break
    prior.append((domain,'draw-ask-link' in flags))
    return flags


def tag_prior(prior,context):
    for program in context:
        d='tool.draw-' in program
        a='tool.dialog-' in program or 'tool.frame-' in program or 'tool.knowledge-' in program
        prior.append(('both' if d and a else 'draw' if d else 'other','tool.draw-ask-link' in program))


def index_cases(cases):
    # Route by one necessary term. No data-dependent thresholds or text templates.
    idx=defaultdict(list)
    for case in cases:
        terms=[frozenset(t.split('|')) for t in case['observable'].split()]
        for item in terms[0]:idx[item].append((case['id'],terms[1:]))
    return idx


def classify(flags,index):
    return {key for f in flags for key,rest in index.get(f,()) if all(not flags.isdisjoint(t) for t in rest)}


class Stats:
    def __init__(self):
        self.texts=set()
        self.worlds=set()
        self.sessions=set()
        self.rows=self.scenario=self.late=self.rich=self.joint=self.seen=self.exact=self.max_state=0
        self.sources=Counter()
        self.first=None
    def add(self,sid,r,t,w,seen,exact):
        self.rows+=1
        self.texts.add(t)
        self.worlds.add(w)
        self.sessions.add(sid)
        self.late+=r[3]>=10
        self.rich+=r[4]>100
        self.joint+=r[3]>=10 and r[4]>100
        self.max_state=max(self.max_state,r[4])
        self.seen+=seen
        self.exact+=exact
        self.sources[r[0]]+=1
        # A conservative subset known to have additional postconditions for every row.
        self.scenario+=r[0].startswith(('talk-','studio-'))
        if not self.first:self.first=(r[0],r[1],r[2])
    def stats(self):
        return [self.rows,len(self.texts),len(self.worlds),len(self.sessions),self.late,self.rich,
                self.joint,self.max_state,self.scenario,self.seen,self.exact,len(self.sources),
                *(self.first or ('','',''))]


def write(folder,name,fields,rows):
    with (folder/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(fields)
        w.writerows(rows)


def main(cache,folder,extras):
    info,menu=source('typed')
    cases=list(csv.DictReader((HERE/'cases.csv').open()))
    rules=index_cases(cases)
    labels=[case['id'] for case in cases]
    require(len(labels)==len(set(labels)),'Duplicate use case')
    labels=['all']+labels
    opnames=[op[5:] if op else None for op in menu['ops']]
    names=[obj['id'] for obj in menu['public']]
    for key in names:
        if key.startswith(('field.','speech.','kb.','p.','kind.','fresh.','act.','knowledge.')):
            labels.append('@'+key)
    labels+=opnames[1:]
    require(len(labels)==len(set(labels)),'ID collision')
    stats=defaultdict(Stats)
    counters=Counter()
    words,worlds,session_ids,train_text,train_pairs={},{},{},set(),set()
    totals=Counter()
    current=None
    prior=[]
    seq=Counter()
    for part,r in workbook(cache,info,extras):
        src,session,turn,clock,n,world,targets,program,split,text,q,gap,claims,nodes,context=r
        require(clock==int(turn) and clock>=0,'Broken clock')
        key=(part,src,session)
        if clock==len(context):
            current=key
            prior=[]
            session_ids.setdefault(key,len(session_ids))
        tag_prior(prior,context)
        require(current==key and len(prior)==clock,'Unobserved context '+str(key))
        sid=session_ids[key]
        form=' '.join(text.casefold().split())
        tid=words.setdefault(form,len(words))
        wid=worlds.setdefault(world,len(worlds))
        if part=='train':
            train_text.add(tid)
            train_pairs.add((tid,wid))
        ops=tuple(opnames[v[1]] for v in targets)
        args=[{k:(names[i] if 0<=i<len(names) else i) for k,i in zip(menu['slots'][v[1]],v[2:])} for v in targets]
        flags=markers(ops,args,prior,clock,n,q,claims,nodes)
        found=classify(flags,rules)
        found.update(ops)
        found.update(f for f in flags if f.startswith('@'))
        found.add('all')
        seen=tid in train_text if part!='train' else False
        same=(tid,wid) in train_pairs if part!='train' else False
        for label in found:
            stats[label,part].add(sid,r,tid,wid,seen,same)
        seq[' '.join(ops),part]+=1
        counters[src,part]+=1
        totals[part]+=1
    require(totals['train']==sum(v[0] for v in info['modules'].values()) and
            totals['dev']==sum(v[1] for v in info['modules'].values()),'Wrong published denominator')
    require(totals['test']==28972 and totals['supplement']==1392,'Wrong evaluation release')
    # Include every observed catalogue argument, even outside the reviewer list.
    labels+=sorted(set(k for k,_ in stats)-set(labels))
    folder.mkdir(exist_ok=True,parents=True)
    write(folder,'coverage',['case','split','requests','distinct_text','distinct_world','source_sessions',
            'previous_10','world_over_100','both','max_world','scenario_lower_bound','seen_train_text',
            'seen_train_text_world','sources','example_source','example_session','example_turn'],
            ([label,p,*stats[label,p].stats()] for label in labels for p in PARTS))
    write(folder,'sources',['source',*PARTS],([s,*[counters[s,p] for p in PARTS]] for s in sorted({s for s,_ in counters})))
    write(folder,'programs',['ordered_tool_types',*PARTS],([s,*[seq[s,p] for p in PARTS]] for s in sorted({s for s,_ in seq})))
    write(folder,'matrix',['case',*PARTS,'distinct_train_text','distinct_train_world','long_train','train_gap','evaluation_gap'],
          ([k,*[stats[k,p].rows for p in PARTS],len(stats[k,'train'].texts),len(stats[k,'train'].worlds),
            stats[k,'train'].joint,int(not stats[k,'train'].rows),int(not(stats[k,'test'].rows+stats[k,'supplement'].rows))] for k in labels))
    meta={k:info[k] for k in ('menu','dataset','implementation','revision','stream','holdout')}
    meta.update(counts=totals,registry=sha(HERE/'cases.csv'),artifacts={p.name:sha(p) for p in sorted(folder.glob('*.csv'))},
                test=sha(cache/'test.jsonl'),wire=info['arrays']['wire.npz'],simulations={})
    for name in extras:
        with gzip.open(cache/(name+'.gz'),'rt') as f:meta['simulations'][name]=json.loads(next(f))[-1]
    (folder/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(totals,flush=True)


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
