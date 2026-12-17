"""Additional test only. Independent role vocabulary, the same singular pronoun in different worlds."""
import build
from sessions import Action,VALUES,REL
from ontology import WithTypes,from_wordnet,wordnet_root
from dialogue.support import panel,STAMP
import json,os,sys
from pathlib import Path
from collections import defaultdict
from compare import SPEC,REFERENCES,CIRCUITS,WORK,Readings,records,parse,single,run,digest,totals,Gemma,Wires,fingerprint
from publish import publish

MODULE='assistant/editor-reference-people-test-v1'
META=Path(__file__).with_name('people.json')


def situations():
    words=sorted({row[k] for row in panel() for k in ('field','alias')})
    assert len(words)==48
    questions=('What is their name?','Do you remember their name?')
    def tail(q,subject,value,possessive):
        key='user' if possessive=='My' else 'assistant'
        return [Action(possessive+' book is red.','write',key+'/book','object','colour','red'),
                Action(q,'ask',subject,'person','name',value,'their')]
    for i,(parent,possessive) in enumerate((('user','My'),('assistant','Your'))):
        for j,q in enumerate(questions):
            yield 'test','absent',f'absent-{i}-{j}',tail(q,'?','',possessive)
            for index,word in enumerate(words):
                uid=f'{i}-{j}-{word}'
                def person(k):
                    name=VALUES['name'][(k+17*i+7*j)%len(VALUES['name'])]
                    role=words[k%len(words)]
                    text=(f"{possessive} {role}'s name is {name}." if j==0 else f'{possessive} {role} is called {name}.')
                    return Action(text,'write',parent+'/'+role,'person','name',name)
                a,b=person(index),person(index+1)
                yield 'test','single','single-'+uid,[a,*tail(q,a.key,a.value,possessive)]
                yield 'test','ambiguous','ambiguous-'+uid,[a,b,*tail(q,'*','',possessive)]


def prepare():
    cases=list(situations())
    texts=sorted({g.text for _,_,_,goals in cases for g in goals})
    reader=Readings('rvss')
    values=reader.read(texts,jobs=4)
    missing=[t for t,v in zip(texts,values,strict=True) if not v]
    backup=Readings('brainvss') if missing else None
    extra=dict(zip(missing,backup.read(missing),strict=True)) if missing else {}
    def canon(raw):
        return ' || '.join(single(parse(v)) for v in raw.split(' || ')) if raw else ''
    build.syntax={t:canon(v or extra.get(t)) for t,v in zip(texts,values,strict=True)}
    assert all(build.syntax.values())
    rows=[r for case in cases for r in build.run(case)]
    seal=publish(MODULE,build.FIELDS,rows)
    from verify import verify_block
    for i in range(0,len(rows),512):
        verify_block([dict(zip(build.FIELDS,r,strict=True)) for r in rows[i:i+512]])
    meta=dict(module=MODULE,manifest=seal,source=STAMP,rows=len(rows),sessions=len(cases),texts=len(texts),
              reader=reader.cache_key,backup=backup.cache_key if backup else None,unread=missing)
    META.write_text(json.dumps(meta,indent=2)+'\n')
    print(meta,flush=True)


def measure(mode):
    from itertools import groupby
    meta=json.loads(META.read_text())
    assert digest((Path('dataset')/MODULE/'manifest.csv').read_text())==meta['manifest']
    groups=[list(ep) for _,ep in groupby(records(MODULE),key=lambda r:r['session'])]
    assert len(groups)==meta['sessions']
    types=from_wordnet(wordnet_root())
    m=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    roles=sorted({g[0]['session'].split('-')[-1] for g in groups if g[0]['source']=='single'})
    report=dict(model=mode,dataset=fingerprint(),panel=meta['manifest'],roles={w:types.get(w) for w in roles})
    report['in_simulator_train']=sorted(set(roles).intersection(REL['person']['train'].split()))
    # The live catalog already includes the role vocabulary.
    variants=[('catalog',m)] if CIRCUITS else [('base',m),('lexicon',WithTypes(m,types))]
    for method,policy in variants:
        rows,_=run(policy,'test',64 if mode=='toolLLM' else 96,paired_groups=groups)
        assert len(rows)==meta['rows']
        (WORK/(mode+'-'+method+'-people.json')).write_text(json.dumps(rows,ensure_ascii=False))
        results=defaultdict(list)
        for r in rows:
            results[r['source']].append(r)
            if r['source']=='single':
                role=r['session'].split('-')[-1]
                results['seen-role' if role in report['in_simulator_train'] else 'other-role'].append(r)
        report[method]={k:totals(v) for k,v in results.items()}
        for g in ('single','ambiguous','absent'):
            print(mode,method,g,report[method][g]['resolve_grounded'],flush=True)
    (SPEC.parent/'comparison'/(mode+'-people.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    assert REFERENCES
    if sys.argv[1]=='prepare':prepare()
    else:
        for mode in sys.argv[1:]:measure(mode)
