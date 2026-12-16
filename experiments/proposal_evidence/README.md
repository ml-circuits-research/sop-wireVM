# Does the evidence justify the whole call?

We trained a checker on the read operations the agent actually reached, including candidates it would have left at a stop.<br>
At the same number of proposals, explicit role evidence gained 2.2 exact calls on test and lost 8.2 on development. Even perfect selection could recover only 23.2 on test and none on the long subset.<br>
Reject this change. The final choice alone has little room to improve. Investigate the observations the agent fails to reach.

[Protocol](protocol.md) · [Training policies](folds.json) · [Training observations](training.json) · [Fits](fit.json) · [Frozen runs](sealed.json) · [Results](results.json) · [Public tool](../../wirevm/tools/proposal_evidence.py) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/66cd48f3be6d832e374407fde1e6a31476a8db91/dataset/toolVSS)

## What the agent learned from

We kept the [reply interpreter](../answer_interpretation/README.md). Two additional action models and two reply comparators were trained on opposite halves of the 16,142 SGD training dialogues to obtain training paths. Each agent walked the other half, with a phrase table counted outside the current dialogue. Reused numerical features and older models are only partially cross-fitted. The five previous actors and the full interpreter were kept frozen for evaluation.

After an exact request or draft the checker releases the corresponding reply. A different question has unknown continuation. The agent never receives system wording, future messages or the expected operation. The evaluator uses simulator system actions after the public decision. No human labels or language models supply new supervision. Only 5,102 training dialogues earned a follow-up and 169 earned at least two. The 5,276 earned replies gave 4,356 eligible terminal choices. Of 4,177 reads the agent selected, 3,805 were exact. Of 179 candidates considered after a stop, 60 would have been exact. On 4,268 comparable proposals the checker identified 458 argument defects across 15,361 fields, including omissions.

After a request for a service and before a confirmation, the decision is between a complete read of that service and stopping. At a stop, the highest ranked eligible read is considered if unique. At a proposal, only that proposal can be considered. No questions, openings, drafts or transactional proposals change. The comparison does not search for a different assignment or invoke services.

The control sees the 133 features of the candidate and six quantities derived from the menu and scores. The full model adds 54 descriptors per contract role, including optional roles left blank, prior binding probabilities, witnesses and evidence for revisions. It pools over roles and receives an auxiliary loss on comparable role assignments. This tests the package of role inputs and role supervision together. The control disables both, retaining the same initialization and training schedule. Both have 17,026 parameters including unused control weights. Compressed sizes are 67,806 and 67,858 bytes. All fits used the GB10.

## The same number of proposals

Average counts through the first operation on 2,482 development and 4,201 test dialogues. There are 588 and 945.4 eligible decisions respectively. The parent proposes 513.4 and 870 of these. Within each split and seed we match those counts by ranking all eligible proposals. This uses the batch and cannot serve as an online decision.

| Condition | Dev exact | Dev wrong | Test exact | Test wrong | Test exact on 1,254 long paths |
|---|---:|---:|---:|---:|---:|
| Parent with interpreted replies | 796.4 | 177.8 | 1,329.8 | 355.6 | 11.4 |
| Menu and scores | 788.8 | 185.4 | 1,331.4 | 354 | 11.4 |
| With role evidence | 788.2 | 186 | 1,332 | 353.4 | 11.4 |
| Perfect ranking over eligible reads | 803.8 | 170.4 | 1,353 | 332.4 | 11.4 |

Adding role evidence to the parent gains +2.2 exact operations on test with a 95% interval of [−1.6, 5.4] and loses 8.2 on development [−12.2, −3.8]. Against the control, changes are +0.6 [−2.6, 2.6] on test and −0.6 [−2.4, 2.0] on development. For each of 10,000 paired dialogue resamples, keep the seeds together and recalculate the proposal count and both rankings. These panels were previously inspected. This is not an independent confirmation.

The perfect ranker is restricted to one eligible proposal per reached endpoint and unchanged questions. On test it could promote 23.2 previously missed exact proposals. On long test paths it cannot gain a single operation. An earlier question could change that bound.

## Streaming decision

Propose when the learned logit exceeds zero. This threshold was fixed before scoring. The prior without reply interpretation is shown separately and can have different trajectories. Columns are averages over the same five actor seeds. The unseen column covers 3,027 dialogues whose destination service was absent from training.

| Condition | Dev exact | Dev wrong | Test exact | Test wrong | Test exact after intervention | Test unseen exact |
|---|---:|---:|---:|---:|---:|---:|
| Before reply interpretation | 725 | 168.6 | 1,271 | 340.2 | 687.6 | 439.4 |
| Parent with interpreted replies | 796.4 | 177.8 | 1,329.8 | 355.6 | 746.4 | 487.4 |
| Menu and scores | 787 | 185.4 | 1,323.6 | 346.2 | 740.2 | 482.8 |
| With role evidence | 791.4 | 196.6 | 1,329.2 | 349.2 | 745.8 | 489 |

The full streaming rule reduced errors by 6.4 on test but increased them by 18.8 on development. On test it recovered nine exact calls and lost 9.6 existing ones. All terminal variants preserve 1,031.2 and 1,540 unknown continuations on development and test respectively. No social opening could be eligible. The 5,000 SODA messages reproduce 2,570.4 contacts including 530 immediate proposals. There is no measurement of free conversation or subsequent calls.

## Reproduction

Use the [parent environment and trained actors](../answer_interpretation/README.md#reproduction) and sibling ledgers. The verification checks hashes, first choices and the actual strict terminal step against the previously published trajectories. It also rebuilds the unchanged SODA rows from those trajectories.

```bash
source experiments/proposal_evidence/env.sh
python "$WC/elicited.py" --verify
python "$WC/grade_readiness.py" --verify
```

To regenerate the features, weights and held decisions locally from the parent products, use the following commands.

```bash
source experiments/proposal_evidence/env.sh
env -u CUDA_VISIBLE_DEVICES python "$WC/half_policies.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$WC/elicited.py"
env -u CUDA_VISIBLE_DEVICES python "$WC/fit_readiness.py"
python "$WC/free_run.py"
python "$WC/grade_readiness.py"
```
