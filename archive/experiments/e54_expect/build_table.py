"""Construct the E54 frequency tables without opening a test conversation or test link."""
import csv,gzip,hashlib,io,json,sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from read_sides import WORK, ROOT
from verify import rows, sides
from wirevm import corpus,parse
from wirevm.tools.event_key import wordnet
from wirevm.tools.expectations import indices, literal, project, reply_evidence, reply_literal

STAGE=WORK/'stage3'
FILES=('expectations','replies','lexicon','global','heads')
HEADER=['tier','event','relation','tail','support','sources']


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def write(folder,name,header,records):
    path=folder/(name+'.csv.gz')
    count=0
    with path.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',mtime=0,fileobj=raw,compresslevel=4) as z,io.TextIOWrapper(z,encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header)
        for row in records:
            w.writerow(row)
            count+=1
    return dict(rows=count,bytes=path.stat().st_size,sha256=digest(path))


def dialogue(i):
    counts=Counter()
    support=[]
    module=f'scale-soda-{i:04}'
    assert i<120
    for uid,_,ts in corpus.load(module):
        if uid not in people[i]:
            continue
        seen=set()
        for j,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role']:
                continue
            counts['pairs']+=1
            rel,status=reply_evidence(y['texts'],y['circuits'],lexicon)
            counts[status]+=1
            if not rel:
                continue
            for pos in range(len(x['circuits'])-1,-1,-1):
                graph=x['circuits'][pos]
                if not graph:
                    continue
                levels,_,_=project(parse(graph))
                if levels:
                    counts['event']+=1
                    for k in indices(levels):
                        if (k,rel) not in seen:
                            seen.add((k,rel))
                            support.append((k,rel,uid,f'{i}/{uid}/{people[i][uid]}/{x["role"]}/{j}/{pos}'))
                    break
    return counts,support


def retained(buckets):
    for key,items in sorted(buckets.items()):
        for (relation,tail),refs in sorted(items.items()):
            if len(refs)<2:
                continue
            ids=set()
            sources=[]
            for uid,source in refs:
                if uid not in ids:
                    ids.add(uid)
                    sources.append(source)
            if len(sources)>=2:
                yield (*key,relation,tail,len(sources),' '.join(sources))


def build(folder):
    global people,lexicon
    folder.mkdir(exist_ok=True,parents=True)
    wordnet()
    checks=json.loads((ROOT/'stage1.json').read_text())['groups']['construction']
    # The shared syntax archive is an immutable lookup. Only IDs from construction
    # links are projected, counted or added to either vocabulary.
    lookup=list(sides())
    heads=set()
    people=defaultdict(dict)
    lexicon=defaultdict(set)
    groups=defaultdict(lambda:defaultdict(list))
    memo={}
    relations,tails,stats=Counter(),Counter(),Counter()
    for r in rows('construction'):
        i=int(r['module'])
        assert 0<=i<120
        if r['usable']!='1':
            continue
        uid=r['uid']
        assert uid not in people[i] and r['person_x']
        people[i][uid]=r['person_x']
        index=int(r['head_id'])
        text,graph=lookup[index]
        heads.add(literal(text))
        relation,tail=r['relation'],literal(lookup[int(r['tail_id'])][0])
        if not tail:
            raise ValueError('empty training tail')
        relations[relation]+=1
        tails[tail]+=1
        if phrase := reply_literal(tail):
            lexicon[phrase].add(relation)
        if index not in memo:
            levels,route,_=project(parse(graph))
            memo[index]=(indices(levels),route)
        tiers,route=memo[index]
        stats[route]+=1
        stats['with_key']+=bool(tiers)
        # Each parquet row is a lossless foreign key to module, UID, PersonX,
        # original_index and syntax sides in the pinned construction manifest.
        ref=uid,r['parquet_row']
        for key in tiers:
            groups[key][relation,tail].append(ref)
    assert sum(relations.values())==checks['valid']==sum(tails.values())
    meta=dict(total=sum(relations.values()),head_projection=stats,relation_counts=relations)
    print('sources',meta,flush=True)
    files=meta['files']={}
    files['expectations']=write(folder,'expectations',HEADER,retained(groups))
    del groups,lookup,memo
    files['heads']=write(folder,'heads',['normalized'],([h] for h in sorted(heads)))
    files['lexicon']=write(folder,'lexicon',['tail','relations'],((t,' '.join(sorted(rs))) for t,rs in sorted(lexicon.items())))
    files['global']=write(folder,'global',['kind','item','count'],
                 ((name,x,c[x]) for name,c in [('relation',relations),('tail',tails)] for x in sorted(c)))
    print('events',files['expectations'],flush=True)
    by_reply=defaultdict(lambda:defaultdict(list))
    count=Counter()
    with ProcessPoolExecutor(9) as pool:
        for i,(c,values) in enumerate(pool.map(dialogue,range(120))):
            count.update(c)
            for k,rel,uid,source in values:
                by_reply[k][rel,''].append((uid,source))
            if i%30==29:
                print('modules',i+1,count,flush=True)
    files['replies']=write(folder,'replies',HEADER,retained(by_reply))
    meta['dialogue']=count
    meta['manifest']=json.loads((ROOT/'inputs.json').read_text())['toolVSS/expect-construction-v1']
    (folder/'manifest.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    print('turns',files['replies'],flush=True)


if __name__=='__main__':
    assert sys.argv[1] in ('a','b')
    build(STAGE/sys.argv[1])
