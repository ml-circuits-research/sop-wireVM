# Inferring the next displacement in a dialogue

We tested whether a longer trajectory helps predict the next operation with its complete argument bindings.<br>
Exact recovery rose from 41.87% to 49.63%, while proposals on turns without a recorded operation rose from 1.41% to 2.22%.<br>
Keep the projection experimental. Older evidence reopened paths, and selection became less reliable where both representations supported the target.

[Geometria în română](geometry.md) · [Protocol](protocol.md) · [Implementation and commands](method.md) · [Results](results.json) · [Paired ledger](https://github.com/ml-circuits-research/sop-llm-dataset/tree/5e1ad703c5ac3e3251c416e3a60acde6400e5f0f/dataset/toolVSS/discourse-v1) · [Source and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/5e1ad703c5ac3e3251c416e3a60acde6400e5f0f/dataset/toolVSS/DISCOURSE.md)

## What changed

We fitted two projections on the same 16,142 training dialogues and evaluated all 42,297 user turns in 4,201 test dialogues from Schema-Guided Dialogue. These are simulated service interactions with human wording. At each decision the observed history comes from the archive. The target is the next recorded call with exact service, method, keys and canonical values, or no call. Actions were **proposed only**. No live service, authorization, natural reply, or independently completed dialogue is measured.

| Decision or group | N | Last machine step + current message | Whole prefix | Paired change in percentage points, 95% interval |
|---|---:|---:|---:|---:|
| Exact operation | 13,239 | 5,543 | 6,571 | +7.76 [7.22, 8.32] |
| Service absent from training | 9,669 | 4,013 | 4,639 | +6.47 [5.86, 7.10] |
| Same current text occurs with different targets | 2,714 | 2,100 | 2,417 | +11.68 [10.31, 13.09] |
| Complete target is possible only with older evidence | 2,109 | 0 | 1,125 | +53.34 [51.17, 55.60] |
| Complete target is possible in both | 6,803 | 5,543 | 5,446 | −1.43 [−1.93, −0.92] |
| Proposal without a recorded call, lower is better | 29,058 | 411 | 644 | +0.80 [0.65, 0.96] |
| All decisions match within one recorded trajectory | 4,201 | 455 | 589 | +3.19 [2.45, 3.93] |

The paired change uses 10,000 bootstrap draws of whole dialogues. The false proposal row reverses the sign of correct abstention. Groups overlap. The two models share the fitting rule. Longer prefixes create additional competing operations and candidate values, hence more training comparisons. The estimate concerns the whole change of representation and fitting data. It does not isolate a causal effect of adding a memory cell to a fixed policy. No policy or threshold was changed after the measurement. The [training-only audit](audit.json) used case-folded tokens. The test conflict group above uses exact whitespace-normalized strings.

## What limits progress?

Of 13,239 actual operations, the full history put the target within reach on 8,912. Among these, 7,035 got the method right, and 6,571 got every argument right. Hence the 6,668 errors break down into **4,327 missing from the projection**, **1,877 wrong or omitted operations despite available support** and **464 binding errors after the right operation was chosen**. No change of ranking within this candidate set can fix the first group. A correct operation without matching arguments is insufficient.

Using the same chosen method and fields, always copying the most recent witness yields 6,304 exact operations versus 6,571 with learned selection. Both variants of the main comparison preserved the chosen operations and source links on all 42,297 decisions after a bijective relabeling of grounded values. This does not test extraction of unknown words.

### Post-score diagnosis

After scoring, [the availability check](boundary.py) traced the [4,327 excluded targets](boundary.json). Give the checker the correct operation and argument roles. Each row below adds access to the previous rows. Counts are newly covered operations. This is deliberately privileged and the order of relaxations matters.

| Additional access | Newly covered |
|---|---:|
| Allow a value already present under a different role | 1,728 |
| Also allow copying a normalized span from a user message | 507 |
| Also open earlier result rows that had not been disclosed to the projection | 307 |
| Also reveal annotated canonical values of user acts through the current turn | 1,785 |

The last group uses privileged labels. This is a decomposition of what information would suffice, not additional correct answers. The first group is a reason to investigate whether a relation between coordinate systems can be learned from earlier transitions. Free copying across roles would also admit many incompatible paths. A useful test must recover genuinely new bindings while preserving existing ones, controlling false proposals, and withholding entire service schemas.

## Reproduction

See the [full commands](method.md) and [model](history.json) and [control](recent.json) fingerprints. To reproduce the later diagnostic run `PYTHONPATH=.:experiments/discourse WIREVM_CACHE=../external-data/wirevm/discourse/cache python experiments/discourse/boundary.py` from the repository root after replay. The [numeric ledger verifier](verify.py) needs only the sibling dataset checkout, NumPy and this code. The compact fitted archives are in external storage and can be rebuilt with the fit command. The browser demo and local dialogue candidate are unchanged.
