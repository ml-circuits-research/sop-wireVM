"""Additional panels registered before E29 optimization. Do not pool scores across units."""
import json
from statistics import mean

def credit(y):
    gold,costs=y
    winners=[i for i,c in enumerate(costs) if c<=min(costs)+1e-7]
    return int(gold in winners)/len(winners)

def collect(base,keys,read,grades):
    results=dict(intervals=read(base/'e28/intervals.json',{}),alternate=read(base/'e30/alternate/summary.json'),
                 depth=read(base/'e30/depth.json'),pretraining=read(base/'e28/coverage.json'),
                 context={},bench={},last={},gpt2={})
    for k in keys:
        tag=k+'-8'
        for key,path in [('context',base/f'e32/{tag}-scores.json'),('last',base/f'e33/{tag}-last-word.json')]:
            row=read(path)
            if row:
                if tag in grades:assert row['digest']==grades[tag]['sha256']
                results[key][k]=row
        if k in results['context']:
            results['context'][k]['judged']=read(base/f'e32/{tag}-review.json')
        if results['alternate'] and k in results['alternate'] and tag in grades:
            for i in range(1,21):
                assert read(base/f'e30/alternate/session-{i:02}.json')['digests'][k]==grades[tag]['sha256']
    for name in ['ARC-Easy','ARC-Challenge','OpenBookQA','HellaSwag','BoolQ','WinoGrande','LAMBADA','LAMBADA-plain','analogical_similarity','english_proverbs','irony_identification','metaphor_understanding','logical_deduction','riddle_sense','BrainTeaser-WP']:
        reference=read(base/f'e33/{name}-gpt2.json')
        if not reference:continue
        if name.startswith('LAMBADA'):
            scores=[int(cost[0]==1) for gold,cost in reference]
            ids=[json.loads(line)[0] for line in (base/'e33/LAMBADA.jsonl').open() if all(json.loads(line)[1][0]['circuits'])]
        else:
            scores=list(map(credit,reference))
            info=read(base/f'e33/{name}-results.json')
            if info:
                data=read(base/f'e33/{name}-costs.json')
                assert len(data)==info['n'] and all(reference[r[0]][0]==r[1] for r in data)
                ids=[r[0] for r in data]
                for tag,digest in info['sha256'].items():
                    if tag in grades:assert digest==grades[tag]['sha256']
                # Compare on a common fully representable subset. Unknown is
                # a wireVSS action marker, not a missing VSA input atom.
                known=[row for row in data if not row[2]]
                assert len(known)==info['n']-info['unknown']
                if known and len(known)!=len(data):
                    info['covered']=dict(n=len(known),gpt2=mean(scores[r[0]] for r in known),
                         uniform=mean(1/len(r[4]['wire6-8']) for r in known),
                         accuracy={k:mean(credit((r[1],r[4][k+'-8'])) for r in known) for k in keys})
                results['bench'][name]=info
            else:ids=[]
        results['gpt2'][name]=dict(n=len(scores),accuracy=mean(scores),matched=len(ids),matched_accuracy=mean(scores[i] for i in ids) if ids else None)
    return results

def panel(x,keys,table,pct):
    text=[]
    def ci(v):return f'{100*v[0]:+.2f} [{100*v[1]:+.2f}, {100*v[2]:+.2f}]'
    if x['pretraining']:
        c=x['pretraining']['total']
        text+=['### E28 output vocabulary audit',
               f"Of {c['target_wires']:,} supervised wires, {c['unknown_wires']:,} ({pct(c['unknown_wires']/c['target_wires'])}%) contained an unknown action in the wireVSS labels. "
               f"At least one occurred in {c['affected_items']:,} of {c['items']:,} examples. "
               f"Of {c['unknown_labels']:,} missing labels, {c['unknown_str_actions']:,} were literal strings and {c['unknown_ref_actions']:,} were relative references. "
               "These examples remained in pretraining. The point losses use the original vectors. "
               "See the [label audit](experiments/e28_scale/coverage.py)."]
    if x['intervals']:
        text+=['### Paired effects on conversation',
               'Percentage point differences and 95% descriptive intervals from [5,000 paired session resamples](experiments/e28_scale/paired_intervals.py). '
               'These intervals describe test sample noise for fixed checkpoints. They omit uncertainty across training seeds.',
               table(['Contrast','Panel','Syntax','Repeated reply','Consecutive questions','Repeated sentence'],
                     [[pair,p,*[ci(v[k]) if k in v else '—' for k in ('syntax_valid','repeat','questions_in_row','repeat_sentence')]] for pair,panels in x['intervals'].items() for p,v in panels.items()])]
    alt=x['alternate']
    if alt:
        axes=('sense','specificity','continuity','consistency','flow','engagement')
        text+=['### Complementary review group',f"Three-way choices include {alt['ties']} ties. Compare paired depths below.",
               table(['Model',*axes,'Wins /20','No break /20','Instruction /20','Unread /200'],
                     [[k,*[v['averages'][a] for a in axes],v['wins'],v['no_break'],v['requests_met'],v['reader_failures']]
                      for k,v in alt.items() if k!='ties'])]
    if x['depth']:
        text+=[table(['Family','6 preferred','12 preferred','Tie'],[[k,*[v.get(t,0) for t in ('6','12','tie')]] for k,v in x['depth'].items()])]
    if x['context']:
        text+=['### E32 source and request robustness',
               'The first column counts questions where both formulations contain an answer clue. '
               'Subsequent columns use the anonymous local judge. Full means all requested parts are supported. '
               'Each group of 12 uses the same articles. Extra counts replies with an additional unsupported claim.']
        def numbers(v):
            d=v['judged']
            if not d:return ['—']*10
            return [d['closed'].get('supported',0),d['one'].get('supported',0),*[d[k]['full'] for k in ('two','three','reverse','nine-first','nine-last','eighteen-first','eighteen-last')],
                    sum(c.get('wrong',0) for c in d.values()),sum(c.get('extra',0) for c in d.values())]
        text.append(table(['Model','Both clues /36','Closed /36','One /36','Two /12','Three /12','Reverse /12','9 first /12','9 last /12',
                           '18 first /12','18 last /12','Wrong /348','Extra /192'],
                          [[k,v['both_phrasings'],*numbers(v)] for k,v in x['context'].items()]))
    if x['gpt2']:
        text+=['### E33 public tasks',
               'Frozen [GPT-2 small reference](experiments/e33_bench/gpt2_reference.py). The full split and matched subset are distinct. '
               'GPT-2 uses its native text window. LAMBADA checks exact greedy subtoken prefix for GPT-2. '
               'Our [method](experiments/e33_bench/README.md) differs from published protocols.',
               table(['Task','Full n','Full %','Matched n','Matched %'],
                     [[name,v['n'],pct(v['accuracy']),v['matched'] or '—',pct(v['matched_accuracy'])] for name,v in x['gpt2'].items()])]
    if x['bench']:
        text+=[table(['Task','Scored','Unknown','Cut','Uniform %','Majority %',*keys],
                      [[n,d['n'],d['unknown'],d['truncated'],pct(d['uniform']),pct(d['majority']),*[pct(d['accuracy'][k+'-8']) for k in keys]] for n,d in x['bench'].items()]),
               'Paired accuracy differences in percentage points for 12 minus 6 layers, with descriptive 95% intervals.',
               table(['Task','wireVSS','pointVSA','circuitVSS'],
                     [[n,*[ci([d['paired'][k]['delta'],*d['paired'][k]['interval']]) for k in ('wire','point','circuit')]] for n,d in x['bench'].items()])]
        text+=['Unknown counts items with an unavailable wireVSS action in at least one choice. Cut counts shortened prompts. '
               'Uniform guesses uniformly over choices. Majority always guesses the most frequent gold index, which can be misleading on small or ordered splits.',
               'Post-hoc coverage check using only items without missing actions. This changes the population and cannot isolate a causal vocabulary effect.',
               table(['Task','Fully covered','Uniform %','GPT-2 %',*keys],
                     [[n,c['n'],pct(c['uniform']),pct(c['gpt2']),*[pct(c['accuracy'][k]) for k in keys]]
                      for n,d in x['bench'].items() if (c:=d.get('covered'))])]
    if x['last']:
        text+=[table(['LAMBADA first word','Scored','Correct','Empty','Accuracy %'],
                      [[k,d['read'],d['correct'],d['empty'],pct(d['correct']/d['read'])] for k,d in x['last'].items()])]
    return text
