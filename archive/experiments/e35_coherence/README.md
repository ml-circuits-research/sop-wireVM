We separated earlier history from the current message and replayed literal choices in E29 wireVSS 12.<br>
The model favored the real prior exchange 73.5% of the time at equal length but reused few specific prompt words in free replies.<br>
Prioritize a controlled lexical learning comparison on dialogue and defer more direct point training.

## History

[probe.py](probe.py) reuses the first 1,024 SODA development conversations in E25 and
the last E29 checkpoint. It scores a supplied fourth turn after changing the first
exchange, the third message, or both. The replacement comes from the conversation
71 places ahead, wrapping within this partition. The equal-length variant takes
the preceding conversation within the same prior position count, excluding
singletons. Drop removes the first two messages. Each row retains only pairs
that fit and have no unknown target. The fixed subset also excludes either side
using a copy target and checks identical action IDs. This removes the possibility
of comparing spelling to a copy. Each comparison has its own denominator.

| Replaced input | Fixed pairs | Real history preferred | Mean gain in nats per action |
|---|---:|---:|---:|
| All three messages | 938 | 91.79% | 0.11989 |
| Current message only | 938 | 83.26% | 0.07195 |
| Earlier exchange only | 938 | 75.59% | 0.02882 |
| Earlier exchange, equal position count | 932 | 73.50% | 0.02546 |
| Drop earlier exchange | 938 | 71.64% | 0.02496 |

[Full results](context.json) include 2,000 session bootstrap resamples. Ties within
1e-6 nat per action receive half credit. The equal-length interval is 70.49–76.29%.
The first literal alone wins 63.63% in that comparison. With copies included, the
whole-history swap reproduces 91.96% on 970 sessions. These are teacher-forced
scores against unrelated histories. Topic overlap, style or speaker cues can help.
The test does not demonstrate recall over long conversations or understanding of a correction.

## Free generation

[words.py](words.py) analyzes 512 other sessions with three replies each. The
visitor messages are fixed even after a different bot reply. The frequency sample
contains 215,836 train turns from SODA modules 0000–0003. Terms are unique per turn,
lowercase ASCII alphabetic runs of at least three letters. Specific means present
in under 1% of training turns. Rare means at most one turn per 10,000. Novel means
absent from the visitor messages through this turn and the preceding replies in
the same trajectory. The shuffled column pairs an answer with a different user's
message at the same turn index, offset by 71 sessions. This is a lexical control.

| Replies out of 1,536 | Specific current term | Shuffled | Introduces a rare term |
|---|---:|---:|---:|
| SODA reference | 284 | 12 | 380 |
| E28 wireVSS 6 | 20 | 14 | 116 |
| E29 wireVSS 12 | 46 | 9 | 178 |
| E29 pointVSA 12 | 2 | 4 | 1,306 |

[Counts](words.json) are distinct from the existing new-detail test, which only
counts follow-ups introducing a new detail. A rare introduction can be fitting
and an exact repetition can be irrelevant. Inspection of the 30 flagged examples
drawn with seed 35 found both a plausible offer of a distraction after a stressful
financial situation and many misplaced names or nouns. This is a selected sample, unsuitable
for estimating overall quality. All raw examples stay in external storage.

[replay.py](replay.py) replays **generated** SOP prefixes in batches, including
trimmed histories. It inspects new lexical values before unbinding and decodeNL.
It skips any value that could have been copied and the rest of that wire because
the stored circuit omits the choice between a copy and direct prediction.
A literal can contain multiple words. P is the softmax conditional on choosing
among the 98,654 literal strings, excluding structural and copy actions.
It is a model score, not a calibrated probability of being correct.

* [Replay](replay.json) reproduced 143/143 rare choices and 6,170/6,171 other
  choices. One near tie reversed between stored CPU generation and batched GPU replay.
  The median winning P was 0.912% for rare choices and 44.26% for the others.
  In 77 of 143 rare choices the winner received under 1%.
* The value “punching” won 21 times, including after “You're welcome”.
  Its median P was 0.033% and maximum 0.0451%. It was already in the old
  24,576-value inventory. Rescoring the same queries against that smaller set
  leaves all 21 wins intact and changes 86 of 143 rare choices. This local
  intervention says nothing about the quality of a regenerated full dialogue.
* [formulas.py](formulas.py) reapplies E20's normalization and four old social
  practice sources to the archived E29 browser panel. Only [1 of 131](formulas.json)
  social replies matches an old full formula with rVSS or brainVSS, zero with
  spaCy-direct. The 126/131 matches in E20 refer to E18 direct. Fragments still repeat.

## Interpretation for review

The input includes a role-independent 384-dimensional lexical bundle in addition
to the 2,048-dimensional structured wire. The same literal shares a value atom
before binding and a lowercased lexical atom across roles. The output GRU scores
a shared fixed codebook. There is no trainable row per literal, but the shared
layers can still learn relationships. The current experiment does not identify
fixed lexical coding as the dominant cause. The E17 BPE comparison also changed
the sequence, targets and number of updates. The E29 facts group accounted for
58.44% of examples and 37.81% of supervised wires. The rest includes instructions
and memory tasks alongside conversations.

Proposed next comparison, not run here. Use the same multi-turn SODA examples,
order, backbone initialization, reader, schema, copy policy, decoder and update
budget for both wireVSS arms. Compare fixed codes with a small trainable lexical
residual tied across input and output. Record the extra parameters separately.
Keep BPE as an independent reference. Measure specific term reuse over shuffled
prompts, novel detail reuse, real history preference with the last turn fixed,
tone and entity preservation, repetition and blinded free conversation. Keep
earlier test labels out of training. Changing both lexical coding and data only
in one arm would make the result ambiguous.

## Reproduction

From the repository root with the E25 panel, E29 archives, browser panel and
free generations in external storage, plus the sibling compressed dataset, run

```sh
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
P=experiments/e35_coherence
python "$P/probe.py"
python "$P/words.py"
python "$P/replay.py"
python "$P/formulas.py"
```

The local inspection sample and per-slot trace go to the external e35 directory.
