"""Upper bound for a source selector that cannot edit the selected statement."""
from collections import Counter
import json

from scenarios import ROOT, OWNERS, data, readings
from wirevm.tools import dialogue, session, source_match


def check():
    graphs = readings()
    counts = {name: Counter() for name in ('subject', 'symmetric')}
    for row in data('test'):
        target = row['target']
        speaker_turn, *statement = dialogue.turn(graphs[row['s'+target]], 2*int(target), 'user')
        expected = (OWNERS[int(row['owner'])], row['field'], row['value'])
        direction = 'inverse' if int(row['inverted']) else 'direct'
        for name, check_claim in [('subject', session.claim), ('symmetric', source_match.projected_claim)]:
            fact = check_claim(statement, speaker_turn)
            valid = fact and fact['positive'] and (fact['owner'], fact['field'], fact['value']) == expected
            counts[name][direction+'_trials'] += 1
            counts[name][direction+'_accepted'] += int(bool(valid))
            counts[name]['max_pairs'] += int(bool(valid))
    return counts


if __name__ == '__main__':
    results = check()
    print(results)
    (ROOT/'claim-ceiling.json').write_text(json.dumps(results, indent=2)+'\n')
