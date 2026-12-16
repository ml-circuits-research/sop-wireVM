"""Pworker launcher for the mixed dialogue version. Keep the two previous releases reproducible."""
from varied_run import env, run, HERE, sys, Path
env['WIREVM_EDITOR_DIALOGUE']='1'
edition='state'
if sys.argv[1:2]==['references']:
    sys.argv.pop(1)
    env['WIREVM_EDITOR_REFERENCES']='1'
    edition='references'
if sys.argv[1:2]==['dialogue/rebuild']:
    edition='dialogue'
else:
    env['WIREVM_EDITOR_STATE']='1'
work=Path(env['DR'])/('reference-dialogue' if edition=='references' else edition)
(work/'logs').mkdir(parents=True,exist_ok=True)
for name in ('comparison','transfer'):(HERE/edition/name).mkdir(parents=True,exist_ok=True)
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
    elif job=='probes':
        for mode in sys.argv[2:]:
            run('dialogue/support',mode)
            run('dialogue/source_audit',mode)
            if mode!='toolLLM':run('dialogue/social','compare',mode)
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
