"""Inspect source roles in all reversed test paths, plus one observed transfer."""
from score_entry import HERE,OUT,load,sha,source,rows_from,HEAD,json
from wirevm.tools.discourse import surface


def inspect():
    meta = load(HERE/'results.json')['test']
    blob = (OUT/'test.json').read_bytes()
    assert sha(blob)==load(HERE/'frozen.json')['test']['sha256']
    ds = dict(source('test')[1])
    rows = iter(rows_from('grounded-entry-test',meta['manifest'],HEAD))
    examples = {}
    for n,steps in json.loads(blob):
        lost = {}
        for j,decision in enumerate(steps):
            row = next(rows)
            assert row['dialogue']==n and row['turn']==j*2
            for a in ('previous','filtered'):
                if not (row[a+'_exact'] if row['call'] else not row[a+'_full']):
                    lost.setdefault(a,j)
        if not ('filtered' in lost and 'previous' not in lost or n=='2_00066'):
            continue
        i = lost.get('filtered',lost.get('previous'))
        step = steps[i]
        anchors = {}
        for role,(v,kind,t,lo,hi) in (step['calendar']|step['stable']).items():
            words = surface(ds[n][t][0])
            anchors[role] = dict(source=kind,turn=t,phrase=' '.join(words[lo:hi]),inferred=v,
                                 expected=ds[n][i*2+1][1][1].get(role))
        examples[n] = dict(first_difference=i*2,failed_at={a:j*2 for a,j in lost.items()},anchors=anchors,
                           methods=[c[0][1] for _,c in ds[n] if c])
    assert len(examples)==1+meta['complete']['lost'][4]
    return examples


if __name__=='__main__':
    (HERE/'examples.json').write_text(json.dumps(inspect(),indent=2)+'\n')
