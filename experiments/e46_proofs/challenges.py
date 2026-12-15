"""Counterfactual tests, never exported as new training examples."""
from collections import Counter
import json
from run import ROOT, rows, inputs
from wirevm import Refused
from wirevm.corpus import multiline
from wirevm.reading import Readings
from wirevm.tools.answer_match import meaning
from wirevm.tools.ontology import Inference, OutsideFragment, Ambiguous
from wirevm.tools.proofs import start, discover, certify


def variants(row, twin):
    # E44 keeps the two actor links and order fixed. Only the two species are swapped.
    # Ask for the literal species of EACH pet. The correct actor may differ from the
    # original, which is deliberately supplied as the hint on both trials.
    verb = row['prompt'].split()[1]
    actors = {row[k][:-1].split()[2]:row[k].split()[0] for k in 'abcd'
              if row[k].split()[1]==verb}
    for k in 'abcd':
        if row[k]!=twin[k]:
            pet, category = row[k][:-1].split(' is ')
            yield f'Who {verb} {category}?', actors[pet], k


def run():
    data = list(rows())
    reader = Readings('rvss')
    engine = Inference()
    pairs = list(zip(data[::2],data[1::2]))
    prompts = sorted({q for r,t in pairs for q,_,_ in variants(r,t)})
    questions = dict(zip(prompts,reader.read(prompts,jobs=4,chunk=64)))
    results = Counter()
    errors = Counter()
    for row,twin in pairs:
        facts, original = inputs(row)
        hint = meaning(multiline(row['output']),engine.words)
        for q,actor,k in variants(row,twin):
            results['changed_question']+=1
            try:
                vm = start(engine,facts,questions[q])
                m,_,status = discover(vm,hint)
                if not m:
                    errors[status]+=1
                    continue
                v,_ = certify(engine,facts,questions[q],m.trace)
            except (Refused, OutsideFragment, Ambiguous) as exc:
                errors[type(exc).__name__]+=1
                continue
            if v.wmem[v.answer_wire].get('subject')!=actor:
                results['incorrect']+=1
            else:
                results['correct']+=1
                results['correct_over_wrong_hint']+=int(hint!=actor)
                results['direct_three_calls']+=int(len(m.trace)==3)
            # Both pets now have the exact class demanded by the changed question.
            # Each has an individual proof. The whole context must veto either choice.
            j, = [i for i in 'abcd' if row[i]!=twin[i] and i!=k]
            two = facts.copy()
            two['abcd'.index(j)] = multiline(twin[j+'_sop'])
            proposal,_,_ = discover(start(engine,two,questions[q]),hint)
            if proposal:
                results['ambiguous_with_proposal']+=1
                try:
                    certify(engine,two,questions[q],proposal.trace)
                except Refused as exc:
                    if 'ambiguous' not in str(exc):
                        raise
                    results['ambiguous_refused']+=1
                else:
                    results['ambiguous_accepted']+=1
    report = dict(pairs=len(pairs),distinct_questions=len(prompts),results=results,errors=errors)
    print(report)
    (ROOT/'challenges.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
