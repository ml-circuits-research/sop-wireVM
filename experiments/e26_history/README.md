# E26 · Does earlier history change the reply?

We compared E18 restarts with a real or permuted first exchange in 123,774 SODA training examples.<br>
The real arm chose the right context 60.5% of the time, but only 79/131 generated responses were plausible versus 96 for E18.<br>
Keep E18. Report context recognition and free generation separately.

[Study](study.py) runs both arms together. Only 3,548,160 attention parameters
change. Each step combines one practice loss with 0.20 times one SODA loss.
The shared SODA pool comes from E20. We exclude 22,820 single exchanges,
1,085 earlier copy sources, 66 unpaired and 7 identical histories. A shuffled
cycle replaces the earlier exchange within a length group. The current user
message, target, positions and copy labels are fixed. A cycle can include
two excerpts of one conversation. We did not enforce distinct dialogue IDs.

The two final training records have identical label hashes. Each arm used
62,007 additional E18 practice examples, for 5,873,825 logical wires across
roles, including 1,806,758 supervised wires. At step 800 the corresponding
target count was 471,067. Pairing and exclusion counters refer to the prepared
pool, which can be ahead of the processed batches in the interim report.

| Arm | Four contexts / 2,630 | Real prior preferred / 2,633 | Action perplexity | Plausible / 131 | Clean / 32 | Linked / 77 | Updates / 15 |
|---|---:|---:|---:|---:|---:|---:|---:|
| [E18](brief-scores.json) | 47.95% | 57.05% | 3.67 | 96 | 12 | 37 | 8 |
| [Permuted](permuted-scores.json) | 59.24% | 56.82% | 2.75 | 83 | 4 | 30 | 7 |
| [Real](real-scores.json) | 60.53% | 59.59% | 2.75 | 79 | 1 | 25 | 6 |

The isolated difference for real versus permuted history is 1.29 percentage
points for four choices. Both arms also received the current message and
the same rehearsal. The gain relative to E18 includes these changes.
[Early](wave-1/comparison.json) and [final](wave-2/comparison.json)
development judgments use anonymous shuffled histories graded by the coding
assistant. Natural and acceptable generic replies count. Labels can be inherited
only on identical histories. [Topic](wave-2/topic.json) is scored separately.
The [real](real-quality.json) and [permuted](permuted-quality.json) Python
tests include 1,536 free SODA replies each. Prior-answer repetition was 5.96%
and 5.37% respectively versus 7.81% in [E18](../e25_point/e18-quality.json).
No review grade entered training.

Run from the repository root with the E20 and E18 caches and the E25 panel.

```sh
V=experiments/e26_history
python "$V/study.py"
python "$V/score.py" brief permuted real
CUDA_VISIBLE_DEVICES='' python "$V/free.py" real permuted
EXPERIMENT="$V" MODEL_GROUP=e26 bash experiments/e20_generalize/eval.sh permuted-800 real-800 permuted real
for n in 1 2; do
  python "$V/masked.py" report "$n"
  python "$V/masked.py" topic-report "$n"
done
```
