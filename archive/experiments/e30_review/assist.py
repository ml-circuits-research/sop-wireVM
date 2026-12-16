"""Prepare later scenario files for review.py on another CPU, using the same local server."""
from concurrent.futures import ThreadPoolExecutor
import csv,os
import torch
from review import tags,work,root,play,Bot,dump,reading


@torch.inference_mode()
def run():
    assert not torch.cuda.is_available() and reading.reader_name()=='rvss'
    torch.set_num_threads(1)
    work.mkdir(exist_ok=True)
    bots={tag:Bot(tag) for tag in tags}
    with (root/'scenarios.csv').open() as f:
        scenes={int(s['id']):s for s in csv.DictReader(f)}
    with ThreadPoolExecutor(3) as pool:
        for i in range(20,10,-1):
            path=work/f'session-{i:02}.json'
            if path.exists():continue
            # Always leave at least one full scene between this job and the serial worker.
            if any((work/f'session-{j:02}.json').exists() for j in range(i-2,i)):break
            tmp=work/f'aux-{i:02}.json'
            dump(tmp,play(i,scenes[i],bots,pool))
            try:
                os.link(tmp,path)
            except FileExistsError:
                pass
            finally:
                tmp.unlink()


if __name__=='__main__':run()
