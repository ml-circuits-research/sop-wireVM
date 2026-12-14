"""Formalize authored dialogue data with the external syntax reader and pin compressed parts."""
from domain import data,dialogues,work,root
from wirevm import corpus,reading,sop
import sys,os,runpy,shutil,re
from collections import Counter
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import blocked,norm

def split(s):return re.split(r'(?<=[.?!]) +',s)
def main():
    assert reading.reader_name()=='spacy-direct'
    exclusion=blocked()
    pool={}
    for domain in data:
        seen=set()
        keep=[]
        for topic,uid,lines in dialogues(domain):
            key=tuple(map(norm,lines[::2]))
            if any(s in exclusion for s in key) or key in seen:continue
            seen.add(key)
            keep.append((topic,uid,lines))
        pool[domain]=keep
    texts=sorted({s for entries in pool.values() for _,_,lines in entries for line in lines for s in split(line)})
    print('requests',sum(map(len,pool.values())),'sentences',len(texts),flush=True)
    parsed=dict(zip(texts,reading.read(texts,jobs=4),strict=True))
    absent=[s for s,v in parsed.items() if not v]
    print('empty readings',len(absent),absent[:4],flush=True)
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    transfer=runpy.run_path('spark/soda-export.py')['transfer']
    for domain,items in pool.items():
        rows=[]
        count=Counter()
        for topic,uid,lines in items:
            circuits=[[parsed[s] for s in split(t)] for t in lines]
            if not all(all(group) for group in circuits):continue
            def literals(i):return {v for c in circuits[i] for w in sop.parse(c) for _,v in w.strings()}
            if topic not in literals(-1) or not any(topic in literals(i) for i in range(0,len(lines),2)):continue
            count[uid.split('-')[1]]+=1
            for i,t in enumerate(lines):
                for j,s in enumerate(split(t)):
                    rows.append((uid,'train',i,('user','assistant')[i%2],j,s,' '.join(parsed[s].splitlines())))
        name='scene-'+domain+'-v1'
        try:
            corpus.ROOT=work/'staged'
            corpus.save(name,rows,dict(reader='spacy-direct',model=os.getenv('SOP_NLU_SYNTAX_MODEL'),**count))
            print(transfer(name),count,flush=True)
            path=corpus.folder(name)/'manifest.csv'
        finally:corpus.ROOT=original
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(path,corpus.folder(name))
        assert len(list(corpus.load(name)))==sum(count.values())
if __name__=='__main__':main()
