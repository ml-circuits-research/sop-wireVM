# Controlled drawing corpus for the expanded menu

CPU rVSS and the 95-operation executor handled 540 generated sessions with fixed reference programs.
The independent effect check admitted 599 of 600 turns across all splits. The extra object in one chain is preserved as a diagnostic.
Only 480 admitted turns belong to training. The pilot measures data integrity and tool coverage. No policy predicted these programs.

## Running the pilot

From the repository root, use the installed reader in the sibling soplang-nlu checkout and the existing local knowledge build.

```sh
source experiments/diagram_dialogue/env.sh
R="$(realpath "$DR")/references-round"
P="$R/expanded/bulk-training"
nice -n 15 python3 -B experiments/bulk/training/generate.py "$P" --seed 731 --train-per-form 8 --eval-per-form 3
nice -n 15 python3 -B experiments/bulk/training/generate.py "$P" --verify
```

The generator requires a new output directory. Verification keeps the archive untouched, checks the fingerprints, reopens the actual saved inputs, validates the archived SOP syntax with soplang-nlu and repeats every admitted program. Diagnostics are read again with rVSS. Each scenario has its own seed derived from the template, global seed and replicate. Increasing the number of replicates preserves earlier scenarios.

## What the rows mean

- Every request was synthesized from [forms.csv](forms.csv), [lists.csv](lists.csv), [labels.csv](labels.csv), numbers and the shared [palette](../../../worlds/editor/palette.csv). There is no transcript input, user history file, API request or evaluation probe source. The 18 families each have three training templates and one each for development and test. Label pools of 36, 24 and 24 are disjoint. No exact request appears in different splits after case folding. The same operation families occur across splits.
- [scenes.mjs](scenes.mjs) constructs a board of 5–16 nodes, with edges and groups where needed, and prescribes calls and separate outcome predicates. The two-turn families make and use a selection. Each request is supervised, including the selection. An episode enters the target set only if every step works. Short scenarios do not count as long-context history.
- [worker.mjs](worker.mjs) runs the real CPU reader, validates the reading, submits typed SOP calls through the expanded policy boundary, applies the same confirmation function as the UI for the exact predeclared removals, and reopens the result. It passes the current state and current reading to the transaction. The expected effects are private to the verifier.
- [verify.mjs](verify.mjs) checks the reopened objects against the requested additions, removals, selected IDs, requested updates, unaffected attributes and ordered edges. It checks chart values, consent, undo depth, revisions, typed change receipts, and whether the reply identifies the affected objects. Property values are checked in the restored graph. The reply check does not require a verbal rendering of every changed property.
- `edition.json` identifies the generator and declarations by hash, the menu, schema, library and reader stamps, counts and refusal phases. `manifest.csv` hashes each uncompressed CSV and carries the menu and schema digests. A shard has at most 999 records plus its header. Never load `diagnostics/` as training data. Its failed attempt includes the actual reading, precondition, proposed program, failure reason and observed response when available.
- Rows under `data/{train,dev,test}/` carry `source=bulk-generated-v1` and `example=target`. The session key fixes split, template and replicate. Replay from the first turn's `initial_world` in `turn` order with that turn's `text`, `syntax` and `calls`. Use `approved_ids` only for the confirmation step. The stored responses, hashes and position counts serve as checks. Recompute current wires and observed results during training. Reference calls and future results never become inputs to earlier choices.

## Pilot results

| Split | Sessions retained / offered | Two-turn sessions | Targets / offered turns | Distinct request texts | Distinct operation sequences | Bulk operations reached | Maximum positions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 432 / 432 | 48 | 480 / 480 | 417 | 20 | 20 / 20 | 119 |
| Dev | 53 / 54 | 6 | 59 / 60 | 54 | 20 | 20 / 20 | 117 |
| Test | 54 / 54 | 6 | 60 / 60 | 55 | 20 | 20 / 20 | 115 |

A program shape counts the sequence of operations, ignoring arguments. A distinct text counts filled-in labels and numbers. These are 90 session templates and 100 turn patterns, with 60 turn patterns in training. Coverage of all 20 operations does not imply coverage of all their arguments, unusual phrasing or long mixed conversations.

The local CPU build took 57.2 seconds and verification took 9.0 seconds. The SHA-256 of `manifest.csv` was `305f6957afd24d0977581dca3f2f266483748b88ce754357c382848e07acdea9` in both runs.

## Reader and executor regression for upstream review

The development fixture `chain-4`, replicate zero, uses the synthetic request “Set up five new nodes called Opal, Coral, Willow, Zephyr and Quartz and link consecutive ones in order.” See [opal.sop](opal.sop) for the original rVSS output, preserved in reader order. Reader checkout `3ff239f1623f1d8fd6c1b5e6dbb63a859896db19` validates the circuit with no findings. Its `x4` nominal puts the five names and the first conjunction into a single head. The coordination at `x5` joins the two actions and accounts for the second conjunction.

The executor should create five nodes and four directed links, in the given order. The reader-backed literal split exposes the first conjunction as a value from the fused nominal. The enumeration currently consumes that value as another name. Check the ordered node count and every link, even when the reading passes validation and the transaction commits. The full failing record is kept in `diagnostics/dev/`. The fixture is a reader regression example only.

The actual delivered receipt shows the unintended sixth node.

> Added Opal → Coral, Coral → Willow, Willow → Zephyr, Zephyr → and, and → Quartz.
