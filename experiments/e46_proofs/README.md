We tested blind and reference-guided discovery on 500 pairs of simulated contexts with swapped facts.<br>
All 1,000 blind traces replayed, and even a deliberately wrong hint never changed the certified witness.<br>
Keep reference hints optional during preparation. Require a fresh proof before accepting any example.

## E46 · Can the answer leak into a discovered solution?

The owner asked for both blind discovery and reconstruction with a known
answer, with strict rejection of unexplained steps. The primary check is
whether an incorrect reference can become a certified answer. The
[experiment](run.py) uses existing [E44](../e44_discovery/README.md)
training contexts. It does not fit a policy or measure a trained chatbot.

### Allowed information

1. Start from the four archived rVSS premise circuits and the question.
   Use the E43 projection to give each assertion a local ID. Only explicit
   names and supported positive clauses are allowed. Neither the old
   verdict nor the recorded calls are used.
2. Enumerate [typed calls](../../schemas/tools/proofs.sop) with at most
   one open requirement, five calls per route including termination and
   128 attempted calls per search. Blind discovery uses breadth-first
   order. Guided discovery moves a branch up the queue if its proposed
   subject matches the hint. The hint can neither introduce a subject nor
   supply an argument. This is limited guidance, not full reverse chaining.
3. A proposed actor and object create a requirement. A class membership
   satisfies it directly or through a proved taxonomy path and inheritance.
   Only a confirmed actor–object pair can terminate the trace. The
   hypothesis carries no evidentiary weight. This exercise tests deduction
   and hypothesis checking. It does not induce general rules from examples.
4. [Replay](../../wirevm/tools/proofs.py) the operations and reference IDs
   on a fresh VM. Reject extra parameters, literals, unrelated steps and
   invalid dependencies. Recompute every WordNet edge and run the separate
   SOP inference procedure on **all** premises to check the exact witness
   and unique subject. Both calculations share the reader projection and
   noun graph, so errors in these sources may survive both checks.
5. For the blind run, replace the open subject in the question with the
   proved actor. rVSS reads the resulting declarative sentence. The
   packaged decodeNL must reproduce it and the re-reading must agree.
   Only then read the short reference and test its meaning and that of
   the recomposed sentence against the proof. Repeat discovery with the
   correct and swapped references. Each candidate is replayed without its
   hint. Only the blind traces enter the archive.

In the [first pair](example.json), Diana admires Milo, a honeybee. Lucy
admires Buddy, a porcupine. For “Who admires a mammal?” the trace uses
Lucy's link, Buddy's type and three recorded WordNet edges. It realizes
“Lucy admires a mammal.” The reference is “Lucy.” Swapping the two animal
types gives “Diana admires a mammal.” No prepared reply is retrieved.

### Measurements

| [Discovery](results.json) over 1,000 inputs | Attempted calls | Search only, seconds | Replayed |
|---|---:|---:|---:|
| Blind | 26,000 | 0.3184 | 1,000 |
| Correct hint | 22,000 | 0.3446 | 1,000 |
| Wrong hint | 26,000 | 0.3344 | 1,000 |

The correct hint cut attempted calls by 15.4%. This single CPU run gives no
evidence of a wall-clock speedup. The combined loop took 6.224 seconds
with cached readings, including all three modes, verification, rendering
and removal tests. It excludes startup, original parsing, the subsequent
schema check and packaging. This time cannot estimate preparation of
unrestricted dialogue. Schema validation accepted all 1,000 blind runs.

| Intervention | Result |
|---|---:|
| Wrong hint changes the certified witness | 0/1,000 |
| Swapped reference accepted for the original answer | 0/1,000 |
| Old trace accepted after swapping the animal types | 0/1,000 |
| Answer obtained after dropping the decisive membership, correct hint supplied | 0/1,000 |
| Answer obtained after dropping the decisive relation, correct hint supplied | 0/1,000 |
| Re-read conclusion answers the same question as the short reference | 1,000/1,000 |

The [additional probes](challenges.json) reuse the first world of each
pair. They ask about the exact species of each pet, keeping the original
answer as a hint. All 1,000 direct queries (84 question texts) took three
calls, including 500 where the subject had to change. Giving both pets
the requested species produced 1,000 plausible individual proofs. The
whole-context check rejected every single-subject answer. These probes
are diagnostic variants of the same contexts and are excluded from export.

### Scope and artifacts

The main set has **one** sequence of five operations, 12 argument
patterns and 126 distinct conclusions. The [compressed annotations](https://github.com/ml-circuits-research/sop-llm-dataset/tree/295ae22ff3faa0e0fd28e252101a51a5bc70faa6/dataset/toolVSS/proofs-v1)
join to bindings-v1 on group and branch. Count each context once, keep
each pair in the same split and expose only facts and question to the
policy. [Manifest fingerprints](manifests.json) pin both versions. There
are no new independent conversations here. No weights, chat release or
frozen training mixture changed. Broader evaluation needs unrelated tool
families and real prompts, including requests outside the supported fragment.

### Reproduction

Run from sop-wireVM with the Python dependencies, Node, the E43 WordNet
pack and sibling soplang-nlu, soplang-words-lib and sop-llm-dataset
checkouts. The default working directory for generated data is
../external-data/wirevm/e46. The last command writes or checks the
versioned archive and the local manifest.

```sh
export PYTHONPATH=. SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
export WIREVM_CACHE=../external-data/wirevm/e43/cache
python experiments/e46_proofs/run.py
python experiments/e46_proofs/challenges.py
python experiments/e46_proofs/package_data.py
python -m unittest discover -s tests -p 'test_*.py'
```
