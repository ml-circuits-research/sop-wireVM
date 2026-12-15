# How much of the next movement depends on older dialogue?

We trained toolVSS on 125,643 recorded decisions to choose the next movement from syntax and the last observed service frame.<br>
On test, older text improved paired direction choices by 8.27 points. Typed date and clock evidence improved exact local proposals by 22.37 points.<br>
Keep the projection for research. Too many proposals still have wrong arguments to enable service execution.

[Pre-fit protocol](protocol.md) · [Method and commands](method.md) · [Calendar follow-up](frames.md) · [Paired CSV ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/a5caf819/dataset/toolVSS/DISCOURSE.md#movements-within-a-dialogue-and-canonical-values)

## Subsequent reader comparison

[Crossing spaCy-direct and rVSS](reader-results.md) supports rapid offline preparation with spaCy and verification with the intended deployment reader. The brainVSS reader recovered no additional correct proposals in the small paired comparison against spaCy. The prepared model remains experimental.

## What the movement means

The last recorded operation supplies a local frame. Each subsequent user turn can have no logged operation, lead outside that service, or invoke a specific local method. The model learns to score these choices from scratch. It sees rVSS circuits and public method contracts. A separate binder must ground each parameter of a proposed local method. The training signals are recorded calls and their arguments in the Schema-Guided Dialogue simulator. The [audit](audit.json) verifies identical input projections after discarding dialogue annotations.

This study starts after an operation. A departure signal does not choose the next service. A no-call decision does not produce a response. All decisions use **recorded** previous steps. No external operation is performed, and the scores do not measure naturalness, consent or autonomous completion of a dialogue.

## Orientation and exact proposals

Three fits per text view. All use identical methods and the same full-history binder **after** choosing a direction. The last column is the mean paired change from the trained exchange model to the trained trajectory model, in percentage points with 95% intervals over conversations or disjoint pairs. [Frozen inputs and weights](frozen.json) · [Bindings](bindings.json) · [All outcomes](results.json)

| Population and outcome | Current | Last exchange | Full history | Change |
|---|---:|---:|---:|---:|
| Development, both directions on 118 pairs | 0% | 86.16% | 88.98% | +2.82 [0.56, 5.65] |
| Test, both directions on 246 pairs | 0% | 56.23% | 64.50% | +8.27 [4.34, 12.33] |
| Development, method alone on 2,770 local calls | 68.74% | 92.12% | 93.18% | +1.06 [0.47, 1.66] |
| Test, method alone on 3,678 local calls | 63.78% | 83.79% | 84.88% | +1.10 [0.49, 1.68] |
| Development, complete local calls | 27.98% | 34.31% | 34.60% | +0.29 [−0.05, 0.64] |
| Test, complete local calls | 15.59% | 19.21% | 19.91% | +0.70 [0.31, 1.09] |
| Test, correctly recognized departure on 5,360 changes | 59.22% | 69.70% | 75.20% | +5.50 [4.69, 6.30] |
| Test, local proposal on 24,181 turns without a call | 0.84% | 1.11% | 0.69% | −0.41 [−0.49, −0.33] |

The pairs have identical final text, service and previous method, but different movement labels. A deterministic current-message model cannot pass a pair. When the preceding system message must also match, we found **one pair per split**. This cannot establish how often older memory is indispensable with the entire last exchange fixed. The last exchange accounts for much of the measurable gain. Clearing older state without refitting reduced test pair success from 64.50% to 44.72%, while test local calls including arguments stayed close at 19.91% and 19.98%. These are different abilities.

On 406 training prefixes, [substituting earlier text](invariants.json) changed every recurrent score vector and neither restricted view. Substituting future turns preserved earlier logits exactly. Neither result certifies correctness. A separate [downstream check](results.json) found that blocking consultation of the preceding result on a predicted movement would suppress 30 of 338 unsolicited deliveries on test, while losing 7.67 correct answers and preventing 2.33 wrong or partial ones. Keep read obligations independent of movement.

## Where the call fails

In [the training audit](train-evidence.json), a literal match to every argument was possible within the latest exchange and its logged evidence on 4,939 of 18,871 local calls. A further 7,005 needed earlier evidence. Even checking all earlier values without enforcing their roles left 6,927 calls missing at least one literal. Dates and times were the only missing formats on 5,937 of those. The absent dates represented only 16 distinct days. A fixed calendar lookup would be particularly misleading.

The separate [typed witness test](frame-results.json) leaves all movement decisions fixed. It infers which argument keys use ISO dates and clocks from call logs and adds programmed interpretation of named English months and explicit AM/PM times. It retrains the binder. A supplied reference year is needed for yearless dates. For this simulation both training halves imply 2019. The system does not recover that year from the current message.

| Metric | Development, original → typed | Test, original → typed |
|---|---:|---:|
| All requested arguments available under their roles | 1,293 → 1,951 | 1,184 → 2,225 |
| Correct with the method supplied | 1,038 → 1,544 | 930 → 1,776 |
| Correct with the learned selector | 958.3 → 1,455 | 732.3 → 1,555 |
| Change in complete local calls, points | +17.93 [16.09, 19.77] | +22.37 [20.94, 23.87] |
| Incorrect complete proposals on local calls | 802 → 791 | 1,071 → 1,033.3 |
| Local proposals without a logged call | 106.3 → 114.3 | 167.7 → 178.7 |
| Local proposals on departures | 84 → 93.3 | 203 → 215.7 |
| Incorrect transactional proposals, all turns | 349.7 → 356.7 | 624.3 → 634 |

Counts averaged over three fits. On test, 1,555 correct proposals are 42.28% of required local calls. Across all turns the system would emit an average of 1,427.7 incorrect local proposals, including proposals when no local call was required. The ratio of correct to all emitted proposals is about 52%. Unseen-service exact recovery improved by 23.72 [22.11, 25.36] points.

[Changing the supplied year](frame-bindings.json) leaves the words and logged history untouched. On test an average of 807.3 otherwise exact local proposals changed a selected date by one year. Complete proposals dropped to 714.3. The separate format check covers 365 days and 1,440 minutes without a reader. These interventions identify dependence on an external coordinate frame. They do not demonstrate general calendar reasoning.

The [test loss decomposition](support.json) with typed evidence is exhaustive. At least one canonical value is missing from all candidates in 1,163 cases. Only a different role holds a missing value in another 290. Candidate selection loses 449 with the method supplied. Of 1,776 remaining possibilities the selector recovers a mean 1,555. The largest failure occurs before ranking. A larger movement model cannot reconstruct missing values on this fixed support.

A [post-score crossing](crossed.json) applies the typed binder to all earlier movement decisions. On 2,594 test dialogues containing local calls, complete recorded decision sequences rose from 10.88% with current text to 19.07% with the exchange to 21.15% with full history. The last increase was 2.08 [1.42, 2.74] points. Correct on both matched turns including arguments remained 36.31% with full history. On development, older history increased wrong proposals on local calls by 0.79 [0.39, 1.22] points.

## Portable research model

The [first typed fit](../../models/toolVSS/trajectory.zip) includes the 237,729-parameter selector and the learned binding scorer with the dictionary derived from the training call log. This derivative uses the [same attribution and CC BY-SA 4.0 terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/a5caf819/dataset/toolVSS/DISCOURSE.md). Supply the public schema, reader and observed prefix separately. [Single-step replay](calendar-online.json) matched all 52,056 batched decisions and corresponding proposed arguments. The ZIP is 1,019,209 bytes. Median CPU time per turn on test was 0.45 ms excluding parsing, external work and text delivery. [Original portable replay](online.json).

Use the [offline session](online.py) to inspect proposals. For each user turn pass the preceding system text, its circuit and any recorded operation, then the current user text and circuit. Reset per conversation. An operation returned by the session is a proposal only. This package has no external client. The existing demo and default chat policy have not changed.
