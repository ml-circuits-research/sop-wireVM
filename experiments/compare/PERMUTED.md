# Separate experiment with permuted declarations

Can the two wire models point at a marked declaration when the preferred answer cannot be memorised by name? The typed menu with 66 operations is the control. Neither checkpoint is eligible for the public demo.

## Protocol

Reuse the control session IDs, programs, train/dev/test split, module weights, initial seed, optimizer, lengths for batch sorting, and three-pass budget. Verify the ordered program digest and action IDs against the frozen control before fitting. Select each model by autonomous effects on all 20,604 development requests. Run both selected models and the published typed controls on the ordinary test, once unchanged and once with a fixed permutation of names and unchanged addresses. Test data remains outside model selection.

During training, permute declarations within each family per session. Keep each kind paired with its fresh variant. Rewrite field and category literals in structured state and execution results, including the party categories. Keep declared cues, user words and type evidence, updating their pointers. Use only the original executor for calls and effects. Remove field.hobby, kind.group, fresh.group, cue.hobby and accept.group from the training options. The original declarations return at inference. Generated targets point to the new addresses of their real tool arguments.

Stratify the held-out requests by a direct pointer from frames.match or frames.value-kind. The question count is the number of emitted question receipts from the dialogue tools. It measures a response type. It does not certify the relevance of a clarification. The strict effect score remains unchanged.

## Running

Use a separate output directory alongside the prepared typed control from the main branch at d2de1ed2. Follow the common setup in README.md, including the dataset, npm dependencies and SQLite build. From the root of this branch run the following commands.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export CONTROL="$(realpath "$DR/compare")"
export DR="$CONTROL/continued/symbols"
node --test experiments/compare/symbols.test.mjs
PROCS=14 python experiments/compare/prepare.py symbols
WORKERS=9 python experiments/compare/permuted.py control
WORKERS=12 python experiments/compare/permuted.py fit
```

The comparison reads only the control's packed menu, models, input arrays and panel. Each result under `$DR/compare/symbols` records the model and code digests. Copy the small reports only. Keep weights, generated arrays and server files in the external working directory.

## Address diagnostic on development

The regular measurement restores five declarations between training and evaluation. This changes the numerical addresses of every dynamic wire. To distinguish this effect from the extra choices, `python experiments/compare/positions.py toolVSS` runs the selected export twice on development. Both inputs keep the unpermuted 170 training declarations. They exclude all held-out markers and expose exactly the same choices. The second run reserves five inaccessible rows at the end of the constant table, leaving the addresses of the first 170 cells unchanged. The mask forbids selecting a reserved row in every argument position. Each policy follows its own calls. This diagnosis affects neither training nor model selection.
