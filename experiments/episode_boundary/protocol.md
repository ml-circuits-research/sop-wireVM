# Which part of history belongs to a new goal?

The last offline policy completed 492 of 4,201 recorded test paths. An inspection of its outputs found 1,291 correct service changes in 5,360 opportunities. Both development and test have been inspected. This is exploratory. The goal is to distinguish selecting a destination from transporting an earlier value to it.

Use the same weights, readings, public contracts, filtered phrase table and simulation date as [the previous study](../grounded_entry/README.md). Keep the learned local decision to stay, switch or use a local method fixed. Only at a predicted switch, independently change the history for two functions.

| Arm | Destination and readiness | Argument binding |
|---|---|---|
| full | Full prefix | Full prefix |
| split | Since the previous operation | Full prefix |
| recent | Since the previous operation | Since the previous operation |
| bind | Full prefix | Since the previous operation |

The short view starts with the first user message after the last operation. It excludes the result-bearing reply. Keep the exclusion of the currently active service for every arm, with the same abstention rule. Calendar and phrase extraction already use this window. Compare each new arm to full and split to recent. No weight updates or changes to thresholds.

Primary question. Does split increase exact paths from entry on both panels while keeping wrong proposals from increasing? Track wrong transactional proposals separately and block adoption if these increase. A claimed gain must also improve switches. Otherwise keep full. Recent and bind measure the price of removing access to earlier values. No selection by best observed variant.

Freeze predictions before joining reference labels. Require timing, method and complete argument equality. A premature, missing or different call ends the path. Carry the old local scorecard forward, checking parity with the published ledger at every turn. Measure exact switches, correct destinations, extra proposals on turns expecting none and first failures. Report paired 95% intervals by resampling whole dialogues 10,000 times. Both speakers still come from the recorded path. No external execution.

For explanation only, mark switches where an argument value appeared in an earlier operation or result but has no literal mention in the short view. This is a proxy for reuse and can include coincidences. Check repetitions of the identical last user message across contexts. Estimate what a perfect choice among these four proposals could possibly recover while keeping earlier steps fixed. Also estimate the ceiling from perfecting all switches alone under recorded replay. These ceilings use answers after scoring and are never available to the policy.
