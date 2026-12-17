"""Pworker launcher for the mixed dialogue version. Keep the two previous releases reproducible."""
from varied_run import env, run, HERE, sys, Path
env['WIREVM_EDITOR_DIALOGUE']='1'
edition='state'
if sys.argv[1:2] in (['references'],['backgrounds'],['world'],['circuits']):
    edition=sys.argv.pop(1)
    env['WIREVM_EDITOR_REFERENCES']='1'
    if edition=='circuits':env['WIREVM_EDITOR_CIRCUITS']='1'
    if edition in ('world','circuits'):env['WIREVM_EDITOR_WORLD']='1'
    if edition=='backgrounds':env['WIREVM_EDITOR_BACKGROUNDS']='1'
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
        sys.exit('Run wires or language directly. Inputs are now built in RAM by the simulator.')
    elif job=='evaluate-world':
        if edition!='world':raise ValueError('requires world edition')
        for mode in sys.argv[2:]:
            if mode not in ('toolVSS','wireVSS','toolLLM'):raise ValueError(mode)
            run('compare',mode,'test','cuda')
            run('world/reporting',mode)
            run('dialogue/measure',mode)
            run('references/people',mode)
            run('references/boards',mode)
    elif job=='package-world':
        if edition!='world':raise ValueError('requires world edition')
        run('distribute','catalog','wireVSS','toolVSS')
        run('release')
        run('references/package')
    elif job=='wires':
        run('wire_fit','both','6')
        for mode in ('toolVSS','wireVSS'):
            run('compare',mode,'test','cuda')
            run('transfer',mode)
            run('dialogue/measure',mode)
        run('distribute','catalog','wireVSS','toolVSS')
        run('release')
    elif job=='probes':
        for mode in sys.argv[2:]:
            if edition in ('references','backgrounds','world'):run('references/diagnose',mode)
            run('dialogue/support',mode)
            run('dialogue/source_audit',mode)
            if mode!='toolLLM':run('dialogue/social','compare',mode)
    elif job=='language':
        run('gemma_fit','2')
        run('compare','toolLLM','test','cuda')
        run('transfer','toolLLM')
        run('dialogue/measure','toolLLM')
        run('gemma_export','Q5_0')
    elif job=='roles':
        run('references/people',*sys.argv[2:])
        run('references/boards',*sys.argv[2:])
        run('references/ontology',*sys.argv[2:])
        for mode in sys.argv[2:]:run('dialogue/support',mode,'--lexicon')
    elif job=='typed':
        assert edition in ('references','backgrounds','world')
        run('references/package')
        run('parity','--people')
        import subprocess
        subprocess.run(['node',str(HERE/'parity.mjs'),'--people'],env=env,check=True)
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
