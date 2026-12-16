"""Check the unchanged arm against the parent and compare paired reference frames."""
import argparse
import json
from hidden import HERE, STORE, PARENT, HEAD, publish, q, rows_from
from frames import HEADER


def score(split, rows):
    prior = rows_from('joint-transition-'+split, q.load(PARENT/'results.json')[split]['manifest'], HEAD)
    original = {(r['dialogue'], r['turn']): r for r in prior if r['first']}
    assert len({r['dialogue'] for r in rows}) == len(rows)
    for r in rows:
        old = original[r['dialogue'], r['turn']]
        assert old['target'] >= 1
        assert r['original'] == int(old['scores_index'] >= 2 and old['scores_index'] == old['target'])
        assert all(r[k] in (0, 1) for k in HEADER[2:])
    return dict(n=len(rows), **{k: sum(r[k] for r in rows) for k in HEADER[2:]},
                all_four=sum(all(r[k] for k in HEADER[3:]) for r in rows),
                gained_explicit=sum(r['absolute'] and not r['original'] for r in rows),
                lost_explicit=sum(r['original'] and not r['absolute'] for r in rows),
                flips_relative=sum(r['original'] != r['shifted_relative'] for r in rows),
                flips_explicit=sum(r['absolute'] != r['shifted_absolute'] for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    check = parser.parse_args().verify
    path = HERE/'frames.json'
    report = dict(protocol=q.sha((HERE/'frames.md').read_bytes()))
    for split in ('dev', 'test'):
        tag = 'calendar-frames-'+split
        if check:
            digest = q.load(path)[split]['manifest']
        else:
            raw = q.load(STORE/(split+'-frames.json'))
            digest = publish('toolVSS/'+tag+'-v1', HEADER, raw)
        rows = rows_from(tag, digest, HEADER)
        if not check:
            assert raw == [[r[k] for k in HEADER] for r in rows]
        report[split] = dict(score(split, rows), manifest=digest)
        print(split, report[split])
    if check:
        assert report == q.load(path)
    else:
        path.write_text(json.dumps(report, indent=2)+'\n')
