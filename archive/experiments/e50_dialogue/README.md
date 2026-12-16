We replayed the E48 toolVSS checkpoint on 20 four-turn conversations with its own prior replies.<br>
It asked 64 questions in 80 turns and returned 13 empty replies. Topic extraction was the first call 62 times.<br>
Keep this checkpoint as a control and train a broader dialogue policy. The comparison is in progress.

# E50 · General dialogue with toolVSS

## Owner objective

> rafin3aza datsetul sibantren3aza toolVSS pina e decebt ca chatbit general, gindeste rezonabil, raspunde fluent si rezonabil

The requested product is a small, locally usable English assistant that
follows a conversation, replies naturally, uses evidence for factual claims
and handles uncertainty. Keep processing in general tools. Module-specific
search during preparation is allowed. The deployed policy must choose from
the common legal menu with no task identifier or reference reply.

## Review snapshot before training

* [Baseline responses and executed calls](e48.csv) and [counts](e48.json)
  come from the E17 diagnostic. It is visible during development. The
  first example asks “What kind of minutes?” after a ferry passenger says
  they have a few minutes. Exact repetition is zero, which masks repeated
  use of the same question frame. We need dialogue-level evaluation.
* [E48](../e48_reasoning/README.md) gives the original mixture and training
  choices. [E49](../e49_controls/README.md) isolates source use and turn
  loss. The local E48 ZIP and the public browser release remain unchanged.
* The active work is in sop-wireVM. The [v2 data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/815f7908fd2e1a11ab4cf1e515bf15300f8f0da4/dataset/toolVSS)
  remain pinned. New training modules get distinct manifests in the same
  dataset repository. Cache files and raw source text stay in external-data.

## Current plan and review questions

1. Rebalance dialogue supervision. In E48, 6,170 of 7,065 new conversation
   rows taught questions about a noun. Mine broader dialogue moves from
   SODA training modules 0–119, existing conversational exercises and
   independently labeled affect data. Keep social formulations as data.
   Deduplicate prompts and avoid counting repeated training presentations
   as new information. Keep the final 25 SODA modules separate.
2. Make the next decision depend on the utterance, recent speaker-tagged
   history, prior actions and inspectable evidence. Compare a small learned
   lexical and structural scorer alongside the existing VSA policy against
   E48. Record the exact representation, parameter count, routing and
   ablations. No external language model writes replies or training labels.
3. Retain checked memory, catalog lookup and SOP deduction. Test context
   continuity, corrections, speaker identity, implicit follow-ups, polarity,
   requests to listen or stop asking questions, unrelated topics, unsupported
   requests and the ability to change subject. Explore grounded content
   tools where the corpus shows a gap. Log tool refusals and raw failures.
   No prompt-specific answer branches or silent substitution of gold replies.
4. Verify each published supervision trace by execution. Keep sources and
   reader circuits, compact model distribution and a reproducible fit.
   Re-run the existing proof, swapped-value, memory and catalog controls.
   Report regressions separately from conversational improvements.
5. Main comparison is blind preference over complete conversations, with
   anonymized order, ties allowed, first failure and evidence turn recorded.
   Use separate evaluation-only conversations, including longer exchanges
   and unseen wording. A local judge is secondary to inspectable transcripts.
   Track relevance and continuity, inappropriate questions, repeated frames,
   unsupported claims, empty replies, appropriate uncertainty and fluency.
   A reduction in question marks alone cannot qualify a release. Report
   both automatic checks and actual dialogues. Keep unresolved issues open.

## Reproduce the baseline

Use Python dependencies and the sibling soplang-nlu, sop-llm-dataset and
soplang-words-lib repositories described in E48. From sop-wireVM run

```sh
export PYTHONPATH=. SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export WIREVM_CACHE=../external-data/wirevm/e43/cache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
python experiments/e50_dialogue/panel.py
```
