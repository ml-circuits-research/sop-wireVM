"""Post-score checks. Do learned links still work with new accompanying arguments?"""
from collections import Counter,defaultdict
import csv
import io
import json
from zipfile import ZipFile
from observe import HERE,OUT,MODEL,load,sha,source,read
from wirevm.tools.discourse import surface
from wirevm.tools.entry_lexicon import segments


def support():
    links = defaultdict(dict)
    with ZipFile(MODEL) as archive:
        for name in archive.namelist():
            for row in csv.DictReader(io.StringIO(archive.read(name).decode())):
                links[tuple(row['phrase'].split())][row['role']] = row['value']
    known = defaultdict(set)
    _,series = source('train')
    syntax,info = read(series)
    assert info==load(HERE/'table.json')['reader']
    for _,turns in series:
        i = next(j for j,r in enumerate(turns) if r[1])
        args = turns[i][1][1]
        for text,_ in turns[:i:2]:
            for _,_,p in segments(text,syntax[text]):
                for k,v in links.get(p,{}).items():
                    if args.get(k)==v:
                        known[p,k,v].update((key,w) for key,w in args.items() if k!=key)
    return known


def probe(split,known):
    from score_entry import rows_from,HEAD
    ds = dict(source(split)[1])
    blob = (OUT/(split+'.json')).read_bytes()
    assert sha(blob)==load(HERE/'frozen.json')[split]['sha256']
    report = load(HERE/'results.json')[split]
    rows = iter(rows_from('grounded-entry-'+split,report['manifest'],HEAD))
    counts = defaultdict(lambda:defaultdict(Counter))
    domain = defaultdict(Counter)
    movements = Counter()
    for n,decisions in json.loads(blob):
        turns = ds[n]
        first = next(i for i,z in enumerate(turns) if z[1])-1
        introduction = turns[first+1][1][0][0].rsplit('_',1)[0]
        OK = dict.fromkeys(('previous','both','filtered'),True)
        for j,decision in enumerate(decisions):
            i = j*2
            actual = turns[i+1][1]
            r = next(rows)
            assert n==r['dialogue'] and i==r['turn']
            if OK['both'] and (not r['both_exact'] if actual else r['both_full']):
                point = 'before' if i<first else 'opening' if i==first else 'after'
                movements[point]+=1
            for a in OK:
                OK[a] &= bool(r[a+'_exact'] if actual else not r[a+'_full'])
            if i!=first or 'method' not in decision:
                continue
            method,args,_ = actual
            for key in ('calendar','names','stable'):
                for k,(v,tag,step,lo,hi) in decision[key].items():
                    if list(method)!=decision['method']:
                        status = 'method'
                    elif k not in args:
                        status = 'unsolicited'
                    elif v==args[k]:
                        status = 'right'
                    else:
                        status = 'value'
                    counts[key]['all'][status]+=1
                    if key=='calendar':
                        shifted = decision['shifted'].get(k)
                        test = 'no_shifted_value' if not shifted else 'same' if shifted[0]==v else 'changed'
                        counts[key][test][status]+=1
                        continue
                    p = surface(turns[step][0])[lo:hi]
                    assert (p,k,v) in known
                    co = {(field,z) for field,z in args.items() if field!=k}
                    overlap = co & known[p,k,v]
                    subset = 'no_other_field' if not co else 'seen_background' if overlap else 'disjoint_background'
                    counts[key][subset][status]+=1
                    if r['unseen']:
                        counts[key]['unseen_service'][status]+=1
        domain[introduction].update(OK)
        domain[introduction]['n']+=1
    assert next(rows,None) is None
    assert sum(movements.values())+report['complete']['totals'][3]==len(ds)
    for i,k in [(1,'calendar'),(2,'names')]:
        assert counts[k]['all']['right']==report['evidence']['entry']['right'][i]
        assert sum(counts[k]['all'].values())==report['evidence']['entry']['add'][i]
    biggest = max(domain,key=lambda k:domain[k]['both']-domain[k]['previous'])
    rest = Counter()
    for k,v in domain.items():
        if k!=biggest:
            rest.update(v)
    return dict(by_origin=counts,by_opening_domain=domain,omitted=biggest,others=rest,first_disagreement=movements)


if __name__=='__main__':
    known = support()
    result = {s:probe(s,known) for s in ('dev','test')}
    (HERE/'context.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    for s,data in result.items():
        print(s,data['omitted'],data['others'],data['first_disagreement'],data['by_origin'],flush=True)
