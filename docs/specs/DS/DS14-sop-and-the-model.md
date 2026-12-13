[Specifications](../README.md) › DS14 SOP Lang and the model

# Where SOP Lang is, and where it is not

> **DS14.** Explains what is built.
> **Requirements:** [UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers), [UR-04](../UR.md#ur-04-instructions-are-twires) · **Functions:** [FS-02](../FS.md#fs-02-twires-instructions-that-are-sop-lang-wires) · **Qualities:** [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "Is the training and the operation explained well? The audience is programmers, not ML researchers. Write these things in separate pages, and explain them to me too. Is it a kind of SOP Lang modality, or how?" ([UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers))

This page answers a frequent question: is the learned part "SOP Lang"? Short answer: everything the system
reads, writes, executes and keeps is SOP Lang; the model itself is not. It is a table of numbers that chooses
among SOP wires.

| Part | Form | SOP Lang? |
| --- | --- | --- |
| The problem | a circuit of `syntax.*` wires from soplang-nlu | yes |
| Numbers of the text | `@q1 vm.num value=8 of=$w3 unit="shelves"` | yes |
| KB and context memory | wires (`@k.dozen k.number word="dozen" value=12`, `@p1.r2 …`) | yes |
| A TWire's contract | a type and slots in `schemas/wirevm.sop` | yes |
| A call | a wire: `@t1 tool.mul a=$q1 b=$q2` | yes |
| A derived result | a wire with its origin: `@r1 vm.num value=104 by=$t1` | yes |
| An engine's rules | wires (`worlds/kin/rules.sop`), run by sopworld | yes |
| A trace, an answer with its proof | a circuit | yes |
| A TWire's meaning | Python code (or an engine) | no: code that a wire names |
| The features | integers computed in Python from the wires | no |
| **The model** | 262,145 floats and a vocabulary, in `model.npz` | **no** |

## How to think about it

SOP Lang is the **language of the machine**: its memory, its instructions and its history. The model is the
**part that picks the next instruction**. It looks at wires and returns one choice among calls that are
themselves wires. The arrangement is like a chess program: the board, the moves and the game record are in
the notation of chess; the evaluation function that ranks moves is a table of numbers.

Because of this split:

- **Everything that happened can be read as SOP**: which call, on which wires, with which result, resting on
  which words of the text. The model's part in it is one choice per step, and its probability.
- **What the model knows cannot be read as SOP.** A weight says "the fact '`tool.mul`, and parameter b is in a
  clause with *each*' adds this much to the score of a call". That is a tendency, not a rule; there is
  no way to turn the table into a rule base that does the same thing.
- **Hard knowledge belongs in wires, soft preference in the model.** "A dozen is 12", "a grandparent is a
  parent's parent", "never more than 100 pencils": wires, in the KB, an engine's rules or the context.
  "In a sentence with *each*, multiply": the model, because it is a habit learned from examples and may need
  exceptions.

## Could more of it become SOP?

Some of what is learned can be turned into wires later, and it is in the plan:

| Learned thing | As SOP | State |
| --- | --- | --- |
| A sub-sequence of calls that recurs in many traces | a macro TWire: a new instruction whose meaning is the sequence ([Self-learning](DS04-self-learning.md#later-new-twires-from-traces)) | not built |
| A regularity between the shape of a sentence and the call it leads to | a rule wire proposed for review, then run by an engine | not built; an idea |
| The choice itself, step by step | stays in the model | — |

The model will always be numbers. What the project gains from SOP Lang is that the model's inputs, outputs and
consequences are explicit and checkable, so its numbers never act unseen.
