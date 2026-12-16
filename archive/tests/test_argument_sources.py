"""Source interpretation tests. Stub only the set of words surviving the reader."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from wirevm.tools.argument_sources import Sources, Dialogue, cardinals, stance
from wirevm.tools.discourse import surface


def event(text):
    return text,text,None


class ArgumentTests(unittest.TestCase):
    def setUp(self):
        fields = {'add_feature':('Whether to add the feature',['True','False']),
                  'stay_length':('Length of stay in days',[]),
                  'recipient_name':('Name of the recipient to transfer the money to',[])}
        self.src = Sources([dict(service_name='trial',slots=[
            dict(name=k,description=d,possible_values=v) for k,(d,v) in fields.items()],
            intents=[dict(name='plan',optional_slots={'add_feature':'False'})])])
        m = SimpleNamespace(service='trial',name=('trial','plan'),transactional=True,
                            required=('stay_length',),optional=('add_feature',))
        self.proposal = SimpleNamespace(contract=m,values={})
        reader = patch('wirevm.tools.argument_sources.read_words',
                       side_effect=lambda s:frozenset(surface(s)))
        reader.start()
        self.addCleanup(reader.stop)

    def fill(self,*texts):
        return self.src.fill(list(map(event,texts)),self.proposal)

    def test_scope(self):
        self.assertEqual(self.fill('Begin','Confirm without the feature?','Yes')['add_feature'].value,'False')
        self.assertEqual(self.fill('Begin','Confirm with the feature?','Yes')['add_feature'].value,'True')
        self.assertFalse(self.fill('Begin','Confirm without the feature?','No'))
        self.assertFalse(self.fill('Begin','Confirm the feature','Yes, but change it'))
        self.assertFalse(self.fill('Begin','No feature. Add feature?','Yes'))

    def test_earlier_answer(self):
        p = self.fill('Begin','Would you like the feature?','No','Confirm three days?','Yes')
        self.assertEqual((p['add_feature'].kind,p['add_feature'].value,p['add_feature'].step),('answer','False',2))
        self.assertEqual(p['stay_length'].value,'3')
        self.assertEqual(self.fill('Begin','Confirm three days?','Yes')['add_feature'].kind,'implicit')
        self.assertFalse(self.fill('Include the feature','Please confirm','Yes'))

    def test_assignment_stays_put(self):
        self.proposal.values = dict(add_feature='False',stay_length='2')
        self.assertFalse(self.fill('Begin','Confirm the feature for three days?','Yes'))

    def test_units(self):
        self.assertEqual(list(cardinals(surface('twenty five days'))),[(0,2,'25')])
        for key,text in [('recipient_name','65 dollars'),('stay_length','three rooms'),
                         ('stay_length','4 days or 6 days')]:
            self.assertIsNone(self.src.quantity('trial',key,text,text))
        self.assertIsNone(stance(surface('Yes, instead change it')))

    def test_delivery_scope(self):
        for move in (1,2,3,None):
            self.assertIsNone(Dialogue.deliver(move,None,None,True))
