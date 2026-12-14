"""Source only train split jokes and riddles. Keep public evaluation prompts separate."""
from pathlib import Path
import os,csv,hashlib,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
root=Path(__file__).resolve().parent
data=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e31/dialogues'
data.mkdir(parents=True,exist_ok=True)
sources={'jokes':('shuttie/dadjokes','6e7d1330cafd54d51dca0dbab2224f64a6f275b4','train.csv'),
         'riddles':('g-ronimo/riddles_evolved','bc5648714f8a891dce962eb52b6aadff2b3469ef','data/train-00000-of-00001-2d84ce7a67dbeb56.parquet')}
def fetch(key):
    repo,revision,part=sources[key]
    out=data/(key+Path(part).suffix)
    if not out.exists():
        url=f'https://huggingface.co/datasets/{repo}/resolve/{revision}/{part}'
        subprocess.run(['curl','--proto','=https','--proto-redir','=https','--retry','3','-fsSL',url,'-o',str(out)+'.part'],check=True)
        Path(str(out)+'.part').replace(out)
    return out

def clean(s):return ' '.join(s.replace('’',"'").split())
def rows(key):
    if key=='jokes':
        for i,r in enumerate(csv.DictReader(fetch(key).open())):
            if r.get('question') and r.get('response'):yield i,clean(r['question']),clean(r['response'])
    else:
        for i,r in enumerate(pq.read_table(fetch(key)).to_pylist()):
            if len(r['messages'])>=2:yield i,*map(clean,r['messages'][:2])
def prepare():
    from select_wiki import blocked,corpus,norm
    from expand import bad,exclude
    from wirevm import textdata,reading
    from collections import Counter
    import re,runpy,shutil
    assert reading.reader_name()=='spacy-direct'
    deny=blocked()
    seen=set()
    # Avoid verbatim test items even across corpora.
    for path in sorted((data.parents[1]/'e33/original').glob('*.parquet')):
        for r in pq.read_table(path).to_pylist():
            for k in ('inputs','question','ctx','sentence','question_stem'):
                if r.get(k):deny.add(norm(r[k]))
    omit=re.compile(r'https?:|www\.|@|[\[\]{}<>]|\b(?:reddit|edit|nsfw|repost|sex\w*|sperm|breast\w*|butt\w*|porn\w*|virgin\w*|nude\w*|dick\w*|penis|vagina\w*|condom\w*|stripper\w*|gay|lesbian|homophob\w*|racis\w*|white|black|jew\w*|muslim\w*|islam\w*|christ\w*|religio\w*|priest\w*|god|hell|damn|jesus|allah|trump|biden|obama|politic\w*|blind|deaf|disab\w*|retard\w*|fat|ugly|yo mama|your mom|suicid\w*|ass|asshole|arse|crap|poop\w*|pee|piss\w*|shit\w*|fart\w*|bloody|pussy|balls|screw\w*|nuts|slave\w*|women|wom[ae]n|wife|husband|divorce\w*|pregnan\w*|girlfriend|boyfriend|gun\w*|terror\w*|alcohol|drunk|bar|beer|wine|stab\w*|funeral\w*|injur\w*|disaster\w*|rape\w*|nazi\w*|prostitut\w*|holocaust|incest|\w*phob\w*|midget\w*|china|chinese|mexican|indian|african|russian|ukrain\w*|immigra\w*|police|prison\w*|orphan\w*|crash\w*)\b',re.I)
    batches={}
    for key in sources:
        batch=[]
        for i,q,y in rows(key):
            line=q+' '+y
            if not q or not y or len(q.split())>75 or len(y.split())>75 or not line.isascii():continue
            if omit.search(line) or bad.search(line) or exclude.search(line):continue
            if key=='jokes':
                # Most source questions have no terminal punctuation.
                if len(q.split())<3 or not re.match(r"^(?:what|why|how|when|which|who|where|did|do|have you|can you)\b",q,re.I):continue
                q=q.rstrip(' .?!')+'?'
            if norm(q) in deny or norm(q) in seen or not norm(y):continue
            seen.add(norm(q))
            batch.append((i,textdata.sentences(q),textdata.sentences(y)))
        print(key,'candidate pairs',len(batch),flush=True)
        batches[key]=batch
    texts=sorted({s for batch in batches.values() for i,a,b in batch for s in a+b})
    mapping=dict(zip(texts,reading.read(texts,jobs=6),strict=True))
    print('texts',len(texts),'unread',sum(not s for s in mapping.values()),flush=True)
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    for key,batch in batches.items():
        name='everyday-'+key+'-v1'
        entries=[]
        answers=Counter()
        repo,pin,part=sources[key]
        for i,qs,ys in batch:
            if not all(mapping[s] for s in qs+ys):continue
            answers[' '.join(ys)]+=1
            for j,group in enumerate((qs,ys)):
                for n,s in enumerate(group):
                    entries.append([str(i),'train',j,('user','assistant')[j],n,s,' '.join(mapping[s].splitlines())])
        try:
            corpus.ROOT=data/'staged'
            folder=corpus.folder(name)
            corpus.save(name,entries,dict(source=repo,revision=pin,part=part,source_sha256=hashlib.sha256(fetch(key).read_bytes()).hexdigest(),
                licence='Apache-2.0',reader='spacy-direct',model='en_core_web_lg',items=sum(answers.values()),distinct=len(answers)))
            print(export(name),len(answers),flush=True)
        finally:corpus.ROOT=original
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(folder/'manifest.csv',corpus.folder(name))
        assert sum(1 for _ in corpus.load(name))==sum(answers.values())
if __name__=='__main__':prepare()
