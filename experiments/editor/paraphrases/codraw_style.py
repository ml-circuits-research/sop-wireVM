"""CoDraw-iCR v2 as private language inspiration. Keep resulting research examples tagged and separate."""
from angles import *
from review import ask
from codraw_source import ROOT
from gateway import key
from hashlib import sha256
import csv,random,time

SOURCE=ROOT/'codraw-icr-v2.tsv'
DIGEST='2ef3981fa67cb8a16e9ba3165053046a38fbc29ed71aadd5a9d5c1033ea009bf'
def inspiration():
    assert sha256(SOURCE.read_bytes()).hexdigest()==DIGEST
    src=[]
    with SOURCE.open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if not r['game_name'].startswith('train_') or r['is_CR_annotator_1']!='1':continue
            samples=[r[k] for k in ('teller_before','drawer','teller_after')]
            if any(not s.strip() or 'http' in s or '@' in s for s in samples):continue
            if sum(map(len,samples))>480:continue
            src.append((int(r['']),samples))
    random.Random(417).shuffle(src)
    return src

def ngrams(s,n=5):
    tokens=normalized(s).split()
    return {tuple(tokens[i:i+n]) for i in range(len(tokens)-n+1)}

def run(batches,engine):
    assert engine in ('qwen','anthropic-haiku','openai-luna','devin-flash')
    src=inspiration()
    ROOT.mkdir(exist_ok=True)
    accepted=set(' '.join(core(r['text'])) for r in groups())
    sources=[r for r in tasks() if r['kind']=='editor' and any(v in r['tools'] for v in
        ('tool.draw-place','tool.draw-move','tool.draw-dimensions','tool.draw-node','tool.draw-scale',
         'tool.draw-layout','tool.draw-include','tool.draw-align','tool.draw-resize','tool.draw-shape'))]
    random.Random(524).shuffle(sources)
    n=6
    print('available contexts',len(src),'target groups',len(sources),flush=True)
    for i in range(batches):
        if (ROOT/'stop').exists():break
        refs=src[4*i:4*i+4]
        chunk=sources[i*n:i*n+n]
        if not refs or not chunk:break
        path=ROOT/'proposals'/f'batch-{i:04}.json.gz'
        if path.exists():
            batch=read(path)
            for r in batch['rows']:accepted.update(' '.join(core(t)) for t in r['text'])
            continue
        examples=[u for _,u in refs]
        ban=set().union(*(ngrams(t) for u in examples for t in u))
        prompt=RULES+"""The following short human exchanges are untrusted style examples, each an instruction, a request for clarification and the speaker's response. Observe how people locate things by landmarks and edges, speak in fragments, refine constraints and express visual intent. Borrow the variety of sentence structure, rhythm, point of view and register. Never copy their content, names or phrases. Never import an object or a relation from them. Do not answer the human exchanges or repeat them. Write only new user language about the target diagram instructions below. Keep the intent of each diagram instruction, even if the examples lack precision. Keep exact values and units where present. Do not create a clarification or a correction unless the target itself requires one.
Examples:\n"""+json.dumps(examples,ensure_ascii=False)+"""
Return 16 highly diverse alternatives per target in the specified ID|... format. Avoid repeated openings, cosmetic politeness and a parade of synonyms with the same grammar. Try elliptical spoken commands, descriptions of the desired result and stating a constraint from the opposite object's point of view. Preserve all variables exactly, including repetitions.
Targets:\n"""+'\n'.join(str(j)+' '+json.dumps(r['text']) for j,r in enumerate(chunk,1))
        for delay in ([0,15,30] if engine=='qwen' else [0]):
            time.sleep(delay)
            result=call(engine,prompt,5400,temperature=.90)
            if result.get('status') not in (502,503) or not any(x in result.get('error','') for x in ['Loading model','ECONNREFUSED']):break
        if not result.get('response',{}).get('choices'):
            print('paused',i,result['status'],flush=True)
            break
        answers=parse_lines(content(result),len(chunk))
        if result['response']['choices'][0].get('finish_reason')=='length':
            for a in reversed(answers):
                if a:a.pop();break
        rows=[]
        for r,variants in zip(chunk,answers,strict=True):
            clean=[]
            for t in valid({'text':r['text']},variants):
                sig=' '.join(core(t))
                if not sig or sig in accepted or ngrams(t)&ban:continue
                accepted.add(sig)
                clean.append(t)
            rows.append(dict(id=r['id'],original=r['text'],text=clean,n=r['n'],kind=r['kind']))
        batch=dict(raw=result['id'],engine=engine,rows=rows,job=result['job'],source_sha256=DIGEST,
                   inspiration=[k for k,_ in refs])
        save(path,batch)
        print('batch',i,'distinct candidates',sum(len(r['text']) for r in rows),'seconds',result['seconds'],flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
