"""Review batches as they arrive, using a different engine. Never repeat an undecided call silently."""
import sys,time
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from review import HOME,ask,read

def consume(after,ceiling,seconds):
    start=time.monotonic()
    seen=set()
    pending={}
    with ThreadPoolExecutor(5) as pool:
        while time.monotonic()-start<seconds and len(seen)<ceiling:
            files=sorted((p for p in (HOME/'candidates').glob('*.gz') if p.name not in seen and
                          p.stat().st_mtime>after),key=lambda f:f.stat().st_mtime)
            for f in files:
                if len(pending)>=10 or len(seen)>=ceiling:break
                seen.add(f.name)
                if (HOME/'checked'/f.name).exists() or (HOME/'unresolved'/f.name).exists():continue
                batch=read(f)
                judge='anthropic-haiku' if batch['engine']=='openai-luna' else 'openai-luna'
                pending[pool.submit(ask,batch,judge)]=f.name
            if not pending:
                time.sleep(20)
                continue
            ready,_=wait(pending,return_when=FIRST_COMPLETED)
            for task in ready:
                task.result()
                del pending[task]
        for task in pending:task.result()
    print('screened stream through',len(seen),'candidate batches')

if __name__=='__main__':
    consume((HOME/sys.argv[1]).stat().st_mtime,int(sys.argv[2]),int(sys.argv[3]))
