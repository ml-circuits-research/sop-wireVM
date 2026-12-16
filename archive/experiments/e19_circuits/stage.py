"""Bound temporary storage for a second VSA dimension while retaining the primary cache."""
from concurrent.futures import ProcessPoolExecutor
from collections import deque
import json,multiprocessing,tempfile
from pathlib import Path
from cache import build,folder,work,root,write,social


def directories(schedule,dim,workers,reference):
    if not workers:
        for label,group in schedule:
            yield label,group,folder(dim)
        return
    # Spawn rather than fork a process with an active CUDA context.
    manifest=json.loads((root/f'cache-{reference}.json').read_text())
    target=folder(dim)
    target.mkdir(parents=True,exist_ok=True)
    pending=deque()
    with ProcessPoolExecutor(workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        def enqueue(label,group):
            temporary=None
            if label.startswith('base-'):
                temporary=tempfile.TemporaryDirectory(prefix='projection-',dir=work)
                dest=Path(temporary.name)
            else:
                dest=target
            # Focused practice reuses the complete mixed cache.
            jobs=[] if label=='focused' else [pool.submit(build,(dim,n,dest)) for n in group]
            pending.append((label,group,temporary,dest,jobs))
        todo=iter(schedule)
        for _ in range(min(4,len(schedule))):
            enqueue(*next(todo))
        while pending:
            label,group,temporary,dest,jobs=pending.popleft()
            try:
                for job in jobs:
                    name,metadata=job.result()
                    for k in ('source','ids','stats','unique','lengths'):
                        if json.loads(json.dumps(metadata[k]))!=manifest[name][k]:raise ValueError((name,k))
                    if temporary:
                        # Keep the small index and digest. Only the temporary vector block expires.
                        for ext in ('.npz','.json'):
                            (target/(name+ext)).write_bytes((dest/(name+ext)).read_bytes())
                yield label,group,dest
            finally:
                if temporary:temporary.cleanup()
            item=next(todo,None)
            if item:enqueue(*item)
    if (target/'selected.json').exists():
        combined={name:json.loads((target/(name+'.json')).read_text()) for name in manifest}
        write(root/f'cache-{dim}.json',combined)
