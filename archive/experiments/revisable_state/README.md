# Keeping a dialogue state open to revision

We tested whether a model should be able to revise an initial interpretation when choosing the arguments of an operation.<br>
With identical scores, revision raised exact test operations from 1,718 to 1,773 of 3,678 and reduced incorrect proposals from 1,341 to 1,229.<br>
Keep alternative bindings in toolVSS research. At 59.06% exact among emitted test proposals, this version remains offline.

[Pre-fit protocol](protocol.md) · [Sources](sources.json) · [Training](training.json) · [Fit](fit.json) · [Frozen decisions](frozen.json) · [Paired results](results.json) · [Numeric ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/3f7cc3dc/dataset/toolVSS/DISCOURSE.md#letting-an-assignment-change)

## What a position holds

Each axis is a role in the selected operation. The position keeps a set of possible values on each axis. Each value retains its typed sources, its quoted spans, or both. Repetition contributes multiple witnesses to a single possibility. The empty selection is available on every axis. It defers an operation if the role is compulsory.

The previous [operation choice](../operation_choice/README.md) could add a quote only to an empty coordinate. It fixed every initial assignment and considered one sufficiently confident source per noncategorical field. Here we keep all typed candidates and the eight highest scoring address pairs per noncategorical field. Eight was a fixed compute limit. The pointer sees only positions from the observed prefix, with speaker and syntax from the reader. There is no proposed operation before a first actual service call has established the active frame in evaluation.

[Projection](../../wirevm/tools/revisable_state.py) · [Network](../../wirevm/tools/revision_model.py). A shared network encodes 55 numeric features per possible assignment, including support, competition, chronology, and overlap with other roles. Elementwise maxima across values and across roles summarize the local and operation-wide alternatives. Shared scoring gives the same decisions under a reordering of these sets. Ties leave a coordinate open. No feature contains the literal answer, a service identifier or a role name. Upstream retrieval uses public role descriptions and the observed words.

All 50,623 **training** operations supply a method and their logged arguments. They yield 208,461 role decisions, including 161,645 supplied values. Of those values, 133,728 were available from at least one source. For 31,069 operations the available values covered every supplied field. The [contract audit](history.json) found 18 training calls missing one compulsory argument each. They remain in training with that role labeled empty. All development and test calls supplied the required roles. Missing evidence and an intentionally omitted field both train the empty choice. This leaves a real ambiguity about why an operation should be withheld. Every training dialogue gets source and typed predictions fitted on the other half of train. The reader for offline training was spaCy-direct, with the corrected clock reading for the pointer. Evaluation used rVSS. There were no manually labeled examples or pretrained language models used to choose actions.

The new network has 20,289 parameters. Twelve passes on the GB10 took 14.26 seconds for this network alone, excluding the reader, pointer, binder, preparation and evaluation. The [archive](../../models/toolVSS/revisable-state.zip) contains this network and the 2,305,731-parameter address model. It occupies 8,630,430 bytes and uses the [shared base](../../models/toolVSS/trajectory-transfer.zip) of 1,019,211 bytes. The reader is separate. [Checksums and attribution](distribution.json). These are research weights. No service or browser integration is enabled.

## Comparison on recorded prefixes

The initial interpretation comes from the typed binder at the current step. Locked keeps every value that it selected. Free can replace it or leave that role empty. Both use **the same trained network on the same input**. The constraint is applied only at final selection. Previous is the unfiltered whole-operation scorer. All three reuse the same predicted movements. No confidence cutoff is applied to these rows.

| Population and policy | Exact option available | Exact local proposals | Incorrect proposals | Of which transactional | Exact sequences |
|---|---:|---:|---:|---:|---:|
| Development, previous | 1,485 | 1,478 | 979 | 406 | 555 |
| Development, locked | 1,676 | 1,539 | 909 | 343 | 589 |
| Development, free | 1,998 | 1,723 | 690 | 202 | 680 |
| Test, previous | 1,662 | 1,649 | 1,402 | 736 | 592 |
| Test, locked | 1,931 | 1,718 | 1,341 | 699 | 624 |
| Test, free | 2,272 | 1,773 | 1,229 | 612 | 640 |

Exact recovery is over 2,770 development and 3,678 test local operations. Errors count all 18,837 and 33,219 eligible decisions respectively. Sequence counts require every local operation to be exact and every other movement to match the recorded direction in 1,883 and 2,594 dialogues containing a local operation. The experiment supplies previous replies, calls and results from the archive at each step. It tests neither autonomous conversation nor generation of an answer.

The table below gives free minus locked, in percentage points. The 95% paired intervals resample whole conversations 10,000 times for a single fit. Both populations have been studied before.

| Measure | Development | Test |
|---|---:|---:|
| Exact local recovery | +6.64 [5.64, 7.67] | +1.50 [0.79, 2.21] |
| Exact local recovery on unseen service names | +3.69 [2.53, 4.89] | +1.92 [1.09, 2.75] |
| Incorrect proposals over all decisions | −1.16 [−1.32, −1.01] | −0.34 [−0.42, −0.26] |
| Exact minus incorrect over all decisions | +2.14 [1.84, 2.45] | +0.50 [0.35, 0.65] |
| Exact sequences | +4.83 [3.75, 5.95] | +0.62 [0.00, 1.23] |

Revision gained 113 exact test calls and lost 58. Replacing without dropping gained 101 and lost 19. Dropping without replacing gained 12 and lost 38. The other loss involved both. Of 144 previously wrong proposals that disappeared, 31 were withheld and 113 became correct. Another 32 errors appeared. The reduction in errors thus includes real corrections. The sequence interval touches zero.

## Two checks after scoring

**[Across domains](transfer.json).** Test recovery improved in ten domains, tied in three and fell in four among the 17 with a local operation. Removing the strongest contributor, Services, leaves 1,168 versus 1,140 exact calls over 2,995, a difference of +0.93 points [0.20, 1.66]. On development, removing Music leaves +3.62 points. These exclusions were chosen after seeing the numbers. Absolute quality varies sharply. Test had zero exact operations on the 55 local payment calls. In the unseen-service test subset, free got 1,523 of 2,919 and locked got 1,467. On familiar services free got 250 of 759 and locked got 251. Unseen service names may share domains and roles with training.

**[Actual changes over time](history.json).** Revising a proposed interpretation of the current prefix differs from changing the value of a previous recorded call. Compare a supplied field with the last earlier operation in the same service that supplied that field. Of 1,028 test calls where at least one such value changed, exact recovery rose from 489 to 504. On 1,739 calls with unchanged shared values it rose from 600 to 610. On 911 calls with no shared field it rose from 629 to 659. Only 15 of the net 55 additional exact calls belong to the first group. A change may also reflect a new objective. This is association, with no demonstration of how the model would respond to a deliberate correction.

## Remaining limits

Among 3,678 local targets the fixed movement misses 602. On the 3,076 correct movements there are still 804 without a full set of accessible values. The model then misses 499 of the 2,272 reachable targets. Of the 3,002 proposals made on all test decisions, 1,229 disagree with the log, including 612 transactional proposals. The large remaining costs are evidence availability, selection among reachable options and movement. An automatic abstention policy would require separate measurement. No external action was performed.

## Reproduction

After the [operation choice](../operation_choice/README.md) preparation, run from the repository root. The last two commands only need committed weights and numeric ledgers with their manifests. The dataset repository is a sibling of this repository.

```bash
source experiments/revisable_state/env.sh
CUDA_VISIBLE_DEVICES=0 python "$R/evidence.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$B/direct-cache" python "$R/states.py"
CUDA_VISIBLE_DEVICES=0 python "$R/learn_state.py" train
CUDA_VISIBLE_DEVICES=0 python "$R/learn_state.py" freeze
python "$R/evaluate.py"
python "$R/transfer.py"
python "$R/history.py"
python "$R/distribution.py"
python "$R/distribution.py" --verify
python "$R/evaluate.py" --verify
```
