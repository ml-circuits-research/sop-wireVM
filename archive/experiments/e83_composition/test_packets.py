"""Verify the transaction boundary using actual readers, goal projection and tools."""
import unittest
from compound import Conversation
from wirevm import parse
from wirevm.converse import read_turns


class Packet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session=Conversation()

    def setUp(self):
        self.session.bot.reset()

    def send(self,text):
        turn,=read_turns([text],reader=self.session.bot.reader)
        return self.session.run(turn['circuits'])

    def test_two_queries_one_visible_reply(self):
        result=self.send('My name is Ada. Your name is Borel. What is your name? What is my name?')
        self.assertEqual(result['route'],'composed')
        self.assertEqual(result['text'],'Borel. Ada.')
        ws=self.session.bot.history
        speakers=[w.get('speaker') for w in ws.values() if w.type=='dialog.turn']
        self.assertEqual(speakers,['user']*4+['assistant'])
        self.assertEqual([w.get('text') for w in ws.values() if w.type=='dialog.ready'],['Borel.','Ada.'])
        self.assertTrue(all(ref in ws for w in ws.values() for _,ref in w.refs()))
        self.assertTrue(parse(result['circuits'][0]))

    def test_no_speculative_commit(self):
        # A greeting has no memory contract. The atomic route must see the untouched state.
        result=self.send('My name is Ada. Hello!')
        self.assertEqual(result['route'],'atomic')
        self.assertEqual(self.session.bot.index,2)
        self.assertFalse(any(w.type=='dialog.record' for w in self.session.bot.history.values()))


if __name__=='__main__':
    unittest.main()
