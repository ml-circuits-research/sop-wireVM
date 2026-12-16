"""Human-readable paired endpoints. No inference or access to benchmark labels."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREV = ROOT.parent/'e70_semantics'


def read(name,folder=ROOT):
    return json.loads((folder/(name+'.json')).read_text())


def counts(values):
    return [values['B']['original']['count']]+[values[a]['vector']['count'] for a in 'BCDE']


def interval(x):
    l,r = x['ci95']
    return f"{x['points']:+.2f} [{l:+.2f}, {r:+.2f}]"


def row(items):
    return '| '+' | '.join(str(v) for v in items)+' |'


def summary(partial=False):
    tables = []
    old = read('memory',PREV)
    def test(name,metric,label,reference='—'):
        if partial and name=='events':
            return
        values = read(name)['metrics'][metric]
        n = values['B']['examples']
        tables.append((f'[{label}]({name}.json) / {n:,}',values,reference))

    test('recall','all','Sessions with both answers and sources',old['all']['vector']['count'])
    for i,wording in enumerate(['Ordinary','Inverted']):
        for j,alias in enumerate(['same field','renamed field']):
            k = f'inverted{i}_synonym{j}'
            test('recall',k,wording+', '+alias,old[k]['vector']['count'])
    for k,label in [('invertedAny_synonym1','All renamed'),('inverted1_synonymAny','All inverted')]:
        test('recall',k,label,87 if 'Any_synonym1' in k else 0)
    test('recall','wrong_citations','Wrong session citations ↓',12)
    test('recall','present','Single valid source answered',384)
    test('recall','absent','Single unrelated source cited ↓',384)
    for k,label in [('correct','Correct action'),('false_activation','False activation ↓')]:
        test('actions',k,label,read('intents',PREV)['final'][k]['vector']['count'])
    for k,label in [('all','Top-five consequence'),('seen','Seen wording'),('unseen','Unseen wording')]:
        test('events',k+'_conversation',label,read('events',PREV)[k]['vector']['count'])
    for k,label in [('false','False equivalence ↓'),('reversed','Reversed roles ↓'),('actor','Different actor ↓'),
                    ('relation','Different verb ↓'),('negated','Negated ↓'),('passive','Passive accepted'),
                    ('strict','Passive outranks every error')]:
        test('traps',k,label)
    test('recall','rank_synonym0','Before cutoff, same field first')
    test('recall','rank_synonym1','Before cutoff, renamed field first')
    block = ['## Counts','',
             'The denominator appears beside each endpoint. A downward arrow marks errors. The last column is historical. MiniLM used forced retrieval in memory and had no E45 run. A dash denotes an unmeasured endpoint.','',
             row(['Endpoint','A','B','C','D','E','E70 MiniLM']),row(['---']+['---:']*6)]
    for title,values,prev in tables:
        block.append(row([title,*[f'{n:,}' for n in counts(values)],f'{prev:,}' if isinstance(prev,int) else prev]))
    block += ['','## Paired changes from A in percentage points','',
              'Each cell gives the difference and the 95% bootstrap interval. A positive difference on an error row means more failures. The linked files also contain marginal rates, bounds, discordant pairs and the number of clusters.','',
              row(['Endpoint','B − A','C − A','D − A','E − A']),row(['---']+['---:']*4)]
    for title,values,_ in tables:
        block.append(row([title,*[interval(values[a]['delta']) for a in 'BCDE']]))
    return '\n'.join(block)


def resources():
    cost = read('latency')
    intents, events = read('actions')['indices'], read('events')['indices']
    size = read('context')['zip_bytes']
    brain = cost['brain_zip']
    shared = cost['shared_zip']+cost['stations']
    header = ['Arm','Extra zip MB, shared / separate','Bytes per point','Extra ms with existing read',
              'ms for standalone vector','Intent lookup ms','E60 index MB','E54 dense index MB']
    lines = ['## Size and latency','',
             'Median warmed CPU milliseconds per input. The two vector columns exclude lookup. The intent lookup uses one query at a time. Sizes are decimal MB. A has a variable number of sparse features, so point size is the median.',
             '',row(header),row(['---']+['---:']*(len(header)-1))]
    for arm in 'ABCDE':
        v = cost[arm]
        extra = size if arm=='E' else 0
        alone = extra+(brain if arm in 'BCE' else 0)
        intent_index = cost['e60_bytes'] if arm=='A' else intents[arm]['index_bytes']
        event_bytes = 'none' if arm=='A' else f"{events[arm]['index_bytes']/1e6:.2f}"
        lines.append(row([arm,f"{extra/1e6:.2f} / {alone/1e6:.2f}",f"{v['point_bytes']['median']:,.0f}",
                          *[f"{v[t+'_ms']['median']:.3f}" for t in ('incremental','standalone','lookup')],
                          f"{intent_index/1e6:.2f}",event_bytes]))
    lines += ['',
        f"Measured on {cost['architecture']}, CPU {cost['cores']}, one thread, 32 warmups and 1,000 readable E60 training prompts. The extra reader alone took {cost['reader_ms']['median']:.3f} ms median. {cost['missing']} prompts had no valid greedy brainVSS tree. We keep failed reads in the timing and skip unavailable points in the scan. [Full means, medians, p95 and bytes](latency.json).",
        '',
        f"The zip columns cover additional weights and word tables. They assume the existing soplang-nlu installation already provides its shared assets. A fresh installation also has a shared zip and station data totaling {shared/1e6:.2f} MB. The figures exclude application code, the Python and JS runtimes, existing toolVSS checkpoints and the common E54 table. E adds the compressed SODA table. Dense index sizes are resident FP32 arrays before filtering missing entries. The A intent index includes all of the E60 intent arrays.",
        '',
        'A extracts sparse features from the circuits that the policy already requires. No extra brainVSS call is needed. D can read the words directly. B, C and E use the same greedy parse. Incremental time assumes the circuit and per-token kind state are available in the reader process, including the cost of converting the circuit to a tree. The current JS API would need to expose that state for C. Standalone timing adds the actual paired brainVSS read to each sample, including reader IPC. It omits the measurement adapter’s disk writes and duplicate replay of kinds. Fetch and scan costs for the dense index are separate from the size of the reader. No browser speed is inferred.']
    return '\n'.join(lines)


if __name__=='__main__':
    print(summary('partial' in sys.argv))
    if 'partial' not in sys.argv:
        print()
        print(resources())
