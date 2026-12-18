# SimulatedConversation · unfinished training sessions

This separate review pool contains attempts with at least one committed transaction and unmet private objectives.
The JS executor reproduced each saved transition, including rejected steps and rollbacks.
Only individually justified decisions on a safe prefix can become supervised examples.

The simulated human alone sees the private objective. The assistant receives public wires and the current request, with history disabled and protocol=single-sop-wire. The training process reconstructs the prefix. It has no access to the private objective, termination reason, outstanding goals, future wires or external model feedback.

In edition.json, retained counts archived attempts in this partition. completedGoals and family success counts describe the original run. Costs for all attempts are shared with the successful partition and must be counted once. In sessions, missing names the unmet predicates and termination records why the conversation ended. Replay must reproduce those predicates exactly. Join turns, steps and contexts by session, turn and step. Public wires can grow inside a transaction. The saved world changes only on commit. Neither this record nor a successful transaction is a training verdict.

Use the [review procedure](https://github.com/ml-circuits-research/sop-wireVM/tree/main/experiments/simulated_conversation/training.md). Never use this partition for development or evaluation.
