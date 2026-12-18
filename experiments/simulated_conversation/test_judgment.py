import json
import unittest

from judgment import parse_vote, visible

class JudgmentTests(unittest.TestCase):
    def test_no_future_or_private_or_rejection_information(self):
        row = dict(text="question",public_context="input",program="program",
                   after="world",response="reply",next="secret",goal="secret")
        turn = dict(row=row,attempts=[dict(status="rejected",result="secret"),
                                     dict(status="accepted",result="proof",raw="secret")])
        data = visible(turn)
        self.assertNotIn("secret",json.dumps(data))
        self.assertEqual(data["results"],["proof"])

    def test_no_implicit_acceptance(self):
        self.assertEqual(parse_vote('{"verdict":"context","reason":"missing a part"}')[0],"context")
        for text in ('yes', '{}', '{"verdict":"accept","reason":""}',
                     '{"verdict":"unsure","reason":"partial"}'):
            with self.assertRaises(ValueError):
                parse_vote(text)

if __name__=="__main__":
    unittest.main()
