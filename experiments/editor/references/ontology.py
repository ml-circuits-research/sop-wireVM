"""Same frozen policies and episodes. Only the executing tool has access to WordNet."""
from collections import defaultdict
from dataclasses import replace
from hashlib import sha256
import json,os,sys
from pathlib import Path
from compare import SPEC,WORK,REFERENCES,episodes,Gemma,Wires,run,digest,fingerprint,specification,parse
from wirevm.tools.role_types import from_wordnet, CATEGORIES

class WithTypes:
    def __init__(self,policy,types):
        self.policy=policy
        self.types=types

    def run(self,requests):
        # Do not install a global dictionary. Replay of the independent gold program stays untouched.
        return self.policy.run([replace(x,session=replace(x.session,role_types=self.types)) for x in requests])


def key(row):
    return row['session'],row['turn']


def compare_roles(mode,types):
    original=json.loads((WORK/(mode+'-test-report.json')).read_text())
    assert original['manifest']==fingerprint()
    base={key(x):x for x in json.loads((WORK/(mode+'-test.json')).read_text()) if x['source'].startswith('talk-')}
    groups=[ep for ep in episodes(('test',)) if ep[0]['source'].startswith('talk-')]
    m=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    rows,seconds=run(WithTypes(m,types),'test',64 if mode=='toolLLM' else 96,paired_groups=groups)
    assert len(rows)==len(base)==specification()['counts']['test.additional_turns']
    assert all((x['text'],x['target'])==(base[key(x)]['text'],base[key(x)]['target']) for x in rows)
    (WORK/(mode+'-lexicon-test.json')).write_text(json.dumps(rows,ensure_ascii=False))
    report=dict(model=mode,manifest=fingerprint(),lexicon=digest(json.dumps(dict(types),sort_keys=True)),
                entries=len(types),mapping=sha256(CATEGORIES.read_bytes()).hexdigest(),seconds=seconds,groups={})
    subsets=defaultdict(list)
    roles=defaultdict(set)
    for row in rows:
        group='references' if row['source'].startswith('talk-reference-') else 'initial'
        subsets[group].append(row)
        subsets[row['source']].append(row)
        if group=='references':
            for wire in parse(row['target']):
                if wire.type=='tool.dialog-relate':
                    role=wire.get('role').removeprefix('literal.').casefold()
                    roles[role].add(row['session'])
    report['reference_roles']={role:dict(sessions=len(uids),wordnet=types.get(role)) for role,uids in sorted(roles.items())}
    measured=('success','complete','grounded','write_correct','resolve_entity','resolve_grounded','pronoun_write',
              'pick_grounded','ambiguous_resolved','missing_resolved','assertion_on_unresolved','unexpected_write',
              'invented_on_missing','unexpected_drawing','source_available')
    for group,segment in subsets.items():
        scores=report['groups'][group]={}
        for metric in measured:
            pairs=[(base[key(r)]['metrics'][metric],r['metrics'][metric]) for r in segment if metric in r['metrics']]
            if not pairs:continue
            assert len(pairs)==sum(metric in base[key(r)]['metrics'] for r in segment)
            scores[metric]=dict(n=len(pairs),base=sum(x for x,y in pairs),lexicon=sum(y for x,y in pairs),
                only_base=sum(x and not y for x,y in pairs),only_lexicon=sum(y and not x for x,y in pairs))
    path=SPEC.parent/'comparison'/(mode+'-lexicon.json')
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    for g in ('references','initial'):print(mode,g,report['groups'][g]['complete'],flush=True)


if __name__=='__main__':
    assert REFERENCES
    source=Path(os.getenv('WIREVM_WORDNET','../sop-knowledge-worlds/sources/wordnet/raw/wordnet31'))
    lookup=from_wordnet(source)
    for name in sys.argv[1:]:compare_roles(name,lookup)
