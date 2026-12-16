# Which service questions should survive a relevance check?

We compared the existing candidate ranking, a product of three confidence scores, and a learned check of whether the next reply discloses the ranked field.<br>
At equal budget on paired test histories, precision fell from 18.66% with the product to 15.13% with the learned check. It retained just 73 of 1,004 observed hits at the fixed cutoff.<br>
Reject this verifier. Preserve the simpler score for comparison and keep the demo unchanged.

[Pre-fit protocol](protocol.md) · [Independent proposals](parents.json) · [Fit](fit.json) · [Results](results.json) · [Ordering diagnosis](transfer.json) · [CSV ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/1b420b22/dataset/toolVSS/DISCOURSE.md#evidence-for-asking-a-service-question)

## Test

The [previous study](../next_disclosure/README.md) predicts a mandatory field when a service appears to require a clarification. Each prefix is considered with every service available, then with each service disabled in turn. The public descriptions and lexical index stay fixed. Disabled operations are removed **before** normalizing the distribution over candidate goals. All proposals are frozen before selecting the appropriate deletion for scoring. Removing the service that supplied the logged call makes the exact call unreachable. The unrelated control removes a different service determined by the hash of the dialogue ID. This measures the ability to track the exact goal under intervention. The archive does not reveal whether a substitute would satisfy a real user.

For each of 39,339 training prefixes, the destination and field networks were trained on the opposite half of the training conversations. These copies used the same schedules as the full models. Among 19,333 full and 20,790 blocked candidate questions, 5,505 corresponded to the next literal disclosure. The learned check used 41 numerical signals of method support, role competition and evidence (3,217 parameters). Labels come solely from the operation log and messages. SODA was reserved for evaluation. The product multiplies the destination probability, the probability of waiting, and the score for a new disclosure on the top role. These are dependent scores. The product has no guarantee of calibration. At inference both checks see the same choices from the two original full models.

A hit requires the right proposed method and field and the canonical value first occurring in the next user message, as in the previous study. A missing hit can also reflect a paraphrase or a different useful question. Scores measure compatibility with the observed conversation. The system never asks the user a question in this replay.

## Equal numbers of questions

The table reports the share of retained candidates that were hits. The first two rows include both the live and blocked version of each prefix. The actual retained set is reranked in each of 10,000 whole-dialogue bootstrap draws. Boundary ties have fractional weight. Intervals cover variation in the archived conversations conditional on one fit. Both splits have been studied previously.

| Half of candidates kept | Product | Learned | Learned minus product, points with 95% interval |
|---|---:|---:|---:|
| Development, paired / 5,013 candidates | 33.01% | 29.38% | −3.63 [−4.76, −2.62] |
| Test, paired / 8,380 candidates | 18.66% | 15.13% | −3.53 [−4.53, −2.55] |
| Test, full catalog / 3,780 candidates | 38.52% | 30.95% | −7.57 [−9.69, −5.70] |

At one quarter and three quarters of the paired test candidates the learned score also lost 2.53 and 2.43 points. Adjusting the cutoff alone cannot explain this ordering failure.

## Fixed decisions

These counts use 0.5 on each score. The first column accepts every available ranking. The repeated, mistimed and wrong-destination rows overlap the total of retained questions. SODA has no logged service destination, so its last row measures activity only.

| Test observation | All | Product | Learned |
|---|---:|---:|---:|
| Full-catalog questions / 9,078 steps | 3,780 | 940 | 149 |
| Hits / 1,894 eligible steps | 1,004 | 430 | 73 |
| Hits lost to filtering | 0 | 574 | 931 |
| Hits with no question when the required service disappears / 1,894 | 86 | 340 | 73 |
| Hits retained when an irrelevant service disappears | 1,004 | 430 | 73 |
| Already supplied fields / 4,877 earlier steps | 476 | 59 | 2 |
| Wrong destination / 4,877 earlier steps | 799 | 115 | 11 |
| Questions on the actual first call / 4,201 | 372 | 28 | 23 |
| Any service question under removal of the required service / 9,078 | 4,600 | 756 | 26 |
| Service questions on isolated SODA / 5,000 | 3,624 | 461 | 30 |

## Why this result matters

[Post-score diagnosis](transfer.py) compares each hit with every other candidate lacking an observed hit in the full menu, with half credit for ties. The learned check ranks these pairs correctly 78.02% of the time on its own fitting rows versus 74.72% for the product. That reverses on development (64.32% versus 71.32%) and test (57.32% versus 70.85%). Even within identical proposed method and field on test, it reaches only 55.91% versus 70.15%. The median score of the learned check on actual hits falls from 0.363 in fitting to 0.111 on test. The three most frequently retained correct field and method combinations account for 62 of its 73 hits. This supports poor transfer. Catalog changes, observed domains, reader and sizes of the parent fits vary together, so it cannot identify a single cause.

In 90 of the product's 430 correct decisions the model would ask for some other service if the necessary one were disabled. In this design renormalizing among enabled choices changes the estimated goal. Distinguishing what a person wants from which operations are available is a separate architectural question.

## Reproduction

Use the same external archive, packed inputs and reading caches as [next disclosure](../next_disclosure/README.md). Research copies and rejected weights stay under `$GATEDATA`. The last command needs only the published numerical ledgers, manifests and tracked metadata.

```bash
source experiments/question_value/env.sh
CUDA_VISIBLE_DEVICES=0 python "$GATE/parents.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$GATE/survey.py" train
python "$GATE/survey.py" dev test soda
CUDA_VISIBLE_DEVICES=0 python "$GATE/fit_value.py"
python "$GATE/score_value.py"
python "$GATE/transfer.py"
python "$GATE/score_value.py" --verify
```
