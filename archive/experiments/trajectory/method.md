# Movement, bindings and the effect on the response

[Protocol fixed before training](protocol.md) · [Separate follow-up](frames.md) · [Source archive](../e37_planning/services.json)

## What constitutes a step

At user turn t the observed prefix is the ordered sequence of pairs (previous system utterance, current user utterance), through t inclusive. The first system entry is empty. The last **observed** call establishes an active service and previous method. There is no score before such a call. The assistant has many possible ways to answer without an operation. All of them share one outcome on this axis.

The possible movements are staying in this frame without making a service call, leaving the frame and proposing one of the methods of the current service. The label comes directly from the next logged call, or its absence. Leaving is observed whenever a different service runs next. In particular, leaving does not predict which other service runs or what arguments it needs.

[The archive projection](prefixes.py) drops intents, states, actions, annotations of value spans and the list of services used by the entire dialogue. It retains human-paraphrased text and the recorded simulator inputs and outputs. The [audit](audit.json) independently strips the archive before repeating the projection. No test dialogue has exactly the same utterance sequence as a training dialogue. Some final pairs of utterances with their active frame match training. The test populations have been used in earlier investigations.

## Which part of memory is learned

For each rVSS circuit, form the two existing normalized 1,024-dimensional VSA bundles from [the destination projection](../../wirevm/tools/destinations.py). One contains literals. The other binds each role to its value or the type at the end of a reference. Repeated mentions can interfere. The two vectors cannot recover every edge of the original graph.

A shared affine transform, layer normalization and tanh project each point to 64 coordinates. A GRU updates a 96-dimensional state from the two text projections in speaker order. The scorer of each local option sees the state **before** the current pair, the current pair, a description of the local geometry and the projected public contract with its products against the two utterances. The geometry includes whether the candidate repeats the preceding method, required and optional role counts and their overlaps, and transaction flags. Contract terms come from its public name, description and argument roles. The two non-method choices use separate indicators. Changing menu order permutes the method scores.

The current-message condition zeros the preceding system projection and the earlier state. The exchange condition zeros just the state. The trajectory condition uses both. Clearing the state of an already trained trajectory model tests reliance on that state. Clearing it can also put the model off its training distribution. The independently trained exchange comparison addresses that limitation. All arms share the same network allocation, including unused GRU weights in the restricted conditions. The logits do not receive candidate argument values. The previous frame is given to every model.

## Which part retains exact evidence

[The binder](binder.py) keeps source offsets and turn numbers separate from the learned state. It uses the existing [role and value scorer](../../wirevm/tools/discourse.py) and its tree fitting procedure, with speaker and observation tags. A value can appear in a previous call, be unique among the possible rows given previously disclosed evidence, or match an utterance under the same field in a public enumeration or the training call vocabulary. Literal matching uses tokenization and case folding with an rVSS witness. All compatible rows must agree to grant a result link. On a tie for a selected argument or absent required evidence there is no complete proposal. Older links are candidates and can be obsolete. An observed binding never proves the user authorized an action.

All selectors share the same binder and its entire prefix. Consequently an exact call in the current-message condition can already include values from older turns. The comparison isolates the **choice of operation**. An advantage from copying older values is a different measurement.

The follow-up adds [a calendar and clock codec](../../wirevm/tools/value_frames.py). It uses a reference year derived only for this archived simulation. The runtime caller must supply a year to interpret an utterance with a month and day but no year. No relative date or timezone resolution is implied. The shifted-year test changes this one assumption, retaining the original observation history. It tests sensitivity of selected arguments rather than alignment with a second recorded dialogue.

## Exact measurements

* The exact local outcome requires the correct method, all and only its recorded arguments, and the corresponding canonical values. The optional evidence diagnostic checks whether the raw values are available anywhere, even under a different role. The binder ceiling supplies the recorded method while retaining all of the learned argument decisions.
* A wrong proposal is a complete local proposal differing from the recorded local call. Separate counts measure local proposals on a departure or with no logged call, and transactional errors. The wrong counts exclude blocked proposals. A blocked proposal still fails to recover its target.
* A trajectory with at least one local call passes only if every eligible decision matches. A departure requires the departure signal. Each step is conditioned on the actual recorded prefix. No externally visible action is performed.
* The collision procedure forms deterministic pairs of different dialogues in lexical order of dialogue ID and turn. Each pair shares a user utterance and a previous service and method, with different recorded movement labels. Each dialogue is used at most once. The stricter control also requires the immediately preceding system text to match. These observations are naturally occurring contrasts, with other uncontrolled differences.
* The consequences for answers use the [previously verified first isolated run](../effects/provenance-live.json) on its disjoint observation panels. Intersection with a predicted movement would block the original answer. Count correct answers lost, errors prevented, and unsolicited deliveries prevented. This intervention evaluates suppression of a read, without substituting a new answer.
* Each table uses the counts from three fits. Differences in percentage points use the mean across fits inside each resampled cluster. Resample whole dialogues, or the disjoint pairs, 10,000 times with seed 8417. Intervals describe variation over these conversations. They do not estimate uncertainty over all possible model initializations.

## Reproduction

From the repository root, use the pinned Schema-Guided Dialogue archive and sibling rVSS checkout as in [the observation study](../effects/README.md). Use Python with NumPy and PyTorch. The tree fitting interpreter additionally needs scikit-learn 1.9.1. The numerical check below uses NumPy 2.5.3 there. Keep the English time locale. Set FIT_PYTHON to the corresponding interpreter if separate. Raw archives, rVSS caches, tensors, vocabularies and transient weights go into sibling external storage. The previous numeric ledgers in the sibling dataset checkout are needed for the read intervention.

```bash
source experiments/trajectory/env.sh
python "$J/audit.py"
python "$J/evidence.py"
python "$J/cache.py"
python "$J/prefixes.py" train dev test
CUDA_VISIBLE_DEVICES=0 python "$J/learn.py" train
CUDA_VISIBLE_DEVICES=0 python "$J/learn.py" freeze
CUDA_VISIBLE_DEVICES=0 python "$J/invariants.py"
OMP_NUM_THREADS=4 "${FIT_PYTHON:-python}" "$J/binder.py"
OMP_NUM_THREADS=3 "${FIT_PYTHON:-python}" "$J/calendar_frame.py" --fit
python "$J/evidence.py" --all
python "$J/score.py" --publish
python "$J/frame_score.py" --publish
python "$J/online.py"
python "$J/online.py" --framed
```

The first run overlapped reading and training. It used `python "$J/prefixes.py" --user-only train dev test` followed by `CUDA_VISIBLE_DEVICES=0 python "$J/learn.py" train --views current --user-only` and later `CUDA_VISIBLE_DEVICES=0 python "$J/learn.py" train --views exchange trajectory`. The freeze command checks the current utterance vectors and aligned rows of that shortcut against the full preparation. The selectors receive zero system evidence in the current condition either way.

Publication refuses to overwrite different ledger contents. To verify published aggregates without training or the source archive, run the following with the sibling dataset checkout.

```bash
source experiments/trajectory/env.sh
python "$J/score.py" --verify
python "$J/frame_score.py" --verify
```

For the [support decomposition](support.json) and [post-score crossing](crossed.json), run the following after the original binders and ledgers are available.

```bash
python "$J/support.py"
python "$J/crossed.py"
```
