"""Replay the exported model against archived SVGs and all terminal outcomes."""
from archive import read,webmeet
from wirevm.tools.drawing_policy import Policy
from wirevm.tools.terminal_choice import Model
from fit import MODEL
from scenarios import frozen
from course import run


if __name__=='__main__':
    policy=Policy(Model.load(MODEL))
    tasks,inputs=frozen('test')
    for group in ['runs','webmeet-runs']:
        if group.startswith('webmeet'):
            ext,inputs=webmeet.load()
            tasks=[u for u,_,_ in ext]
        refs={s['uid']:s for s in read(group+'-svg') if s['policy']=='trained'}
        assert len(refs)==len(tasks)
        for u in tasks:
            row=run(u,inputs,policy)
            assert row['svg']==refs[u.uid]['svg'] and row['success']==int(refs[u.uid]['success']),u.uid
        print(group,len(tasks),'identical final SVGs and outcomes')
