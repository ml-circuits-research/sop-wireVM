# Where do the unavailable values come from?

We traced every missing argument under a nominated method to possible sources preceding the call and compared with values from other dialogues.<br>
Of 2,014 first test failures with missing arguments, 505 had a match for every gap. Dropping the reader support requirement still covered 505.<br>
Test how the interpreter turns observed expressions into canonical values, especially before the initial operation. Automatically asking for every missing value would repeat information.

[Design](protocol.md) · [Results and bit definitions](results.json) · [Parent proposals](../joint_transition/README.md) · [Earlier coverage](../joint_transition/coverage.json) · [Ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/0ea49539/dataset/toolVSS/DISCOURSE.md#sources-of-unavailable-role-values)

## What actually stops a path?

We used the retained scores-only selector. A path ends at the first difference from a demonstrated call, including silence when an operation was needed or an extra proposal. The current user message, earlier messages and results are visible. The method and reference value are supplied only for this diagnosis. A nomination includes a method even if required arguments are missing. Deciding that the desired operation is unavailable still fails a required step.

| First outcome from opening | Development | Test |
|---|---:|---:|
| Finished all calls | 326 | 545 |
| Extra proposal | 118 | 160 |
| Required method absent | 64 | 196 |
| Exact proposal present but missed | 422 | 653 |
| All values present in their roles, combination missed | 462 | 633 |
| Some value unavailable in its role | 1,090 | 2,014 |
| All dialogues | 2,482 | 4,201 |

Among these 2,014 first failures, 1,426 happen at the initial operation, 478 at a change of service and 110 at a local operation. The earlier report used the serial policy for its first divergence counts. The menus and missing values on all recorded prefixes are the same.

## Does the history distinguish the value?

For each gap, we also substituted the recorded value from every occurrence of the same public method and role in other dialogues on that panel. We average these indicators per query before summing. This controls for recurring values, including common numbers. The history stays fixed. It is a descriptive comparison on a selected population. It does not show that a mention applies to the desired role.

| Source for a missing test field | Own value / 5,027 | Expected matches after substitution |
|---|---:|---:|
| User tokens retained by reader | 519 | 136 |
| System tokens retained by reader | 524 | 129 |
| Dates, times or cardinals with tokens retained | 1,005 | 339 |
| Earlier call arguments or stable results | 922 | 465 |
| Union of the above | 2,354 | 850 |
| Public default alone | 391 | 426 |
| Membership in the public choices | 1,817 | 1,817 |

Columns overlap. At first divergence the union matches 795 of 2,435 missing values versus 275 expected. On development it matches 1,209 of 2,296 across all prefixes versus 453 expected. The complete test count rises from 2,354 to 2,360 when speech and conversions no longer require the tokens to survive in the reading. This checks token multiplicity in one turn, leaving attachment, negation, order and the identity of the speaker's intended referent unresolved.

Of 4,052 deficient test calls on recorded histories, 1,554 have matches for every missing value. At first failure that is 505 calls, including 253 initial, 209 service changes and 43 local. A match anywhere in a multi-row result is insufficient to identify the right row. The broader diagnostics in results.json also count those rows, values linked under other roles, defaults and enumerations. They are not approved sources for automatic insertion.

## What could perfect use of this evidence buy?

| Allowed change | Development paths | Test paths |
|---|---:|---:|
| Keep the measured policy | 326 | 545 |
| Only repair deficient arguments of the already emitted correct method using the observed union | 386 | 625 |
| Choose timing, nominated method and any combination from the existing grid perfectly | 956 | 1,326 |
| Also allow the observed union at that role | 1,442 | 1,937 |
| Supply every reference value whenever its method is nominated | 2,327 | 3,628 |

The last four rows are optimistic bounds. A path can require several repairs. In the second row, a different earlier decision, a withheld call or even a missed combination with all values already present still blocks the path. For the other rows the oracle may wait whenever appropriate. All paths assume unchanged recorded speech. Neither the control nor the bound is a measure of free dialogue.

## Reproduction

The [previous setup](../joint_transition/README.md#reproduction) and sibling dataset supply the inputs. Verification uses integer rows only. Rebuilding also requires the external reader caches, the prior weights and the frozen menus.

```bash
source experiments/evidence_paths/env.sh
python "$TR/measure.py" --verify
# To rebuild
python "$TR/trace.py"
python "$TR/measure.py" --publish
```
