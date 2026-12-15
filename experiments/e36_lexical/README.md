We compared fixed and learned literal codes over 36 SODA modules.<br>
Learned codes recovered 28 vs 17 details, but the stable blind vote favored the control 41 to 21.<br>
Close free-generation training and leave the E29 demo frozen.

## Final checkpoint

[Stage 12](paired-12.json) covered 260,328 dialogues and 23,682,369 wires.
Both models received 19,551 updates. The paired 95% intervals for detail reuse
and fixed-message history both include zero. The [original order](judgment-12.json)
favored the control 64 to 33. The [reverse order](judgment-12-reverse.json)
favored it 60 to 50. [Across both](judgment-12-stable.json), 53 judgments
changed. The [resource rule](decision-12.json) did not support wider codes.
The owner ended this comparison at 36 modules. Earlier longer-run planning
notes below are historical. Both exports and the optimizer state were
saved before termination. No further stage is scheduled.

## Fixed current message

[Original E29 evaluation](../e29_facts/trajectory.py) replaced all three messages,
including the current user turn, on the SODA development split. [E35](../e35_coherence/README.md)
isolated the influence of the earlier exchange on that same split.

Here [prior.py](prior.py) uses [the E26 sampler](../e25_point/history.py) on the
separate 3,072 SODA test conversations. Replace just the first user/assistant
exchange with the next one of the same length in wire positions. Keep the third
message, fourth reply and absolute positions fixed. Count lower mean action
cost for the supplied reply as a win. A tie within 1e-6 nats receives half credit.
E29 adds literal strings with count one, hence they have the same preference
for copying as out-of-vocabulary input. To match E26, exclude pairs requiring
any of those extra strings as direct output actions. The separate no-copy subset on E29 support
avoids comparisons where a literal would be spelled in one context and copied
in the other.

| E29 wire12-8 before training | Pairs | Wins | Real history preferred |
|---|---:|---:|---:|
| Original E26 support | 2,633 | 1,970 | 74.82% |
| Expanded E29 support | 2,918 | 2,180 | 74.71% |
| Expanded support, neither side copies | 2,811 | 2,092 | 74.42% |

[Scores](wire12-8-prior.json) are conditional on a reference answer. No evidence
of long-term memory or coherent generation follows from these scores alone.

## Matched training design

Both arms start with the same quantized E29 wire12-8 predictor. They continue
the same 36-module continuation from a **145-module pool** using the E28 turn conversion and
train split. The E28 manifest counts 1,041,763 conversations with 94,636,213
input and reply wires in those modules. This is re-exposure to dialogues used
in pretraining. No manual formulas, factual QA, ratings, external text features
or auxiliary search enter this additional pass. The control is trained equally
long. A comparison to the earlier published weights alone would include the
effects of extra exposure and the different domain mix.

* Both have 12 layers at width 384, the same 2,048-dimensional wire point, the
  same fixed 384-component lexical summary, and the same action inventory.
  The fixed arm has 23,547,456 parameters. [The learned arm](lexical.py) adds
  98,654 rows of 16 parameters and one 16 × 384 projection for 25,132,064 total.
  A row corresponds to an exact literal string, including capitalization. Some
  strings span multiple words. Inputs outside the inventory retain their fixed
  encoding and copy route. This experiment does not change vocabulary coverage.
* The same trainable residual is added to the lexical channel of a wire and
  to the codebook used by the field GRU and its output scores. The input sums
  residuals over available literals and divides by the square root of their
  count. A zero table at initialization preserves the exact original function.
  The extra IDs are only for lookup and are stripped before the transformer.
  [check.py](check.py) checks both gradient paths, every index through float16
  transport and identical starting hidden states and action book on a real input.
* [Training](train.py) uses one stream with identical windows, batch size 16,
  targets and update count for both arms, matched dropout seeds, AdamW,
  backbone rate 0.00012, code table rate 0.002 and new projection rate 0.00012.
  Both optimizers are saved after each group, including the final singleton.
  The initial paired GPU loss agreed at 1.002278. The number of new parameters
  and a single random seed limit attribution. A null result would weaken the
  hypothesis for this intervention and training budget.
* Stage 01 is an early engineering readout. Stage 12 is the final checkpoint.
  [Free generation](free.py) reuses the original E25 scripts, 88-position input
  policy, SOP decoder, copy mechanism, decodeNL and greedy generation after
  rowwise int8 packing. Compare new-detail reuse on 896 eligible follow-ups,
  E26 history preference and blind chat. Report syntax, repetition, recall and
  tone coverage alongside these. [compare.py](compare.py) resamples paired
  sessions. These intervals do not address seed variation or shared distractors.
* [Blind review](blind.py) presents the same 131 social turns with each arm's
  preceding answers, randomized order and masked names. A local Qwen judge
  grades the last reply for naturalness, fit, continuity and appropriate detail.
  Both acceptable and both poor are separate outcomes. Net preference is the
  difference in wins divided by 131. Order, key and individual reasons stay
  outside Git. The first 30 shuffled pairs also form a human review sheet.
  No feedback is used in optimization. This is a previously used development
  panel and a single automated reviewer, not an independent human benchmark.

## Resource decision at 36 modules

Added at 08:18 CET after the stage 01 history scores were available and before
any stage 12 training or results. The user proposed allowing an earlier switch
to a 48-component variant and permitted extra GPU time to resolve small effects.
The [decision](decision.py) compares B16 with fixed on the first 36 modules
(stage 12). Require all three of the following before reallocating the control budget.

1. More hits out of 896 eligible new details.
2. Higher earlier-exchange preference on the original E26 subset of 2,633 pairs.
3. More wins on the 131 anonymous comparisons, counting neither and tie as zero net.

In addition require a positive lower endpoint of the paired 95% bootstrap
interval for detail reuse or net blind preference. This is a resource heuristic
under repeated evaluation. It does not establish a statistically confirmed
architecture advantage. Keep the control under ties, weak evidence or a mixed
result. Training can continue while a panel is pending. If the decision favors
switching, retain the matched control receipts and compare B48 from the same
E29 base against B16 at equal update counts. Both arms use the same reader and
data order. Do not compare unequal exposure as an architecture effect.

### Position control

The first stage 01 judge preferred the first position 79 times and the second
18 times. At 08:44 CET we added a second blind presentation of every pair with
the order reversed, keeping all messages, instructions and decoding parameters
unchanged. Report both runs. Additional stable wins require the judge to pick
the same model under both presentations. Any disagreement contributes zero net
credit across the same 131 turns. Before switching to B48, also require a
positive stable net preference. If relying on preference for a positive
interval, require that result under stable scoring too. This additional check
can only make a switch less likely. No stage 12 data had been evaluated.
Truncated judge outputs are discarded. The identical request is retried with
room for the complete reason, without changing any completed votes.

## Separate pointVSA diagnostic

[point_candidates.py](point_candidates.py) replays 256 E34 evaluation conversations
using the supplied earlier wires. For each string slot it ranks the 98,654
inventory entries plus available user strings by unbound similarity. The wire
rows require **every** literal to be present in its own top K. The last row
also requires the predicted type, arity and ordered keys to match the reference.
This is optimistic about combinations. It supplies the true prefix, ignores
stop decisions, references and enum correctness, and does not choose a completed
reply. Several different replies could be plausible.

| Reference coverage | Eligible | First | Top 5 | Top 10 | Top 50 |
|---|---:|---:|---:|---:|---:|
| Literal with supplied address | 7,142 | 1,940 | 2,159 | 2,191 | 2,308 |
| All literals on a wire | 4,642 | 1,457 | 1,618 | 1,637 | 1,695 |
| Predicted shape and all literals | 4,642 | 1,385 | 1,530 | 1,541 | 1,581 |

[Counts](point-candidates.json) reproduce E34 top one. Cosine regression
toward a single normalized target favors the direction of the conditional
mean of normalized targets in expectation. That fact does not establish how
often this particular trained network confuses different continuations. A
mixture of separately weighted predicted points could represent ambiguity.
The current chat selects one shape and one set of values per point.

## Concurrent inference

The first control social panel ran sequentially on CPU. The [concurrent
runner](batch.py) groups calls to the same transformer, GRU, score matrix
and literal lookup across separate sessions. It keeps private histories and
uses the existing Chat prediction and response code. The longest session in
each batch determines the right padding. Causal attention keeps the extra
positions out of earlier predictions. The [parity check](parity.json) matched
text, SOP circuits, stop status, trimming and drift on all 178 control turns
and the first four learned sessions (12 turns). The batched run of the 178
control turns took 23.53 seconds including model load, with concurrent training.
This sample does not guarantee identical rounding on arbitrary near ties.
The long panels use the batched path for both arms. The remaining checkpoint
comparisons use the batched path for all panels.

## Reproduction

Use the training environment in the repository root with the E28 progress
manifest, E29 archives, E25 panel, sibling compressed dataset and the existing
local evaluator. The scoring and judge jobs can wait on the training process
in separate shells. Use the same external directory through all stages.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
P=experiments/e36_lexical
python -m pip install --target ../external-data/wirevm/e36/eval-packages greenlet==3.5.6
python "$P/prior.py" wire12-8
CUDA_VISIBLE_DEVICES='' python "$P/check.py"
CUDA_VISIBLE_DEVICES='' python "$P/point_candidates.py"
bash "$P/run.sh" &
until test -s ../external-data/wirevm/e36/train.status; do sleep 1; done
bash "$P/score.sh" &
until test -s ../external-data/wirevm/e36/score.status; do sleep 1; done
bash "$P/judge.sh" &
wait
```

For stage 01, start the scoring watcher alongside training to export the first
checkpoint before the next group overwrites resume.pt. The stage 12
predictors are exported by the trainer. Keep prior progress, optimizer,
inspection data and unmasked grades in external-data/wirevm/e36.
