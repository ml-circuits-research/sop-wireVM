"""Keep requests whose required literals or explicitly named diagram objects lack their own syntax values."""
from assemble import MODULE, publish
from shared import *


def needed(row):
    # Rows from the new simulator name the endpoints of every arrow, deletion and selection.
    for call in parse(row['calls']):
        for key,ref in call.refs():
            if ref.startswith('literal.'):
                value=next(w.get('text') for w in parse(row['input']) if w.id==ref)
            elif ref.startswith('obj') and call.type in ('tool.draw-select','tool.draw-delete','tool.draw-arrow'):
                value=next(w.get('label') for w in parse(row['state']) if w.id==ref)
            else:
                continue
            assert value and value.casefold() in row['text'].casefold()
            yield call.type,key,value


def run():
    assert DIALOGUE
    totals=Counter()
    kinds=Counter()
    rows=[]
    distinct=set()
    alternates={r['text']:r for r in records(MODULE+'/reader-errors')}
    version,={r['reader'] for r in alternates.values()}
    for name,stamp in specification()['manifests'].items():
        if not name.startswith('talk-'):continue
        assert digest((Path('dataset')/MODULE/name/'manifest.csv').read_text())==stamp
        for row in records(MODULE+'/'+name):
            if row['text'] in alternates:continue
            totals['rvss']+=1
            args=list(needed(row))
            if not args:continue
            totals['with_argument']+=1
            strings=[(w.type,k,v) for part in row['syntax'].split(' || ') for w in parse(part) for k,v in w.strings()]
            standalone={v.casefold() for _,_,v in strings}
            issue=False
            for call,key,value in args:
                totals['arguments']+=1
                if value.casefold() in standalone:continue
                found=[f'{t} {k}={v}' for t,k,v in strings if value.casefold() in v.casefold()]
                kind='embedded' if found else 'absent'
                kinds[kind]+=1
                distinct.add(row['text'])
                rows.append([row[k] for k in ('split','source','session','turn','text','syntax','calls')]+
                            [version,call,key,value,kind,' | '.join(found)])
                issue=True
            if issue:
                totals['affected']+=1
                totals[row['split']+'_affected']+=1
    columns='split source session turn text syntax calls reader tool key expected status matching_values'.split()
    stamp=publish(MODULE+'/reader-observations',columns,rows) if rows else None
    result=dict(reader=version,totals=totals,by_argument=kinds,distinct_requests=len(distinct),manifest=stamp)
    SPEC.with_name('reader-audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(result)


if __name__=='__main__':run()
