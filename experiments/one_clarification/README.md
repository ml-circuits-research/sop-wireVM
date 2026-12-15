# What does one clarification buy?

We let a simulated user choose one value for a missing mandatory argument when toolVSS had already selected the operation.<br>
Strict test paths rose from 498 to 525 of 4,201. First wrong proposals rose from 1,049 to 1,197, including 89 more transactional mistakes.<br>
Reject automatic interruption on a single empty field. A correct answer can still complete a wrong proposal.

[Protocol](protocol.md) · [Opportunity](opportunity.json) · [Frozen choices](frozen.json) · [Results](results.json) · [Independent sequential check](replay.json) · [Failure analysis](reasons.json) · [Default sensitivity](defaults.json) · [Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/2a8294c6/dataset/toolVSS/DISCOURSE.md#one-structured-clarification-before-an-operation)

## The intervention

Start with [the previous candidate](../contract_grounding/README.md). A logged user message can leave one mandatory role empty in a nominated operation. Can one extra observation change the trajectory? The existing policies determine the operation, timing, assignments and remaining gap. There is no additional training.

* **Silence** continues as before.
* **Choice** offers one structured selection at the first eligible gap. A small public enumeration supplies the options. Otherwise the tool can display only values in that role's candidate grid with a literal witness in the user's reader-accepted messages. This includes both aligned spans and whole syntax literals. It can offer a single candidate for confirmation, at most eight alternatives, or no menu. No unseen result row supplies a suggestion.
* **Form** is a diagnostic with a much stronger user. At the first single gap, the user can supply a canonical value even if it was absent from all candidates. It tests what would happen if the role were filled perfectly when the goal permits it.

The [choice tool](../../wirevm/tools/operation_clarification.py) stores an immutable copy of known assignments, the public role, a digest of the session prefix and a single-use token. Each branch can change only the unresolved coordinate. Refusal and stale or invalid responses produce no proposal. A question is a structured host event. No new language response is generated and no service is called.

The agent's choices were sealed before asking the [simulated user](simulation.py). That user knows the next demonstrated goal. When the service matches and the field is present, it supplies that single value if possible. It sees neither the nominated method nor the other assignments and cannot veto a premature action. It has no real hesitation, interpretation errors or changing preferences. On the 5,000 isolated social messages it has no service goal. The added observation affects the current proposal. The archive supplies all other speech. The policy appends its own matching proposal with the logged result. The first mistimed, different, extra or missing call stops the path.

**Strict completion** also requires that any interruption led to the correct operation at that moment. A refusal costs the path. Permissive completion ignores a refusal when the call sequence is otherwise exact. A correct answer followed by a different operation always fails. A wrong proposal counts a complete proposal at the first divergence. A missing operation also ends a path but does not increment wrong proposals. The previous all-prefix local scorecard remains the [starting reference](../contract_grounding/results.json) with 2,191/3,678 exact local calls, 1,033/33,219 wrong proposals and 857/2,594 complete local sequences. The following counts instead include only decisions actually reached.

## Matched paths

| Outcome | Silence | Choice | Form |
|---|---:|---:|---:|
| Strict test paths / 4,201 | 498 | 525 | 654 |
| Permissive test paths | 498 | 544 | 655 |
| Strict paths with several operations / 3,577 | 244 | 265 | 351 |
| Strict paths starting in an unseen service / 3,027 | 277 | 295 | 397 |
| Correct calls reached / 13,239 | 2,526 | 2,690 | 3,115 |
| First wrong test proposals | 1,049 | 1,197 | 1,505 |
| Of which transactional | 210 | 299 | 350 |
| Strict development paths / 2,482 | 275 | 409 | 493 |
| First wrong development proposals | 813 | 892 | 1,055 |
| Of which transactional | 93 | 113 | 128 |
| Extra questions on isolated SODA messages / 5,000 | 0 | 17 | 18 |

Choice gains 47 and loses 20 strict test paths, +0.64 percentage points [0.26, 1.02]. The risk of a first wrong proposal rises by 3.52 points [2.98, 4.09]. On development the corresponding changes are +5.40 [4.39, 6.49] and +3.18 [2.50, 3.87]. The strongest development contributor is RideSharing. Reverting its offers alone leaves 316 strict paths. Reverting Services, the strongest test contributor, leaves 512. The evaluation uses 10,000 paired resamples of whole dialogues. Both panels have been inspected before, including the estimated opportunity below.

**Does the particular choice matter?** Give a blind selector the same acceptance or refusal from the simulated user. Upon acceptance select uniformly among the offered values. Only one can reproduce the demonstrated action. Over 588 test dialogues with multiple options, the expected count is 16.33 strict paths. Informed selection completes 38, a difference of +3.68 percentage points [2.60, 4.88]. On development it completes 155 against 67.50 expected on 509 dialogues. The difference is exactly zero on single-option offers by construction. This calculation credits the information supplied by a user, without claiming the model inferred that answer.

## Why a good answer can lead to a bad action

| Disjoint outcome of the first choice on test | Count |
|---|---:|
| Needed option missing from the list | 552 |
| Different service or no such argument | 90 |
| Correct immediate operation | 106 |
| Premature proposal | 24 |
| Different method in the same service | 2 |
| Other arguments disagree | 115 |
| Total interruptions | 889 |

Of 247 accepted choices, 153 returned a literal already present somewhere in user speech. This can be legitimate disambiguation or a redundant question. Of 106 immediately successful choices, 55 have no earlier identical user phrase. The 141 immediate mistakes following an answer include some paths that already made a wrong proposal under silence. The net increase of 148 first wrong proposals comprises 127 immediate errors on previously uncounted paths and 21 newly reached later mistakes.

Public options account for 127 questions and 62 immediately correct operations. Options recovered from the dialogue account for 762 questions and 44 immediately correct operations. Public menus gained 24 strict paths and lost two. Retrieved menus gained 23 and lost 18. The different populations have different difficulty. In particular the service field may require a canonical value absent from any literal in the current discussion.

### What changes if explicit defaults are optional?

Among those 115 other-argument mismatches, 54 differ solely by omission or inclusion of declared defaults. We ran a [separate live replay](defaults.md) after observing this. It treats an omitted optional value as equivalent to the declared default except for the sentinel dontcare. It keeps the policy's own proposed dictionary in subsequent history. Results are available under that equivalence assumption. This cannot establish that any actual service or user would accept the substitution.

| Alternative agreement on test | Silence | Choice | Form |
|---|---:|---:|---:|
| Strict paths | 515 | 546 | 688 |
| First wrong proposals | 979 | 1,075 | 1,345 |
| Of which transactional | 141 | 181 | 201 |

The rejection stands. Even with default equivalence, asking about one gap leaves the rest of the action unverified. Next investigate when the agent can predict that every other field and the timing are jointly supported. An offered list must also be likely to contain an acceptable option. Measuring the value of a question requires both tests.

### Scope of the initial estimate

Exactly 189 test paths and 262 development paths differ only in one missing mandatory argument. The preliminary counts of paths that could be fixed by always asking at the first such gap in the [original protocol](protocol.md) had a zero-index error. The exploratory command treated a first opportunity at turn zero as absent. The [reproducible audit](opportunity.py) finds 176 test and 243 development opportunities there, including 24 and 146 enumerated roles. These corrected figures equal the gains before losses for Form. The policy and scorer have always used a separate flag for an interruption. The independent replay checked every recorded interruption index, answer, matched-call count and first divergence against the original ledgers.

## Reproduction

Use the [previous preparation](../contract_grounding/README.md#reproduction) from the repository root with the sibling dataset. The first two commands after setup verify the published ledgers. Regenerating the offers and driving the policy require the previous snapshots, readings and models.

```bash
source experiments/one_clarification/env.sh
python "$ASK/score_questions.py" --verify
python "$ASK/defaults.py" --verify
python "$ASK/opportunity.py"
python "$ASK/freeze_questions.py"
python "$ASK/score_questions.py" --publish
python "$ASK/replay.py"
python "$ASK/reasons.py"
python "$ASK/defaults.py"
python -m unittest discover -s tests -p 'test_*.py'
```
