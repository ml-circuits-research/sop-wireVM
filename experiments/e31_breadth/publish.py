"""Export one representable, source-linked definition per article."""
import os,runpy,shutil,hashlib
from collections import defaultdict,Counter
from select_wiki import root,work,prior,vocab,digest,corpus,seen,blocked,norm,json,gzip
from wirevm import reading,assistant as a
from prepare_mix import encode

columns=['page_id','title','url','history','shard','row','start','stop','paragraph_sha256','answer_sha256']
def publish(name,entries,answer_reader='spacy-direct'):
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    counts=Counter()
    refs=[]
    rows=[]
    for page,title,url,history,source,turns in entries:
        refs.append([page,title,url,history,*source])
        counts.update(train_items=1,train_articles=1)
        for i,t in enumerate(turns):
            wires=t['circuits'][0].splitlines()
            rows.append((page+'-0','train',i,t['role'],0,t['text'],' '.join(wires)))
            counts['train_wires']+=len(wires)
            if i:counts['train_targets']+=len(wires)
    try:
        corpus.ROOT=work/'staged'
        folder=corpus.folder(name)
        folder.mkdir(exist_ok=True,parents=True)
        h=hashlib.sha256()
        files=[]
        for start in range(0,len(refs),999):
            src=folder/f'sources-{start//999:03d}.csv'
            corpus.write_csv(src,[columns,*refs[start:start+999]])
            files.append(src)
            h.update(src.read_bytes())
        corpus.save(name,rows,dict(reader='spacy-direct',model='en_core_web_lg',snapshot='20231101.en',
                                  **({'answer_reader':answer_reader} if answer_reader!='spacy-direct' else {}),
                                  sources_sha256=h.hexdigest(),**counts))
        export(name)
        for src in files:
            out=corpus.compressed_folder(name)/(src.name+'.gz')
            if not out.exists():out.write_bytes(gzip.compress(src.read_bytes(),mtime=0))
            assert gzip.decompress(out.read_bytes())==src.read_bytes()
    finally:corpus.ROOT=original
    corpus.folder(name).mkdir(exist_ok=True)
    shutil.copy(folder/'manifest.csv',corpus.folder(name))
    for (uid,split,ts),ref in zip(corpus.load(name),refs,strict=True):
        assert uid==ref[0]+'-0' and split=='train' and digest(ts[-1]['text'])==ref[-1]
    print(name,counts,flush=True)
    return dict(counts)

def run():
    assert reading.reader_name()=='spacy-direct' and os.getenv('SOP_NLU_SYNTAX_MODEL')=='en_core_web_lg'
    assert a.DEVICE=='cpu'
    sources=json.loads((work/'provenance.json').read_text())
    chosen=json.loads((work/'candidates.json').read_text())
    store=reading.store()
    codec=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    groups=defaultdict(list)
    rejected=Counter()
    held=blocked()
    titles=seen()
    answers=set()
    for label,title,answer,(page,url,history),q in chosen:
        page=str(page)
        assert sources[page][-1]==digest(answer) and norm(q) not in held and norm(title) not in titles
        titles.add(norm(title))
        if norm(answer) in answers:
            rejected['duplicate']+=1
            continue
        ts=[dict(role=role,text=text,texts=[text],circuits=[store.known[text]]) for role,text in [('user',q),('assistant',answer)]]
        if not all(t['circuits'][0] for t in ts):
            rejected['missing']+=1
            continue
        if encode(codec,ts) is None:
            rejected['unknown_target']+=1
            continue
        answers.add(norm(answer))
        groups[label].append((page,title,url,history,sources[page],ts))
    print('rejected',rejected,flush=True)
    summary={f'breadth-{d}-v1':publish(f'breadth-{d}-v1',entries) for d,entries in sorted(groups.items())}
    assert len(answers)+sum(rejected.values())==len(chosen)
    (root/'counts.json').write_text(json.dumps(summary,indent=2)+'\n')
    (root/'rejected.json').write_text(json.dumps(dict(rejected),indent=2)+'\n')
    print(sum(map(Counter,summary.values()),Counter()),flush=True)
if __name__=='__main__':run()
