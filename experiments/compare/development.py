"""Choose the first pass with the most solved requests on development only."""
import os,sys,shutil,time,json
from evaluate import evaluate
from train import DEST,SMALL,ARMS,PASSES,source,sha,details,selection,released,safe_open
from release import archive,pack_wire,load_file

def validate(arm,mode,epoch,workers):
    folder=DEST/arm
    stem=mode+f'-pass{epoch}'
    path=folder/(stem+'.safetensors')
    report=folder/(stem+'-dev.json')
    while not path.is_file():time.sleep(4)
    info,menu=source(arm)
    with safe_open(path,framework='pt') as f:
        if f.metadata()!=details(arm,mode,PASSES,epoch):raise ValueError('Wrong pass')
    files,_=pack_wire(mode,load_file(path),dict(menu,dataset=info['menu']))
    out=folder/(stem+'.zip')
    archive(out,files)
    trial=dict(arm=arm,path=str(out),sha256=sha(out),dataset=info['menu'])
    stats=evaluate(mode,workers,trial)
    stats.update(epoch=epoch,weights=sha(path))
    print(arm,mode,epoch,stats['scores'],flush=True)
    temp=report.with_suffix('.next')
    temp.write_text(json.dumps(stats,indent=2)+'\n')
    os.replace(temp,report)

def choose(arm,mode):
    winner=selection(arm,mode)
    folder=DEST/arm
    tmp=folder/(mode+'.selected')
    shutil.copyfile(folder/(mode+'-pass'+str(winner['epoch'])+'.safetensors'),tmp)
    os.replace(tmp,folder/(mode+'.safetensors'))
    released(arm,mode)
    print('selected',arm,mode,winner['epoch'],flush=True)

if __name__=='__main__':
    arm,mode=sys.argv[1:3]
    assert arm in ARMS and mode in SMALL
    for i in range(1,PASSES+1):
        validate(arm,mode,i,int(sys.argv[3]))
    choose(arm,mode)
