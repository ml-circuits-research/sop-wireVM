We re-ran the E42 memory test on 100 sessions with held-out wording and intervened at three boundaries.<br>
9 pairs passed normally, 9 with perfect projection, 72 with a complete index and 80 with prescribed calls.<br>
Keep storage decisions and slot extraction separate. Pause new deduction work to focus on conversation.

# E52 · Where information disappears

Count both owners correct per session. Each query starts from an independent copy after the same assertions. A single correct query also needs evidence. These are diagnostics on familiar development failures.

| Intervention | Correct writes / 250 | Queries / 200 | Pairs / 100 |
|---|---:|---:|---:|
| Unchanged E42 | 80 | 62 | 9 |
| Correct projected facts after resolve | 82 | 64 | 9 |
| Complete index available to recall | 80 | 149 | 72 |
| Prescribed sequence, unchanged projections | 214 | 170 | 80 |
| Prescribed plus perfect projection | 250 | 200 | 100 |
| Prescribed plus complete index | 214 | 200 | 100 |

The projection oracle replaces the **result** of resolve for a fact, conditional on calling it. This is a slot-level reader control. All 200 original questions already project correctly. A separate intervention replaces the entire input with canonical wording and changes policy features too. It gives 80 pairs. It cannot isolate parser quality.

On the original inputs 168 of the 170 failed writes start with the social menu. Forcing only the write sequence recovers 74 pairs. Forcing only the question sequence leaves 9. Perfect retrieval among records actually written leaves 9 too. A complete independent index of original assertions bypasses missing writes only when recall is invoked. These controls do not establish that retrieval is the main error. The 36 remaining unprojectable assertions under the prescribed sequence involve hobby values outside the single nominal complement supported by resolve.

Use the pinned E42 ZIP and E38 inputs. From the repository root with the project environment and reader available run

```bash
export PYTHONPATH=.:experiments/e38_dialogue
mkdir -p ../external-data/wirevm/{e38,e52}
python experiments/e38_dialogue/read.py
python experiments/e52_audit/memory.py
python experiments/e52_audit/oracles.py
python experiments/e52_audit/questions.py
python experiments/e52_audit/forms.py
```

[Baseline and partial interventions](memory.json) · [Oracle counts](oracles.json) · [Mined forms](forms.csv) · [Checks](forms.json)

Event questions use training interactions in modules 0–119. Keep wh-questions following a declarative and recurring at least twice within a module. Count is a lower bound after that filter. Keep the most frequent licensed wording per normalized graph, tense and question type. The deictic vocabulary and tense licenses are explicit design choices. SODA supplies the actual words, IDs and graphs. Persona rows are separate KB data. Each realization must pass decodeNL with punctuation restored, identical reader output and schema validation.
