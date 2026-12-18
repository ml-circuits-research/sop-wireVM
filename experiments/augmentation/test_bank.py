"""Offline smoke test. The fake review decisions below never enter a durable dataset."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from bank import AugmentationBank, cpu_layout, CURATE, BANK
from bind import bind
from model import make

sys.path.insert(0, str(CURATE))
from curate import curate, Edition

PILOT = Path("../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1")


class BankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.groups = Path(scratch.name) / "groups.jsonl"
        cls.report = Path(scratch.name) / "selection.json"
        votes = {}
        for meta, batch in Edition(PILOT).sessions():
            for i, item in enumerate(batch["turns"]):
                choice = "reject" if item["row"]["error"] else "context" if i == 0 else "accept"
                votes[meta["session"], i] = {"offline": dict(verdict=choice, reason="shape-test-only")}
        args = SimpleNamespace(module=[PILOT], verdicts=[], judge=["offline"], audit_only=False)
        with patch("curate.verdicts", return_value=(votes, [])), cls.groups.open("w") as f:
            checked = curate(args, f)
        cls.report.write_text(json.dumps(checked))
        cls.target = checked["totals"]["target"]
        cls.decisions = checked["totals"]["target_decisions_with_stop"]
        cls.base = cpu_layout("linked")
        torch.set_num_threads(1)

    def test_call_mask_keeps_only_the_reviewed_prefix(self):
        from bank import select_decisions
        gold=np.array([[0,10,12],[0,12,13],[0,14,0],[1,11,1],[1,17,0],
                       [2,10,12],[2,14,15],[2,16,0]],dtype=np.int32)
        kept=select_decisions(gold,[3,2,3],[[0,1],[0,1],[1]])
        np.testing.assert_array_equal(kept,gold[[0,1,3,4,6]])
        for invalid in ([[0],[2],[0]],[[0],[],[0]],[[0],[0]],[[1,1],[0],[0]]):
            with self.assertRaises(ValueError):
                select_decisions(gold,[3,2,3],invalid)
        gold[1,2]=0
        with self.assertRaises(ValueError):
            select_decisions(gold,[3,2,3],[[0,1],[0,1],[1]])

    def test_three_encodings(self):
        original_as_tensor = torch.as_tensor

        def cpu_tensor(value, *args, **kwargs):
            # The inherited workload always allocates on CUDA. In this test only,
            # redirect tensor creation to CPU while leaving all indexing intact.
            if kwargs.get("device") == "cuda":
                kwargs["device"] = "cpu"
            return original_as_tensor(value, *args, **kwargs)

        previous = None
        for variant in ("linked", "twice", "separate"):
            with self.subTest(variant=variant):
                base = cpu_layout(variant)
                data = AugmentationBank(base, self.groups, self.report)
                self.assertEqual(data.menu, base.menu)
                self.assertEqual(data.roles, base.roles)
                self.assertEqual(len(data.train), self.target)
                self.assertEqual(len(data.gold), self.decisions)
                self.assertFalse(data.dev.any())
                self.assertTrue(all(e[2] > 0 for e in data.examples))
                self.assertEqual(data.metadata["requests"], self.target)
                # Check against the signed corpus prefix alone. No training rows
                # or full original representation are loaded for this test.
                n = data.constants + 1
                sizes = np.fromfile(BANK / "sizes", dtype="<u4", count=n)
                np.testing.assert_array_equal(sizes, data.sizes[:n])
                triples = np.fromfile(BANK / data.encoding, dtype="<u4", count=3*int(sizes.sum())).reshape(-1, 3)
                start = sizes.cumsum(dtype=np.int64) - sizes
                np.testing.assert_array_equal(bind(triples, start), data.vectors[:n].numpy())
                for i, (j, size) in enumerate(zip(start, sizes, strict=True)):
                    np.testing.assert_array_equal(data.terms[i, :size].numpy(), triples[j:j+size, 2])
                if previous is not None:
                    np.testing.assert_array_equal(data.gold, previous.gold)
                    np.testing.assert_array_equal(data.wire, previous.wire)
                    np.testing.assert_array_equal(data.types, previous.types)
                    if variant == "twice":
                        np.testing.assert_array_equal(data.edges, previous.edges)
                        self.assertTrue(torch.equal(data.vectors, previous.vectors))
                        self.assertTrue(torch.equal(data.terms, previous.terms))
                indices = data.train[[len(data.train)-1, 0, 1, 0]]
                with patch.object(torch, "as_tensor", cpu_tensor):
                    encoded, inputs, types, rows, y = data.batch(indices)
                self.assertEqual(len(rows), data.actions[indices].sum())
                self.assertEqual(len(y), len(rows))
                if variant != "separate":
                    ids, graph = inputs
                    width = len(data.menu["public"]) + ids.shape[1]
                    self.assertGreater(graph.shape[1], 0)
                    self.assertTrue(torch.all((graph[2] >= 0) & (graph[2] <= len(base.roles))))
                    self.assertTrue(torch.any(graph[2] == 0))
                    self.assertEqual(set(data.metadata["unknown_edges_in_symbol_table"]),
                                     {"3000323243", "3000867696", "4141348430"})
                    self.assertTrue(torch.equal(graph[0] // width, graph[1] // width))
                    self.assertTrue(torch.all(graph[1] % width < data.constants+y[graph[1] // width, 1]))
                for mode in ("toolVSS", "wireVSS"):
                    with torch.no_grad():
                        net = make(mode, data).eval()
                        op, scores = net(net.embed(*encoded), inputs, types, rows, y[:, 1], y[:, 2])
                    self.assertEqual(op.shape, (len(rows), len(data.menu["ops"])))
                    a, k = torch.where(y[:, 3:] >= 0)
                    self.assertTrue(torch.all(scores[a, k, y[a, k+3]] > -1e4))
                    self.assertTrue(torch.isfinite(op).all() and torch.isfinite(scores).all())
                previous = data

    def test_untrusted_selection(self):
        changed = self.report.with_suffix(".mutated")
        report = json.loads(self.report.read_text())
        report["stream_sha256"] = "invalid"
        changed.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            AugmentationBank(self.base, self.groups, changed)

    def test_no_self_assigned_role_numbers(self):
        fake = SimpleNamespace(**{**vars(self.base), "roles": []})
        with self.assertRaisesRegex(ValueError, "exact role table"):
            AugmentationBank(fake, self.groups, self.report)


if __name__ == "__main__":
    unittest.main()
