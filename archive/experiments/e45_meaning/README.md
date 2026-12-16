We compared VSA similarity and proof checks on 1,000 simulated questions with short and passive answers.<br>
Role normalization recovered every passive. No tested cosine ranked the short answer above all four errors.<br>
Use similarity to propose candidates. Require an answer supported by the question and facts for acceptance.

## E45 · Can we match an answer beyond its exact wording?

The [panel](panel.py) reuses 500 paired E44 training contexts, three verbs
and nine question texts. It is a controlled diagnostic with correlated
examples. For evaluation only, the reference name selects the full
subject–verb–object statement from the context. We construct a passive
paraphrase, keep the short reply, and construct four near misses by
changing the actor, reversing the roles, changing the verb or negating the
statement. rVSS read all 1,843 distinct strings. The constructed reference
does not enter [E46 discovery](../e46_proofs/README.md).

The test is whether each acceptable alternative ranks strictly above
**every** near miss by cosine, allowing 1e-6 for numerical noise.
[Scores](scores.json) use 1,024 and 8,192 dimensions. No threshold was fitted.

| Representation | Passive wins at both sizes | Short answer wins at both sizes |
|---|---:|---:|
| Whole VM state | 0/1,000 | 0/1,000 |
| Reply fields | 0/1,000 | 0/1,000 |
| Normalized actor, verb, patient, polarity | 1,000/1,000 | 0/1,000 |

The 1,024-dimensional state gave a reversed statement mean cosine 0.9755
and a passive 0.7833. The role vector binds hand-normalized argument roles
to values. Once normalized, active and passive have identical fields by
construction. A short reply supplies only the actor field.

The [contextual comparator](../../wirevm/tools/answer_match.py) separately
requires a unique proved answer to the question. A full statement must
also preserve the relation, its direction, positive polarity and a proved
object. It verified all 1,000 short answers and 1,000 passives, and left
all 4,000 near misses unverified. Unverified answers can include truths
irrelevant to the question. This is a narrow symbolic comparison with a
[three-verb table](../../worlds/dialogue/verb-forms.csv), with no trained
semantic model or general paraphrase claim.

As a separate diagnostic, we removed each phrase itself from the existing
26-item SODA bank. For 24 phrases with a same-family neighbor, the nearest
state or field vector belonged to that family in 13–15 cases. A match
appeared in the top five in 18 cases. These development labels measure
phrase grouping only. They do not measure appropriateness in conversation.

### Reproduction

Use the [E46 prerequisites](../e46_proofs/README.md#reproduction) from
the repository root, then run

```sh
python experiments/e45_meaning/evaluate.py
```
