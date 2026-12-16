"""Final common training stream. Existing verified vectors are reused under a strict prefix extension."""
from collections import Counter
from hashlib import sha256
import random
from combined import f,l,root,work as original,json,sys,multiprocessing,ProcessPoolExecutor
from conversation import conversation,domains
from select_wiki import blocked,norm
from wirevm.stream import convert
from wirevm.sop import REF
soda=[f'scale-soda-{n:04d}' for n in random.Random(731).sample(range(76),9)]
tasks=['instruct-advice','instruct-constraints','instruct-rephrase','instruct-questions','smoltalk-spacy-v1']
play=['everyday-jokes-v1','everyday-riddles-v1']
added=[*tasks,*play,*soda]
work=f.base/'e29/blend'
work.mkdir(exist_ok=True)
final=root/'final'
final.mkdir(exist_ok=True)
f.work=l.work=work
l.root=final
f.cache=l.cache=work/'cache'
old_rows=f.rows
old_social=list(f.social)
f.social=[*old_social,*added]

def more(name,stats=None):
    if stats is None:stats=Counter()
    denied=blocked()
    for filename,keys in [('e30_review/scenarios.csv',['opening']),('e32_context/questions.csv',['question','reworded'])]:
        with (root.parent/filename).open() as stream:
            for r in f.csv.DictReader(stream):denied.update(norm(r[k]) for k in keys)
    used=set()
    for uid,split,ts in f.corpus.load(name):
        if split!='train':continue
        if name in soda:ts=convert(ts)
        if any(t['role']!=('user','assistant')[i%2] for i,t in enumerate(ts)):
            stats['other_roles']+=1
            continue
        turns=list(range(1,len(ts),2))
        if name in soda:random.Random('mix31/'+name+'/'+uid).shuffle(turns)
        for j in turns:
            stats['considered']+=1
            part=ts[:j+1]
            while len(part)>2 and (sum(map(f.positions,part[:-1]))+1>88 or sum(map(f.positions,part))>160):
                part=part[2:]
            if any(not v['circuits'] or not all(v['circuits']) for v in part):
                stats['reading']+=1
                continue
            if sum(map(f.positions,part[:-1]))+1>88 or sum(map(f.positions,part))>160:
                stats['length']+=1
                continue
            if any(norm(v['text']) in denied for v in part[::2]):
                stats['held_prompt']+=1
                continue
            answer=norm(part[-1]['text'])
            if name in soda and answer in used:
                stats['duplicate']+=1
                continue
            if any(len(c.splitlines())>48 for c in part[-1]['circuits']):
                stats['wire_limit']+=1
                continue
            used.add(answer)
            stats['used']+=1
            yield f'{uid}/{j}',part
            if name in soda:break

def rows(name):
    if name in added:yield from more(name)
    else:yield from old_rows(name)
f.rows=rows

def extra_values(name):
    stats=Counter()
    values=set()
    for _,ts in more(name,stats):
        available={v for t in ts[:-1] if t['role']=='user' for c in t['circuits'] for w in f.sop.parse(c) for _,v in w.strings()[:f.a.MAX_COPY]}
        values.update(v for c in ts[-1]['circuits'] for w in f.sop.parse(c) for _,v in w.strings() if v not in available)
    print(name,stats,flush=True)
    assert stats['used']>0
    return name,values,dict(stats)

def prepare():
    assert not f.torch.cuda.is_available()
    f.cache.mkdir(exist_ok=True)
    before=json.loads((original/'vocab.json').read_text())
    added_values=set()
    report={}
    with ProcessPoolExecutor(5,mp_context=multiprocessing.get_context('fork')) as pool:
        for name,values,stats in pool.map(extra_values,added):
            added_values.update(values)
            report[name]=stats
    vocab={**before,**dict.fromkeys(sorted(added_values-before.keys()),1)}
    (work/'vocab.json').write_text(json.dumps(vocab))
    (final/'selection.json').write_text(json.dumps(report,indent=2)+'\n')
    print('extended literals',len(before),len(vocab),flush=True)
    schema=f.reading.declared_schema()
    old=f.a.Codec(schema,before,None,build_book=False)
    new=f.a.Codec(schema,vocab,None,build_book=False)
    assert old.symbols==new.symbols[:len(old.symbols)]
    assert all(old.prefer_copy(w)==new.prefer_copy(w) for w in vocab)
    with ProcessPoolExecutor(5,mp_context=multiprocessing.get_context('fork')) as pool:
        records=dict(pool.map(f.build,added))
    assert all(report[k]['used']==records[k]['items'] for k in added)
    (work/'additions.json').write_text(json.dumps(records))

def join():
    verified=json.loads((root/'verified.json').read_text())
    assert verified['unknown_labels']==0
    assert verified['digest']==sha256((original/'vocab.json').read_bytes()).hexdigest()
    before=json.loads((original/'vocab.json').read_text())
    vocab=json.loads((work/'vocab.json').read_text())
    assert list(before.items())==list(vocab.items())[:len(before)] and all(vocab[w]==1 for w in vocab.keys()-before.keys())
    schema=f.reading.declared_schema()
    manifest=json.loads((root/'sources.json').read_text())
    for name,record in manifest.items():
        assert all(record[k]==v for k,v in f.point_cache.key(name,schema,before).items())
        # IDs are appended. A previously copyable literal keeps its pointer label.
        # No previous unknown target can acquire a new label because there were none.
        record['prefix_version']=record['version']
        record.update(f.point_cache.key(name,schema,vocab))
        for ext in ('.vsa','.npz'):
            src=(original/'cache'/(name+ext)).resolve()
            path=f.cache/src.name
            if not path.exists():path.symlink_to(src)
            assert path.resolve()==src
    additions=json.loads((work/'additions.json').read_text())
    assert not additions.keys() & manifest.keys()
    manifest.update(additions)
    (final/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('merged',len(manifest),{k:sum(v[k] for v in manifest.values()) for k in ['items','wires','targets']},flush=True)
    import combined
    combined.root=final
    combined.work=work
    combined.verify()

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='verify':join()
    elif sys.argv[1]=='train':
        meta=json.loads((final/'verified.json').read_text())
        assert meta['digest']==sha256((work/'vocab.json').read_bytes()).hexdigest()
        l.run()
    else:raise ValueError(sys.argv[1])
