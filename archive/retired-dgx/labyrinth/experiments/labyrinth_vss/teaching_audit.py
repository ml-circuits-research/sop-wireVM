"""Post-score audit of automatic teaching signals only. Never an online feature extractor."""
import argparse
import json
from pathlib import Path
from collections import Counter
from .clarification_bound import corpus, samples, key, half, stream, strip_annotations, revealed, compatible, reference
from wirevm.tools.effects import new_coordinates
from wirevm.tools.dialogue_space import pieces


def occurs(value,text):
    x,y=pieces(value),pieces(text)
    return bool(x) and any(y[i:i+len(x)]==x for i in range(len(y)-len(x)+1))


def run(dev):
    panels={k:{x:Counter() for x in ('immediate','delayed','missing','fields','values')}
            for k in ['empty','single','multiple']}
    for schemas,d in corpus(dev):
        refs={key(r):r for r in samples(d) if half(r)}
        clean=strip_annotations(d)
        for r,before,_ in stream(clean,False):
            if not half(r):
                continue
            o=r['obs']
            keys=schemas[o['service']]
            o['visible']=revealed(o['rows'],keys,before)
            now=clean['turns'][r['turn']+1]
            spoken=' '.join(now['utterance'].split())
            initial=set(new_coordinates(o,keys,spoken))
            later=initial.copy()
            # A naive extension: one extra system response, stop at a new non-empty result.
            following=clean['turns'][r['turn']+2:r['turn']+4]
            if (len(following)==2 and following[0]['speaker']=='USER' and following[1]['speaker']=='SYSTEM'
                    and not following[1].get('frames') and not now.get('frames')):
                later.update(new_coordinates(o,keys,following[1]['utterance']))
            # Reference data only below this line.
            target=reference(refs[key(r)])
            expected=set(target)
            group=('empty','single','multiple')[min(2,len(target))]
            out=panels[group]
            for kind,signal in [('immediate',initial),('delayed',later)]:
                out[kind].update(total=1,exact=int(expected==signal),omitted=int(bool(expected-signal)),
                                 added=int(bool(signal-expected)),no_signal=int(not signal))
            hits=compatible(o['rows'],o['visible'],keys)
            for field in expected-initial:
                v=target[field]
                reason=('already_visible' if field in dict(o['visible']) else
                        'absent_after_filter' if not any(row.get(field)==v for row in hits) else
                        'unmatched_surface' if not occurs(v,spoken) else 'span_collision_or_overlap')
                out['missing'][reason]+=1
                out['fields'][field]+=1
                shape=('boolean' if v.casefold() in ('true','false') else
                       'with_digit' if any(c.isdigit() for c in v) else 'words')
                out['values'][shape]+=1
    source=json.loads((Path(__file__).parents[1]/'effects/signal.json').read_text())['dev']
    if any(source[k]!=dict(v['immediate']) for k,v in panels.items()):
        raise ValueError('reference diagnostic mismatch')
    return dict(groups=panels,note='Post-score only. Missing counts are per field. Immediate/delayed are per request. One later reply can belong to a new question. No scores of a retrained policy.')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--dev',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    report=run(args.dev)
    with args.out.open('x') as f:
        json.dump(report,f,indent=2)
        f.write('\n')
    print(report)
