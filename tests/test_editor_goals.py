"""Adversarial tests of the effect auditor. Wrong calls can be schema-valid."""
import os
from pathlib import Path
import subprocess
import sys
import unittest


class GoalControl(unittest.TestCase):
    def test_counterexamples(self):
        root=Path(__file__).resolve().parents[1]
        env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(root),str(root/'experiments/editor')]),DR='.')
        cmd="""
from circuits.semantics import studio
from circuits.provider_check import check
from shared import *
from references.sessions import Action

def reject(f):
    try:f()
    except (AssertionError,ValueError):return
    raise AssertionError('Accepted a valid but unrelated effect')

before=Session.start(Canvas.initial([('Alpha','grey'),('Beta','grey')]))
vm=before.begin('@w syntax.nominal head="Beta"')
link(vm,'obj1','obj2')
after=close(vm)
studio(before,after,('','connect','Alpha','Beta'),'')
reject(lambda:studio(before,after,('','connect','Beta','Alpha'),''))
vm=before.begin('@w syntax.nominal head="Lyon"')
slot,=do(vm,'dialog-field',subject='party.user',field='field.city')
do(vm,'dialog-write',address=slot,value='literal.Lyon')
after=close(vm)
goal=Action('test','write','user','person','city','Lyon')
check(before,{'text':'test'},goal,Counter(),(after,dict(trace=single(vm.events))))
reject(lambda:check(before,{'text':'test'},replace(goal,field='name'),Counter(),(after,dict(trace=single(vm.events)))))
"""
        subprocess.run([sys.executable,'-c',cmd],cwd=root,env=env,check=True)
