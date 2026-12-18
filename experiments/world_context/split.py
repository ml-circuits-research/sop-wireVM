"""Bound I/O while preserving the original source order."""
import gzip
import os
from pathlib import Path
from contextlib import ExitStack

root = Path(os.environ['WORKDIR'])
with ExitStack() as stack:
    buckets=[stack.enter_context(gzip.open(root/f'train-{i}.gz','xb',compresslevel=1)) for i in range(10)]
    with gzip.open(root/'train.jsonl.gz','rb') as raw:
        for i,line in enumerate(raw):
            buckets[i%len(buckets)].write(line)
