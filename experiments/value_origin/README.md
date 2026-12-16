# Where a requested value is lost

We examined the user evidence available before the first recorded operation, with all preceding replies supplied.
Of 394 missing arguments on 520 held read-only paths, 266 had a different surface expression associated with the requested value.
Test whether training calls can teach that association [without the private annotations](../answer_interpretation/README.md).

## What the observer missed

[Protocol](protocol.md) · [Results including flags and value types](results.json) · [Reference panel](../independent_requests/order.md)

The checker first asks the public observer to nominate methods and provide arguments. It subsequently opens the reference and looks for each missing value. A method outside the nominations counts separately. The argument denominator includes all supplied optional values of nominated methods. The grid includes current assignments. A method can have every required value somewhere in the grid and still receive an incorrect assignment.

| With recorded replies supplied | Development | Test | Independent development | Independent test |
|---|---:|---:|---:|---:|
| First operations | 2,482 | 4,201 | 343 | 520 |
| Method absent | 107 | 357 | 6 | 19 |
| All values in the appropriate grids | 1,671 | 2,315 | 192 | 186 |
| Exact method assignment | 1,410 | 1,998 | 128 | 115 |
| Arguments of nominated methods | 5,670 | 9,346 | 1,078 | 1,828 |
| Missing from their grid | 893 | 2,132 | 154 | 394 |
| Literal tokens retained | 40 | 123 | 2 | 14 |
| Existing typed conversion | 296 | 439 | 34 | 86 |
| Other wording linked by simulator | 340 | 898 | 105 | 266 |
| Surface evidence without token support | 0 | 1 | 0 | 0 |
| Simulator information alone | 189 | 480 | 13 | 28 |
| Public default alone | 28 | 191 | 0 | 0 |
| Unlocated | 0 | 0 | 0 | 0 |

The last seven rows partition missing arguments in priority order. The independent subset consists of a disjoint initial block of at least two requests immediately followed by a read-only operation. It is already part of the full panel. These calculations give no credit for finding the questions.

On that test subset 323 of the 394 missing values were supplied to a matching request according to the private records. Of the 266 with a recognized alternate wording, 182 are text and 84 times. In 223 cases the same wording up to four tokens and the canonical value occurred in a training conversation before and at the first call, regardless of role. A co-occurrence can be accidental.

Supplying every literal and converted value to the correct grid could bring full value availability to 235 of 520. Adding the private wording links could bring it to 473. Token support checks multiplicities within a message. It establishes neither the right sense nor attachment to the intended field. The bounds assume perfect attachment. Simulator information is used only by the checker.

## Reproduction

Use the [independent requests environment](../independent_requests/README.md) and the sibling dataset. Omit the verification flag to rebuild from the archive and the original observer.

```bash
source experiments/value_origin/env.sh
python "$VE/audit_values.py" --verify
```
