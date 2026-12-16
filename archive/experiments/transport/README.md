# Can a learned relation move evidence between roles?

We held the next-operation policy fixed and learned to use a value observed under a different role.<br>
On the reserved split we recovered 17 additional complete calls in 7,666. None of the gains came from previously unseen services. On the previously examined split we recovered three additional calls in 13,239.<br>
Keep the original system. The relation helped rank alternatives on familiar schemas, with little evidence of useful transfer.

[Protocol](protocol.md) · [Training](train.json) · [Reserved results](dev.json) · [Prior population](test.json) · [Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/8da878edca448336f312b810eaa06a08a0439231/dataset/toolVSS/DISCOURSE.md#changes-of-coordinates) · [Original projection](../discourse/README.md)

## What was learned

A missing binding might already be available under a different role. In the [training audit](availability.json), requiring a prior explicit mention of every missing role would cover at most 401 of 2,479 such cases. The most recent machine frame already identified the right service on 1,764. We use every argument role of that frame. The frame is visible before predicting. The existing policy can still choose a different service.

The [training program](learn.py) masks direct evidence for a candidate role and value. It asks whether the next movement uses that value in that role given the remaining sources. Each of the two models gets the same 10,936,379 comparisons from 16,142 training trajectories, with 102,163 positive pairs. These are correlated candidates. The context model gets 58 measurements including the time, type and source of evidence and the previous machine observations. The relation model adds 29 measurements derived from overlap of public role names, terms in descriptions, enumerated values and the current message. Neither model uses role names or opaque value IDs as classifier categories. The [runtime](../../wirevm/tools/transport.py) attaches a proposed binding to its original witnesses, scopes it to the selected frame and disallows further hops through inferred edges.

The [frozen policy](../discourse/history.json) still chooses a proposal or abstains. No service call was executed. All observations are recorded prefixes of human-worded simulated conversations from [SGD](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78). The archive and source attribution are unchanged. The development split was reserved for this next-call task. It had been used in unrelated dialogue studies. The test split had informed the hypothesis.

## Results

| Reserved development population | N | Original | Context | Relation |
|---|---:|---:|---:|---:|
| Exact recorded operation and all arguments | 7,666 | 4,476 | 4,428 | 4,493 |
| Unseen service | 3,411 | 1,807 | 1,802 | 1,807 |
| Exact on original support | 6,168 | 4,476 | 4,428 | 4,476 |
| Proposals without recorded operations, lower is better | 16,697 | 305 | 307 | 306 |
| Entire recorded trajectory matches | 2,482 | 485 | 471 | 493 |

The change in exact operation recovery for Relation was +0.22 percentage points against Original, paired 95% interval [0.13, 0.33], and +0.85 against Context [0.66, 1.06]. The original support was preserved. Of 478 calls blocked by role, 344 had a visible frame, 31 came into reach, and 17 were recovered. No previously correct call was lost.

| Earlier test population | N | Original | Context | Relation |
|---|---:|---:|---:|---:|
| Exact recorded operation and all arguments | 13,239 | 6,571 | 6,578 | 6,574 |
| Unseen service | 9,669 | 4,639 | 4,646 | 4,641 |
| Exact on original support | 8,912 | 6,571 | 6,567 | 6,571 |
| Proposals without recorded operations, lower is better | 29,058 | 644 | 653 | 646 |
| Entire recorded trajectory matches | 4,201 | 589 | 588 | 589 |

The change for Relation was +0.023 points against Original [0.000, 0.053] and −0.030 against Context [−0.091, 0.013]. Of 1,728 role-blocked calls, 1,511 had a visible frame and three became reachable. All three were recovered. No previously correct call was lost. Estimates use 10,000 paired draws of whole dialogues and describe uncertainty within these populations. They do not sample new service families. The proposal and witness checks also ran with a bijection of grounded IDs on every turn. The two splits have 24,363 and 42,297 turns.

## Why a small overall gain can conceal very different geometries

In a [post-score diagnostic](rank.py) give away that new bindings are required and how many. Among all potential new links in the visible frame, every required link must outrank every alternative. Ties count against the model. This test skips the original policy and the 0.5 acceptance cutoff. Its successes cannot be counted as extra recovered calls.

| Strict ranking in the visible frame | [Development](dev-rank.json) | [Test](test-rank.json) |
|---|---:|---:|
| Context | 26 / 344 | 38 / 1,511 |
| Relation | 215 / 344 | 125 / 1,511 |
| Relation on familiar services | 178 / 219 | 13 / 18 |
| Relation on unseen services | 37 / 125 | 112 / 1,493 |
| Relation when also given the missing axes, cases with competing choices | 287 / 344 | 511 / 1,509 |

On development the 344 cases form 25 groups by service and missing role set. The three largest contain 200 cases. On test the 1,511 cases form 41 groups, the three largest contain 1,046, and the largest contains 366 with zero strict successes. Giving each group equal weight yields 38.06% and 21.73% strict accuracy respectively. The datasets differ in schema familiarity and in the mixture of transitions. These are associations, with no controlled causal isolation of service novelty. Even a chooser told how many links to accept would misrank most unseen cases. Moving the numerical cutoff alone cannot correct those orderings.

A stronger test should learn a shared coordinate system from effects that remain the same under a change of schema. It must distinguish a pure renaming from a genuine change in an operation's behavior. The current data show recorded actions. They cannot tell us the consequence of a path that was never taken.

## Reproduction

Use the [earlier setup](../discourse/method.md) including its full-history model, cached rVSS readings, pinned source and sibling dataset repo. The two additional scorer packs together use 47,825 bytes in external storage. The fit uses scikit-learn 1.9.1. Set FIT_PYTHON if the fit environment differs. The parallel option uses Linux fork, preserving archive order.

```sh
export PYTHONPATH=.:experiments/transport:experiments/discourse
export WIREVM_CACHE=../external-data/wirevm/discourse/cache
JOBS=15 TRANSPORT_JOBS=5 bash experiments/transport/replay.sh --fit
python experiments/transport/availability.py
python experiments/transport/rank.py dev
python experiments/transport/rank.py test
python experiments/transport/verify.py
```

The final verifier recomputes the paired comparisons from the released numeric ledgers alone. The ranking check needs the external models, original source and score run. No input text or values are included in the public ledgers.
