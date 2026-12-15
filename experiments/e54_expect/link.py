"""Reconstruct immutable module boundaries and verify every conversation against the actual stored content."""
import csv,gzip,hashlib,json,re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import monotonic
from read_sides import WORK,ROOT,SRC,verify,pq,Readings,OFFSET
from wirevm import corpus,textdata

FIELDS=['row','original_index','uid','speaker','head','relation','tail','valid']


def partition():
    seq=[]
    count=0
    i=0
    columns=['speakers','dialogue','original_index','PersonX','head','relation','tail']
    for batch in pq.ParquetFile(SRC).iter_batches(batch_size=2048,columns=columns):
        for r in batch.to_pylist():
            i+=1
            if i<=OFFSET:
                continue
            names=list(dict.fromkeys(r['speakers']))
            turns=[('speaker'+str(names.index(n)+1),t) for n,t in zip(r['speakers'],r['dialogue'])]
            words=sum(len(t.split()) for _,t in turns)
            if count and count+words>1000000:
                yield seq
                seq=[]
                count=0
            aligned=len(r['speakers'])==len(r['dialogue'])
            speaker='speaker'+str(names.index(r['PersonX'])+1) if aligned and r['PersonX'] and r['PersonX'] in names else ''
            seq.append((i-1,r['original_index'],speaker,r['head'],r['relation'],r['tail'],turns,aligned))
            count+=words
    if seq:
        yield seq


def index(seq):
    result={}
    for pos,orig,x,h,r,t,turns,aligned in seq:
        cut=[(role,textdata.sentences(re.sub(r'\s+',' ',s))) for role,s in turns]
        if not cut or any(not texts for role,texts in cut):
            continue
        uid=hashlib.sha256(json.dumps(cut).encode()).hexdigest()[:20]
        result[uid]=(pos,orig,x,h,r,t,cut) if uid not in result else None
    return result


def scan(pair):
    i,seq=pair
    rows=index(seq)
    counts=Counter(raw=len(seq),discarded=len(seq)-len(rows),unaligned=sum(not item[-1] for item in seq))
    path=WORK/f'linked-{i:03}.csv.gz'
    errors=Counter()
    with gzip.open(path,'wt') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(FIELDS)
        for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
            counts['archived']+=1
            row=rows.pop(uid)
            if not row:
                counts['ambiguous']+=1
                continue
            pos,orig,x,h,r,t,cut=row
            assert cut==[(turn['role'],turn['texts']) for turn in ts]
            counts['content_match']+=1
            counts['speaker_match']+=bool(x)
            valid=bool(x and r and known.get(h) and known.get(t))
            counts['valid']+=valid
            counts['both_read']+=bool(known.get(h) and known.get(t))
            w.writerow([pos,orig,uid,x,h,r,t,int(valid)])
            for reason,value in [('person',x),('head',known.get(h)),('tail',known.get(t))]:
                if not value:
                    errors[reason,h if reason=='head' else t if reason=='tail' else r]+=1
    assert not rows
    return i,counts,errors


def main():
    global known
    start=monotonic()
    sha=verify()
    reader=Readings('spacy-direct')
    known=reader.known
    assert reader.cache_key=='spacy-direct-en_core_web_lg'
    assert len(known)==284170
    groups={'construction':Counter(),'test':Counter(),'all':Counter()}
    failures=Counter()
    with (ROOT/'modules.csv').open('w') as f,ProcessPoolExecutor(9) as pool:
        pending=[]
        for i,seq in enumerate(partition()):
            pending.append(pool.submit(scan,(i,seq)))
            if len(pending)>13:
                pending[-14].result()
            if i%20==0:
                print(i,round(monotonic()-start,1),flush=True)
        assert len(pending)==145
        for job in pending:
            i,c,errors=job.result()
            if not i:
                keys=['raw','discarded','unaligned','archived','content_match','speaker_match','both_read','valid']
                w=csv.writer(f,lineterminator='\n')
                w.writerow(['module',*keys,'source_digest','links_digest'])
            src=next(csv.DictReader(open(f'dataset/scale-soda-{i:04}/manifest.csv')))
            assert int(src['items'])==c['archived']
            digest=hashlib.sha256(gzip.decompress((WORK/f'linked-{i:03}.csv.gz').read_bytes())).hexdigest()
            w.writerow([i,*[c[k] for k in keys],src['sha256'],digest])
            groups['construction' if i<120 else 'test'].update(c)
            groups['all'].update(c)
            failures.update(errors)
    with (ROOT/'unlinked.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['side','example','count'])
        for (reason,example),count in failures.most_common(20):
            w.writerow([reason,example,count])
    triples={}
    for i in range(145):
        for r in csv.DictReader(gzip.open(WORK/f'linked-{i:03}.csv.gz','rt')):
            k=(r['head'],r['relation'],r['tail'])
            triples[k]=bool(int(r['valid'])) or triples.get(k,False)
    total=groups['all']
    report=dict(source=sha,reader=reader.cache_key,distinct_texts=len(known),read=sum(map(bool,known.values())),
                distinct_triples=len(triples),valid_distinct=sum(triples.values()),groups=groups,
                passed=10*total['valid']>=7*total['archived'])
    (ROOT/'stage1.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    main()
