# Is the whole operation supported?

The [previous test](../answer_interpretation/README.md) corrected individual roles but also turned stops into wrong proposals. Under a strict replay the new mistakes involved both revised and untouched roles. A movement through dialogue is ready only when the destination, timing and the entire assignment agree. Can an agent learn to distinguish that outcome from its own experience, including its own incomplete attempts?

## Unit of observation

Keep the public observer, phrase interpreter and five original action policies from the previous test. Start at the opening. Allow only the actual chosen actions to elicit observations. A question must match exactly by service and field set with no examples. A confirmation must match the whole draft. No further user message after a mismatch. No service is called. At the first operation or stop, after one or more questions and before any confirmation, consider the following local alternative.

* If the policy makes a read-only proposal for a service it asked about, consider that exact proposal.
* If it stops, consider the highest scoring complete read-only proposal for a service it asked about. Abstain on ties or absence.
* Leave all other decisions unchanged. In particular never replace a question, pending draft or transaction. No changes at the opening, including the isolated social panel.

Train on all 16,142 SGD training dialogues with a policy that takes its own steps. Split by the existing two dialogue folds. Fit the action selector and reply comparator for each held half on examples from the opposite half. Count associations on the opposite half. The earlier numerical training features and shared parent observers are reused and only partially cross-fitted, as in the parent experiment. The held panels play no part in fitting. Use spaCy-direct at training and rVSS for evaluation.

A private checker compares the local proposal with the recorded system action only after freezing the public choice. It labels timing and full correctness, and checks each role on the matching method at the correct time, including any unfilled optional role. No manual labelling, LLM, user acts, system words or future responses enter these decisions. An alternative question is unobserved. A proposed operation before the recorded endpoint is scored as premature. An unproposed read revealed at a stop is scored against the same pending system action.

## What is learned

Use one shared role encoder with mean and maximum pooling, a whole-operation prediction and an auxiliary per-role prediction on comparable methods. Feature sources include the parent's public action descriptors, policy margins and local evidence, including support for previously untouched values or omitted roles. Compare with the same scorer seeing only public action descriptors and margins, with the role input zeroed and no role loss. Both use the same proposals, seed 731, 12 passes, batches of 256 and AdamW at 0.002. Keep the earlier five policies frozen in evaluation. No threshold search. No hand vocabulary.

## Decision

Primary measure is exact proposals gained **at the same number of proposals as the parent with reply interpretation** on the identical strict trajectories. Sort only eligible terminal proposals for each seed and split. Keep the number of accepted eligible proposals fixed. Resolve score ties with a deterministic hash of the dialogue id. The id is never a feature. This comparison measures discrimination on a batch. It cannot be used as an online decision. Report how many perfect replacements are even possible. Compare the role-aware model against both the parent and the menu-only model. Require positive changes on development and positive lower test bounds for both comparisons to support the role hypothesis.

Also test a streaming decision which proposes if its whole-call logit exceeds zero, corresponding to equal costs for a lost correct proposal and a wrong proposal. Compare strict exact and wrong proposals against the earlier systems with and without interpretation. Hold the number of questions and the observations fixed by construction. Report stops and unknowns, paths with at least one or two prior interventions, and unseen services. Verify the opening, transactional behavior and unchanged paths. Report paired dialogue bootstrap intervals over 10,000 resamples, holding the five initialization results together. Panels have been inspected. Do not promote if strict successes fail to improve or wrong proposals rise on either split against either parent. A positive result concerns the first operation alone and still requires independent validation for longer sessions. Retain the browser unchanged.
