# Selection edits and interruptions

Use [one row per case and menu](results/matrix.csv) and the [full calls and outcomes](results/terra.json) together. These are synthetic capability checks. They do not measure either trained model or spontaneous language.

Both arms start from the same typed 66-operation library. Only the second adds the two declared [selection](../bulk/README.md) and [question](../questions/README.md) profiles and the corresponding instructions. An API decision is a single SOP call or STOP. The assistant sees the current request and public state, then its own results. It never receives the scenario, expected effects or a future turn. A failure preserves the earlier world. Every successful transaction is saved and reopened before continuing. Requests for deletion in these offline scenarios have an external consent flag. The website requires actual consent.

| Task | Cases | 66 solved | 95 solved | 66 calls / refused steps | 95 calls / refused steps |
|---|---:|---:|---:|---:|---:|
| Draw and edit | 20 | 15 | 20 | 126 / 5 | 48 / 0 |
| Leave and resume questions | 11 | 1 | 9 | 45 / 6 | 44 / 3 |

The denominator for a question scenario is one whole trajectory. The test requires the specified open obligations and observable changes at every step, including after interruptions. Some behaviors require new state by construction. A conservative confirmation before deleting Oak missed the immediate-deletion criterion. A report of unknown home city left no issue for the next answer. These checks do not grade wording or exclude every possible extra memory write. Only arrows have the full 0–3 interruption sweep here.

For 4, 8, 15 and 28 nodes, [direct reference programs](drawing.mjs) use n−1 versus 2 actions for both a fan and deleting outgoing edges, floor(n/2) versus min(floor(n/2),3) to recolor the red nodes, 5 versus 2 to create five named nodes, and 3 on each menu for a four-node chain. We compare the shorter direct plan for each menu. This is not an exhaustive planner search. All five failed old programs exceeded 12 operations. [Recorded plans](results/plans.json) also give position counts, scene revisions and verify one undo checkpoint. No input was truncated.

The 54 turns per menu cost an estimated $0.634072 and $0.364325 in logical usage (230 and 149 provider requests including retries and stops). Identical prefixes can share cached provider responses. These figures do not represent separate charges. Job `job-f87b3380e489` used Terra through PWorker. Byte-for-byte replay from the private response cache reproduced the report.

## Reproduction

Use the [typed comparison](../compare/README.md) deployment, the installed rVSS reader and the usual environment. Set `R` to the references round directory, `OUT` to an empty working directory and `JOB` to the PWorker job ID. Paid mode requires an authorized running job. Keep recordings out of Git.

```bash
E=experiments/expanded
node "$E/compile.mjs" --check
node "$E/read.mjs" experiments/questions/cases.mjs "$OUT/questions.json"
node "$E/read.mjs" "$E/drawing.mjs" "$OUT/drawing.json"
node "$E/compare.mjs" plans "$OUT"
node "$E/compare.mjs" paid "$OUT" "$JOB"
node "$E/compare.mjs" cached "$OUT" "$JOB"
cmp "$OUT/paid.json" "$OUT/cached.json"
# Entirely offline, using only the published results
python3 "$E/report.py"
```
