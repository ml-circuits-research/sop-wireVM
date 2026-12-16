"""Publish new episodes separately. Reuse immutable base, wording and arrow manifests."""
from migrate import *
from publish import publish
from collections import defaultdict
from itertools import chain
import subprocess

MODULE='assistant/editor-dialogue-v1'
FIELDS=[*HEADER,'input','example']


def check_block(sessions):
    raw=io.StringIO()
    print(single(PUBLIC),file=raw)
    for rows in sessions:
        s=restore(rows[0]['state'])
        for n,r in enumerate(rows):
            assert n==int(r['turn'])
            vm=s.begin(r['syntax'],svg_version=renderer_version(r))
            execute(vm,parse(r['calls']))
            s=close(vm)
            assert single(vm.messages)==r['input'] and single(vm.state)==r['state']
            if single(vm.events)!=r['trace']:
                actual=single(vm.events)
                expected=r['trace']
                start=next((j for j,(a,b) in enumerate(zip(actual,expected)) if a!=b),min(len(actual),len(expected)))
                raise ValueError((r['source'],r['session'],r['text'],actual[max(0,start-48):start+90],expected[max(0,start-48):start+90]))
            assert s.scene==vm.scene and hash_scene(s)==r['state_sha256'],r['session']
            assert vm.response==r['response'] and (digest(vm.svg) if vm.svg else '')==r['svg_sha256']
            print(single((*vm.state,*vm.messages,*vm.events)),file=raw)
    result=subprocess.run(['node',str(HERE/'validate.mjs')],input=raw.getvalue(),text=True,capture_output=True)
    if result.returncode:raise ValueError(result.stderr[:960])
    return sum(map(len,sessions))


def sessions(path):
    with gzip.open(path,'rt') as fh:
        group=[]
        for row in csv.DictReader(fh,fieldnames=FIELDS):
            if row['turn']=='0' and group:
                yield group
                group=[]
            group.append(row)
        if group:yield group


def blocks():
    group=[]
    for source in ('prior','new'):
        for ep in sessions(WORK/(source+'.csv.gz')):
            if source=='new' or any('tool.dialog-field' in r['calls'] for r in ep):
                group.append(ep)
            if len(group)>=512:
                yield group
                group=[]
    if group:yield group


def verify():
    runs=0
    with Pool(8) as pool:
        for i,n in enumerate(pool.imap(check_block,blocks())):
            runs+=n
            if i%10==0:print(i,runs)
    print('Verified',runs)
    (WORK/'verified.json').write_text(json.dumps({'turns':runs,'digests':digests()}))


def digests():
    return {p:sha256((WORK/(p+'.csv.gz')).read_bytes()).hexdigest() for p in ('prior','new')}


def assemble():
    data=defaultdict(list)
    wording=defaultdict(set)
    counts=Counter()
    calls=Counter()
    sources=defaultdict(Counter)
    h=sha256()
    with gzip.open(WORK/'stream.partial','wb',compresslevel=1) as stream:
        for group in chain(sessions(WORK/'prior.csv.gz'),sessions(WORK/'new.csv.gz')):
            fresh=group[0]['source'].startswith('talk-')
            split=group[0]['split']
            counts[split+'.sessions']+=1
            if fresh:counts[split+'.additional_sessions']+=1
            buf=io.StringIO()
            writer=csv.writer(buf,lineterminator='\n')
            for r in group:
                assert r['split']==split
                row=[r[k] for k in FIELDS]
                writer.writerow(row)
                if r['example']=='context':
                    counts['history']+=1
                    continue
                counts[split+'.turns']+=1
                if fresh:
                    data[r['source']].append(row)
                    counts[split+'.additional_turns']+=1
                    calls.update(re.findall(r'@\S+ (tool\.\S+)',r['calls']))
                sources[r['source']][split]+=1
                wording[split,fresh].add(normalized(r['text']))
            b=buf.getvalue().encode()
            h.update(b)
            stream.write(b)
    for split in ('dev','test'):
        assert not wording['train',True].intersection(wording[split,False])
    assert counts['train.turns']-counts['train.additional_turns']==447841
    assert counts['test.turns']-counts['test.additional_turns']==13213
    assert counts['dev.turns']-counts['dev.additional_turns']==12328
    assert counts['history']==40425
    stamp=json.loads((WORK/'verified.json').read_text())
    assert stamp['digests']==digests()
    print(counts,flush=True)
    manifests={}
    for domain,rows in data.items():
        manifests[domain]=publish(MODULE+'/'+domain,FIELDS,rows)
    public=publish(MODULE+'/public',['wire'],[[str(w)] for w in PUBLIC])
    with gzip.open(WORK/'failures.csv.gz','rt') as failures:
        reader=csv.reader(failures)
        header=next(reader)
        failures=list(reader)
        if failures:
            manifests['diagnostics']=publish(MODULE+'/diagnostics',header,failures)
    with gzip.open(WORK/'reader-errors.csv.gz','rt') as log:
        reader=csv.reader(log)
        header=next(reader)
        alternates=[[*row[:-1],' '.join(row[-1].splitlines())] for row in reader]
        if alternates:
            manifests['reader-errors']=publish(MODULE+'/reader-errors',header,alternates)
    training=wording['train',True]|wording['train',False]
    summary=dict(counts=counts,manifests=manifests,public=public,space=MODULE,by_source=sources,
                 additional_calls=calls,diagnostics=len(failures),reader_errors=len(alternates),replayed=stamp['turns'],
                 text_diagnostic={split:dict(unique=len(wording[split,True]),
                     unseen=len(wording[split,True]-training)) for split in ('train','dev','test')},
                 training=dict(base_digest=digest(BASE.read_text()),columns=FIELDS,stream=h.hexdigest(),
                               contract=digest(Path('schemas/tools/conversation.sop').read_text())))
    SPEC.write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    (WORK/'stream.partial').replace(WORK/'stream.csv.gz')
    print(fingerprint())


if __name__=='__main__':
    verify()
    assemble()
