# Starting a session

How to start a Claude session on this repository, here or on the DGX Spark, so that it knows what to do.

## On the DGX Spark

1. Do the setup of [spark/README.md](spark/README.md#1-setup-once) once (the container, the four checkouts side by
   side, the tests passing).
2. Start Claude Code inside the container, in the `sop-wirevm` folder.
3. Send this as the first message:

   > Read AGENTS.md, then spark/README.md, and follow the list "For a session started on the Spark" in order.
   > Stop at the first step that fails and tell me what failed, with its output. Commit and push the results
   > and the documentation as you go, on main.

The session finds there: the rules of the code ([AGENTS.md](AGENTS.md)), the steps and their order
([spark/README.md](spark/README.md)), the design and what is still open
([DS33](docs/specs/DS/DS33-text-out.md), sections 7 to 10), and how to report numbers (only measured ones,
each with its command and result file).

## Anywhere else

Send as the first message: "Read AGENTS.md and docs/specs/README.md", then the task. The open work is in
[the plan](docs/specs/DS/DS08-plan.md#experiments-in-order) and under "Open against the requirements" in
[docs/specs/README.md](docs/specs/README.md).

## Why the first message

Claude Code reads a file named CLAUDE.md by itself; this repository keeps its notes for agents in AGENTS.md
instead, so the first message points to them.
