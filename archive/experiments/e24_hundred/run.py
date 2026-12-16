"""Generate independently. Targets and problem labels never enter the node process."""
from suite import work,root,base
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,json,time
def generate(tag,reader):
    folder=work/'runs'/tag
    folder.mkdir(parents=True,exist_ok=True)
    model=base/'models'/('e23/continue64-8' if tag=='initial' else 'e24/'+tag)/'browser.zip'
    for i in range(360):
        if tag=='initial' or (root/tag/'train.json').exists():break
        time.sleep(3)
    inputs=json.loads((work/(reader+'-inputs.json')).read_text())
    assert all(list(row)==['turn','input'] and row['turn']=='1' for row in inputs)
    def part(j):
        d=folder/str(j)
        d.mkdir(exist_ok=True)
        (d/(reader+'-inputs.json')).write_text(json.dumps(inputs[j::6]))
        path=d/(reader+'.json')
        subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model,reader,d,'greedy',path],check=True,stdout=subprocess.DEVNULL)
        return json.loads(path.read_text())
    rows=[None]*len(inputs)
    with ThreadPoolExecutor(6) as pool:
        for i,results in enumerate(pool.map(part,range(6))):rows[i::6]=results
    (folder/(reader+'.json')).write_text(json.dumps(rows))
    print(tag,reader,len(rows),sum('error' in r for r in rows),flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:generate(tag,sys.argv[1])
