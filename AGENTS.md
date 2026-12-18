# Notes for coding agents

- Owner decision, 18 December 2026. Name model strategies truthfully. toolVSS and wireVSS use no LLM at inference, including on errors. toolLLM is explicitly fine-tuned. apiLLM is external and requires a deliberate opt-in. LLMs may teach, generate data and judge results offline. Keep generated proposals separate from executor-verified effects and never expose private goals to the assistant. Use pworker for server model requests. Browser API calls use the user’s own provider settings. Never commit keys, credentials, raw API logs or owner conversations. The owner authorized training on simulations on 18 December. Keep the source modules separate in sop-llm-dataset. Keep the original reviewed cohort intact. The owner also authorizes separate train-only open dialogue and SODA batches supervised by the teacher after independent executor replay. Track their weaker, technical admission criterion. Exclude private objectives, unobservable repairs and evaluation data.

- Run training through the workspace **pworker** scheduler. Use the [small-model job and preflight](experiments/compare/README.md#training-through-pworker) and the [Ploinky Workers runbook](https://github.com/AssistOS-AI/Ploinky-Worker/blob/main/docs/training.md). Plan first, submit once, record the ID and monitor the original job through completion. Verify actual recovery checkpoints and input digests before a retry. Keep the language model paused until the owner explicitly resumes it.
- Commit each verified fix as a focused change and report the commit and test status at each phase. Keep experimental branches separate from published models.
- Retrain both toolVSS and wireVSS in every small-model round on the same verified inputs. Report drawing and dialogue separately. Run toolLLM at the agreed milestones.

- **Two rules bound the code** (`docs/specs/DS/DS30-core-and-tools.md`; `tests/test_architecture.py` enforces them).
  (1) The syntactic analysis comes from soplang-nlu: write text, never syntax wires; circuits come through
  `wirevm/reading.py`. (2) All processing goes in tools (`wirevm/tools/`: TWires, loaders, checks). The core
  (`vm.py`, `twires.py`, `think.py`, `search.py`, `model.py`) manages the machine, searches over variants and
  queries the model; put no logic for solving a kind of request there. The model names no key and no wire type,
  and no check is written by hand (`docs/specs/DS/DS32-three-architectures.md`). `experiments/baseline_m0/` is
  an archive of the first model, kept only to reproduce E1 to E7; do not import it from `wirevm/`.

- The **only** session engine and editor providers live in portable JavaScript under `browser/`. Use `SOPWorldInstance` and the typed state contract in [the world guide](experiments/editor/world/). Python calls those modules through the persistent Node adapter in `tools/session-runtime.mjs`. Do not reimplement state transitions, validation, pronoun resolution, layouts or rendering in a trainer. Run `node tools/state-profile.mjs` after changing state schema declarations. Declare editor tool returns and permitted write scopes in `worlds/editor/effects.sop`. Run `node tools/effect-profile.mjs` after changing any tool, result or syntax schema. Test invalid results and rollback with `npm test`. Test reload, rollback, and replay with the same shipped catalog. Recompute observations in memory for each training run. Never use saved observations or future results as model inputs.
- For the active editor, follow [the circuits review and commands](experiments/editor/circuits/). Both VSS strategies use the structural encoder in `browser/editor-wires.mjs`. Extra observations must be typed, sourced results of tools or world state. Keep semantic hints out of the encoders. Verify the state, effect and gesture profiles and run `node tools/editor-modules.mjs` and `python3 tools/check-collections.py`.
- In the active editor, declare one owner for each type in [modules.sop](worlds/editor/modules.sop). A circuit can depend on its own module and explicitly imported shared types. Shared data belongs in a common module. Register the reason and overlap check for every family in [families.json](worlds/editor/families.json). No cross-domain exceptions. Declare application data in schemas/worlds/editor and only calls in schemas/tools. Check both input links and returned wires. A mixed application can execute different modules in one session. A module may write only its own declared scopes. See [module checks](experiments/editor/world/#module-boundaries).
- In dialogue and drawing, all local strategies (including toolLLM) use the current request and committed world state only. Do not feed earlier messages, their syntax or rendered replies to a local policy. apiLLM alone supports a separately declared optional transcript condition. Keep transcript export and offline replay separate. Tools resolve mentions, maintain outstanding questions and verify claims against their sources. Check both the tool alone and how the learned policy calls it. See [the current contract](experiments/editor/references/).
- For a new SOP wire, observation, relation or callable tool, follow the general [teach-twire guide](.claude/skills/teach-twire/SKILL.md). Use the checks and training path of the consuming application. Stateful dialogue and drawing use `experiments/editor`. The arithmetic benchmark is separate.
- Tests: `python3 -m unittest discover -s tests -p 'test_*.py'`. They must pass before and after a change. They
  run on readings kept in `readings/`; if a change makes them read new texts, run `python3 -m wirevm.reading`
  with `SOPLANG_NLU_ROOT` set, and commit the file it writes.
- Training and test data for comparing tool models: the shared dataset `datasets/mix-v1` (`wirevm/datasets.py`),
  built once, labels verified by replay, checked against its manifest when loaded. Add kinds there, not
  per experiment.
- Text in, text out (the model also writes syntax wires): `wirevm/wireseq.py`, `wirevm/textdata.py`,
  `wirevm/wirelm.py` (needs PyTorch); design: `docs/specs/DS/DS33-text-out.md`.
- **On the DGX Spark** (a machine with an NVIDIA GPU, where the large runs happen): start with `spark/README.md` and follow it in order.
- The design and what was measured: `docs/specs/README.md`. Report only measured numbers, with the command
  and result file that produced them.
- For chat use [DS34](archive/docs/specs/DS/DS34-chat.md). Keep raw data, reader caches and experimental
  checkpoints in `../external-data/wirevm`. Commit processed domain CSVs in `dataset/` with a manifest
  and up to 1,000 physical lines including the header. Keep compact distributions of milestone models.
