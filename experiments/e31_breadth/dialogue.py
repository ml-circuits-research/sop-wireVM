"""Keep natural multi-turn exchanges intact. Derive one target per assistant turn when loading."""
import csv,gzip,hashlib,json,os,shutil,runpy,subprocess
import pyarrow.parquet as pq
from collections import Counter
from select_wiki import root,work,blocked,norm,corpus
from wirevm import reading,textdata
source='AIMadeSimpleResearch/simple-everyday-conversations'
revision='7d0fc8907a2fb3031aafa4ffce2076ba104864b7'
file=work/'dialogues/simple.parquet'
expected='9ab227b784e6ef79f8560efbd214aaa7c6973c9746c1ab9a58ccc0f46d9abbb7'
name='simple-everyday-v1'
def run():
    file.parent.mkdir(exist_ok=True)
    if not file.is_file():
        url=f'https://huggingface.co/datasets/{source}/resolve/{revision}/data/train-00000-of-00001.parquet'
        subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https',url,'-o',str(file)],check=True)
    assert hashlib.sha256(file.read_bytes()).hexdigest()==expected
    assert reading.reader_name()=='spacy-direct' and os.environ['SOP_NLU_SYNTAX_MODEL']=='en_core_web_lg'
    items=[]
    texts=set()
    targets=Counter()
    for r in pq.read_table(file).to_pylist():
        turns=[]
        for j,m in enumerate(r['messages']):
            assert m['role']==('user','assistant')[j%2]
            text=' '.join(m['content'].split())
            if j%2:targets[text]+=1
            parts=textdata.sentences(text)
            assert parts
            texts.update(parts)
            turns.append((m['role'],parts))
        assert len(turns)%2==0
        items.append(turns)
    print(len(items),sum(targets.values()),len(targets),len(texts),flush=True)
    words=sorted(texts)
    parsed=dict(zip(words,reading.read(words,jobs=7),strict=True))
    print('missing',sum(not s for s in parsed.values()),flush=True)
    for strategy in ('rvss','brainvss'):
        missing=[t for t,c in parsed.items() if not c]
        if missing:
            alt=reading.Readings(strategy).read(missing,jobs=1)
            parsed.update(zip(missing,alt,strict=True))
            print(strategy,len(missing),sum(not s for s in alt),flush=True)
    meta=dict(source=source,revision=revision,source_sha256=expected,split='train',licence='Apache-2.0',
              reader='spacy-direct',model='en_core_web_lg',fallbacks='rvss brainvss',sessions=len(items),
              replies=sum(targets.values()),distinct=len(targets),invalid=sum(not s for s in parsed.values()))
    def rows():
        for i,turns in enumerate(items):
            for j,(role,parts) in enumerate(turns):
                for k,s in enumerate(parts):
                    yield (str(i),'train',j,role,k,s,' '.join((parsed[s] or '').splitlines()))
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    try:
        corpus.ROOT=work/'staged'
        folder=corpus.folder(name)
        corpus.save(name,rows(),meta)
        print(export(name),flush=True)
    finally:corpus.ROOT=original
    corpus.folder(name).mkdir(exist_ok=True)
    shutil.copy(folder/'manifest.csv',corpus.folder(name))
    assert sum(1 for _ in corpus.load(name))==len(items)
if __name__=='__main__':run()
