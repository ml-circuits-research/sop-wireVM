"""Move an untouched tail to an independent review queue when provider latencies diverge."""
from frame_screen import HOME,read,one,ThreadPoolExecutor
from collections import Counter


def run():
    folder=HOME/'framing-parallel'
    folder.mkdir(exist_ok=True)
    # Inputs are closed. The primary queues consume oldest-first with 7 and 3 workers.
    # Reserve at least three entire waves for each, including all in-flight calls.
    seen=Counter()
    for p in sorted((HOME/'framing-next').glob('*.gz'),key=lambda p:p.stat().st_mtime):
        if (HOME/'checked'/p.name).exists():continue
        marker=HOME/'frame-failed'/p.name
        retry=marker.exists()
        if retry:
            v=read(marker)
            if (HOME/'raw'/v['judge']/(v['raw']+'.json.gz')).exists():continue
        seen[retry]+=1
        if seen[retry]<=(15 if retry else 27):continue
        if read(p)['engine']!='anthropic-haiku':continue
        assert not (folder/p.name).exists()
        p.rename(folder/p.name)
    tasks=[]
    for p in sorted(folder.glob('*.gz')):
        if (HOME/'checked'/p.name).exists():continue
        marker=HOME/'frame-failed'/p.name
        if marker.exists():
            v=read(marker)
            if (HOME/'raw'/v['judge']/(v['raw']+'.json.gz')).exists():continue
        tasks.append(p)
    print(len(tasks),'unreviewed batches',flush=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one,tasks))


if __name__=='__main__':run()
