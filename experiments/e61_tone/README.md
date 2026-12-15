We evaluated two ways of using lexical polarity to select a response to 5,427 comments.<br>
The permissive variant changed 116 opposite reactions to 115. The strict one left 3 but reduced correct signs from 509 to 67.<br>
Both failed the predeclared test. Keep E60 as the reference.

# E61 · Are upbeat reactions grounded?

[Protocol](protocol.md) · [Reaction families](tone.csv) · [Calibration](fit.json) · [A, E60](toolVSS-e60.json) · [B](toolVSS-e61b.json) · [C](toolVSS-e61c.json)

The response label is the opening action of a joined answer, including interest and approval of future plans among positive classes. This improves upon E57's literal action lookup, which missed joined responses. The same label map is applied to all three. Unread turns remain in the denominator. An uncommitted reply means the bot chose a class outside the polar lists. Such replies may still sound odd.

| End-to-end result | E60 | B, new word estimates | C, require direct evidence |
|---|---:|---:|---:|
| Matching sign in 2,933 polarized comments | 509 | 514 | 67 |
| Opposite sign | 116 | 115 | 3 |
| Uncommitted | 2,308 | 2,304 | 2,863 |
| Polar reply in 2,494 other comments | 523 | 522 | 12 |
| Both directions in 32 scripted pairs | 10 | 15 | 15 |
| Polar on 48 scope controls | 11 | 11 | 0 |
| Mixed script contrasts / 6 | 3 | 4 | 4 |
| Mixed script questions / 160 | 19 | 19 | 39 |
| SODA distinct responses / 1,992 | 63 | 63 | 48 |
| SODA same action as last turn | 491 | 491 | 623 |

Of E60's 116 disagreements, 112 were positive responses to negative comments. C loses 442 matching responses. Neither variant satisfies the primary condition, so a new full memory audit was unnecessary. The 99/100 catalog results are unchanged. The detector for direct requests misclassified four variants of a contrast as farewells. The adjective in the first half was shared with a polite closing. Neither the script question rate nor a better lexical classification score establishes conversational quality.

## Sources and procedure

GoEmotions uses the [pinned inputs](../e48_reasoning/goemotions.json) from [Demszky et al.](https://github.com/google-research/google-research/tree/7951440944924ac61b6e2f9a2a3c715834005c40/goemotions). We use human label groups as a proxy for tone. Mixed annotations and unclassified comments count as other. A comment's emotion need not be the correct reaction of the listener. The [VADER word ratings](https://github.com/cjhutto/vaderSentiment/tree/44fc044cd877310ee8278a0eadf34bcd50d41d06) are by C. J. Hutto, [MIT license](VADER-LICENSE.txt). We use the mean ratings as an input to a new estimate. The full VADER rules are absent.

Development macro F1 determined the weight and threshold among 56 settings. Test macro F1 for the word-only diagnostic rose from 0.664 to 0.675. Applied to chat, B uses that evidence on direct, scoped utterances only. C also suppresses polar choices lacking a matching observation.

From the E60 environment with GoEmotions data access, the E58 SODA replay cache and a configured rVSS reader, run

```bash
export PYTHONPATH=.:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E61_WORK=../external-data/wirevm/e61
python experiments/e61_tone/prepare_tone.py
python experiments/e61_tone/calibrate.py
for file in models/toolVSS-e60.zip "$E61_WORK"/toolVSS-e61?.zip
do
  python experiments/e61_tone/measure_tone.py "$file"
done
```
