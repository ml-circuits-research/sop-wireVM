"""Measure surface variety. This offline diagnostic never provides features or labels to a model."""
from collections import Counter, defaultdict
from shared import *


def mask_values(row,calls):
    # Literal IDs are UTF-8 bytes with _xx escapes assigned by editor.perception.
    # A label can also be an ordinary word, e.g. a node named Hub. If no object
    # is referenced, ignore coincidental matches between a board label and a request.
    uses_object=any(ref.startswith('obj') for w in calls for _,ref in w.refs())
    values={json.loads(s) for s in re.findall(r' label=("(?:[^"\\]|\\.)*")',row['state'])} if uses_object else set()
    for w in calls:
        for _,ref in w.refs():
            if ref.startswith('literal.'):
                key=ref.removeprefix('literal.').encode()
                values.add(re.sub(rb'_([a-f0-9]{2})',lambda m:bytes.fromhex(m[1].decode()),key).decode())
    tokens=normalized(row['text']).split()
    patterns=defaultdict(list)
    for value in values:
        bits=normalized(value).split()
        if bits:
            patterns[bits[0]].append(bits)
    out=[]
    i=0
    while i<len(tokens):
        tok=tokens[i]
        length=max((len(v) for v in patterns.get(tok,()) if tokens[i:i+len(v)]==v),default=0)
        out.append('*' if length or tok.isdigit() else tok)
        i+=length or 1
    return ' '.join(out)


def audit():
    if not V2:raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    totals=Counter()
    raw=defaultdict(set)
    forms=defaultdict(Counter)
    test=[]
    for episode in episodes(('train','test')):
        for r in episode:
            if r.get('example')=='context':continue
            calls=parse(r['calls'])
            ops=tuple(w.type for w in calls)
            groups={'any',*ops,'source/'+r['source']}
            if 'tool.draw-all' in ops and 'tool.draw-layout' in ops:
                groups.add('all/'+calls[-1].get('axis'))
            for w in calls:
                if w.type=='tool.draw-set':
                    groups.add('set/'+w.get('property'))
            template=mask_values(r,calls)
            split=r['split']
            if split=='test':
                test.append((r['source'],r['session'],r['turn'],template))
            for k in groups:
                totals[k,split]+=1
                raw[k,split].add(normalized(r['text']))
                forms[k,split][template]+=1
    folder=SPEC.parent/'comparison'
    folder.mkdir(exist_ok=True)
    reference=HERE/'revision' if VARIED else SPEC.parent
    with (reference/'operator-coverage.csv').open() as f:
        for r in csv.DictReader(f):
            for split in (['test'] if VARIED else ['train','test']):
                assert totals[r['tool'],split]==int(r[split+'_requests'])
    with (folder/'wording.csv').open('w') as stream:
        out=csv.writer(stream,lineterminator='\n')
        out.writerow(['group','training_requests','training_normalized','training_masked','top_masked_count',
                      'test_requests','test_normalized','test_masked','test_requests_new_masked'])
        for k in sorted({k for k,s in totals}):
            a,b=forms[k,'train'],forms[k,'test']
            out.writerow([k,totals[k,'train'],len(raw[k,'train']),len(a),max(a.values(),default=0),
                          totals[k,'test'],len(raw[k,'test']),len(b),sum(n for t,n in b.items() if t not in a)])
    assert not raw['any','train'].intersection(raw['any','test'])
    assert len(test)==specification()['counts']['test.turns']
    flags=[[source,session,turn,text not in forms['any','train']] for source,session,turn,text in test]
    (WORK/'wording-flags.json').write_text(json.dumps(dict(manifest=fingerprint(),flags=flags)))
    print('test requests with new masked wording',sum(x[-1] for x in flags),'of',len(test))


if __name__=='__main__':audit()
