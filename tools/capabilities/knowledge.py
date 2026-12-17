"""Expected proofs come from the original assertions independently of the SQLite lookup."""
from hashlib import sha256
from pathlib import Path
from wirevm.sop import parse
from sources import table,materialize

def fixtures(paired=False):
    patterns=table('knowledge')
    counter=0
    # Single current literal per query. Complex names are a separate copy capability.
    for folder in ('k.animals','k.geo','k.time'):
        vocab={}
        facts=[]
        for path in sorted(Path('worlds',folder,'shards').glob('*.sop')):
            for row in parse(path.read_text()):
                if row.type=='core.word' and row.get('of')=='k.animals.animal.name':
                    vocab.setdefault(row.get('means'),row.get('text'))
                if row.type=='k.geo.country' and not row.get('code'):continue
                if row.type=='k.animals.animal' and not row.get('class'):continue
                if row.type in {p['kind'] for p in patterns}:facts.append(row)
        for fact in facts:
            name=fact.get('name')
            if not name or not name.isalpha():continue
            digest=int(sha256((folder+'|'+name.lower()).encode()).hexdigest(),16)
            split=('dev','test')[digest%10] if digest%10<2 else 'train'
            for p in patterns:
                if p['kind']!=fact.type or not fact.all(p['field']):continue
                term=fact.get(p['field']) if p['act']=='in' else name
                if not term.isalpha():continue
                plural=vocab.get(name)
                if '{plural}' in p['question'] and (not plural or not plural.isalpha() or plural==term):continue
                values=dict(term=term,article='an' if term[0].lower() in 'aeiou' else 'a',plural=plural)
                op='inverse' if p['act']=='in' else 'relation' if p['act']=='out' else 'value'
                args=dict(source=p['source'],field=p['field'],direction=p['act'],record=fact.id,
                    value=name if op=='inverse' else fact.all(p['field'])[0],citation=fact.get('core.source'),
                    term=plural if '{plural}' in p['question'] else term,matched=term)
                counter+=1
                if not paired:yield dict(split=split,session=str(counter),turn=0,text=p['question'].format(**values),op=op,args=args)
                if p['field']=='habitat':
                    counter+=1
                    places=next(x['places'].split() for x in table('identity') if x['split']==split)
                    place=places[digest%len(places)]
                    for turn,t in enumerate(table('paired' if paired else 'contrast')):
                        yield dict(split=split,session=str(counter),turn=turn,text=t['question'].format(**values,place=place),
                            op=t['op'],args=dict(args,place=place))

if __name__=='__main__':
    import sys
    materialize(fixtures('--paired' in sys.argv))
