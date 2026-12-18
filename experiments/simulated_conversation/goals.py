"""Sample private outcomes, never utterances or assistant actions."""
import csv
import json
from pathlib import Path
import random
import sys

from wirevm.sop import parse
from wirevm.tools.runtime import _catalog

sys.path.insert(0, str(Path("tools/capabilities").resolve()))
from knowledge import fixtures


def rows(path):
    with Path(path).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def pools():
    identities = next(x for x in rows("tools/capabilities/identity.csv") if x["split"] == "train")
    values = {r["field"]: r["values"].split() for r in rows("experiments/editor/dialogue/values.csv")}
    nouns = {r["category"]: r["train"].split() for r in rows("experiments/editor/dialogue/relations.csv")}
    for area in ("jobs", "social"):
        nouns[area] = [w.get("name") for w in parse(Path(f"worlds/k.people/shards/roles-{area}.sop").read_text())
                       if w.type == "k.people.role" and w.get("name").isalpha()]
    labels = sorted({r["value"] for r in rows("experiments/editor/client-pools.csv")
                     if r["pool"] == "label" and r["value"].isalpha()})
    catalog = _catalog()
    # Source facts are independent of the SQLite lookup. Only use terms
    # assigned to train by the capability generator. Ignore its prompts.
    capitals = [r["args"] for r in fixtures() if r["split"] == "train" and r["op"] == "relation"
                and r["args"]["field"] == "capital" and r["args"]["value"].isalpha()]
    return dict(labels=labels, nouns=nouns, names=identities["names"].split(),
                cities=identities["places"].split(), colours=sorted(set(values["colour"]) & catalog["ink"].keys()),
                shapes=sorted(catalog["book"]["primitives"]), capitals=capitals)


FAMILIES = ("diagram", "people", "objects", "knowledge", "mixed")


def generate(seed, number):
    source = pools()
    for index in range(number):
        family = FAMILIES[index % len(FAMILIES)]
        rng = random.Random(f"{seed}/{family}/{index}")
        a, b = rng.sample(source["names"], 2)
        x, y, z = rng.sample(source["cities"], 3)
        first, second = rng.sample(source["colours"], 2)
        people = [rng.choice(source["nouns"][kind]) for kind in ("jobs", "social")]
        goal = dict(family=family, nodes=[], arrows=[], entities=[], questions=[])
        if family in ("diagram", "mixed"):
            u, v, w = rng.sample(source["labels"], 3)
            goal["nodes"] = [dict(label=u, colour=first), dict(label=v)]
            goal["arrows"] = [[u, v]]
            if family == "diagram":
                goal["nodes"][1]["shape"] = rng.choice(source["shapes"])
                goal["nodes"].append(dict(label=w, colour=second))
                goal["arrows"].append(rng.choice([[v, w], [w, v], [u, w]]))
        if family == "people":
            goal["entities"] = [
                dict(role=people[0], category="person", initial=dict(name=a, city=x),
                     correction=dict(city=y), recall=["name", "city"]),
                dict(role=people[1], category="person", initial=dict(name=b, city=z),
                     correction={}, recall=["city"]),
            ]
        if family == "objects":
            goal["entities"] = [
                dict(role=rng.choice(source["nouns"]["object"]), category="object",
                     initial=dict(colour=first), correction=dict(colour=second), recall=["colour"]),
                dict(role=rng.choice(source["nouns"]["animal"]), category="animal",
                     initial=dict(name=a, age=str(rng.randint(2, 8))), correction={}, recall=["name", "age"]),
            ]
        if family == "knowledge":
            goal["entities"] = [dict(role=None, category="person", initial=dict(name=a, city=x),
                                     correction=dict(city=y), recall=["name", "city"])]
            goal["questions"] = rng.sample(source["capitals"], 2)
        if family == "mixed":
            goal["entities"] = [dict(role=people[0], category="person", initial=dict(name=a, city=x),
                                     correction=dict(city=y), recall=["name", "city"])]
        yield goal


if __name__ == "__main__":
    if len(sys.argv)>3 and sys.argv[3]=="board":
        from board_goals import generate
    elif len(sys.argv)>3 and sys.argv[3]=="extended":
        from extended_goals import generate
    elif len(sys.argv)>3 and sys.argv[3]=="open":
        from soda_source import interactive as generate
    elif len(sys.argv)>3 and sys.argv[3]=="soda":
        from soda_source import generate
    elif len(sys.argv)>3 and sys.argv[3]=="transfer":
        from transfer_goals import generate
    elif len(sys.argv)>3:
        if sys.argv[3] not in ("varied", "observed"):
            raise ValueError("unknown scenario design")
        from variety import varied as generate
    print(json.dumps(list(generate(sys.argv[1], int(sys.argv[2]))), ensure_ascii=False))
