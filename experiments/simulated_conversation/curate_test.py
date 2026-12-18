"""Offline checks. Verdicts below are test doubles in memory, never training data."""
from collections import defaultdict
import io
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import curate

SOURCE = Path("../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1")


def vote(verdict):
    return dict(verdict=verdict, reason="test-double")


class Filtering(unittest.TestCase):
    def setUp(self):
        self.meta = dict(session="one", human="synthetic-user", assistant="synthetic-policy", family="probe")
        self.votes = {("one", i): {"judge": vote("accept")} for i in range(4)}
        self.batch = {"turns": [dict(row=dict(program="unused", text="fixture", syntax="", response="",
                                               repaired="false"), attempts=[]) for _ in range(4)]}
        self.checked = [dict(turn=i, decisions=[["key", [0, i]]], reason="") for i in range(4)]

    def selected(self):
        return list(curate.select(self.meta, self.batch, self.checked, "source", self.votes, ["judge"], False))

    def test_executor_only_cannot_relax_a_reviewed_or_held_out_source(self):
        source = dict(seed="fresh", design="soda", criterion="any-commit", purpose="training")
        for change in (dict(seed="pilot"), dict(purpose="evaluation"), dict(design="transfer"),
                       dict(design="observed"), dict(partition="unfinished"), dict(criterion="")):
            with self.assertRaises(ValueError):
                curate.executor_source({**source, **change})
        with self.assertRaises(ValueError):
            curate.bind_executor_source(dict(objectives=[dict(record="scale-soda-0120")]),source)
        defaults = dict(executor_only=True, verdicts=[], judge=[], audit_only=False)
        for change in (dict(judge=["judge"]),dict(verdicts=["file"]),dict(step_reviews=["file"]),
                       dict(audit_only=True),dict(evaluation=True)):
            with self.assertRaises(ValueError):
                curate.curate(SimpleNamespace(**{**defaults,**change}),io.StringIO())

    def test_provenance_matches_export_format_and_never_labels_a_target(self):
        script = """
          import assert from 'node:assert/strict'
          import {tables} from './experiments/simulated_conversation/export.mjs'
          import {attribution} from './experiments/simulated_conversation/curate.mjs'
          const base={purpose:'training',criterion:'any-commit'}
          const soda={...base,design:'soda'},open={...base,design:'open'}
          const turns=[{row:{session:'s',text:'First'}},{row:{session:'s',text:'Second'}}]
          function exported(goal){
            const config={prompts:{},human:{},assistant:{}}
            const summary={id:'s',retained:true,unique:{}}
            return tables(config,[{summary,goal,turns:[]}]).objectives.map(row=>
              Object.fromEntries(Object.entries(row).map(([k,v])=>[k,String(v)])))
          }
          const source={item:'x',module:'scale-soda-0002',role:'speaker1'}
          const messages=turns.map(({row},i)=>({turn:i*2,text:row.text}))
          const [a,b]=exported({source,messages})
          const [brief]=exported({style:'inspiration',nodes:[],entities:[],arrows:[],questions:[]})
          attribution(soda,turns,[a,b])
          attribution(open,turns,[brief])
          for(const variant of [[a],[b,a],[a,{...b,value:a.value}],[a,{...b,field:'0'}],
                                [a,{...b,item:'y'}],[a,{...b,source:'speaker2'}],[a,brief]])
            assert.throws(()=>attribution(soda,turns,variant))
          for(const variant of [[brief,a],[],[a],[{...brief,value:''}],[{...brief,field:'name'}]])
            assert.throws(()=>attribution(open,turns,variant))
        """
        subprocess.run(["node","--input-type=module","-e",script],check=True)

    def test_safe_prefix_requires_explicit_approval_and_excludes_stop(self):
        self.votes["one",1]["judge"]=vote("context")
        self.checked[1]["decisions"]=[["first",[0,1]],["second",[2,3]],["done",[4,0]]]
        rows=self.selected()
        review=dict(judge="judge",program=curate.digest(b"unused"),manifest="edition",positions=[0,1],stop=False)
        for key,x in (("program","wrong"),("manifest","old"),("positions",[]),("positions",[2]),("positions",[0,0]),("positions",[-1])):
            with self.assertRaises(ValueError):
                curate.apply_steps(rows,{("one",1):{**review,key:x}},"edition")
        with self.assertRaises(ValueError):
            curate.apply_steps(rows,{("one",2):review},"edition")
        curate.apply_steps(rows,{("one",1):review},"edition")
        self.assertEqual(rows[1]["row"]["learn_steps"],[0,1])
        self.assertEqual(rows[1]["decisions"],self.checked[1]["decisions"][:2])
        self.assertEqual(rows[1]["status"]["decisions"],3)
        self.assertNotIn("learn_steps",rows[2]["row"])

    def test_context_keeps_state_and_unsafe_commit_blocks_suffix(self):
        self.votes["one", 1]["judge"] = vote("context")
        self.votes["one", 2]["judge"] = vote("reject")
        rows = self.selected()
        self.assertEqual([s["status"]["reason"] for s in rows],
                         ["accepted", "context-review", "rejected-commit", "depends-on-unsafe-commit"])
        self.assertEqual(rows[1]["row"]["example"], "context")
        self.assertNotIn("row", rows[2])
        self.assertNotIn("row", rows[3])

    def test_recovery_only_on_separately_reviewed_later_steps(self):
        self.votes["one", 0]["judge"] = vote("error-context")
        self.checked[1]["decisions"] = [["call", [0, 1]], ["done", [0, 0]]]
        self.votes["one", 3]["judge"] = vote("reject")
        rows = self.selected()
        self.assertEqual([s["status"]["reason"] for s in rows],
                         ["error-context", "after-error", "after-error", "rejected-commit"])
        check = dict(judge="judge",program=curate.digest(b"unused"),manifest="edition",positions=[0],stop=False)
        with self.assertRaises(ValueError):
            curate.apply_steps(rows,{("one",0):check},"edition")
        curate.apply_steps(rows,{("one",1):check},"edition")
        self.assertEqual([s["row"]["example"] for s in rows[:3]],["context","target","context"])
        self.assertEqual(rows[1]["row"]["learn_steps"],[0])
        self.assertNotIn("row",rows[3])

    def test_rejected_transaction_preserves_next_target(self):
        self.checked[1] = {"skip": "rollback"}
        self.votes["one", 1]["judge"] = vote("reject")
        self.checked[2]["turn"] = 1
        self.checked[3]["turn"] = 2
        self.checked[3]["reason"] = "positions-overflow"
        rows = self.selected()
        self.assertEqual([s["status"]["reason"] for s in rows],
                         ["accepted", "rollback", "accepted", "positions-overflow"])
        self.assertEqual([s["row"]["turn"] for s in rows if "row" in s], [0, 1, 2])
        self.assertEqual(rows[3]["row"]["example"], "context")

    def test_missing_or_conflicting_votes_and_reserved_concepts_fail_closed(self):
        del self.votes["one", 2]
        self.assertEqual(self.selected()[2]["status"]["reason"], "missing-review")
        self.setUp()
        self.votes["one", 0]["other"] = vote("reject")
        self.assertEqual(self.selected()[0]["status"]["reason"], "rejected-commit")
        self.setUp()
        self.batch["turns"][3]["row"]["program"] = "@t1 tool.frame-lookup field=$field.hobby"
        self.assertTrue(all(row["status"]["reason"] == "held-session" for row in self.selected()))

    def test_shortest_canonical_or_no_target_if_state_diverges(self):
        rows = self.selected()
        for r in rows:
            r["decisions"][0][0] = "same"
        rows[0]["decisions"].append(["extra",[1]])
        rows[1]["row"]["calls"]="z"
        rows[2]["row"]["calls"]="a"
        rows[3]["row"]["calls"]="a"
        curate.canonicalize([rows])
        self.assertEqual([r["row"]["example"] for r in rows],["context","context","target","context"])
        for r in rows:
            r["row"]["example"]="target"
        rows[2]["outcome"]="different"
        curate.canonicalize([rows])
        self.assertTrue(all(r["status"]["reason"]=="different-effects" for r in rows))

    def test_conflict_at_a_later_choice_never_labels_either_alternative(self):
        rows = self.selected()
        rows[2]["decisions"].append(["disputed", [1, 7]])
        rows[3]["decisions"].append(["disputed", [1, 8]])
        output, report = io.StringIO(), dict(turns=[])
        curate.write_groups(io.StringIO(curate.line(rows)), {"disputed"}, report, output)
        self.assertEqual([r["example"] for r in json.loads(output.getvalue())[0]],
                         ["target", "target", "context", "context"])
        self.assertEqual(report["turns"][2]["conflicting_steps"], [1])

    def test_no_independent_reviewer_or_no_approvals(self):
        self.votes["one", 0]["synthetic-policy"] = vote("accept")
        with self.assertRaisesRegex(ValueError, "independently review"):
            self.selected()
        self.votes.clear()
        output, report = io.StringIO(), dict(turns=[])
        curate.write_groups(io.StringIO(curate.line(self.selected())), set(), report, output)
        self.assertFalse(output.getvalue())
        self.assertEqual(report["totals"]["skip"], 4)

    def test_reject_bad_reviews(self):
        payload = b"session,turn,judge,verdict,reason\none,1,judge,accept,ok\n"
        path = Path("fixture.csv.gz")
        with patch.object(curate, "compressed", return_value=payload):
            with self.assertRaisesRegex(ValueError, "Repeated vote"):
                curate.verdicts([path, path], ["judge"], False)
            with self.assertRaisesRegex(ValueError, "required judges"):
                curate.verdicts([path], [], False)
        with patch.object(curate, "compressed", return_value=payload.replace(b"accept", b"maybe")):
            with self.assertRaisesRegex(ValueError, "Unknown verdict"):
                curate.verdicts([path], ["judge"], False)


@unittest.skipUnless(SOURCE.is_dir(), "Check out the separate human Terra pilot to test JS replay")
class LiveReplay(unittest.TestCase):
    def test_executor_only_replay_preserves_committed_repairs_without_any_votes(self):
        # Reuse real old traces in memory to exercise the two metadata shapes.
        # This fixture and its mock provenance never become a source edition.
        editions = {}
        for (meta,batch),design in zip(list(curate.Edition(SOURCE).sessions())[-2:],("soda","open"),strict=True):
            sid = meta["session"]
            row = dict(session=sid,update="",recall="false",record="",source="")
            if design=="soda":
                batch["objectives"]=[dict(row,kind="source",record="scale-soda-0001",source="speaker1",
                                         item="test",field=str(2*i),value=curate.digest(t["row"]["text"].encode()))
                                     for i,t in enumerate(batch["turns"])]
            else:
                meta["human"]=meta["assistant"]
                batch["objectives"]=[dict(row,kind="brief",item="human",field="style",value="PRIVATE")]
            info = dict(seed=design,design=design,criterion="any-commit",purpose="training")
            editions[Path(design)] = SimpleNamespace(info=info,stamp=dict(source=design),
                                                    sessions=lambda pair=(meta,batch):[pair])
        args = SimpleNamespace(module=list(editions),verdicts=[],judge=[],executor_only=True,audit_only=False)
        data = io.StringIO()
        with patch.object(curate,"Edition",side_effect=editions.get):
            report = curate.curate(args,data)
        self.assertEqual(report["format"],curate.EXECUTOR_FORMAT)
        self.assertEqual(report["judges"],[])
        self.assertEqual(report["reviews"],[])
        self.assertGreater(report["reasons"]["rollback"],0)
        self.assertGreater(report["totals"]["repaired_targets"],0)
        self.assertNotIn("PRIVATE",data.getvalue()+json.dumps(report))
        for t in report["turns"]:
            self.assertEqual(t["judges"],{})
            if t["example"]=="target":
                self.assertEqual(t["decisions"]+len(t["rejected_steps"]),t["attempted"])
                self.assertEqual(t["rolled_back_steps"],[])

    def test_unrelated_review_does_not_reclassify_older_source(self):
        # Unmatched steps are rejected at the end. A different edition should
        # never be asked to authorise a step from a later training source.
        args = SimpleNamespace(module=[SOURCE], verdicts=[], judge=["judge"], audit_only=False)
        with patch.object(curate, "verdicts", return_value=({}, [])), patch.object(
                curate, "reviewed_steps", return_value=({("different-session", 0): {}}, [])):
            with self.assertRaisesRegex(ValueError, "Call reviews do not match"):
                curate.curate(args, io.StringIO())

    def test_typed_encoder_on_accepted_repaired_and_context_turns(self):
        votes = defaultdict(dict)
        n_rollback = 0
        for meta, batch in curate.Edition(SOURCE).sessions():
            for i, t in enumerate(batch["turns"]):
                verdict = "accept"
                if t["row"]["error"]:
                    n_rollback += 1
                    verdict = "reject"
                elif i == 0:
                    verdict = "context"
                votes[(meta["session"], i)]["judge"] = vote(verdict)
        output = io.StringIO()
        args = SimpleNamespace(module=[SOURCE], verdicts=[], judge=["judge"], audit_only=False)
        with patch.object(curate, "verdicts", return_value=(votes, [])):
            report = curate.curate(args, output)
        self.assertEqual(report["reasons"]["rollback"], n_rollback)
        self.assertGreater(report["totals"]["repaired_targets"], 0)
        self.assertGreater(report["totals"]["emitted_context"], 0)
        self.assertEqual(report["totals"]["replayed_sessions"], report["totals"]["training_sessions"])
        for group in output.getvalue().splitlines():
            for i, row in enumerate(json.loads(group)[0]):
                self.assertEqual(set(row), set("source module split session turn text syntax calls expected example".split()))
                self.assertEqual((row["turn"], row["split"], row["module"]), (i, "train", "simulated"))
                self.assertTrue(row["expected"] and row["calls"])
        encoded = subprocess.run(["node", "experiments/compare/encode.mjs", "typed"], text=True,
                                 input=output.getvalue(), stdout=subprocess.PIPE, check=True)
        groups = [json.loads(x) for x in encoded.stdout.splitlines()]
        self.assertEqual(sum(len(x["gold"]) for x in groups), report["totals"]["target_decisions_with_stop"])
        self.assertEqual(sum(len(x["lens"]) for x in groups), report["totals"]["target"])
        for g in groups:
            self.assertTrue(all(p == ["simulated", "train"] for p in g["parts"]))


if __name__ == "__main__":
    unittest.main()
