# E74 · Can a reaction carry the user's actual event?

The E73 audit found that recalling personal properties is irrelevant in most scripted dialogue. The owner wants a plausible assistant that follows the discussion, uses learned contextual decisions and can show where each fact came from. Keep E66 and the public demo intact. E73 supplies the experimental parent. No further question menus, free text generation, pretrained text model, manual replies or new tool call.

## Intervention

Reuse the reflection operation. Learn how to express an existing acknowledgement or reaction by binding an entire observed, first-person proposition to a short introduction licensed from SODA. The predicted choice competes with keeping the parent's wording. Keep questions, persona, memory and task answers unchanged at this step. A neutral reflection must select a clause from a multi-sentence turn. Positive or negative forms need corroborating polarity from the existing policy. Do not save an inference as a user statement. Never output an unverified text. Check speaker, perspective, predicate, arguments, original word multiplicity and the re-read syntax subtree, including relations, before execution. Keep an actual trace and the source clause. Fall back to the usual reply on uncertainty or failed certification.

## Data and decisions

Exploration covered 0–99, including 5,360,054 adjacent speaker changes. A shared noun occurred in 638,019 pairs, including formulaic greetings and vague nouns. Reusing an isolated noun can change the claim. We also counted frequent introductions to a second-person proposition. The [prefix inventory](prefixes.csv) is a **human-curated** semantic grouping of attested SODA patterns with at least 150 shared-word occurrences each. Retain their counts and examples. No per-topic or per-test-word code.

Use modules 0–99 for fitting, 100–119 for calibration, 120–144 for evaluation. The archives contain spaCy readings. Evaluate end to end separately with rVSS. The module split is historical and other experiments have used it. Freeze a new 20-dialogue slice by hash excluding the old E66 panel before scoring. Retain the original sequence of one speaker's turns and run each bot with its own replies. Do not filter on which version changed.

The reply serves as supervision only. Find the current user's clause that the SODA reply revisits, by aligning the second-person predicate or content with the observed first-person proposition. Use nonmatches and unrelated replies as alternative examples. Train a compact classifier on the input syntax alone. Report the noise in this proxy. Calibrate one acceptance threshold for each family on construction data to maximize F1 against the weak family label among eligible cases, resolving ties conservatively. Do not tune after test.

## Measures

Measure supported selection on held-out SODA, including examples without a matching reference. Separately report the proportion of delivered answers that correctly carry a source proposition with a checked citation. Report refusals, direct copying, questions, repeats within a conversation, reply coverage, empty replies, tone mismatches and a sample of changed outputs. Use paired resampling of conversations for the change in source-bearing replies. Contrast first-person facts with reversals, questions, uncertainty, corrections and negative wording. Show at least 20 multi-turn conversations for human review with order blinded. One correct syntactic transformation is insufficient evidence of a better chat. Re-evaluate the experimental parent's memory and direct-intent controls. Report the remaining scope honestly.
