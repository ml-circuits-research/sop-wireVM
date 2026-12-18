"""DS38 finite control. Run from sop-wireVM with --out <report.json>."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
from random import Random

from wirevm.tools.labyrinth.grounded import (
    Apprenticeship, Field, World, answer, cost, menu, replay, run,
)


def fixture(prefix, modes, choice, seed, distractor="common"):
    """Every field and every value gets a fresh name. Modes never enter policy inputs."""
    def make(i, mode):
        name = f"{prefix}_{i}"
        x, y, z = ((name + suffix,) for suffix in ("-x", "-y", "-z"))
        before, after = {
            "common": ((x, x), None),
            "split": ((x, y), None),
            "repair": ((x, x), (y, y)),
            "missing": (((), ()), None),
            "conflict": ((x+y, x+y), None),
            "delete": ((x, x), ((), ())),
            "diverge": ((x, x), (y, z)),
            "agree": ((x, y), (z, z)),
            "partial": ((x, ()), None),
        }[mode]
        return Field(name, before, after)

    fields = [make(i, key) for i, key in enumerate(modes)]
    goals = tuple(f.name for f in fields)
    fields.append(make("unused", distractor))
    Random(seed).shuffle(fields)
    return World(tuple(fields), goals, choice)


def training():
    # Exactly two goals, never more than one nontrivial field at once.
    for i, mode in enumerate(("common", "split", "repair", "missing", "conflict")):
        for j, choice in enumerate((0, 1, None)):
            yield fixture(f"train{i}_{j}", ("common", mode), choice, 3*i+j)


def fit():
    models = {"learned": Apprenticeship(), "no_observation": Apprenticeship(False)}
    for world in training():
        for policy in models.values():
            policy.learn(world)
    return models


def evaluation(groups):
    # Each group has a paired irrelevant edit, a relevant edit and an identity swap.
    cases = {
        "unchanged": (("common", "common", "common"), 0),
        "distractor": (("common", "common", "common"), 0),
        "different": (("common", "split", "common"), 0),
        "swap": (("common", "split", "common"), 1),
        "refusal": (("common", "split", "common"), None),
        "correction": (("common", "repair", "common"), 0),
        "deletion": (("common", "delete", "common"), 0),
        "conflict": (("common", "conflict", "common"), 1),
        "revision_then_choice": (("common", "diverge", "repair"), 1),
        "ambiguity_removed": (("common", "agree", "repair"), None),
        "missing_other": (("common", "partial", "repair"), 0),
        "missing_chosen": (("common", "partial", "repair"), 1),
    }
    for i in range(groups):
        for label, (modes, choice) in cases.items():
            yield i, label, fixture(f"held{i}", modes, choice, i+197,
                                    "diverge" if label == "distractor" else "common")


def target(world):
    """Independent evaluator on the final snapshot. Never sent to the policy."""
    result = {}
    rows = (0, 1) if world.choice is None else (world.choice,)
    for f in world.fields:
        if f.name not in world.goals:
            continue
        table = f.revision if f.revision is not None else f.rows
        values = [set(table[i]) for i in rows]
        if any(len(x) != 1 or x != values[0] for x in values):
            return None
        result[f.name] = next(iter(values[0]))
    return result


def sweep(s, *, ask_first=False):
    """Transparent engineering baseline with explicit contract knowledge."""
    legal = menu(s)
    if ask_first and ("ask", -1) in legal:
        return ("ask", -1)
    if s.blocked:
        return ("abstain", -1)
    for a in legal:
        if a[1] in s.goals:
            return a
    return ("answer", -1) if ("answer", -1) in legal else ("ask", -1)


def experiment(groups=12, budget=16):
    if groups < 1 or budget < 1:
        raise ValueError("groups and budget must be positive")
    models = fit()
    learned = models["learned"]
    summary = {}
    examples = {}
    records = []
    for name, choose in {**models, "always_ask": lambda s: sweep(s, ask_first=True),
                         "contract_sweep": sweep}.items():
        totals = Counter(dict(complete=0, supported_answers=0, justified_abstentions=0,
                              unsupported_answers=0, premature_abstentions=0,
                              budget_exhausted=0, questions=0, calls=0, cost=0))
        panel = defaultdict(Counter)
        pairs = defaultdict(dict)
        for group, label, world in evaluation(groups):
            expected = target(world)
            state, moves, trace = run(world, choose, budget)
            if replay(world, trace) != state:
                raise RuntimeError("failed deterministic replay")
            values = {k: v["value"] for k, v in answer(state).items()}
            correct = (state.stop == "answer" and values == expected)
            justified = (state.stop == "abstain" and expected is None and state.blocked)
            ok = correct or justified
            questions = sum(op == "ask" for op, _ in moves)
            totals.update(episodes=1, solvable=int(expected is not None),
                          unsolvable=int(expected is None), complete=int(ok),
                          supported_answers=int(correct), justified_abstentions=int(justified),
                          unsupported_answers=int(state.stop == "answer" and not correct),
                          premature_abstentions=int(state.stop == "abstain" and not justified),
                          budget_exhausted=int(not state.stop), questions=questions,
                          calls=len(moves), cost=sum(map(cost, moves)))
            panel[label].update(n=1, complete=int(ok), questions=questions, calls=len(moves))
            pairs[group][label] = (ok, values, [x[0] for x in moves])
            records.append(dict(arm=name, group=group, case=label, ok=ok, calls=len(moves),
                                questions=questions, status=state.stop or "budget"))
            if name == "learned" and group == 0:
                examples[label] = dict(world=asdict(world), expected=expected, output=answer(state),
                                       status=state.stop or "budget", sop=trace)
        controls = Counter()
        for pair in pairs.values():
            controls.update(
                all_cases_correct=int(all(x[0] for x in pair.values())),
                irrelevant_invariant=int(pair["unchanged"][0] and pair["unchanged"] == pair["distractor"]),
                changed_identity=int(pair["different"][0] and pair["swap"][0] and
                                     pair["different"][1] != pair["swap"][1]),
                revision_updates_one=int(pair["unchanged"][0] and pair["correction"][0] and
                                         sum(pair["correction"][1].get(k) != v
                                             for k, v in pair["unchanged"][1].items()) == 1))
        summary[name] = dict(totals=totals, cases=panel, paired=controls)
    return dict(scope="Structured finite simulator. Supplied goals, no NLU or human interaction.",
                train=dict(worlds=learned.worlds, nonterminal_states=learned.states,
                           targets="all minimum-cost valid moves per reachable state"),
                test=dict(groups=groups, call_budget=budget, goals=3, distractors=1,
                          cost="4 for ask, 1 otherwise. Multiple variants per group."),
                summary=summary, examples=examples, records=records)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--groups", type=int, default=12)
    ap.add_argument("--budget", type=int, default=16)
    args = ap.parse_args()
    report = experiment(args.groups, args.budget)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(json.dumps({k: v["totals"] for k, v in report["summary"].items()}, indent=2))


if __name__ == "__main__":
    main()
