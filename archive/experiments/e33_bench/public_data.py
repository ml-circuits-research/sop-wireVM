"""Read public evaluation prompts independently of candidate answers. Never submit the last LAMBADA word."""
import re,os,hashlib,json,ast,sys
from verbal import bank,register
added=register()
sources_to_skip=["BrainTeaser-SP"]
from fetch import path,sources,root,work
import pyarrow.parquet as pq
from wirevm import textdata,reading

def clean(x):
    return ' '.join(x.strip().split())
def rows(name):
    if name=='LAMBADA':
        for line in path(name).read_text().splitlines():
            before,target=clean(json.loads(line)['text']).rsplit(' ',1)
            yield before,[],target
        return
    for row in pq.read_table(path(name)).to_pylist():
        if name in bank:
            scores=row['multiple_choice_scores']
            if sum(scores)!=1:continue
            yield row['inputs'],row['multiple_choice_targets'],scores.index(1)
        elif name=='BrainTeaser-WP':
            options=ast.literal_eval(row['choice_list'])
            if options[row['label']]!=row['answer']:continue
            yield row['question'],options,row['label']
        elif name=='BoolQ':
            yield row['passage']+' '+row['question'].strip().rstrip('?')+'?',['No.','Yes.'],int(row['answer'])
        elif name=='HellaSwag':
            yield row['ctx'],row['endings'],int(row['label'])
        elif name=='WinoGrande':
            yield row['sentence'].replace('_','[blank]'),[row['option1'],row['option2']],int(row['answer'])-1
        else:
            opts=row['choices']
            yield row.get('question',row.get('question_stem')),opts['text'],opts['label'].index(row['answerKey'])

def raw(name):
    assert hashlib.sha256(path(name).read_bytes()).hexdigest()==json.loads((root/('verbal.json' if name in added else 'sources.json')).read_text())[name]['sha256']
    for i,(q,choices,gold) in enumerate(rows(name)):
        if choices:assert 0<=gold<len(choices)
        yield i,clean(q),list(map(clean,choices)),gold

def build(name):
    out=work/(name+'.jsonl')
    data=list(raw(name))
    records=[]
    for i,q,choices,gold in data:
        turns=[textdata.sentences(t) for t in [q,*choices]]
        if name=='LAMBADA':turns[0].append('What is the next word?')
        records.append((i,turns,gold))
    texts=sorted({t for _,turns,_ in records for group in turns for t in group})
    parsed=dict(zip(texts,reading.read(texts,jobs=5),strict=True))
    missing=0
    with out.with_suffix('.tmp').open('w') as f:
        for i,turns,gold in records:
            ts=[dict(texts=g,text=' '.join(g),role='assistant' if j else 'user',circuits=[parsed[t] for t in g]) for j,g in enumerate(turns)]
            if not all(t['circuits'] and all(t['circuits']) for t in ts):missing+=1
            f.write(json.dumps([i,ts,gold])+'\n')
    out.with_suffix('.tmp').replace(out)
    print(name,len(data),len(texts),missing,flush=True)

if __name__=='__main__':
    assert reading.reader_name()=='spacy-direct' and os.environ['SOP_NLU_SYNTAX_MODEL']=='en_core_web_lg'
    for name in (added if '--verbal' in sys.argv else sources):
        if name not in sources_to_skip:build(name)
