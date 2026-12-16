"""Pworker launcher for the mixed dialogue version. Keep the two previous releases reproducible."""
from varied_run import env, run, HERE, sys, Path
env['WIREVM_EDITOR_DIALOGUE']='1'
work=Path(env['DR'])/'dialogue'
(work/'logs').mkdir(parents=True,exist_ok=True)
(HERE/'dialogue'/'comparison').mkdir(exist_ok=True)
if __name__=='__main__':
    job=sys.argv[1]
    if job=='caches':
        for script in ('wire_data','bind','gemma_data'):run(script)
    elif job=='wires':
        for mode in ('toolVSS','wireVSS'):
            run('wire_fit',mode,'6')
            run('compare',mode,'test','cuda')
            run('transfer',mode)
            run('dialogue/measure',mode)
        run('distribute','catalog','wireVSS','toolVSS')
        run('release')
    elif job=='language':
        run('gemma_fit','2')
        run('compare','toolLLM','test','cuda')
        run('transfer','toolLLM')
        run('dialogue/measure','toolLLM')
        run('gemma_export','Q5_0')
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
