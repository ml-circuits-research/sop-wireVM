import csv
import json
import unittest
from pathlib import Path
from summary import outcomes, partition, persistence, picks, path_to_pick, directional_changes

def row(own, reset, changed=False, exact=True):
    a={'ok':own,'answer':'ok','sameProgram':True,'stateEqual':exact,'first':None}
    b={**a,'ok':reset}
    r={'observed':a,'corrected':b,'target':None,'expected':'ok','domain':'dialog','delta':['facts'] if changed else []}
    if changed:r['referenceOnOwn']={'ok':False,'error':None,'responseEqual':True}
    return r

class StateAudit(unittest.TestCase):
    def test_paired_outcomes(self):
        rows=[row(a,b) for a in [False,True] for b in [False,True]]+[row(False,True)]
        self.assertEqual(outcomes(rows),dict(n=5,own=2,reset=3,both=1,reset_only=2,own_only=1,neither=1))

    def test_strict_gain_can_occur_with_the_same_calls_and_answer(self):
        gain=row(False,True,changed=True,exact=False)
        loss=row(True,False,changed=True)
        loss['observed']['answer']='different'
        result=directional_changes([row(True,True),gain,loss])
        self.assertEqual(result['corrected_only']['both_programs_exact_and_same_answer'],1)
        self.assertEqual(result['observed_only']['n'],1)
        self.assertEqual(result['observed_only']['both_programs_exact_and_same_answer'],0)

    def test_persistence_respects_session_boundaries(self):
        first=row(False,False,exact=False)
        stale=row(False,True,changed=True,exact=False)
        restored=row(False,True,changed=True)
        by,sessions=partition([[first,stale,restored],[first,row(False,False,changed=True,exact=False)]])
        result=persistence(by['different'])
        self.assertEqual([result[k] for k in ['n','restored','persisted']],[3,1,2])
        self.assertEqual(result['reset_program_on_own'],dict(accepted=3,exact_text=3,strict=0))
        self.assertEqual(sessions['ever_restored'],1)
        self.assertEqual(sessions['different_but_exact_at_end'],1)
        self.assertEqual(len(by['continuation']),3)
        with self.assertRaises(AssertionError):partition([[stale]])
        with self.assertRaises(AssertionError):partition([[first,row(True,True)]])

    def test_legal_choice_pointer_differs_from_executable_choice(self):
        prior=row(False,False,exact=False)
        prior['target']=dict(type='tool.frame-link',args=dict(kind='person',role='x'))
        prior['observed']['first']=dict(type='tool.frame-link',args=dict(kind='place',role='y'))
        r=row(False,True,True,False)
        q={'pointer':True,'visible':True,'open':True,'size':2,'field':'f'}
        r['target']=dict(type='tool.dialog-pick',args={'choice':'x'})
        r['pick']=dict(correct={**q,'resolved':'e1'},self={**q,'error':'no unique match'})
        result=picks([r])
        self.assertEqual(result['correct']['executable'],1)
        self.assertEqual(result['self']['type_legal'],1)
        self.assertEqual(result['self']['open_and_all_shown'],1)
        self.assertEqual(result['self']['executable'],0)
        self.assertEqual(path_to_pick([[prior,r]])['first_call_mismatches_on_that_turn'],{'tool.frame-link / kind+role':1})

    def test_all_published_pick_rows_reconcile(self):
        base=Path(__file__).parent/'results'
        panels=[]
        for mode in ('toolVSS','wireVSS'):
            with (base/(mode+'-pick-cases.csv')).open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),120)
            ids=[(r['source'],r['session'],r['turn']) for r in rows]
            self.assertEqual(len(set(ids)),len(rows))
            panels.append(ids)
            result=json.loads((base/(mode+'-test.json')).read_text())['pick']
            for side,entry in [('own','self'),('reset','correct')]:
                total=lambda key:sum(int(r[side+'_'+key]) for r in rows)
                self.assertEqual(total('strict'),result[side])
                self.assertEqual(total('pointer_legal'),result[entry]['type_legal'])
                self.assertEqual(total('all_visible'),result[entry]['open_and_all_shown'])
                self.assertEqual(total('choice_accepted'),result[entry]['executable'])
                self.assertEqual(total('correct_first_call'),result[entry]['predicted_correct_choice'])
        self.assertEqual(*panels)

if __name__=='__main__':unittest.main()
