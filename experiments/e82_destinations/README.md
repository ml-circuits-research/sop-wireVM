# Can a projection identify every requested outcome?

We trained a shared scorer over possible fields and compared independent random addresses with VSA role binding.<br>
Exact requests reached 77.41% and 77.62%. With binding the score was 96.29% on familiar services and 68.98% on unseen ones.<br>
Keep evidence and candidate goals separate. This test gives no clear reason to prefer binding for identifying goals.

[Protocol](protocol.md) · [Schedule](schedule.md) · [Source and observation hashes](source.json) · [Readings](syntax.json) · [Results](results.json) · [Design](../../docs/specs/DS/DS38-predictive-navigation.md)

## What it identifies

The user message and the immediately preceding service observation determine a set of requested fields. The scorer sees the reader circuit, the names of fields already mentioned and the candidate schema descriptions. It receives neither prior field values nor the correct user labels. One coefficient set scores every candidate instead of having a classifier head per known field. This permits an unseen service to enter the experiment. Neither arm sees the earlier dialogue, learns the service transition model or makes a choice between paths.

The [source](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78) uses recorded service scenarios and human paraphrases. These are simulated APIs, not calls to operational services. Use every user message immediately following one result-bearing frame, 49,531 training turns from 16,001 dialogues and 13,022 test turns from 4,192 dialogues. Five test messages were unreadable and retained. The observation frame already identifies the service. The learner does not have to find the service from scratch.

| Full-set criterion | Cases | Literal overlap | Independent addresses | VSA binding |
|---|---:|---:|---:|---:|
| Requested fields, all | 3,325 | 1,085 | 2,574 | 2,581 |
| Seen service identifier | 1,052 | 409 | 1,008 | 1,013 |
| Unseen service identifier | 2,273 | 676 | 1,566 | 1,568 |
| Multiple requested fields | 1,356 | 302 | 952 | 951 |
| False requests on empty sets, lower is better | 9,697 | 1,768 | 119 | 63 |
| All requested fields and recorded values | 3,325 | 1,084 | 2,573 | 2,578 |
| Multiple fields and recorded values | 1,356 | 302 | 952 | 950 |

The primary difference is +0.21 percentage points, paired 95% interval [−0.98, +1.42] over 2,492 dialogues with requests. Both arms pass bipolar sketches to the same learned network. Only the representation of a structural pair changes. The difference cannot say whether all VSA methods work. The false activation counts favor binding in this run. They are a secondary result. The comparison uses one training seed, with no adjustment for the several diagnostics. Unseen service IDs can share fields and terminology with training. They also differ in task mix. The observed gap is a transfer warning, not a causal effect size.

The strongest distinction is between understanding the request and executing it. With the requested fields supplied, exact filtering on the previous observation recovered 3,322/3,325 complete value sets. Three had no compatible row. **None** of the requests left several compatible rows. Of the 747 unsuccessful full answers in the bound arm, 744 had missed at least one target or added an extra one. This setting hardly tests navigation after the target is known. Reversing the result order preserved every supplied-goal result. Hiding all requested columns prevented every corresponding retrieval. A correct structured result has no conversational realization in this experiment.

## Reproduction

Use the pinned [E37 service archive](../e37_planning/services.json), the same sibling NLU installation as [the Spark guide](../../spark/README.md), PyTorch, NumPy, and the sibling dataset repository. Run `bash experiments/e82_destinations/replay.sh --fit` from the repository root. The compressed matrices remain in the external experiment cache. Each classifier has 312,257 parameters. The [independent](independent.json) and [bound](bound.json) archives occupy 584,082 and 584,610 bytes, excluding the reader, schema and runtime. Parameters were stored as float16 and scored in float32. Replay without the flag uses those files and verifies their hashes. The [paired ledger manifest](../../dataset/toolVSS/destinations-v1/manifest.csv) records 52,088 decisions on 13,022 messages. Each message appears once under each of four conditions.
