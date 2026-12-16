# Can the agent use its own question to interpret the reply?

We changed the proposed argument values after a question, keeping the action selector and the historical replay rules fixed.<br>
Both learned variants finished 724 of 3,013 test paths with an intervention. The variant using question addresses made 19 more wrong proposals than its paired control.<br>
Keep the earlier policy. More exact operations became available, but almost all attainable longer paths diverged at the opening.

[Supply protocol](route_supply.md) · [Bounds](route_supply.json) · [Comparison protocol](reply_binding.md) · [Tool](../../wirevm/tools/reply_binding.py) · [Training records](reply-training.json) · [Fits](reply-fit.json) · [Independent replay](reply-replay.json) · [Scores](reply-results.json) · [First discrepancies](reply-obstacles.json) · [Published ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/d1be7b01/dataset/toolVSS/DISCOURSE.md#missing-interventions-and-evidence-in-replies)

## Which interventions would unlock a route?

Among the 1,254 test paths with at least two interventions, the first unavailable action with perfect selection was a plain question in 88, a question with examples in 193, a confirmation in 307 and the first operation in 516. Exactly 150 paths were attainable. The private checker then followed the demonstrations beyond the first missing action, still suppressing system language and using the same three nominations. Among the 588 paths initially missing a question or confirmation, just **52** had a matching final proposal with the historical prefix restored, including the requirement to match the last draft. These are 10, 35 and 7 in the three intervention groups. On development only 34 of 300 had such a proposal.

Each row below changes one source of information from the original menu and gives the checker perfect selection throughout. Rows do not add up. The examples test counts exact ordered values contained in public field options or observed at the same service and field during training. Recombination allows different assignments in the existing role grids, including omission of optional extras. Observations include syntax-supported token spans and number, date or time conversions. The public ceiling adds enumerations and declared defaults. All ceilings enforce the action sequence and the identity constraint on transactions.

| Ideal selection through the first operation | Dev / 769 | Test / 1,254 |
|---|---:|---:|
| Original choices | 198 | 150 |
| Allow public or previously observed examples | 228 | 182 |
| Also allow requests on any public contract | 231 | 195 |
| Supply all preceding interventions privately, keep terminal proposal | 232 | 202 |
| Original requests, recombine supported alternatives for drafts and calls | 282 | 256 |
| Also admit observations from user readings | 378 | 346 |
| Also admit public options and defaults | 434 | 475 |

The table counts paths where every required value is present somewhere in an allowed source. It says little about whether those values can be identified from the evidence. The last three rows motivated a separate learning comparison.

## One change at the point of interpretation

We examined all 16,142 training dialogues. We used the first operation and valid confirmation dictionaries after a plain request to the same service, on nominated methods. We ended the training prefix before an example-bearing or structurally unrepresentable intervention. A demonstration can teach an assignment even if the earlier selector would have missed the question. We used 13,042 positions from 11,398 dialogues. Of 57,346 fields, 16,001 were omissions and 4,372 had an unavailable reference and were excluded from the loss. The other 52,974 targets including omissions trained both models. No text or annotations from the system's interlocutor beyond the available user readings supply labels. The previous models have the same partial cross-fitting as the parent experiment.

Both models see the same alternatives, their origins, existing role scores and an explicit omission. Further candidates come from contiguous syntax literals, conversions and polarity readings. A candidate must have an observation source. A polarity reading can still have a different discourse meaning. It never licenses a transaction. Each model scores alternatives for one field at a time. The model using addresses has eleven additional active inputs describing whether a request covered that field and whether the proposed value comes from the corresponding reply. The control masks those inputs with zero during fitting and evaluation. Its action selector still sees the same previous actions. We also mask the new inputs after fitting as a separate disruption control.

Both networks have 8,001 parameters. They trained for 12 passes on the GB10 from identical initialization and batch order. Their compressed weights occupy 32,298 and 32,301 bytes respectively. The original action policy uses the previous estimates and evidence summaries. We update the proposed values, eligibility and field presence. No proposal can modify the last confirmed draft. We score simulated proposals only.

## Results under the same historical rule

Every variant must match the question or confirmation to receive the next recorded user message. We stop at the first difference. The independent sequential replay reproduced the choices reached in the frozen ledgers. The original decisions also match the earlier ledger at every supported position. The table excludes alternative replies with unknown outcomes from success. All variants make identical opening decisions by construction.

| Test measure | Prior | Reassigned without address | Reassigned with address | Address removed after fitting |
|---|---:|---:|---:|---:|
| Attainable with at least one intervention / 3,013 | 1,043 | 1,206 | 1,222 | 1,173 |
| Completed with at least one intervention / 3,013 | 689 | 724 | 724 | 703 |
| Attainable with two or more / 1,254 | 150 | 250 | 261 | 239 |
| Completed with two or more / 1,254 | 9 | 9 | 7 | 9 |
| Completed on unseen services with interventions / 2,244 | 187 | 215 | 216 | 194 |
| All completed through first operation / 4,201 | 1,256 | 1,291 | 1,291 | 1,270 |
| Wrong proposed operation | 317 | 413 | 432 | 403 |
| Wrong transactional proposal | 0 | 0 | 0 | 0 |
| Alternative intervention, reply unknown | 1,498 | 1,474 | 1,475 | 1,473 |
| Stopped | 1,130 | 1,023 | 1,003 | 1,055 |
| Social exposure / 5,000 | 2,727 | 2,727 | 2,727 | 2,727 |

The primary paired difference on test is 0.00 percentage points [−0.17, +0.17], three gained and three lost. The address model makes 19 extra wrong proposals relative to its paired control, +0.45 [0.24, 0.69]. On development, 373 completions with interventions became 407 without the link and 408 with it out of 1,884. The paired difference was +0.05 [−0.11, +0.27]. Longer completions were 12, 11 and 11 of 769. Wrong proposals on development were 170, 214 and 233 of 2,482. Intervals resample entire dialogues 10,000 times on previously inspected panels. The drop to 703 when hiding the address at inference shows dependency on this input. A separately trained control still reaches 724.

## Where does the path diverge?

On the **261** attainable longer paths with addresses, 240 choices first disagree at the opening, 13 at intermediate steps and one at the operation. Seven complete. Of the 240, 132 openings ask only for fields present in the historical requests but include at least one asked later. The rest comprise 47 other services, 33 stops, 20 partially overlapping requests with additional fields, four disjoint requests, two strict subsets and two premature proposals. On development 311 of 338 attainable paths diverge at the opening, of which 210 include a later field and no extraneous fields.

Privately supplying the correct first intervention would give 58 test completions, versus 81 with the prior model. Supplying every intervention would give 199 versus 133. The differences between availability and realization thus extend beyond the opening. Changing the binder also changes which actions are offered and which states the unchanged selector sees. A user could reasonably answer a differently grouped question. This experiment cannot award those hypothetical replies. It measures no later service operations, wording or complete chat quality.

## Verification

Use the [parent setup](README.md#reproduction) and the sibling dataset. The following checks read the ledgers, reconstruct the outcomes and compare hashes.

```bash
source experiments/matched_interventions/env.sh
python "$EM/route_supply.py" --verify
python "$EM/learn_replies.py" verify
python "$EM/score_replies.py" --verify
python "$EM/reply_obstacles.py" --verify
```

Regeneration requires the external inputs and parent models.

```bash
source experiments/matched_interventions/env.sh
python "$EM/route_supply.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$EM/learn_replies.py" collect
env -u CUDA_VISIBLE_DEVICES python "$EM/learn_replies.py" fit
python "$EM/replay_replies.py"
python "$EM/score_replies.py"
python "$EM/reply_obstacles.py"
```
