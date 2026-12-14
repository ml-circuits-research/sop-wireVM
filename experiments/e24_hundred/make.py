"""Materialize training and evaluation inputs once. Task labels never enter the predictor."""
import csv,os,re,json,random,sys,runpy,shutil,gzip
from pathlib import Path
from collections import defaultdict
from wirevm import reading,corpus
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e23_knowledge'))
from study import examples,topics,base
work=base/'e24'
names='Alice Ben Carla David Ethan Frank Grace Hugo Irene James Kate Leo Maya Nora Oscar Paul Quinn Rose Sean Tina Vera Will Zoe Adam Bella Colin Diana Eric Fiona George Helen Ivan Julia Kevin Laura Mark Nina Oliver Peter Rita Simon Tom Victor Wendy Aaron Beth Chris Daniel Emma Felix Gina Henry Jack Karen Lisa Miles Neil Owen Pat Rachel Sam Terry Uma Vince Yara Zane Andy Bob Carol Dawn Evan Fred Harry Jane Lucy Matt Nick Robin Sarah Tony'.split()
cities='London Rome Paris Berlin Madrid Lisbon Oslo Tokyo Sydney Boston Dublin Vienna Prague Miami Denver Ottawa Seattle Austin Dallas Chicago Venice Athens Cairo Beijing Moscow Warsaw Sofia Toronto Atlanta Phoenix Detroit Orlando Houston Memphis Oxford Cambridge Milan Nice Madrid Liverpool Leeds Bristol York Glasgow Manchester Portland Tampa Baltimore Newark Dallas Naples Geneva Zurich Turin Florence Copenhagen London Bergen Budapest Lyon Ottawa Delhi Mumbai Bangkok Barcelona Lima Seoul Dubai Bristol Vancouver Melbourne Perth Auckland Sydney Dublin Brussels Edinburgh Munich Shanghai Montreal Singapore Helsinki Verona Bremen Riga Porto Brussels Lille Graz'.split()
cities=list(dict.fromkeys(cities))
colors='red blue green orange purple white yellow brown gray black pink gold'.split()
def restore():
    work.mkdir(exist_ok=True,parents=True)
    source=corpus.compressed_folder('skills-order-v1').parent/'skills-v1.csv.gz'
    with gzip.open(source,'rt') as f:
        rows=list(csv.reader(f))
    assert rows[0]==['domain','task','context','train','test','target'] and len(rows)==101
    with (work/'tasks.psv').open('w') as f:
        csv.writer(f,delimiter='|',lineterminator='\n').writerows(rows[1:])

def specs():
    with (work/'tasks.psv').open() as f:return list(csv.reader(f,delimiter='|'))
def generate():
    keys=topics()
    assert min(len(set(names)),len(cities))>=76,(len(names),len(cities))
    answers={(d,uid):'/'.join(ts[-1]['texts']) for d,k,uid,ts in examples()}
    rng=random.Random(240)
    objects='book chair pen mug bowl cup jar bottle drum cake spoon bag coin brush coat box fork plate lamp key ball shoe hat watch stick toy pencil phone camera radio pencil computer bike clock bell map notebook blanket table basket mirror pillow towel letter glove marble apple orange pear peach potato tomato carrot lemon onion flower leaf shell rock stone feather button ribbon shirt ticket card stamp guitar photo painting poster picture doll wallet candle kite couch ring tent bell mat spoon key tablet phone boot belt lamp'.split()
    objects=list(dict.fromkeys(objects))
    assert len(objects)>=76,len(objects)
    for i,(d,title,p,q,held,r) in enumerate(specs(),1):
        for split,start,count in [('train',0,64),('cal',64,4),('test',68,8)]:
            for pos in range(count):
                idx=pos+start
                def pick(seq,offset=0):return seq[(idx+offset)%len(seq)]
                def select(seq,n):
                    subset=seq[:64] if split=='train' else seq[64:68] if split=='cal' else seq[68:76]
                    return [subset[pos]]+rng.sample([v for v in subset if v!=subset[pos]],n-1)
                a,b,c=select(objects,3)
                if d=='knowledge':
                    a=pick(keys,0 if not start else 24+i)
                    b=pick(keys,7 if not start else 47+i)
                n,m,f=select(names,3)
                city,dest=select(cities,2)
                data=dict(a=a,b=b,c=c,n=n,m=m,f=f,x=f'RK{210+idx}',y=f'BZ{750-idx}',p=city,q=dest,u=pick(colors),v=pick(colors,5))
                if idx%2:data["x"],data["y"]=data["y"],data["x"]
                if d=='knowledge':
                    j=pick(keys[::4],0 if not start else 3)
                    data.update(j=j,fact=answers['objects',a+'0-0'],other=answers['objects',a+'1-0'],wiki=answers['wiki',a+'-0'],
                                second=answers['objects',b+'0-0'],joke=answers['humor',j+'-0'])
                def render(line):
                    s=line.format(**data)
                    return re.sub(r'\ba ([aeiou])',r'an \1',s).split('/')
                user=render(p)+render(held if split=='test' else ('Please help me./'+q if split=='cal' and d=='knowledge' else q))
                target=render(r)
                yield d,f'{i:03d}-{split}-{pos:02d}',split,user,target
def main():
    assert reading.reader_name()=='spacy-direct'
    data=list(generate())
    assert len(data)==7600
    seq=sorted({s for *_,u,r in data for s in u+r})
    print(len(seq),'distinct sentences',flush=True)
    parsed=dict(zip(seq,reading.read(seq,jobs=3),strict=True))
    assert all(parsed.values()),[k for k,v in parsed.items() if not v][:15]
    rows=defaultdict(list)
    by_input={}
    for d,uid,split,user,target in data:
        key=tuple(user)
        assert key not in by_input,(uid,by_input.get(key),key)
        by_input[key]=uid
        for i,ts in enumerate((user,target)):
            for j,s in enumerate(ts):rows[d].append([uid,split,i,('user','assistant')[i],j,s,' '.join(parsed[s].splitlines())])
    original=corpus.ROOT
    os.environ.setdefault('SOP_LLM_DATASET',str((original.parent.parent/'sop-llm-dataset').resolve()))
    export=runpy.run_path('spark/soda-export.py')['transfer']
    for domain,records in rows.items():
        name='skills-'+domain+'-v1'
        try:
            corpus.ROOT=work/'staged'
            corpus.save(name,records,dict(reader='spacy-direct',model='en_core_web_lg',tasks=10))
            print(export(name))
            src=corpus.folder(name)/'manifest.csv'
        finally:corpus.ROOT=original
        corpus.folder(name).mkdir(exist_ok=True)
        shutil.copy(src,corpus.folder(name))
        assert len(list(corpus.load(name)))==760
    corpus.write_csv(root/'tasks.csv',[['id','domain','problem','train_request','alternate_request']]+[[i,d,t,q,h] for i,(d,t,_,q,h,_) in enumerate(specs(),1)])
    with (work/'source.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['domain','task','context','train','test','target'])
        w.writerows(specs())
    file=corpus.compressed_folder('skills-order-v1').parent/'skills-v1.csv.gz'
    file.write_bytes(gzip.compress((work/'source.csv').read_bytes(),mtime=0))
if __name__=='__main__':
    if '--restore' in sys.argv:restore()
    else:main()
