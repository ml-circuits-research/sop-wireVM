# Archive: the first model (M0) and the hand-written checks

E1–E7 tested a policy using manually selected hints.<br>
The resulting baseline depends on problem-specific checks.<br>
Keep it here for reproduction and train new policies through the current tools.

Kept only so that experiments E1 to E7 can be run again as they were measured. Nothing in `wirevm/` imports
this folder, and nothing new should.

- `policy_m0.py`: M0, the first model. It looked at a list of hints written by hand (the unit a number counts,
  the verb of its sentence, which of two numbers is larger, whether a number was already used, ...) and learned
  how much each mattered.
- `checks_m0.py`: the checks of the thinking loop, written by hand ("a count must be whole", "the answer must
  count what the question asks"). E5 calls `checks_m0.register()` to measure them.

Why they were removed, and what replaced them: [Three architectures](../../docs/specs/DS/DS32-three-architectures.md).
