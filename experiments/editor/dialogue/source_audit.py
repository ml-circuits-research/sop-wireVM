"""Count each distinct statement in context once, before the different questions about it."""
from support import *
from wirevm.sop import SopError


def classify(turn,row,owner):
    if turn['error']:return 'refused'
    try:
        calls=parse(turn['calls'])
    except SopError:
        return 'unparsed'
    writes=[w for w in calls if w.type in ('tool.dialog-write','tool.dialog-correct')]
    roles=[w for w in calls if w.type=='tool.dialog-relate']
    if not writes:return 'no_write'
    if not roles:return 'no_relation'
    if len(writes)!=1 or len(roles)!=1:return 'multiple'
    expected='party.'+owner
    if roles[0].get('parent')!=expected:return 'owner'
    if roles[0].get('role')!='literal.'+row['field']:return 'role'
    if not any(w.type=='tool.dialog-field' and w.get('field')=='field.name' for w in calls):return 'field'
    if writes[0].get('value')!='literal.'+row[owner+'_value']:return 'value'
    return 'other_or_later_loss'


def audit(mode):
    rows={r['id']:r for r in panel()}
    with gzip.open(WORK/(mode+'-support.json.gz'),'rt') as f:trace=json.load(f)
    counts=Counter()
    samples={}
    seen={}
    for record in trace:
        if record['removed']:continue
        owner=record['owner']
        row=rows[record['id']]
        pos=int(row[owner+'_turn'])
        history=record['history']
        key=tuple(t['text'] for t in history),pos
        assert key[0]==tuple(row['s'+str(i)] for i in range(4))
        turn=history[pos]
        status='stored' if record['counts']['stored'] else classify(turn,row,owner)
        if key in seen:
            assert seen[key]==status
            continue
        seen[key]=status
        counts[status]+=1
        samples.setdefault(status,dict(panel_id=record['id'],owner=owner,position=pos,turn=turn))
    assert len(seen)==192
    measured=json.loads((DEST/(mode+'-support.json')).read_text())
    assert measured['dataset']==fingerprint() and measured['panel']==STAMP
    assert measured['metrics']['all']['stored']==8*counts['stored']
    out=dict(panel=STAMP,dataset=fingerprint(),model=mode,histories=len({k[0] for k in seen}),
             distinct_sources=len(seen),counts=counts,examples=samples)
    (DEST/(mode+'-origins.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(mode,counts)


if __name__=='__main__':
    for m in sys.argv[1:]:audit(m)
