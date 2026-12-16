# What happens when the user can choose a branch?

The [protocol](clarification.md) was committed before scoring. The [implementation](../../wirevm/tools/clarification.py) uses the original Boolean-supervised projection, a supplied table and bounded search. A possible position is a set of records. Positions with a single complete value vector for the selected axes are already at the exit. The user may narrow a different public dimension. The planner only offers a menu if each option leads to a verifiable answer within budget. It intersects alternatives with a choice and rehearses the full consultations before asking anything. Intermediate choices never commit partial claims.

| Previously examined population | One choice, complete / failed | Up to two, complete / failed | Unsolicited menus at two | Direct, complete / failed deliveries |
|---|---:|---:|---:|---:|
| Development, 1,007 requests and 2,890 other turns | +9 / +9 | +12 / +14 | 6 | 509 / 103 |
| Test, 1,663 requests and 4,866 other turns | +13 / +13 | +18 / +19 | 13 | 779 / 185 |

Failures in this table include incomplete answers. The [follow-up breakdown](partial.json) matched every delivered pair of fields and values against the recorded reference on all compatible witness rows. On test, 15 of the 19 additional failures give a strictly correct subset. For two there is no compatible witness, so the selected fields are known to be wrong but their values cannot be assessed against the original intent. Two more have a different mismatch. On development 9 of 14 are strict subsets. The original direct answers already showed this pattern, with 113 of 185 and 56 of 103 omissions. Excess fields account for 48 and 32 more direct failures.

Exact recovery grew by 1.19 percentage points [0.59, 1.89] and 1.08 [0.61, 1.61] relative to direct execution, with a dialogue bootstrap. The protocol only opens new paths after an abstention, so this increase cannot be negative. It excludes costs. The incremental second choice added three and five complete answers, five and six failures, and zero and two unsolicited interventions. There was no tuning after scoring. This is a simulated, fully cooperative chooser, with a deliberately permissive set of public fields. A choice is a structured host input. No conversational turn responding to such a question was observed.

With one shared projection and exact source checks, 277 and 529 of the direct misses were already selecting the wrong set of destinations. The renderer was the first stopping point on another 174 and 261 correctly selected sets. For 47 and 94 more the values were unavailable or different. Longer search cannot repair the first error. We stop here and keep this optional component outside the default and public chat.

## Reproduction

Use the [frozen predictions](repeats.json) and first Boolean fit described in the [training note](README.md), with the existing reader and result archive. The first script reruns projection on each message, checks equality, exercises every branch through the live interface and freezes both populations before the scorer opens any reference. The output includes 443 verified leaves across 82 offered menus, including non-requests. Only counts and IDs are published in the [numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/3d4611d0/dataset/toolVSS/DISCOURSE.md).

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/echo.py" train --boolean
python "$P/clarify.py"
python "$P/score_clarify.py" --publish
python "$P/partial.py"
python "$P/check_choices.py"
~~~

[Paths and outcomes by population](clarification.json) · [Strict subsets](partial.json) · [Unit checks](../../tests/test_effects.py)
