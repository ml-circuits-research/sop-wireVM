"""Search public actions offline. No policy, vocabulary or pre-written call plan supplies labels."""
from collections import Counter
from multiprocessing import get_context
import pickle
from time import monotonic

from wirevm.vm import Refused
from wirevm.tools.drawing import Frame,Scene,apply,menu
from course import InvalidGoal, expected, same, released, prerequisite, visible, run
from scenarios import WORK, frozen


def continuations(frame,step,target,inputs):
    """Enumerate within one edit budget. Merge paths reaching the same post-edit state."""
    accepted=[]
    branches=[]
    finish=None
    for c in menu(frame):
        if c.op=='stop':
            if step['change']==['stop'] and same(frame.scene,target) and all(v for _,v in frame.messages):
                t=apply(frame,c)
                finish=(frame.scene,c.key,t.message,frame.messages)
                accepted.append(c.key)
            continue
        if c.op=='find' or c.op=='ask':
            t=apply(frame,c)
            if t.error:
                continue
            child=t.frame
            if c.op=='ask':
                if not released(step,frame,c):
                    continue
                reply=step['reply']
                child=child.answer(reply,inputs[reply])
            end,more=continuations(child,step,target,inputs)
            if end:
                branches.extend(more)
                accepted.append(c.key)
                finish=end
            continue
        if not prerequisite(step,frame):
            continue
        # One write per request. Reject branches that cannot give this requested edit.
        try:
            state,_=frame.scene.edit(c.op,c.args)
        except Refused:
            continue
        if not same(state,target):
            continue
        t=apply(frame,c)
        if t.status=='valid' and same(t.frame.scene,target) and visible(t.svg,target):
            assert not finish or (t.frame.scene,c.key)==finish[:2]
            finish=(t.frame.scene,c.key,t.message,t.frame.messages)
            accepted.append(c.key)
    if not finish:
        return None,[]
    return finish,[(frame,tuple(accepted)),*branches]


def explore(task,inputs):
    try:
        expected(task)
    except InvalidGoal:
        return [],'stale name in generated request'
    history=[]
    scene=Scene.initial(task.nodes)
    path=[]
    for i,step in enumerate(task.turns):
        text=step['text']
        frame=Frame(scene,((text,inputs[text]),),history=tuple(history))
        end,branches=continuations(frame,step,expected(task,i+1),inputs)
        if end is None:
            return [],i
        scene,action,message,requests=end
        history.append((tuple(x for x,_ in requests),action,message))
        path.extend(branches)
    # Independent terminal replay from a clean session. Credit only if the complete path works.
    choices=dict(path)
    def follow(f,options):
        return next(c for c in options if c.key in choices[f])
    assert run(task,inputs,follow)['success']
    return list(choices.items()),None


def job(task):
    return task.uid,explore(task,INPUTS)


if __name__=='__main__':
    tasks,INPUTS=frozen('train')
    start=monotonic()
    solved=Counter()
    total=0
    with get_context('fork').Pool(8) as pool, (WORK/'paths.bin').open('wb') as out:
        for i,(task,(uid,(path,fail))) in enumerate(zip(tasks,pool.imap(job,tasks,chunksize=8),strict=True),1):
            assert uid==task.uid
            pickle.dump((task.uid,path,fail),out,protocol=5)
            solved[fail]+=1
            total+=len(path)
            if i==20 or i%512==0:
                print(i,solved,total,round(monotonic()-start,2),'s',flush=True)
