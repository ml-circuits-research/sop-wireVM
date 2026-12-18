import unittest

from snapshots import signed,contexts


class SnapshotTests(unittest.TestCase):
    def test_commit_and_rejection(self):
        turn=dict(session='s',turn='0',public_context='initial',before='saved',after='new')
        steps=[];prior=[]
        view='initial'
        for i,(call,result,commit) in enumerate([('','',''),('wire','answer',''),('','','commit')]):
            key=dict(session='s',turn='0',step=str(i))
            steps.append(dict(**key,action=call,result=result,transaction=commit))
            new=view if not call else view+'\nwire\nanswer'
            prior.append(dict(**key,public_before=view,public_after=new,
                              world_before='saved',world_after='new' if commit else 'saved'))
            view=new
        hashes=list(map(signed,prior))
        self.assertEqual(list(contexts([turn],steps,hashes)),prior)
        for changed in (hashes[:-1],hashes+[hashes[-1]],list(reversed(hashes))):
            with self.assertRaises(ValueError):list(contexts([turn],steps,changed))
        with self.assertRaises(ValueError):list(contexts([{**turn,'after':'changed'}],steps,hashes))
        steps[0]['result']='future'
        with self.assertRaises(ValueError):list(contexts([turn],steps,hashes))
