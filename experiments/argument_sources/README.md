# Can toolVSS reach the operation it can now repair?

We kept the models fixed and tested additional evidence for empty arguments on a recorded dialogue path.<br>
The new evidence recovered 341 more local operations on test. Starting from the opening message, only 10 of those gains were reached and 9 more call paths finished.<br>
Keep the evidence mechanism in research. Measure the first disagreement from the opening alongside every conditional score. Prioritize missing arguments at entry.

[Local protocol](protocol.md) · [Frozen decisions](frozen.json) · [Scorecard](results.json) · [Path protocol](path.md) · [Path scores](path.json) · [Where the gains went](reach.json) · [First failures](opening.json) · [Numeric ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/848c3d86/dataset/toolVSS/DISCOURSE.md#argument-sources-and-the-first-disagreement)

## Two views of the same intervention

For the local measurement the service is already active. Each turn receives the recorded history. Every local operation must match in method, timing and the entire argument dictionary, including optional fields. Wrong means a complete proposal in conflict with the log, including proposals when the speaker should stay or leave. The sequence measure checks every local call and every other movement in dialogues containing a local call. A departure only needs the correct direction in this measure.

For the path measurement a [policy](../../wirevm/tools/operation_path.py) chooses the first operation from the full catalog. It also chooses the destination on departure. A matching proposal receives the recorded result. The next prefix contains the policy's own proposal. At the first difference the replay ends, including an omitted or extra call. Both policies use the same published anticipation model on entry and departure. Only the local branch changes. Historical messages from both speakers, including system confirmations, remain available up to the divergence. A different plausible path cannot earn credit in this test. The environment supplies no counterfactual response. No external service runs.

| Test outcome | Revisable | Joint | Difference in percentage points, paired 95% interval |
|---|---:|---:|---:|
| Exact local calls / 3,678 | 1,773 | 2,114 | +9.27 [8.35, 10.22] |
| Wrong proposals / 33,219 decisions | 1,229 | 1,095 | −0.40 [−0.48, −0.33] |
| Exact post-entry sequences / 2,594 | 640 | 817 | +6.82 [5.86, 7.81] |
| Exact paths from opening / 4,201 | 296 | 305 | +0.21 [0.10, 0.36] |
| Same 2,594 dialogues scored from opening | 93 | 102 | +0.35 [0.15, 0.58] |
| Paths with at least two calls / 3,577 | 113 | 122 | +0.25 [0.11, 0.42] |

On development, exact local calls rose from 1,723 to 1,774 of 2,770. Wrong proposals **rose** from 690 to 697 over 18,837 decisions. Exact conditional sequences rose from 680 to 719 of 1,883. Paths from opening stayed at 125 of 2,482. Intervals use 10,000 paired resamples of whole dialogues for one fixed set of weights. Both populations were already examined, including the reviewer's test field list. These intervals describe sampling variation and cannot correct for test reuse.

**The path explains the difference.** Of the 341 new local successes, 254 occur after an initial failure and 77 after a later one. Ten survive. On development none of the 51 gains are reached. Exact entry on test stays at 1,026 of 4,201. The [entry diagnostic](opening.json) assigns the first obstacle once. There were 55 premature proposals, 766 wrong methods, 393 waits with the correct method, 1,839 missing candidate sets and 122 selection errors. For 212 of the 254 blocked gains at entry the model had the right method and timing but lacked at least one argument. Among those 212, the only missing values coincided with declared defaults in 49 cases, non-default Booleans in 26 and calendar days in 32. These are opportunities. The correct value and the need to supply it remain unknown to the policy.

The [earlier entry audit](../first_operation/bottleneck.json) inspected the first call even if a premature proposal had occurred. Here the earlier mistake takes precedence. Opening attribution uses test only, where the portable catalog and the archived predictions match on every decision.

## What changed inside the local interpreter

The [source tool](../../wirevm/tools/argument_sources.py) adds witnesses to empty roles on transactional proposals after an observed acceptance. The earlier selector, typed interpretation, address model and revision scores stay fixed. We verified identical movement on every eligible step and identical earlier assignments for all 2,713 development and 3,535 test method choices. The additional mechanism uses [English cue data](../../worlds/dialogue/argument-language.csv), public contract terms, reader literals and the text in the current episode. It uses no service-specific table of target answers. The source policy is programmed. There was no training.

| Source used on test | Assignments | Correct value and method | Additional exact calls |
|---|---:|---:|---:|
| Reply to a question about a Boolean | 48 | 48 | 47 |
| Accepting a statement with a Boolean | 186 | 183 | 175 |
| Declared Boolean default with no detected mention | 53 | 49 | 49 |
| Declared default quoted in the summary | 27 | 24 | 24 |
| Explicit quantity and unit | 64 | 64 | 46 |

Accepting a negative proposition preserves its negative value. Refusing a summary does not identify the disputed field. The current tool uses lexical heuristics for the relevant field and polarity. Negation scope, indirect references, partial agreement and omitted details remain sources of errors. The existing dialog.issue mechanism is for disambiguating alternatives. The new mechanism interprets observed pairs locally and does not add a general issue tracker.

**Historical confirmation is a strong cue.** For each gained call we removed the last system turn and user response, holding the selected method fixed for diagnosis. Of the 341 newly correct values, the original model had selected only one that early. Earlier question and answer evidence supported 113, a declared default matched 132 and user quantities matched 46. The union of those probes and the earlier grid covered 292. No probe recovered the other 49. This does not establish that the system could compose its own accurate confirmation. [Control](prior.json)

**Errors still matter.** The intervention removed 149 incorrect proposals and introduced 15. Wrong transactional proposals fell from 612 to 478. Even a correct new argument can allow a proposal whose other arguments are wrong. This explains all 13 new hotel errors on test and 17 on development. Two domains, Buses and RentalCars, supply 270 of the 341 gains. On the test local operations the remaining 1,564 failures divide into 602 movement errors, 474 without a complete set of correct values among the options and 488 missed choices with accessible evidence.

**Answer delivery.** The candidate combines the [linked model with isolated training signals](../effects/provenance-results.md), including Boolean echo supervision and source-preserving separators, with the revisable interpreter. Only a stay can read the last result. We ran this branch using its original evaluation half, disjoint from the local demonstrations. On 1,663 test requests, routing reduced verified correct replies from 1,097 to 1,091 and left 255 wrong or partial. On 4,866 turns without a request, unsolicited deliveries fell from 338 to 309. These figures compare standalone delivery with routing. The arguments intervention leaves movements fixed. Delivery cannot change a proposal already made. The path replay uses recorded utterances and does not feed generated replies back into the environment. [Execution checks](deliveries.json)

## Where the original top fifteen missing values appear

The [old audit](../trajectory/reader-audit.json) counts missing field occurrences. Several can affect one operation. We reproduced its entire field histogram. In 1,453 of 3,678 calls at least one value was missing under its required role, and in 1,163 one was absent from all prior typed roles. With the correct method supplied to inspect the current grid **before the new intervention**, the corresponding counts are 973 and 924. The scopes differ. The newer grid includes quoted spans and is restricted to the method's roles. Of 3,076 actual correct method choices, 804 lacked some necessary evidence. [Test](test.json) · [Development](dev.json)

The last six columns are **overlapping** detections among the old misses. Reply means a matching Boolean answer to a detected direct question. Confirmation includes a matching accepted Boolean statement or an immediately preceding text with an agreement or confirmation cue and a matching value. A previous result may contain a matching value in an unrelated row. The word-number probe accepts cardinals below 100. Literal matching ignores case and punctuation and recognizes explicit clock times and dates. Defaults require exact equality and exclude dontcare. Unlocated means no detected source or Boolean mention. It provides no proof that the user should be asked again.

| Role | Old | Current | Reply | Confirmation | Default | Word number | Prior result | Unlocated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| add_insurance | 199 | 199 | 52 | 122 | 0 | 0 | 0 | 2 |
| additional_luggage | 143 | 143 | 0 | 77 | 119 | 0 | 0 | 1 |
| new_alarm_time | 113 | 0 | 0 | 113 | 0 | 0 | 10 | 0 |
| new_alarm_name | 106 | 73 | 0 | 106 | 32 | 0 | 0 | 0 |
| date | 85 | 85 | 0 | 0 | 0 | 0 | 15 | 70 |
| stay_length | 85 | 45 | 0 | 79 | 0 | 52 | 0 | 0 |
| movie_name | 70 | 15 | 0 | 35 | 0 | 0 | 67 | 0 |
| title | 68 | 10 | 0 | 67 | 0 | 0 | 68 | 0 |
| receiver | 55 | 5 | 0 | 54 | 0 | 0 | 0 | 0 |
| place_name | 53 | 6 | 0 | 45 | 0 | 0 | 53 | 0 |
| journey_start_time | 53 | 0 | 0 | 47 | 0 | 0 | 53 | 0 |
| show_time | 51 | 0 | 0 | 46 | 0 | 0 | 0 | 0 |
| amount | 51 | 0 | 0 | 51 | 0 | 7 | 0 | 0 |
| genre | 43 | 36 | 0 | 0 | 0 | 0 | 9 | 28 |
| therapist_name | 39 | 1 | 0 | 33 | 0 | 0 | 39 | 0 |

[Full counts and mutually exclusive attribution order](sources.json). The fifteen fields account for 1,214 old omissions, including 875 confirmation matches. A remaining 101 have no detected source. Examples include relative dates with an unknown reference day. A value can also be present in a prior parameter, elsewhere in user or system text, or mentioned with unclear polarity. These diagnostics inspect expected values only for scoring.

## Reproduction

Use the [revisable state environment and prepared archive](../revisable_state/README.md#reproduction), the [observation environment](../effects/README.md), and the [first-operation preparation](../first_operation/README.md). The two verification commands need the committed ledgers in the sibling dataset checkout and the Python dependencies. Run from the repository root.

```bash
source experiments/argument_sources/env.sh
python "$AUDIT/scorecard.py" --verify
python "$AUDIT/path.py" --verify
python "$AUDIT/reach.py"
```

For a full replay with the external reader cache and archived predictions, run the following in order. Argument selection and the evaluation path use the CPU. The last diagnostic also reads the previously frozen first-operation grids.

```bash
source experiments/argument_sources/env.sh
python "$AUDIT/menu_audit.py"
python "$AUDIT/locate.py"
python "$AUDIT/freeze.py"
(source experiments/effects/env.sh && python "$AUDIT/deliver.py")
python "$AUDIT/scorecard.py"
python "$AUDIT/prior.py"
python "$AUDIT/path.py"
python "$AUDIT/reach.py"
python "$AUDIT/opening.py"
python -m unittest discover -s tests -p 'test_*.py'
```
