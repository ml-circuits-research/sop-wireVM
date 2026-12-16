# Can toolVSS tell what it still needs?

We compared confidence in an operation and its arguments against a learned check of the available evidence.
At equal coverage, 1,266 of 1,435 test proposals were exact, up from 990. Rejecting doubtful proposals alone reduced exact trajectories from 553 to 465.
Keep the check as an offline diagnostic. Test whether the missing evidence can be obtained before considering a dialogue policy.

[Prior protocol](protocol.md) · [Fit](fit.json) · [Frozen decisions](frozen.json) · [Paired results](results.json) · [CPU replay](replay.json) · [Numeric records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/65efa5d2/dataset/toolVSS/DISCOURSE.md#checking-the-evidence-for-a-proposed-operation)

The first [transfer fit](../trajectory/reader-results.md) predicts what follows the current message after at least one recorded service operation. The inputs include previous actual calls, results and replies. An unresolved argument is a position in an operation contract. The recorded next call supplies training targets automatically. When the chosen method differs from the log, the whole proposal is wrong and per-role training is skipped. A high role score cannot establish that the operation itself is right.

For each of the 125,643 eligible observations in train, both the movement model and the argument model were fitted on the opposite half of the dialogues. An independent bit partitions the vocabulary inside each half. [Movement runs](movement.json) · [Argument runs](binders.json). Of 19,152 locally selected operations, 17,478 had all compulsory arguments. The two estimators saw 17,478 complete proposals and 77,131 role decisions respectively. Each uses shared numeric properties such as competing sources, role counts and confidence. Neither receives service identifiers, value names, reference answers or dialogue IDs. The test and development data have been examined before.

## Comparing equal numbers of proposals

| Set | Kept | Movement only | Product with argument probabilities | Learned | Gain over product, percentage points with paired 95% interval |
|---|---:|---:|---:|---:|---:|
| Development, half | 1,181 | 866 | 961 | 1,146 | +15.66 [13.16, 17.23] |
| Test, quarter | 717 | 490 | 559 | 704 | +20.22 [17.61, 23.54] |
| Test, half | 1,435 | 949 | 990 | 1,266 | +19.23 [17.20, 20.94] |
| Test, three quarters | 2,152 | 1,316 | 1,333 | 1,480 | +6.83 [5.64, 8.00] |
| Test, half within unseen services | 1,160 | 817 | 813 | 1,031 | +18.79 [16.44, 20.87] |

Each bootstrap draw resamples whole dialogues, reranks the proposals and recalculates the quota. The 10,000 draws measure dialogue variability conditional on one trained model. A live system cannot know where future scores will rank.

## Decisions as messages arrive

With the fixed 0.5 cutoff, all 665 initially incomplete local selections on test stay blocked. An additional 1,232 complete proposals are withheld. A wrong transactional proposal means its contract is marked transactional. No operation has execution rights.

| Outcome | Development before → after | Test before → after |
|---|---:|---:|
| Exact proposals | 1,436 → 1,346 | 1,556 → 1,369 |
| Wrong proposals | 926 → 184 | 1,314 → 269 |
| Wrong transactional proposals | 342 → 107 | 643 → 188 |
| Proposal when no call was recorded | 59 → 10 | 100 → 17 |
| Entire sequence exact given recorded prefixes | 533 → 497 of 1,883 | 553 → 465 of 2,594 |

The test loss on sequences is −3.39 points [−4.11, −2.73]. Each next observation is still the recorded one. This is a strict trajectory agreement diagnostic. It cannot measure a changed conversation after a refusal. An alternative to the recorded operation could be reasonable.

When the method was right but the arguments were wrong on complete test proposals, the learned first role hit an error in 711/1,003 versus 522 for the weakest confidence. With just one wrong field it was 566/823 versus 370, a gain of 23.82 points [20.19, 27.55]. On 517 incomplete proposals with the correct method, both found a missing field every time. Including those easy cases overstates the practical benefit.

Without knowing the right method, 1,229 local selections had a role score at least 0.5. The first such role was incorrect in the recorded method in 805 cases. Another 277 flags came from wrong methods and 48 from exact proposals. Asking indiscriminately would waste turns. We have measured neither the usefulness of a clarification nor its answer.

## Reproduction

Use the [reader training and caches](../trajectory/replay-readers.md) first. From the repository root, with the same PyTorch and scikit-learn environments, run

```bash
source experiments/obligations/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$B/direct-cache" OMP_NUM_THREADS=3 \
  "$HOME/semsim-venv/bin/python" "$G/folds.py" binders
CUDA_VISIBLE_DEVICES=0 python "$G/folds.py" movement
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$B/direct-cache" OMP_NUM_THREADS=4 \
  "$HOME/semsim-venv/bin/python" "$G/reviews.py" train
CUDA_VISIBLE_DEVICES=0 python "$G/reviews.py" freeze
python "$G/measure_obligations.py" --publish
python "$G/measure_obligations.py" --verify
python "$G/replay.py"
```

The verification command only needs the published numeric ledgers after sourcing the environment. The [compressed add-on](../../models/toolVSS/obligations.npz) is 50,403 bytes and depends on the [original ZIP](../../models/toolVSS/trajectory-transfer.zip). Replay checks both hashes. Pass the actual reference year for a new session. The recorded simulation uses 2019. The same retention decisions, flagged sets and full role rankings were recovered on all 6,248 selected local methods. Median processing time on a reviewed test turn was 7.02 ms on this machine excluding reading. No browser, production policy or service was changed.
