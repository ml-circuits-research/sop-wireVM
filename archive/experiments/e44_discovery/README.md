We called the inference tool during preparation, withholding reference answers until validation.<br>
It reproduced 1,000 controlled bindings. WordNet paths also supported 140 existing ConceptNet responses.<br>
Keep the two outputs separate. Calling a tool successfully leaves the choice of when to call it untested.

## E44 · Does deduction increase answer coverage?

[Data snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/tree/32409d8befc6e9fb4a8f1af441cbb967df2bcf52/dataset/toolVSS)
and [manifest fingerprints](manifests.json). Neither module changes toolVSS v1.
The [engine and ontology](../e43_inference/README.md) are shared.

### Recorded training prompts

[Discovery](descriptions.py) processes the training split of commons-isa-v1.
For each prompt the reader's about relation proposes a topic. For a unique
sense we enumerate its ancestor paths before revealing the reference. A
complete simple classification must match a single proposed pair of senses.
A parent word may have several meanings when only one fits the path. Check
every source edge and replay the transitive proof with SOP rules. Cache
identical paths. The 1,944 source rows contain three phrasings per assertion.

| [Measured outcome](descriptions.json) | Rows | Distinct sense pairs |
|---|---:|---:|
| Direct edge | 48 | 16 |
| Additional multi-edge proof | 92 | 31 |
| No accepted proof | 1,804 | — |

The timing of 0.1894 seconds covers matching and proof checks on cached
circuits with the graph loaded. There were 31 distinct rule engine queries.
The unmatched reasons were ambiguous sense (858), unresolved or ineligible
class (469), no unique full match (421) and unsupported prompt (56).
A lack of evidence does not imply the response is false. Review files
in the external work directory contain source IDs by reason. A reviewer
can propose a sense, missing construction or independent source. Recheck
every proposed change through execution. No review suggestion is a label.

These are semantic evidence records, not executable response traces.
Some source sentences have grammatical issues. Nothing here validates
conversational style or demonstrates independent truth beyond the graph.

### Controlled execution

[Preparation](bindings.py) constructs 500 pairs. A pair has four facts,
two named individuals, two named animals and one question. Swapping the
animals' types must switch the answer while leaving the question unchanged.
The types come from 28 selected animal terms. The expected answer uses
inverse hyponym edges in the pinned source. The tool sees only the reader
circuits and the compact forward graph. E43 test leaf labels are excluded.
The same ontology underlies the reference and the tool.

The experiment explicitly proposes tool.deduce on the question's final
nominal, then halts on the structured verdict. We require a unique supported
binding, a proof, and a certified surface from the E42 bank or decodeNL.
Realization happens after the VM halt. Keep both members or reject both.
There are nine question strings and one call pattern. This measures an
available operation. No learned selection, end-to-end dialogue, or discovery
of an arbitrary program was evaluated.

| [Preparation](bindings.json) on the local machine | Seconds |
|---|---:|
| Load engine, reader, bundle and prepare cases | 0.820 |
| Read distinct inputs in batches with rVSS, including cache hits | 5.709 |
| Execute the 1,000 VM deductions | 2.441 |
| Compare bindings and check cached outputs | 0.001 |

[Replay](replay.json) on fresh VMs confirmed all 1,000 proof fingerprints,
bindings, realized outputs and schema checks. With graph edges disabled,
all 1,000 became unknown. Both branches changed correctly in all 500 pairs.
Replay with the control and rereading took 14.64 seconds before native
schema checking. This is a separate timing from initial preparation.

## Reproduce

Use the environment and WordNet archive in [E43](../e43_inference/README.md).
Clone sop-llm-dataset alongside the code. For exact proof fingerprints
use soplang-words-lib commit 5384940e54533b8920367fd6bd244c751d76087c.
The first command writes evidence and failure IDs, the second writes
simulations, the third checks saved calls, and the last packages the
two checked CSVs. The packager refuses a different payload at a versioned path.

```sh
export WORDNET31_ZIP="$src"
python experiments/e44_discovery/descriptions.py
python experiments/e44_discovery/bindings.py
python experiments/e44_discovery/replay.py
python experiments/e44_discovery/package_data.py
```
