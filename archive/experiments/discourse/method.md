# Data, projections and reproduction

The [pre-measurement protocol](protocol.md) sets the population, masks, model sizes and metrics. The [mathematical description in Romanian](geometry.md) explains the reachable set and the two sources of error. Every [source fingerprint](source.json) covers unique normalized user messages and schema descriptions in that split. The contract description overlap uses the supplied schema text directly. The user words must have a reading. No unreadable user decision is dropped.

## Training audit

[The training audit](audit.py) counted 50,623 recorded operations. Of these, 13,338 have all their value strings in the transcript up to the current message, after case folding, tokenizing and ignoring punctuation. Allowing canonical values in earlier machine acts and call arguments raises this to 32,801. The check ignores role and negation. This describes availability only. Prior raw service result rows are excluded. [Counts](audit.json).

For any deterministic mapping of a normalized message to one recorded operation or no call, at least 12,780 training decisions must disagree with the record. Within each identical-input group we subtract the largest target count from the group size and sum these differences. Including the previous machine utterance reduces this lower bound to 137 errors. Most such inputs occur once. The bound does not say whether the older evidence necessary for the arguments can be recovered. Neither comparison fits the actual predictor.

## Learned parameters

The train-only dictionary maps token sequences to possible field/value pairs. Counts come from user annotation pairs of equal length in the two lists of surface and canonical values. A training dialogue's dictionary uses only the opposite SHA-256 fold. Both dictionaries at test are replaced by their union with combined counts. A public categorical enumeration can introduce an unseen value. This method can miss novel words or learn a misleading link from an earlier time or domain.

The [projection](../../wirevm/tools/discourse.py) advances by adding typed witnesses for a user observation or the machine's actual previous acts and arguments. It never reads the current user annotation at prediction. Each operation gives a coordinate frame. Field names are matched literally, including across services. Service agreement is a feature. The move scorer gets counts of reachable roles, evidence age, previous act types, relation to a previous operation or service, descriptor overlap, current circuit shapes and lexical roles. The binding scorer gets source types, agreement, age, competition and membership of the observed word in syntax roles. The models share a vocabulary of the 64 most frequent training form and literal combinations and the ten observed roles (cap 24), plus the machine action vocabulary. No specialist model per service. No external language model. The recent condition gets the same absolute turn number.

Each eligible (turn, operation) is a binary training row. An unavailable correct operation contributes no positive row. For an eligible recorded operation, each (role, candidate value) is an additional binary training row. The trees predict the recorded choice and matching role bindings. The [fitter](fit.py) saves numeric arrays plus vocabulary as compressed NumPy files in external storage. It checks the portable scorer against the training library before saving. The [evaluator](score.py) reruns every decision with opaque IDs for already grounded values. At this point the words, role labels, evidence order and ambiguity counts are unchanged. Exact agreement includes the chosen source after renaming. This does not establish robustness to changing words before parsing.

## Reproduce

Use the NLP environment from [setup](../../spark/README.md), the [pinned SGD source](../e37_planning/services.json), a sibling soplang-nlu with rVSS and the sibling dataset checkout. The fit additionally uses scikit-learn 1.9.1 and NumPy 2.5.3. Set FIT_PYTHON to that environment's Python if separate. The other commands require no scikit-learn.

```sh
export PYTHONPATH=.:experiments/discourse
export WIREVM_CACHE=../external-data/wirevm/discourse/cache
JOBS=16 bash experiments/discourse/replay.sh --fit
python experiments/discourse/verify.py
python experiments/discourse/trace.py 0
python experiments/discourse/trace.py 0 --arm recent
```

The trace command takes a zero-based dialogue index in test archive order. It displays one decision at a time and the source turn of each proposed binding. The next step always resumes the recorded trajectory. No user-facing reply or external action is performed. The verification command needs only the paired numeric ledger and code, without the archive, reader or fitted models. It verifies the ledger and aggregate arithmetic, while the full replay also tests the projection.
