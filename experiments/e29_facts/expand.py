"""Additional training-only general knowledge sources, deduplicated against the reserved topics."""
from pool import *
import pyarrow.parquet as pq
from collections import defaultdict
import runpy,shutil
bad=re.compile(r'\b(?:alcohol|alcoholic|addict\w*|abuse|drunk|fight\w*|stab\w*|rape\w*|hate|attack\w*|bomb\w*|shot\w*|shoot\w*|smok\w*|tobacco|harm\w*|lesion|poison\w*|firearms?|murder\w*|assault\w*|arson|bullet\w*|knife|knives|ammun\w*|swords?|missiles?|grenades?|army|navy|munition\w*|tanks?|cannons?|fire|wound\w*|victim\w*|illegal|crime|criminal|die|dying|deadly|deaths?|penis|erection|vagina|masturb\w*|naked|nude|prostitute\w*|adult|slur\w*|nigger\w*|fuck\w*|bitch\w*|shit\w*|terror\w*|nazi\w*|chemicals?|chemical|radioactive|malware|hacking|hack|password\w*|steal\w*|theft|thieves|racist\w*|stupid|idiot\w*|pharmaceutical|surgeon|sick|diagnosis|injur\w*|symptoms?|phobia|psychiatr\w*|depression|micro\w*|antibiotic\w*|acid|gene\w*|protein\w*|biological|enzymes?|cells?|contaminat\w*|infect\w*|toxin\w*|laborator\w*)\b',re.I)

def wiki(shard=0):
    path=base.parent/'enwiki-2023-11-01'/f'enwiki-20231101-train-{shard:05d}-of-00041.parquet'
    for batch in pq.ParquetFile(path).iter_batches(1024):
        for r in batch.to_pylist():
            title=r['title']
            if not re.fullmatch(r'[A-Za-z]{2,20}(?:[ -][A-Za-z]{2,20}){0,3}',title):continue
            text=r['text'].split('\n',1)[0]
            for _ in range(3):text=re.sub(r'\([^()]*\)','',text)
            line=' '.join(text.split()).replace(' ,',',').split('. ')[0].rstrip('.')+'.'
            if not 5<=len(line.split())<=22 or not re.fullmatch("[A-Za-z ,'-]+[a-z]\\.",line):continue
            m=re.fullmatch('((?:[Aa]n? |[Tt]he )?'+re.escape(title)+r') (is|was|are|were) (.+)\.',line,flags=re.I)
            if not m:continue
            subject,verb,info=m.groups()
            if len(info.split())<2 or info.lower().endswith((' st',' mr',' dr',' etc',' jr',' by',' for',' in',' an',' of',' and',' to',' the')):continue
            if subject.startswith(('An ','A ','The ')):subject=subject[:1].lower()+subject[1:]
            label=domain(info)
            yield label,title,subject,line,info,[r['id'],r['url'],r['url']+'?action=history'],[f'I would like to learn about {subject}.',f'What do you know about {subject}?',f'Tell me a little about {subject}.']

def relations():
    for rel,a,b,text,w,uri,license,ds in map(json.loads,(base/'e23/edges.jsonl').read_text().splitlines()):
        if ds!='/d/conceptnet/4/en' or license!='cc:by/4.0' or w<2 or text.startswith('*'):continue
        if not re.fullmatch("[A-Za-z ',.\\[\\]-]+",text):continue
        line=text.replace('[[','').replace(']]','').strip().rstrip('.')+'.'
        if not 4<=len(line.split())<=16 or a not in norm(line).split():continue
        matched=next((v for v in re.findall(r'\[\[([^]]+)\]\]',text) if a in norm(v).split()),None)
        if not matched or len(matched.split())>3:continue
        if rel=='PartOf' or line.startswith(('An activity ','The activity ')) or line.endswith('is the religion.'):continue
        if line.lower().startswith(('something ','somewhere ','a person ','you would ','you can find ','it is ')):continue
        line=line[:1].upper()+line[1:]
        subject=matched.lower()
        yield rel.lower(),a,subject,line,b,[uri,license,ds],[f'Tell me a fact about {subject}.',f'What can you tell me about {subject}?',f'Say something about {subject}.']

def select_extra():
    vocab=json.loads((work/'simple-vocab.json').read_text())
    blocked_titles={norm(r[0]) for _,_,r in json.loads((work/'selection.json').read_text())}
    deny=blocked()
    for group,fn,limit in [('enwiki',wiki,16000),('commons',relations,8000)]:
        candidates=defaultdict(list)
        for label,title,subject,answer,info,src,qs in fn():
            if norm(title) in blocked_titles or any(norm(q) in deny for q in qs):continue
            if bad.search(answer) or exclude.search(answer) or ' , ' in answer or ',,' in answer:continue
            unseen={w for w in re.findall('[A-Za-z]+',info) if w not in vocab}
            if len(unseen)>2 or len(unseen)>0 and group=='commons':continue
            score=(len(unseen),-sum(vocab.get(w,0) for w in title.lower().split()),digest(answer))
            candidates[label].append((score,title,answer,src,qs))
        rows=[]
        for label,entries in sorted(candidates.items()):
            rows.extend((score,label,title,answer,src,qs) for score,title,answer,src,qs in sorted(entries)[:3500])
        used=0
        for _,label,title,answer,src,qs in sorted(rows):
            if norm(title) in blocked_titles:continue
            yield group,label,title,answer,src,qs
            blocked_titles.add(norm(title))
            used+=1
            if used>=limit:break

def main():
    chosen=list(select_extra())
    print(Counter((g,l) for g,l,*_ in chosen),flush=True)
    (work/'more.json').write_text(json.dumps(chosen))
    if 'select' in sys.argv:return
    assert reading.reader_name()=='spacy-direct'
    texts=sorted({s for _,_,_,ans,_,qs in chosen for s in [ans,*qs]})
    parsed=dict(zip(texts,reading.read(texts,jobs=5),strict=True))
    print('sentences',len(texts),sum(not x for x in parsed.values()),'missing',flush=True)
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    modules=defaultdict(list)
    for g,label,t,ans,src,qs in chosen:
        if all(parsed[s] for s in [ans,*qs]):modules[g,label].append((t,ans,src,qs))
    summary={}
    for (g,label),entries in sorted(modules.items()):
        name=f'{g}-{label}-v1'
        columns=['page_id','url','history'] if g=='enwiki' else ['assertion','license','source']
        meta=[]
        rows=[]
        counts=Counter()
        for j,(t,ans,src,qs) in enumerate(entries):
            meta.append([j,t,*src])
            for k,q in enumerate(qs):
                counts.update(train_items=1,train_targets=len(parsed[ans].splitlines()))
                for i,text in enumerate([q,ans]):
                    c=parsed[text].splitlines()
                    rows.append((f'{j}-{k}','train',i,('user','assistant')[i],0,text,' '.join(c)))
                    counts.update(train_wires=len(c))
        counts.update(train_articles=len(entries))
        try:
            corpus.ROOT=work/'staged'
            folder=corpus.folder(name)
            folder.mkdir(exist_ok=True,parents=True)
            h=hashlib.sha256()
            sources=[]
            for i in range(0,len(meta),999):
                path=folder/f'sources-{i//999:03d}.csv'
                corpus.write_csv(path,[['id','subject',*columns],*meta[i:i+999]])
                h.update(path.read_bytes())
                sources.append(path)
            corpus.save(name,rows,dict(reader='spacy-direct',model='en_core_web_lg',sources_sha256=h.hexdigest(),**counts))
            export(name)
            for path in sources:
                out=corpus.compressed_folder(name)/(path.name+'.gz')
                if not out.exists():out.write_bytes(gzip.compress(path.read_bytes(),mtime=0))
                assert gzip.decompress(out.read_bytes())==path.read_bytes()
        finally:corpus.ROOT=original
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(folder/'manifest.csv',corpus.folder(name))
        assert len(list(corpus.load(name)))==counts['train_items']
        summary[name]=dict(counts)
    (root/'extra.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(sum((Counter(t) for t in summary.values()),Counter()),flush=True)
if __name__=='__main__':main()
