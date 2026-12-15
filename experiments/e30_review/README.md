# E30 · Long anonymous conversations

We prepared 20 scenarios for six models in two groups of three, with ten visitor turns and ten bot turns each.<br>
All openings passed rVSS reading. A local Qwen4 control review found the first wrong entity on turn two.<br>
Preserve transcripts and evidence for human review. Keep the local model outside the chatbots.

[Scenarios](scenarios.csv) specify an opening and a private plan. The visitor adapts
to each reply. The bot receives only rVSS readings of the messages, and generates
its own answers and history. Turn six adds one of two checkable constraints.
Odd cases ask for no question, measured by punctuation and Syntax clause form.
Even cases allow at most eight words. An incomplete or empty reply fails either
test. Turn ten is the same farewell. The local model generates turns 2 through 9.

[Local calls](local.py) use a separate fresh context for every visitor turn and
judgment. The reviewer gets only the anonymized transcript, with no generator
label, private plan or target reply. It assigns six 1–5 ratings, a first break,
an evidence turn and a brief explanation. A separate three-way choice includes
a tie option. Since visitor turns adapt, compare scenario-level experiences.
These scores estimate preferences of one model and should be checked by people.
For the [protocol](review.py) and [rubric](../../experiments.md), preserve the
logs under external-data/wirevm/e30. The aggregate goes to summary.json and
anonymous.csv contains the compact transcript panel. The judge never trains
or chooses any response in the bot.

The E29 wrapper starts [run.sh](run.sh) once training finishes. It uses the local
llama.cpp service on loopback and only stops a server it started itself.

Before E29 training we added the remaining depths as a second anonymous
group. This gives 120 dialogues across six models and 1,200 bot turns.
[depth.py](depth.py) independently compares 60 anonymous pairs within families.
Compare three-way wins inside the same group only. See the [ledger](../../experiments.md).

The primary group uses wire12, point12 and circuit6. The alternate group
uses the other three checkpoints. The same scenarios and shuffled presentation
apply to both. [assist.py](assist.py) can produce later sessions in descending
order in a separate process while the main job runs. It uses the same server
and prompt protocol, a private rVSS cache and an atomic create-if-absent step.
Run it first in the standard environment of run.sh, then with REVIEW_GROUP=alternate.
No judge or visitor is part of the deployed chat.

Running several dense 8,192-component CPU scoring jobs together triggered
memory compaction during E32. We stopped that worker pool after its first two
complete model receipts. [Resume](resume.sh) waits for the active review to
finish, reuses complete sessions and verifies the saved model digest and input
cases for the context panel. The remaining article jobs run one worker at a time.
An interrupted parent process can have a nonzero status even when the independent
recovery succeeds. Inspect the per-panel receipts and resume.status.
