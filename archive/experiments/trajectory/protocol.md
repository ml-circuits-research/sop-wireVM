# Which movement has the dialogue reached?

The previous [change of position](../effects/linked-results.md) held the requested axes fixed. The executor could supply a different value even when the learned decision was insensitive to history. Here the decision itself must change.

## Decisions before fitting

Take **all** user turns following at least one recorded operation in the pinned Schema-Guided Dialogue archive. The last operation fixes a local coordinate frame, namely a service, a method and the public contracts in that service. The next recorded system turn either has no operation, leaves this frame, or applies a particular local method. A departure signal does not identify a destination outside the frame. Report it separately. A turn without an operation can still require a spoken response.

Only rVSS readings of utterances, public contracts, and the log of calls, parameters and results are available. The after-state is used as the target during fitting. Discard state, active intent, span and act annotations from the input. No pretrained language model, annotation lexicon, human or LLM labels. Treat logged calls as demonstrations within a simulator with human paraphrases. They do not establish that the recorded step was the only acceptable one.

Fit a common neural score over local contracts, plus abstention and departure. Use the same three initializations (3101–3103), twelve passes of AdamW with learning rate 0.002, batch size 256 dialogues, no resampling or checkpoint selection. Use categorical cross entropy on all eligible turns and take the maximum score. Vary only the dialogue evidence for **selecting** a movement.

* Current sees the latest user circuit and the frame.
* Exchange adds the immediately preceding system circuit.
* Trajectory sees the same pair plus a recurrent summary of all earlier text exchanges in order. The hidden state starts empty on each dialogue. No absolute turn or speaker IDs, service IDs, act labels, table contents, ages or call arguments enter these selectors.

Use one shared evidence binder after selection, with access to the entire causal prefix for **all** selectors. Train it on logged local operations. A value must have a source under its role in previous calls or results, or have a surface match in the dialogue from the public schema or training log. Build the log vocabulary on disjoint halves by dialogue during training. No date parser, manual synonyms or invented default values. Use the existing discourse binding scorer and unchanged zero logit cutoff on optional fields. Missing required evidence blocks a proposal. Never execute an external operation.

## Measures

The primary contrast is **trajectory minus exchange** on exact local operations, including every argument. Also show exchange minus current. Report wrong proposals on local operations, local proposals on turns without any operation and on departures, method selection before binding, departures recognized, exact recovery on services absent from train, and the maximum recoverable by the common binder even with the next method supplied. Separate transactional proposals. Count complete local decision sequences across dialogues that include at least one local operation, under recorded prefixes. An abstention does not earn credit for a departure. A binder failure cannot turn a wrong move into a correct decision.

Inspect matched pairs across different dialogues with identical user text, active service and preceding method and **different next movement classes**. Sort by dialogue and turn, greedily pair disjoint dialogues within each split, including each dialogue at most once. Require both movements correct. Also test the stronger collision with the preceding system text fixed. A pair can reject a memoryless selector. It cannot identify which part of the history caused the difference. Report how much signal remains when the recurrent state before the final exchange is cleared at inference. Use the same weights.

Compare exact, wrong and unsolicited proposals on both development and test. Use all fits, paired 95% bootstrap over whole dialogues (10,000 draws), or disjoint pairs for pair outcomes. These are previously explored splits. A survey already used labels to count collisions. Freeze predictions on both splits before scoring. Do not promote a model merely for more frequent proposals.

As a downstream check, on the existing disjoint observation panels measure what happens to **actual verified read answers** if a predicted change blocks the prior read. Use the existing first isolated fit, unchanged. Show lost correct answers as well as prevented errors and unsolicited deliveries. Simultaneous actions can be legitimate. This is an intervention on the read path only. No change to the default or demo.
