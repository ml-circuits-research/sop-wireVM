"""Select new articles only. Keep the E29 vocabulary and exclude test prompts and titles."""
import sys,json,re,gzip,csv,hashlib
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e29_facts'))
from expand import wiki,base,work as prior,bad,exclude,blocked,domain,norm,digest,corpus
work=base/'e31'
work.mkdir(exist_ok=True)
vocab=json.loads((prior/'vocab.json').read_text())

def extract(i):
    path=base.parent/'enwiki-2023-11-01'/f'enwiki-20231101-train-{i:05d}-of-00041.parquet'
    with path.open('rb') as f:
        h=hashlib.sha256()
        while chunk:=f.read(2**20):h.update(chunk)
    count=Counter()
    entries=[]
    for label,title,subject,answer,info,src,qs in wiki(i):
        if bad.search(answer) or exclude.search(answer) or ' , ' in answer or ',,' in answer:continue
        if not info or info.endswith((' on',' at',' as',' with',' from',' near',' or',' an',' a',' the',' which',' was',' is')):continue
        # Exclude words unlikely to be representable before sending leads to the reader.
        misses=[w for w in re.findall("[A-Za-z]+",info) if w not in vocab and w not in subject.split()]
        count[len(misses)]+=1
        if misses:continue
        prompts=qs+[f'I am curious about {subject}.',f'Can you describe {subject}?',f'Tell me about {subject}.']
        q=prompts[int(digest('ask31/'+title)[:8],16)%len(prompts)]
        entries.append((label,title,answer,src,q))
    print(i,len(entries),count.most_common(3),flush=True)
    return (path.name,h.hexdigest(),entries)

def seen():
    titles=set()
    for name in ('counts.json','extra.json'):
        for module in json.loads((root.parent/'e29_facts'/name).read_text()):
            for path in corpus.compressed_folder(module).glob('sources-*.csv.gz'):
                with gzip.open(path,'rt') as f:
                    for row in csv.DictReader(f):titles.add(norm(row.get('title') or row['subject']))
    with gzip.open(corpus.compressed_folder('knowledge-wiki-v1')/'sources.csv.gz','rt') as f:
        titles.update(norm(r['subject']) for r in csv.DictReader(f))
    return titles

def run(n):
    titles=seen()
    held=blocked()
    ids=set()
    accepted=[]
    hashes={}
    with ProcessPoolExecutor(4) as pool:
        for name,h,entries in pool.map(extract,range(1,n+1)):
            hashes[name]=h
            for label,title,answer,src,q in entries:
                if norm(title) in titles or src[0] in ids or norm(q) in held:continue
                titles.add(norm(title))
                ids.add(src[0])
                accepted.append((label,title,answer,src,q))
    print(len(accepted),Counter(r[0] for r in accepted),flush=True)
    (work/'candidates.json').write_text(json.dumps(accepted))
    (root/'shards.json').write_text(json.dumps(hashes,indent=2)+'\n')
if __name__=='__main__':run(int(sys.argv[1]))
