"""Build the annotated training modules. No training text is used at inference."""
import os,sys,runpy,shutil,csv,gzip,hashlib
from subset import root,work,collect
from wirevm import corpus,reading
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import blocked,norm
def article(a):return ('an ' if a[0] in 'aeiou' else 'a ')+a
def restore():
    # Regenerate the local editorial selections from the published modules.
    from study import examples as rows,sources
    from collections import defaultdict
    fields=defaultdict(list)
    attrs=sources('objects')
    with (work/'humor').open('w') as f:
        for d,k,uid,ts in rows():
            if not uid.endswith('-0'):continue
            if d=='objects':fields[k].extend([attrs[uid.split('-')[0]]['cue'],ts[-1]['text']])
            if d=='humor':f.write('|'.join([k,*ts[-1]['texts']])+'\n')
    with (work/'relations').open('w') as f:
        for k,values in fields.items():f.write('|'.join([k,*values])+'\n')

def examples():
    leads,edges=collect()
    jokes={a:lines for a,*lines in csv.reader(open(work/'humor'),delimiter='|')}
    topics=list(csv.reader(open(work/'relations'),delimiter='|'))
    override=dict(clock='indicate time',shelf='holding books',student='ask question',tree='grow leaves',trumpet='making music')
    for a,k,x,t,y in topics:
        b=article(a)
        for i,(key,text) in enumerate(((k,x),(t,y))):
            obj=next(o for o in edges[a] if key==o or key in o.split())
            if a in override and key in override[a].split():obj=override[a]
            rel,_,_,_,_,uri,lic,dataset=edges[a][obj]
            qs=[[f'Tell me about {b}.',f'I am curious about {b}.',f'What do you know about {b}?'],
                [f'Tell me another fact about {b}.',f'Can you say something about {b}?',f'I was thinking about {b}.']][i]
            turns=[[[q],[text]] for q in qs]
            turns.append([[f'Tell me about {b}.' if i else f'I was thinking about {b}.'],[x if i else y],['What else?'],[text]])
            yield 'objects',a+str(i),[a,key,rel,obj,dataset,uri,lic],turns
        name,s,url,idx=leads[a]
        yield 'wiki',a,[a,name,url,url+'?action=history',idx],[[[q],[s]] for q in (f'What is {b}?',f'How would you describe {b}?',f'Can you explain what {b} is?',f'Define {b}.')]
        if a in jokes:
            yield 'humor',a,[a],[[[q],jokes[a]] for q in (f'Tell me a joke about {b}.',f'Say something funny about {b}.',f'Do you know a joke about {b}?',f'Make me laugh about {b}.')]
def combined():
    from study import topics,examples as rows
    items={(k,uid):[t['texts'] for t in ts] for d,k,uid,ts in rows()}
    # Every subject is known individually. Teach paired answers on half the subjects.
    for k in topics()[:32]:
        a=article(k)
        left=items[k,k+'0-0']
        right=items[k,k+'1-0']
        both=left[-1]+right[-1]
        turns=[[[q],both] for q in (f'Give me two facts about {a}.',f'What are two things you know about {a}?',
                                     f'Can you share two details about {a}?',f'I want two facts about {a}.')]
        for start,finish in [(left,right),(right,left)]:
            for q in ('Any more details?', 'What other things do you know?', 'Anything else about it?', 'Another fact please.'):
                turns.append([*start,[q],finish[-1]])
        yield 'dialog',k,[k,k+'0',k+'1'],turns

def main(dialog=False):
    assert reading.reader_name()=='spacy-direct'
    held=blocked()
    pool=list(combined() if dialog else examples())
    texts=sorted({s for _,_,_,items in pool for turns in items for ts in turns for s in ts})
    sop=dict(zip(texts,reading.read(texts,jobs=2),strict=True))
    assert all(sop.values()),[s for s in texts if not sop[s]]
    headers={'objects':'subject cue relation object dataset assertion license','wiki':'subject title url history page_id','humor':'subject'}
    if dialog:headers={'dialog':'subject first_id second_id'}
    orig=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((orig.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    for d,columns in headers.items():
        name='knowledge-'+d+'-v1'
        meta=[['id']+columns.split()]
        rows=[]
        for domain,key,attr,items in pool:
            if domain!=d:continue
            meta.append([key]+attr)
            for j,turns in enumerate(items):
                assert all(norm(q[0]) not in held for q in turns[::2])
                for i,turn in enumerate(turns):
                    for h,s in enumerate(turn):
                        rows.append([f'{key}-{j}','train',i,('user','assistant')[i%2],h,s,' '.join(sop[s].splitlines())])
        try:
            corpus.ROOT=work/'staged'
            parent=corpus.folder(name)
            parent.mkdir(exist_ok=True,parents=True)
            path=parent/'sources.csv'
            corpus.write_csv(path,meta)
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            corpus.save(name,rows,dict(reader='spacy-direct',model='en_core_web_lg',sources_sha256=digest))
            print(export(name))
            out=corpus.compressed_folder(name)/'sources.csv.gz'
            if out.exists():assert gzip.decompress(out.read_bytes())==path.read_bytes()
            else:out.write_bytes(gzip.compress(path.read_bytes(),mtime=0))
        finally:corpus.ROOT=orig
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(parent/'manifest.csv',corpus.folder(name))
        print(name,len(list(corpus.load(name))))
if __name__=='__main__':
    if '--restore' in sys.argv:restore()
    else:main('--dialog' in sys.argv)
