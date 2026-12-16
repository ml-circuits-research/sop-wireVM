"""Verify separately attributed research examples from the two repositories."""
from collections import Counter, defaultdict
from accepted import existing, INDEX
from diversity import core, redact, structure
from fail_panel import outcome
from groups import episodes, fingerprint, group, normalized, replay, restore, sha256, json


def audit():
    batches=set()
    refs=set()
    by_turn=defaultdict(list)
    for row in existing('inspired'):
        assert row['writer']!=row['reviewer']
        batches.add(row['proposal_sha256'])
        refs.update(row['inspiration_rows'].split())
        by_turn[row['source'],row['session'],row['turn']].append(row)
    assert by_turn
    measured=set()
    masked=set()
    patterns=set()
    counts=Counter()
    slots=len(by_turn)
    for ep in episodes(('train',)):
        if not any((r['source'],r['session'],r['turn']) in by_turn for r in ep):continue
        s=restore(ep[0]['state'])
        for base in ep:
            expected,_=replay(s,base)
            for row in by_turn.pop((base['source'],base['session'],base['turn']),[]):
                assert row['calls']==base['calls']
                obs=outcome(s,base,expected,row['syntax'],True)
                assert (obs=='ok')==(row['execution']=='ok')
                counts[row['eligibility']+' '+row['execution']]+=1
                if obs=='ok' and row['eligibility']=='train':
                    measured.add(normalized(row['text']))
                    masked.add(core(redact(row['text'],group(base)[-1])))
                    patterns.add(structure(row['syntax']))
            s=expected
    assert not by_turn
    manifest=INDEX.with_name('inspired-index.csv')
    out=dict(base=fingerprint(),index=sha256(manifest.read_bytes()).hexdigest(),
             approvals=sum(counts.values()),source_turns=slots,batches=len(batches),
             inspiration_rows=len(refs),results=counts,eligible_distinct_texts=len(measured),
             eligible_distinct_masked_forms=len(masked),eligible_syntax_patterns=len(patterns))
    print(out)
    manifest.with_name('inspired-audit.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':audit()
