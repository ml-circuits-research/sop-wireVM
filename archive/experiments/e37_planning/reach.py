"""Measure legal two-step routes. This is an availability audit, not an agent."""
from collections import Counter
import json
from pathlib import Path

from wirevm import reading, VM

root = Path(__file__).resolve().parent
roles = json.loads((root.parent/'e36_lexical/roles.json').read_text())['rows']
extras = ["Our cat's name is Basil.", "Our dog's name is Dash.",
          "The ship's name is Artemis.", "My cousin's name is Nell."]
questions = ['What is my name?', 'What is your name?']


def panel():
    for r in roles:
        facts = [f"My name is {r['visitor']}.", f"Your name is {r['assistant']}."]
        if r['reverse']:
            facts.reverse()
        for question, gold in zip(questions, [r['visitor'], r['assistant']], strict=True):
            yield facts, question, gold, {r['visitor'], r['assistant']}


def routes(sops, facts, question, gold, names, k):
    context = {}
    for i, fact in enumerate(facts):
        VM(ctxt=context, name=f's{i}').remember(sops[fact])
    vm = VM(ctxt=context, name='ask', k=k)
    vm.load(sops[question])
    reachable = set()
    joint = False
    for name, params in vm.candidates(['tool.ctx-find']):
        branch = vm.fork()
        made = branch.step(branch.call(name, **params))
        if not made:
            continue
        eligible = set()
        for stop, args in branch.candidates(['tool.halt']):
            wid = args['answer']
            if wid not in made:
                continue
            end = branch.fork()
            end.ctxt = dict(branch.ctxt)
            end.step(end.call(stop, **args))
            assert end.halted and end.answer_wire == wid
            eligible.update(set(end.words_of(wid)) & names)
        reachable.update(eligible)
        joint |= names <= eligible
    return dict(questions=1, target_available=int(gold in reachable),
                both_names_same_lookup=int(joint), wrong_also_available=int(bool(reachable-{gold})))


def run():
    reader = reading.Readings('rvss')
    texts = sorted({s for facts, _, _, _ in panel() for s in facts+questions+extras})
    sops = dict(zip(texts, reader.read(texts), strict=True))
    assert all(sops.values())
    results = dict(reader=reader.cache_key, distinct_sentences=len(sops), conditions={})
    for n, k in [(0,4),(4,4),(4,6)]:
        count = Counter()
        for facts, question, gold, names in panel():
            count.update(routes(sops, facts+extras[:n], question, gold, names, k))
        results['conditions'][f'extra_{n}_k_{k}'] = dict(count)
    print(results)
    (root/'reach.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__=='__main__':
    run()
