"""Overlap E54 reading and encoding without changing the normalized event inventory."""
from concurrent.futures import ProcessPoolExecutor
import json
import time
from inputs import WORK,sources
from stars71 import init,encode


def chunks(inputs, size=4096):
    folder = WORK/'parts'
    folder.mkdir(exist_ok=True)
    pending = set(inputs)
    batch = []
    count = 0
    for path in [*sorted(WORK.glob('event[0-9]*.jsonl')),WORK/'event-bulk.jsonl']:
        if not pending:
            break
        if not path.exists() and not path.with_suffix('.tmp').exists():
            raise FileNotFoundError(path)
        last = path.name=='event-bulk.jsonl'
        with (path if path.exists() else path.with_suffix('.tmp')).open('rb') as f:
            while pending:
                pos = f.tell()
                line = f.readline()
                if not line.endswith(b'\n'):
                    if not last:
                        assert not line
                        break
                    if path.exists():
                        f.seek(pos)
                        if not f.readline().endswith(b'\n'):
                            raise ValueError(('incomplete inventory',len(pending)))
                    f.seek(pos)
                    time.sleep(1)
                    continue
                pending.remove(json.loads(line)['text'])
                batch.append(line)
                if len(batch)==size or not pending:
                    out = folder/f'event-{count:04}.jsonl'
                    out.write_bytes(b''.join(batch))
                    yield out
                    batch = []
                    count += 1
    assert not pending and not batch


if __name__=='__main__':
    with ProcessPoolExecutor(2,initializer=init) as pool:
        jobs = []
        for path in chunks(sources('event')):
            for job in jobs:
                if job.done():
                    job.result()
            jobs.append(pool.submit(encode,path))
        for job in jobs:
            job.result()
