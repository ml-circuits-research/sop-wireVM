# Catalogue for independent review

**[Review the public pair at ce85e76758bfaa5d](../world_context/results/review-ce85e76758bfaa5d.csv)**. This table checks the archive hashes of toolVSS roles and wireVSS steps against the published manifest. It joins 281 overlapping rows including the total, named use cases, operations and individual argument values. They are not 281 independent tasks. Read `question` and `observable` together. The latter defines a measurable proxy. For example, two report calls do not establish that the user asked two questions.

* `base_requests` counts supervised rows before weighting. `base_texts` folds whitespace and case. `base_worlds` counts distinct worlds in that source. `no_base` flags absence there, even when examples were later added. 12 such rows have nonzero exposure in the wireVSS continuation.
* Presentations count repeated exposures through the selected epoch. toolVSS has five full weighted passes. wireVSS has four plus the 89,893-slot steps continuation. `wireVSS_extra` is part of the total. `long` counts a request only when its input world has at least ten previous committed user turns AND more than 100 visible state wires. Both public models predate the new language modules.
* Dev, ordinary test and supplements have separate denominators. Blank percentages mean no cases. `no_eval` means none of those splits contains an example. The ordinary test has zero long rows. Use the [separate two-part diagnostic](../world_context/results/joint-development.csv) for questions on larger boards. It starts with a correct world and checks both delivered answers. Do not add those rows to the autonomous scores.
* Rebuild the weighted [base exposures](../world_context/results/base-exposure.csv) using `python -B experiments/world_context/role_review.py --public-counts` in the role training environment. Run `python -B experiments/world_context/current_review.py` with the matching nlu-demo checkout (915f6d1) to assemble the review from the committed tables and verify both archives. The first command requires the local training arrays. The second does not.

**[Historical pair at release 0603b0aac9ef98fc](../world_context/results/review-public.csv)**. Filter by case for the two side-by-side results or by model for one row per case. That release used wireVSS steps and toolVSS growth. Each row includes the actual archive hash. Use base_requests for available supervised rows before sampling, slots for exposure in that continuation, both for requests with ten or more committed earlier exchanges and over 100 state wires. Read blank percentages as no evaluation examples. The histories in the two arms differ. Do not add the rows together. For changes within a model consult [development](../world_context/results/cases-growth-dev.csv) and [test](../world_context/results/cases-growth-test.csv).

**[Single review table for the steps trial](../world_context/results/review.csv)**. Each of the 281 rows joins the original train count to actual training exposure and separate autonomous results on development, the common test and the supplemental test. The two columns for each model count successes and their percentage. Blank percentages indicate an absent evaluation split. The wireVSS column is the model deployed in release cb9001d9fe9d6f71. The toolVSS column is its experimental counterpart. Public toolVSS still uses the earlier one-hop model.

* Read `slots` as training presentations in this partial continuation. `distinct_text` folds case and whitespace. `source_sessions` counts distinct source and session pairs even when there are multiple recipes for the same session. `ten_prior` and `over_100` refer to state before reading the current request. `both` counts their intersection. `facts_and_nodes` requires a claim and a diagram node. `recall_gap` requires a report about a known fact at least two turns old. It excludes other ways of recalling information.
* The long histories prepend verified fact introductions. A change of domain after an unrelated history can therefore raise the switch count. Question counts use reader clauses. A request in a row is a match for an observable condition, without a guarantee that its annotation meets the review question. Check at least one counterexample as well as one success. Look for wrong targets, missed subrequests and changes to unrelated state.
* Start with `ambiguous`, `correct-pronoun`, `joint` and `two-reports`. The ordinary test has no joint long cases or two-report cases. Use the separate [controlled probes](../world_context/results/probes.csv) and [multipart tests](../world_context/results/multipart-test.csv) for those gaps. Never merge these denominators.

Start with [one row per use case](results/matrix.csv), then [the operational definitions](cases.csv) and [detail by split](results/coverage.csv). The [ordered programs](results/programs.csv) count requests once, including different orders. [Sources](results/sources.csv) and [fingerprints](results/manifest.json) identify the inputs. No weights are scored here.

Compare the same request IDs before and after supervising 1,068 earlier turns in [development](../world_context/results/cases-steps-dev.csv) and [ordinary and supplemental tests](../world_context/results/cases-steps-test.csv). The earlier comparison from the parent checkpoint to retained is in [development](../world_context/results/cases-dev.csv) and [test](../world_context/results/cases-test.csv). See the [comparison protocol](../world_context/README.md) for checkpoints, gains and regressions. The held-out scores are for reporting only.

## From available examples to actual training

[All 95 tools in one table](../world_context/results/exposure.csv) joins the original data, three supplements and the last paired training continuation. Each row counts supervised user requests containing the named operation. One request can contribute to several rows. Repeated calls in one request count once. Do not sum across operations.

* `pilot_menu` indicates which 66 operations the small models could choose. The remaining 29 belong to the expanded menu.
* `base_*` columns are the original counts in the matrix. `base_supplement` is a separate **test** partition. `base_simulation` counts the four open cohorts separately. `new_*` columns cover only bulk, questions and multipart. Train and development are separate. Spelling and intent can repeat across examples.
* `base_replayed_long` counts compatible contexts from the common training overlay, before the pilot sample. `retained_slots` counts actual optimizer presentations in the retained continuation for each architecture. `retained_long` is the subset with at least ten earlier committed requests and over 100 public world wires before reading the next request. `of_which_multipart_long` isolates repeated multipart requests in that subset. These are presentations including repetition, not unique intentions. Only 436 underlying multipart targets supply the 4,990 multipart slots.
* `steps_slots` counts the second continuation. Each operation loses `short_replaced` slots and gains `earlier_turns`. Only three operations occur in the 1,068 new training targets. They contain 848 frame-set, 220 draw-node and 148 frame-link exposures, with overlap. All long contexts are unchanged (`steps_long`). Check what decreased before attributing differences to training on prior turns.
* [Reproduction](../world_context/README.md) binds those counts to the original split, assignment and label digests, replacement quotas, and the actual mapping digest in both training logs. The code rejects evaluation rows and checks counts against the published base matrix.

## Supplemental data for the next round

Review [per scenario](results/extended.csv), [all 95 operations](results/operations.csv), [source digests and exclusions](results/extended.json) and [reader or effect failures](results/excluded.csv). Rebuild with `python -m experiments.use_cases.extensions` from the repository root, then `python -m unittest experiments.use_cases.test_extensions`. Requires the sibling sop-llm-dataset repository. The loader checks uncompressed shards, schema and menu, split isolation, session continuity and template IDs. Full effect replay instructions are in [bulk](../bulk/training/), [questions](../questions/training/) and [multipart](../multipart/).

A row counts **supervised user requests**, never repeated calls or context-only introductions. Each operation gets one count per request in these three supplements only. This table is separate from the original corpus below. A zero on a base operation here can coexist with coverage in the original corpus. The menu with 95 operations is available to apiLLM. Only the multipart supplement is eligible for the 66-operation model pilot. The other two have no weight in that training.

* Cases follow the generators' named families. Check the sample utterance against the expected effect in its source module. Program diversity counts ordered operations without arguments. Worlds count distinct serialized pre-state digests. Same text counts exact repeats from training within the same row. Shared templates can still underlie different surface text.
* A whole question scenario includes the interruptions. The four after-detour rows count **only the first target after the gap**, one per session. A zero gap means immediate follow-up. Some scenarios cancel or declare a stale target, so this is not a count of successful resumptions.
* The three supplements have 3,892 train targets, 484 dev and 486 test. All 29 additional operations have examples in all three partitions. Nine of them have only 24 train requests and 3 test requests each. The four multi-part returns to simulated conversations have no corresponding test in the module. This is coverage of generated plans, not evidence of generalization.

## What a row means

Each manually reviewed question in cases.csv has a stable id, an area, and a machine-readable condition on the **reference** actions, reader or prior state. Terms separated by spaces are required together. A vertical bar gives alternatives. A suffix *2 means at least two calls. @ denotes a public constant actually bound to an argument. The remaining derived predicates are in markers() in catalog.py. A fan requires distinct endpoints. A chain needs three consecutive arrow operations in order through four distinct nodes. A detour includes unscored context turns. “Return” means a domain pattern A–B–A, a weak proxy for a topic. “Compound” covers multiple writes or reports or catalogue replies in combination, edits mixed with non-drawing calls, multiple new nodes or multiple arrows. “Questions” uses interrogative clauses from the reader. It can miss or split questions.

The matrix then includes the static values, fields, kinds, choices and operations in the released menu even if never used. Cases overlap. Never sum the case counts. A zero means no matching program or observable, even if a user asked for it in free text. The older-of-two and stale-issue cases cannot be identified by the 66-operation profile. Their zeros mean **unsupported in this representation**. Review them again with a new profile. The list is open to changes. Add the desired outcome, then a condition and a positive and negative regression before counting it. A count alone does not demonstrate either valid annotation or good generalization.

## Data and interpretation

* Train and dev are exactly the supervised rows in the published 66-operation typed arrays before weighting. Entire sessions containing the reserved hobby field or group kind are excluded as in the trainer. Distinguish these intentional holdouts from missing coverage. The common test keeps these cases. Supplemental test rows are separate. The 240 scripted 12-turn sessions and private owner messages are outside these splits.
* Simulation is an independent candidate pool. This snapshot covers open-first through open-fourth, after actual replay and admission by the executor. None is part of the base training counts. These are **not** human quality labels. Other cohorts are left out until replayed and versioned. Retain incomplete and failed traces as diagnostics outside targets.
* A request ends at one STOP. Earlier context still advances the session. Repetitions from sampling do not increase coverage. Normalized text folds case and collapses whitespace. A source session is a (source, session) key, shared by variants. An example locator identifies a source family and turn. Several variations can share it. Distinct worlds use SHA-256 over the exact ordered per-wire structural features before the first call, including prior role wires and excluding current literals, syntax and static catalogue. This representation distinguishes physical order, IDs, times and layout differences. It does not count semantic diversity directly.
* The columns previous_10 and world_over_100 are marginals. Both requires ten previous committed exchanges and strictly more than 100 public world wires before the request. The simulator has the same clock convention. Inputs are never shortened. Seen counts are row counts against normalized training texts or the exact pair with an encoded world. They are not training-set self-overlaps.
* scenario_lower_bound counts only talk-* and studio-* sources with complete scenario checks in the separate [semantic audit](../editor/circuits/semantic-check.json). It intentionally omits partially covered sources. Compare this minimum to the total. Replay alone checks contract legality, not whether a program covers the entire intent. No label is changed by this measurement.
* To review a cell, inspect examples from different source sessions and different worlds. First write down the expected changes, prohibited side effects and required answers from the request and visible state. Then inspect the program, actual receipts, sources and final world. A correct answer to only the first question is incomplete. Keep decisions and alternative valid programs separate from the original references. Never turn development or test cases into training rows.

## Rebuild

Use the [comparison prerequisites](../compare/README.md) including the typed arrays and the released runtime, and the [frozen simulation inputs](../augmentation/README.md). The test replay loads the same menu and reader library as the API diagnostic. Run at repository root.

```sh
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round"
U=experiments/use_cases
C="$R/coverage"
mkdir -p "$C"
export PYTHONPATH="experiments/compare:experiments/editor:experiments/augmentation:experiments/references:$PYTHONPATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
python -B "$U/test_cache.py" "$C/test.jsonl"
python -B "$U/training_cache.py" "$C"
for name in open-first open-second open-third open-fourth
do
  python -B "$U/training_cache.py" "$C" "$R/augmentation/$name"
done
python -B "$U/catalog.py" "$C" "$U/results" open-first open-second open-third open-fourth
python -B "$U/test_catalog.py"
```

The local caches are disposable. Train/dev join the verified array stream to the manifest order and check clock, module, partition and STOP boundaries. The test recomputes the original and translated programs in JS, checks world, SVG, response and every target, then builds its index. The test cache file contains the test utterances and targets and is never fed to a learner. Compare catalogue revisions with fixed denominators and read the source manifests before attributing any change to the model.
