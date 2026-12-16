# Can the same evidence identify a value under a different contract?

We counted how a user's words support a public option, excluding all training votes from the role being filled.<br>
The broader rule reached 513 complete test paths from 492, with 14 more wrong development proposals. The conservative rule reached 498 with fewer mistakes on both panels.<br>
Retain the conservative addition offline. All six extra test paths depend on one domain, and transfer to new roles remains unproven.

[Initial protocol](protocol.md) · [Calibration decision before held predictions](residual.md) · [Training counts](counts.json) · [Unassigned counts](residual.json) · [Frozen inputs](frozen.json) · [Results](results.json) · [Sequential replay](replay.json) · [Concentration](concentration.json) · [Numeric changes and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/f0cbdf90/dataset/toolVSS/DISCOURSE.md#transferring-evidence-to-finite-public-roles)

## The intervention

The [starting policy](../episode_boundary/README.md) sees full history. At a predicted first operation or change of service, the [additional tool](../../wirevm/tools/contract_grounding.py) inspects empty roles with a finite set of permitted values. A witness must come from an aligned user literal in the syntax reading since the last operation. The previous question can point to the field. Possible relations include a number next to a unit on the same wire, a reply to a question with a role word and an explicit named option. Public field names and descriptions supply cue words. Matching uses prefix overlap after basic plural normalization. Conflicting values leave the field empty. Existing nonempty assignments, operation choices and neural weights stay fixed.

Training uses the existing 16,142 dialogues and 31,752 opening or service-change calls. It sees the observed method and compares proposed values with the actual argument dictionary. A missing field counts against the proposed assignment. One group contributes one vote per dialogue, role name and relation, requiring all its proposals to be correct. The relation describes the type of option, the role's required status and its link to the text. It contains no service, field name or answer identity. To use it for a target name, discard every vote from that name, require two or more other names, a majority in each of two hash halves and a pooled Wilson lower bound above half. This is a heuristic for admitting evidence. Votes from different fields in a dialogue can be correlated.

The broader rule counts all eligible proposals, yielding 11,703 votes. A second rule uses only the 2,101 votes where the earlier policy left the role unassigned on training given the recorded method. This calibration is in sample. It favors patterns that complement the earlier system on training. Neither rule receives manual labels, external language model scores or service-specific exceptions. Both use the corrected spaCy-direct training cache and the original rVSS evaluation readings. The [retained extra table](../../models/toolVSS/unassigned-relations.zip) is 870 bytes, derived from Schema-Guided Dialogue under CC BY-SA 4.0. It reloads through Votes.load and augments GroundedPolicy through ContractPolicy in the replay.

## Complete paths and error costs

| Outcome | Starting policy | All training votes | Only unassigned roles |
|---|---:|---:|---:|
| Complete test paths / 4,201 | 492 | 513 | 498 |
| Complete test paths with multiple calls / 3,577 | 243 | 254 | 244 |
| Exact first call without earlier proposal / 4,201 | 1,646 | 1,731 | 1,671 |
| Correct service changes with recorded prefixes / 5,360 | 1,291 | 1,291 | 1,302 |
| Correct calls reached before first error / 13,239 | 2,496 | 2,629 | 2,526 |
| Wrong proposals / 42,297 decisions | 2,617 | 2,569 | 2,581 |
| Of which transactional | 839 | 823 | 839 |
| Extra proposals / 29,058 turns expecting none | 220 | 220 | 220 |
| Complete development paths / 2,482 | 272 | 305 | 275 |
| Wrong proposals / 24,363 development decisions | 1,516 | 1,530 | 1,502 |
| Of which transactional | 288 | 288 | 288 |
| Extra proposals / 5,000 isolated SODA messages | 50 | 50 | 50 |

The broader rule gained 23 and lost two test paths, +0.50 percentage points [0.29, 0.74]. Development gained 38 and lost five, +1.33 [0.85, 1.85]. The development increase in wrong proposals was +0.057 points [−0.004, 0.119]. The predeclared decision uses the counts, so the broader rule fails the constraint even though the increase is uncertain.

The conservative rule gained six and lost zero test paths, +0.14 points [0.05, 0.26]. Development gained four and lost one, +0.12 [−0.04, 0.32]. The uncertainty on development includes a small loss. Estimates use 10,000 paired resamples by dialogue. Both panels have been previously inspected. All three policies have the same local scorecard of 2,191 exact calls from 3,678, 1,033 wrong local proposals on 33,219 decisions and 857 exact post-entry sequences of 2,594.

We checked the three policies sequentially against the frozen decisions. The agent supplies its own matching action before receiving the recorded result. The first missing, different or extra action ends the trajectory. Both speakers' text is historical, including the confirmation questions. The mistake counts include every recorded prefix even if a live trajectory would have stopped earlier. No service runs and no independent dialogue is generated.

## What transfers

| Test assignments | Added | Correct | Wrong value | Omitted in reference | Different method | No operation expected |
|---|---:|---:|---:|---:|---:|---:|
| Broader, quantities | 181 | 121 | 2 | 4 | 8 | 46 |
| Broader, Booleans | 271 | 121 | 60 | 44 | 17 | 29 |
| Broader, named options | 77 | 52 | 1 | 1 | 2 | 21 |
| Broader, names absent from training across types | 180 | 130 | 10 | 3 | 12 | 25 |
| Conservative, all quantities | 79 | 62 | 0 | 4 | 8 | 5 |

An assignment can remain in an incomplete proposal. The broader rule therefore adds 96 values on test turns expecting no operation without increasing the number of extra complete proposals. Excluding a field's votes is weaker than never seeing its name anywhere in training. Earlier components may know that name. On genuinely unseen field names the conservative rule contributes zero assignments on test and 10 correct of 16 on development.

Rotating names and descriptions among fields of the same type, while retaining options and required status, reduces broader test paths from 513 to 498 and development paths from 305 to 260. The conservative control falls from 498 to 492 on test and from 275 to 253 on development. The rotation can also remove candidates and create irrelevant ones. It does not isolate the effect of syntax alone.

The [post-score check](concentration.py) reverts additions in one domain at a time. Removing Hotels alone erases all six conservative test gains. With the broader rule, removing Hotels leaves 506 paths. Removing Homes, its largest development contributor, leaves 283 from 272. These tests keep the same dialogues in each denominator.

**The most important failure is polarity and scope.** Of 60 wrong Boolean values on the correct test method, 45 concern free entry. In dialogue 20_00099 the user requests an attraction without an entry fee. Negating a fee entails free admission. The current rule negates the entire Boolean attribute. Of 44 Boolean assignments to omitted fields, 42 concern suitability for children. In 20_00111 a positive description of a museum triggers that inference without any statement about children. Word overlap and utterance-wide negation cannot establish what the user endorsed. We left these cases unfixed. A transferable solution has to identify the proposition being affirmed or negated.

## Reproduction

From the root, use the [previous setup](../episode_boundary/README.md#reproduction). Verification reuses the published numeric changes, the earlier ledger and committed results. Rebuilding uses both reader caches and stores the two generated archives beside the external snapshots.

```bash
source experiments/contract_grounding/env.sh
python "$ROLES/score_contract.py" --verify
python "$ROLES/concentration.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$ROLES/count_relations.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$ROLES/residual.py"
cmp "$RDATA/unassigned-relations.zip" models/toolVSS/unassigned-relations.zip
python "$ROLES/freeze_contract.py"
python "$ROLES/score_contract.py"
python "$ROLES/replay_contract.py"
python -m unittest discover -s tests -p 'test_*.py'
```
