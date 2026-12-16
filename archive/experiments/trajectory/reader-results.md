# Which syntax reader should we use?

Use spaCy-direct with the large English parser for rapid offline preparation. Check the actual browser reader before publishing. The experiment uses rVSS at inference on the local machine. It does not measure JavaScript latency or change the demo.

[Protocol](readers.md) · [Reproduction](replay-readers.md) · [Frozen training and inference inputs](readers-frozen.json) · [Paired results](readers-results.json)

## Changing the training reader

We read all 335,719 distinct utterances of the three splits with spaCy-direct. The dedicated 16-worker run took 117.13 seconds with an empty cache. Three utterances yielded no accepted circuit. Validity tests the syntax contract. It does not establish correctness of the meaning. The original rVSS preparation included a partially warm cache and used different worker pools. See the matched sample for timings.

Each row below uses the same 125,643 eligible training turns. The two training conditions share three initializations, example order, optimization budgets and year assumption. Each reader supplies both speakers' circuits to the movement selector and the binding procedure. The two learned components are refitted on each reader. The other columns show the effect of changing readers at inference.

| Training | Inference | Exact local calls on development, 2,770 | Exact local calls on test, 3,678 | Incorrect proposals across 33,219 test decisions | Exact test trajectories with a local call, 2,594 |
|---|---|---:|---:|---:|---:|
| rVSS | rVSS | 52.53% | 42.28% | 1,427.7 | 21.15% |
| spaCy-direct | rVSS | 52.31% | 43.07% | 1,468.7 | 22.08% |
| spaCy-direct | spaCy-direct | 52.30% | 43.18% | 1,468.0 | 22.22% |
| rVSS | spaCy-direct | 52.43% | 42.31% | 1,441.3 | 21.16% |

With rVSS at inference, the change from training with spaCy is −0.22 points [−0.59, +0.13] on development and +0.79 [+0.37, +1.22] on test. That is six fewer and 29 more exact local calls respectively, as means over three paired fits. The test increase came with 41 additional incorrect proposals overall, +0.12 points [+0.03, +0.21]. Incorrect transactional proposals rose from 634 to 695.7. The test recovery of the correct movement, including stays and departures, fell by 0.20 points [−0.33, −0.09]. These intervals resample dialogues, conditional on the three fits. Both populations have been studied before.

The aggregate difference does not establish that spaCy is universally better. Its offline speed is useful, and the transfer to rVSS preserves much of the observed performance. No checkpoint was chosen by outcome. The first hybrid fit alone recovered 1,556 complete test calls compared with 1,572 for the first original fit. The archived systems remain offline proposals.

The first attempt tagged every preparation with the default reader name. The reader assertion stopped scoring. We corrected the metadata to record the actual cache key, repeated preparation and training, and verified identical input, order and three weight hashes. Both crossed reading paths now check the reader as well as the circuit digest before scoring.

## Changing the inference reader on identical text

We sampled 160 whole test dialogues by hash. All four readers saw the same 3,084 distinct texts in the same order on 16 CPU workers with fresh caches. Time includes starting the readers. Other machine activity varied. The first rVSS-trained projection was held fixed. All 1,288 eligible turns remain in the panel, including 143 with a recorded local method. [Inputs and timings](sample-frozen.json) · [All outcomes and intervals](sample-results.json)

| Reader | Wall seconds | Invalid circuits | Exact local proposals out of 143 | Incorrect proposals across 1,288 decisions |
|---|---:|---:|---:|---:|
| spaCy-direct | 3.146 | 1 | 47 | 57 |
| rVSS | 25.636 | 2 | 48 | 57 |
| brainVSS | 212.161 | 7 | 46 | 58 |
| combVSS | 186.326 | 1 | 47 | 58 |

Only one or two local decisions separate the readers. On these pairs the 95% intervals for exact local recovery relative to rVSS include zero. This is a test of changing the reader of a fixed model. It cannot decide which model would improve most if trained entirely with brainVSS.

The available combVSS combines brainVSS and rVSS. This machine used a [local c23 snapshot](comb-model.sha256) for its brainVSS component. Standalone brainVSS used the published c24 release. The two runtimes therefore have different components.

**Would combining brainVSS and spaCy help?** A [post-score comparison](complement.json) checks agreement of the actual proposed calls. All 46 correct brainVSS calls are also correct with spaCy. One is correct only with spaCy. Both miss 96. Even perfect selection between their two complete proposals would yield 47. Of their wrong proposals across all turns, 55 are identical. Combining intermediate evidence before proposing a call is a different hypothesis and was not tested.

[Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/a1a4c683/dataset/toolVSS/DISCOURSE.md#crossing-the-training-and-inference-readers) · [First spaCy-trained archive for rVSS input](../../models/toolVSS/trajectory-transfer.zip) · [Streaming parity](transfer-online.json). The archive reproduced all 52,056 movement decisions and proposed arguments with rVSS. It is 1,019,211 bytes plus the external reader. Its training dictionary has the [same dataset attribution and CC BY-SA 4.0 terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/a1a4c683/dataset/toolVSS/DISCOURSE.md). There is no chat or external service execution in this file.

## What the syntax reader may be losing

[Post-hoc source audit](reader-audit.json) · [Reproduction script](reader_audit.py). After the full and sample caches have been prepared as above, run `source experiments/trajectory/readers.sh` and `python "$J/reader_audit.py"` from the repository root. The sample cache is expected at `$BASE/sample/cache`.

On 68,481 distinct nonempty test messages, rVSS had 68 missing readings. Of 2,122 missed local calls with the first transfer fit, 39 had even one nonempty unreadable input in their prefix. A valid circuit may still attach evidence incorrectly. Among 2,625 messages with one separate “am” immediately after a clock-like number, spaCy-direct treated it as a verb or auxiliary 337 times, rVSS once. The diagnostic matches a unique free-standing “am” following 1 through 12 with optional minutes. It flags a structural risk, without assigning an operation failure to that reading.

The first transfer fit identified the local method in 3,076/3,678 recorded local calls and all arguments in 1,556. Checking evidence first gives disjoint outcomes. In 1,453 calls at least one recorded value was unavailable for its field. Of the remaining failures, 283 missed the method and 386 failed on its arguments. The order of this decomposition matters when both fail. Only 222 of the 1,453 lack exclusively dates or times. Among 224 missing clock arguments, 217 already have that value under another field, concentrated in three keys with no learned clock unit. The seven others have no such value among the possibilities. Matching a value does not establish a correct source or intent. The audit uses operation logs for diagnosis only.
