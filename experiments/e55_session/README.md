We forced session recall after a social acknowledgement in 500 two-owner scenarios.<br>
Both answers and their sources were correct in all five panels. The 24 attribution and conflict checks passed.<br>
Test whether a learned policy selects the operation before treating these results as dialogue quality.

# E55 · Reconstructing a property from source turns

[Protocol](protocol.md) · [Counts](forced.json) · [Controls](controls.csv) · [Tool](../../wirevm/tools/session.py)

In E52, a social response prevented the memory action. A successful turn already retains the user's syntax and author. The new consult operation reads those turns on demand. It searches the current message up to its final question and then earlier user turns, newest first. It never treats an assistant reply as testimony about the user. Each candidate gets a turn ID, a clause ID, an owner and a property. The remind operation returns a checked realization of the value. No extra write or generated value is required.

| Original E38 panel | User statements | Correct with source | Complete pairs |
|---|---:|---:|---:|
| Familiar forms | 250 | 200/200 | 100/100 |
| Reserved wording | 250 | 200/200 | 100/100 |
| Reserved values | 250 | 200/200 | 100/100 |
| Cat attribute | 250 | 200/200 | 100/100 |
| Twelve intervening claims | 1,450 | 200/200 | 100/100 |

These are visible development cases. E52 exposed the syntax failure on hobbies. The new contract allows a single activity gerund under an explicit activity property. The old 9/100 includes a learned decision, so the forced result cannot be reported as an improvement in policy accuracy. No output is guaranteed for arbitrary names, novel readers or ambiguous speech. Scope is simple explicit possessive assertions. The role and field lexicons are data. Identity values are currently capitalized. Compound claims, indirect quotations and complex negation remain outside reliable coverage. No new neural training, SODA expectation table or proof expansion took place.

From the repository root with rVSS and the local E38 environment available run

```bash
export PYTHONPATH=.:experiments/e55_session:experiments/e48_reasoning:experiments/e38_dialogue
python experiments/e55_session/audit.py
python experiments/e55_session/controls.py
python -m unittest discover -s tests -p 'test_z_session.py'
```

Passing a format 3 ZIP path to audit.py enables policy decisions for all turns. Each query starts from the same prior dialogue. The check requires the expected owner, property, source turn and a member clause, in addition to the exact text.
