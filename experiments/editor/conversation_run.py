"""The same circuit edition, schema and catalog for replay and the three future fits."""
import os,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
env=dict(os.environ,HF_HUB_OFFLINE='1')
env.setdefault('DR',str(HERE.parents[2]/'external-data/wirevm/diagram-dialogue'))
env['PYTHONPATH']=os.pathsep.join([str(HERE.parents[1]),str(HERE),env.get('PYTHONPATH','')])
if sys.argv[1:2]==['circuits']:sys.argv.pop(1)
edition='circuits'
work=Path(env['DR'])/edition
def run(script,*args):
    command=[sys.executable,'-u',str(HERE/(script+'.py')),*args]
    print(time.ctime(),*command,flush=True)
    subprocess.run(command,env=env,check=True)
    print(time.ctime(),script,'complete',flush=True)


(work/'logs').mkdir(parents=True,exist_ok=True)
for name in ('comparison','transfer'):(HERE/edition/name).mkdir(parents=True,exist_ok=True)
if __name__=='__main__':
    job=sys.argv[1]
    if job=='caches':
        sys.exit('Run wires or language directly. Inputs are now built in RAM by the simulator.')
    elif job=='evaluate-world':
        for mode in sys.argv[2:]:
            if mode not in ('toolVSS','wireVSS','toolLLM'):raise ValueError(mode)
            run('compare',mode,'test','cuda')
            run('world/reporting',mode)
            run('dialogue/measure',mode)
            run('references/people',mode)
            run('references/boards',mode)
    elif job=='wires':
        run('wire_fit','both','6')
        for mode in ('toolVSS','wireVSS'):
            run('compare',mode,'test','cuda')
            run('dialogue/measure',mode)
        run('distribute','catalog','wireVSS','toolVSS')
        run('release')
    elif job=='probes':
        for mode in sys.argv[2:]:
            run('dialogue/support',mode)
            run('dialogue/source_audit',mode)
            if mode!='toolLLM':run('dialogue/social','compare',mode)
    elif job=='language':
        run('gemma_fit','2')
        run('compare','toolLLM','test','cuda')
        run('dialogue/measure','toolLLM')
        run('gemma_export','Q5_0')
    elif job=='roles':
        run('references/people',*sys.argv[2:])
        run('references/boards',*sys.argv[2:])
        run('references/ontology',*sys.argv[2:])
        for mode in sys.argv[2:]:run('dialogue/support',mode,'--lexicon')
    elif job in ('parity','replay'):
        options=['--replay'] if job=='replay' else []
        if options:run('distribute','catalog')
        run('parity',*options)
        import subprocess
        subprocess.run(['node',str(HERE/'parity.mjs'),*options],env=env,check=True)
    elif job=='score':
        run('dialogue/measure','paired')
        run('third_edge','--all')
        run('latency')
    else:
        run(*sys.argv[1:])
