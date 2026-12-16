"""Save spaCy-direct readings in independent compressed modules. No test articles in adaptation."""
import sys,os,csv,hashlib,gzip,json,runpy,shutil
from collections import Counter,defaultdict
from pool import root,work,base,corpus,reading,prompts,trial,bridge,select,norm,blocked

def columns(rec):
    title,fact,url,page,subject,verb=rec
    return prompts(subject,verb),trial(subject),fact

def main():
    assert reading.reader_name()=='spacy-direct'
    chosen=list(select())
    texts={bridge}
    for d,s,r in chosen:
        qs,probe,fact=columns(r)
        texts.update([*qs,probe,fact])
    texts=sorted(texts)
    parsed=dict(zip(texts,reading.read(texts,jobs=6),strict=True))
    assert parsed[bridge]
    denied=blocked()
    assert norm(bridge) not in denied
    pool=defaultdict(list)
    for d,s,r in chosen:
        qs,probe,fact=columns(r)
        if all(parsed[x] for x in [*qs,probe,fact]):pool[d].append((s,r))
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    summary={}
    for d,entries in pool.items():
        rows=[]
        counts=Counter()
        refs=[]
        train=[r for s,r in entries if s=='train']
        index=0
        for split,r in entries:
            title,fact,url,page,subject,verb=r
            refs.append([page,split,title,url,url+'?action=history'])
            qs,probe,_=columns(r)
            counts[split+'_articles']+=1
            groups=[('test' if split=='test' else 'dev','probe',[probe,fact])]
            if split=='train':
                first,_,prior_fact=columns(train[index-1])
                assert prior_fact!=fact
                index+=1
                groups.extend(('train',str(i),[q,fact]) for i,q in enumerate(qs[:4]))
                groups.extend([('train','follow',[qs[4],bridge,qs[5],fact]),
                               ('train','switch',[first[1],prior_fact,qs[6],fact])])
            for partition,variant,turns in groups:
                assert not any(norm(q) in denied for q in turns[::2])
                counts[partition+'_items']+=1
                for i,text in enumerate(turns):
                    sop=parsed[text]
                    rows.append((page+'-'+variant,partition,i,('user','assistant')[i%2],0,text,' '.join(sop.splitlines())))
                    counts[partition+'_wires']+=len(sop.splitlines())
                    if i==len(turns)-1:counts[partition+'_targets']+=len(sop.splitlines())
        name=f'facts-{d}-v1'
        try:
            corpus.ROOT=work/'staged'
            folder=corpus.folder(name)
            folder.mkdir(exist_ok=True,parents=True)
            h=hashlib.sha256()
            sources=[]
            for i in range(0,len(refs),999):
                path=folder/f'sources-{i//999:03d}.csv'
                corpus.write_csv(path,[['page_id','split','title','url','history'],*refs[i:i+999]])
                h.update(path.read_bytes())
                sources.append(path)
            corpus.save(name,rows,dict(reader='spacy-direct',model='en_core_web_lg',snapshot='20231101.simple',
                                       sources_sha256=h.hexdigest(),**counts))
            export(name)
            for path in sources:
                out=corpus.compressed_folder(name)/(path.name+'.gz')
                if not out.exists():out.write_bytes(gzip.compress(path.read_bytes(),mtime=0))
                assert gzip.decompress(out.read_bytes())==path.read_bytes()
        finally:corpus.ROOT=original
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(folder/'manifest.csv',corpus.folder(name))
        assert len(list(corpus.load(name)))==counts['train_items']+len(refs)
        summary[name]=dict(counts)
        print(name,counts['train_articles'],counts['train_items'],flush=True)
    (root/'counts.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(sum((Counter(t) for t in summary.values()),Counter()),flush=True)
if __name__=='__main__':main()
