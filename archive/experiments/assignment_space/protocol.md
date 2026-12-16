# When do alternative interpretations help a complete proposal?

A service operation is a set of assignments to public roles. There may be several possible sources in the history. An interpretation focused on one earlier observation might make several assignments jointly plausible. Taking the most likely value on each axis independently can mix such interpretations. Test this at fixed time, operation, reader outputs and assignment sources. No new service rules, text generation, clarification or change of method.

## Scope before fitting

The [previous comparison](../joint_transition/README.md) showed an optimistic ceiling of 1,326 trajectories if both the selected method and its arguments could change. The [fixed-decision audit](headroom.json) finds a tighter ceiling. Holding the scores-only policy's actions fixed, revisiting the role grid could add at most 96 test paths to its 545, with 83 requiring only one edit. With the serial policy, at most 82 can be added to 498. Both panels have been inspected. These are bounds on an offline replay with perfect decisions.

Use every demonstrated operation across the original 16,142 training dialogues to train the conditional distribution of arguments given the observed history and public method. The method at training comes from the operation log. On held panels only the parent's actual emitted methods get an assignment. Keep the training and evaluation setups, opposite-half models and shared training evidence of the previous experiment. Sparse value sources must come from the existing grid or the parent's selected, supported additions. Optional omission is available. Do not treat a reference value outside the options as a deliberate omission. Marginalize unobserved roles in the likelihood. No additional human annotations, language model or rule specific to a domain.

## One distribution, two decisions

Use one latent variable per proposed operation. Its states are the steps witnessing alternatives and a global state. Conditional on that variable, choose roles independently. Give an alternative a learned change in score when its witnesses include that step. The probability of a complete assignment sums over all these possible common sources. Fit this probability with the observed assignments, using a shared network over role alternatives with no field, service or value IDs. Use one seed 149, hidden size 64, 12 epochs, 256 operations per update and AdamW with learning rate 0.002 and gradient clipping at 1. Select the final epoch. Use identical weights and sources for the following decisions.

* Preserve the parent assignment.
* Maximize each role's marginal probability under the new model.
* Maximize the joint probability of the whole assignment under the same model. Verify the search against exhaustive enumeration on small products. A tie retains the parent.

## Measurement and decision

The primary parent is the scores-only selector retained for research. Use the serial selector as a transfer check. Freeze both decoding decisions for every held proposal before scoring. Require unchanged times, method names, proposal counts and exposure to the 5,000 isolated messages. Confirm sequentially from the opening that matched operations are the only ones to receive results. Speech remains recorded and the first mismatch stops the trajectory. No execution rights.

Measure strict path completion, wrong proposals including transactional ones on both all prefixes and reached steps, the three conditional local statistics, several operations, unfamiliar opening services, and effects by opening domain. Compare using 10,000 paired bootstrap samples of dialogues. Report the number of cases where joint and marginal decisions differ, their exact wins and losses, and whether the candidates include the recorded dictionary. Attribute a benefit to joint decoding only if the test interval in strict completion versus marginals is above zero and development agrees in direction. Retain a decoder for offline research only if it improves completion over the primary parent on both panels and increases neither wrong proposals nor wrong transactional proposals on either, including reached cases. If both qualify and joint decoding is unsupported, prefer the marginal decision. No tuning on these panels or automatic deployment.
