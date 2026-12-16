"""Entry point for a single registered Pworker process. Keep baseline caches and measurements separate."""
import os,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).parent
env=dict(os.environ,WIREVM_EDITOR_VERSION='2',WIREVM_EDITOR_LITERAL_PARTS='1',
         WIREVM_EDITOR_VARIATION='1',HF_HUB_OFFLINE='1')
work=Path(env['DR'])/'varied'
(work/'logs').mkdir(parents=True,exist_ok=True)
(HERE/'varied'/'comparison').mkdir(parents=True,exist_ok=True)


def run(script,*args):
    command=[sys.executable,'-u',str(HERE/(script+'.py')),*args]
    print(time.ctime(),*command,flush=True)
    subprocess.run(command,env=env,check=True)
    print(time.ctime(),script,'complete',flush=True)


if __name__=='__main__':
    if sys.argv[1]=='wires':
        run('bind')
        for mode in ('toolVSS','wireVSS'):
            run('wire_fit',mode,'6')
            run('compare',mode,'test','cuda')
        run('distribute','catalog','wireVSS','toolVSS')
    elif sys.argv[1]=='language':
        run('gemma_fit','2')
        run('compare','toolLLM','test','cuda')
        run('gemma_export','Q5_0')
    elif sys.argv[1]=='compare-all':
        run('compare_all')
        run('third_edge','--all')
        run('latency')
    else:
        run(*sys.argv[1:])
