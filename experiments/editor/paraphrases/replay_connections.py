"""Verify all indexed alternative requests on the new scenes using only published files."""
from training import *


def verify():
    edits=defaultdict(list)
    for v in alternatives({'studio-connections'}):
        edits[v['session']].append(v)
    boards=reordered_connections()
    n=len(boards)
    changed=total=0
    for r in records(SPACE+'/studio-connections'):
        if r['split']!='train':continue
        options=edits.pop(r['session'],[])
        for alt in options:
            base,v=rebind([r],{0:alt},{r['session']:boards[r['session']]})
            row,=rerender(base,v)
            changed+=row['calls']!=alt['calls']
            total+=1
        base,_=rebind([r],None,boards)
        assert base[0]['text']==r['text']
    assert not boards and not edits and total>0
    report=dict(base=fingerprint(),index=sha256(INDEX.read_bytes()).hexdigest(),
                replacement_rows=n,wordings=total,wordings_with_changed_program=changed)
    print(report)
    (SPEC.parent/'comparison'/'connection-wordings.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':verify()
