"""Retrospective audit of which links a policy could actually have used before diverging."""
import argparse
from collections import Counter
import json
from identify import HERE, q, rows_from, TEST_FIELDS
from score_focus import HEADER, HEAD, PARENT, ARMS


def exposure(split):
    links = rows_from('result-links-'+split, q.load(HERE/(split+'-links.json'))['manifest'], TEST_FIELDS)
    events = rows_from('joint-transition-'+split, q.load(PARENT/'results.json')[split]['manifest'], HEAD)
    score = q.load(HERE/'results.json')[split]
    replay = rows_from('result-focus-'+split, score['manifest'], HEADER)
    required = set()
    for event in events:
        if event['target']:
            required.add((event['dialogue'],event['turn']+1))
    out = {}
    for arm in ARMS:
        seen, matched, stops, found = set(), set(), {}, set()
        causes = Counter()
        for e, r in zip(events, replay, strict=True):
            uid, turn = e['dialogue'], e['turn']+1
            assert (uid,turn) == (r['dialogue'],r['turn']+1)
            if uid in stops:
                continue
            seen.add(uid)
            decision = r['hidden_'+arm]
            assert 0 <= decision <= 4
            if decision in (2,4):
                assert e['target']
                matched.add((uid,turn))
                found.add(uid)
            elif decision or e['target']:
                stops[uid] = turn
                kind = 'omitted' if not decision else 'wrong' if e['target'] else 'early'
                causes[('after_' if uid in found else 'before_')+kind] += 1
        assert len(seen)-len(stops) == score['hidden']['totals'][ARMS.index(arm)]
        assert len(matched) == score['hidden_calls']['totals'][ARMS.index(arm)]
        count = Counter()
        for link in links:
            uid = link['dialogue']
            i, j = link['result_turn'], link['next_turn']
            assert (uid,i) in required and (uid,j) in required
            if (uid,i) not in matched:
                continue
            count['obtained_result'] += 1
            if stops.get(uid,j) < j:
                continue
            count['reached_next_call'] += 1
            hit = link['user_semantic'] == link['target']
            count['rank_free_correct_at_next'] += int(hit)
            count['matched_next_call'] += int((uid,j) in matched)
            count['matched_when_rank_free_correct'] += int(hit and (uid,j) in matched)
        out[arm] = dict(dialogues=len(seen), at_least_one_match=len(found), stops=causes,
                        links=len(links), **count)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    path = HERE/'exposure.json'
    result = {split:exposure(split) for split in ('dev','test')}
    if parser.parse_args().verify:
        assert q.load(path) == result
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
    for split in result:
        print(split,result[split]['retained'])
