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



class PeerReviewTests(unittest.TestCase):
    def test_vote_binds_to_exact_observation_and_effect(self):
        from peer_review import bind,digest,line
        fields="before text syntax public_context program after response".split()
        row=dict(session="s",turn="2",**dict(zip(fields,fields)))
        key=dict(session="s",turn=2,prompt="p",judge=dict(model="m",upstream="u"),
                 evidence=digest(line(fields).strip().encode()))
        result=dict(key=key,ballot=dict(verdict="accept",reason="verified",expected="lookup"))
        actor=dict(model="a",upstream="z")
        self.assertEqual(bind(dict(row=row),result,[actor],"p")[3],"accept")
        with self.assertRaises(ValueError):
            bind(dict(row=row),result,[key['judge']],"p")
        for field in fields:
            with self.assertRaises(ValueError):
                bind(dict(row={**row,field:"different"}),result,[actor],"p")

if __name__=="__main__":
    unittest.main()
