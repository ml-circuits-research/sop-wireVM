"""Verify the complete partition before archiving offline votes beside their source."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from packets import require, verify


def merge(packets, name, columns):
    rows = []
    for d in packets:
        with (d/name).open(encoding='utf-8',newline='') as f:
            reader = csv.DictReader(f)
            require(reader.fieldnames == columns, f'Incorrect columns for {d/name}')
            rows.extend(reader)
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return rows,stream.getvalue().encode()


def join_tags(groups,votes):
    rows,payload = merge(groups,'tags.csv',['session','turn','category'])
    tags = defaultdict(set)
    for row in rows:
        k = row['session'],int(row['turn'])
        tag = row['category']
        require(tag in {'reference','return','correction','multipart','other'} and tag not in tags[k],
                f'Unknown or duplicate tag at {k}')
        tags[k].add(tag)
        require('other' not in tags[k] or len(tags[k])==1,f'Conflicting tags at {k}')
    require(tags.keys()=={(r['session'],int(r['turn'])) for r in votes},'Missing or extra tags')
    return payload


def seal(source,packets,date):
    verify(source,packets,True)
    votes,raw = merge(packets,'verdicts.csv',['session','turn','judge','verdict','reason'])
    purpose = json.loads((source/'edition.json').read_text())['purpose']
    require(purpose in ('training','evaluation'),'Unknown purpose')
    tags = join_tags(packets,votes) if purpose=='evaluation' else None
    checksum = lambda b: sha256(b).hexdigest()
    info = dict(date=date,source=source.name,manifest=checksum((source/'manifest.csv').read_bytes()),
                judge='codex-review',purpose=purpose,
                method='Independent agent review. The reviewer saw the request and public circuit before seeing the proposed actions, effects and visible reply. No private goal or small-model predictions. Rollbacks and reader failures receive no vote.',
                votes=dict(Counter(v['verdict'] for v in votes)),sha256=checksum(raw))
    target = source.parent/'simulated-reviews-v1'/source.name
    target.mkdir(exist_ok=False)
    if tags is not None:
        info['tags_sha256'] = checksum(tags)
        (target/'tags.csv').write_bytes(tags)
    (target/'verdicts.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
    (target/'review.json').write_text(json.dumps(info,indent=2)+'\n')
    print(target,info['votes'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('packets',type=Path,nargs='+')
    p.add_argument('--date',required=True)
    args=p.parse_args()
    seal(args.source,args.packets,args.date)
