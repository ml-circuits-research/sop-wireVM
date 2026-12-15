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


if __name__=='__main__':
    print(summary('partial' in sys.argv))
