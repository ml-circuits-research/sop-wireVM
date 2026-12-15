# E81 · Navigating by the predicted effect of a reply

We tested a learned destination and exhaustive execution over the same toolVSS policy, tools and initial observations.<br>
A memory gain appeared under changed wording. A broad destination still grouped incompatible replies, and no path solved more than 455 of 912 reasoning questions.<br>
Keep the goal projection experimental. A stronger goal needs to specify what would count as an answer, including the entity and requested relation.

[Design](../../docs/specs/DS/DS38-predictive-navigation.md) · [Frozen protocol](protocol.md) · [Results](results.json) · [Post-score diagnostic](diagnostic.md) · [Diagnostic results](diagnostic.json)

## A controlled change to the decision

Think of the reachable set as the leaves of an execution tree. Each leaf is a complete checked utterance and a proposed change to the dialogue. A projection learned on the [14,757 released E48 traces](../../dataset/toolVSS/v2/manifest.csv) predicts an effect from the initial working memory. It uses a linear map fitted on the semantic group of the finished reply and whether a record was written. There are 12 observed combinations. It cannot see the desired output text, answer key, correct call, provider result or future. The representation can see the current input and the preceding exchange in working memory. Older commitments remain accessible to the executed tools.

[Search](navigate.py) explores the unmodified legal menu on forked VMs, with depth bound eight. The menu changed after each actual execution. No branch reached the depth bound. The full evaluation across turns, controls and different histories ran 577,288 attempted calls in 8,272 trees with 141,808 completed paths. These are operations on the simulator. They do not count as training examples. Each branch has a product of the frozen E48 VSA policy's conditional choice probabilities.

* **Direct** greedily follows the highest probability call at each step.
* **Complete** chooses the most probable completed path, giving it the same search budget as the learned projections.
* **VSA** and **Local** choose the highest-ranked reachable effect, then the most probable path with that effect. Both maps have 1,024 inputs. VSA uses the packaged bound state vector. Local uses signed hashing of wire types and labeled slot neighborhoods. The final ranking within an effect uses the same VSA policy in both.
* **Supplied** uses the evaluation task's effect, with no answer text or source, then the same path ranking. This diagnostic can miss the correct path. **Any** counts cases with at least one correct completed path, using the answer key for measurement only.

## What changed

| Test | N | Direct | Complete | VSA | Local | Supplied | Any |
|---|---:|---:|---:|---:|---:|---:|---:|
| Both owners correct, familiar wording | 100 | 72 | 72 | 72 | 72 | 72 | — |
| Both owners correct, new values | 100 | 84 | 84 | 84 | 84 | 84 | — |
| Both owners correct, withheld wording | 100 | 0 | 1 | 80 | 78 | 80 | — |
| Both owners correct, 12 intervening statements | 100 | 70 | 70 | 70 | 70 | 70 | — |
| Reasoning, all cases | 912 | 455 | 455 | 455 | 455 | 455 | 455 |
| Both versions correct after changing premises | 120 | 40 | 40 | 40 | 40 | 40 | — |
| All three catalog states | 100 | 99 | 100 | 100 | 63 | 100 | — |
| Visible field with reuse disabled | 100 | 97 | 97 | 97 | 60 | 97 | 100 |
| Hidden field with lookup disabled | 100 | 0 | 0 | 0 | 0 | 0 | 0 |
| Selected SODA follow-up, exact question and source head | 300 | 223 | 222 | 227 | 227 | 227 | 285 |
| Selected SODA social reply, required group | 273 | 194 | 201 | 179 | 174 | 273 | 273 |

Dashes denote joint scores over multiple queries or interventions with different histories. The memory table uses each policy's own earlier choices. Both queries branch independently from that history. The [score file](results.json) also reports individual questions, prepared histories and paired 95% bootstrap intervals. These are previously examined controlled panels with repeated templates and narrow inventories. No average of the rows represents general dialogue quality.

### Which distinctions were lost?

**Memory.** On the withheld wording panel the VSA map gained 79 percentage points over complete-path search, paired 95% interval [71, 87]. Local gained 77 points [69, 85]. Each answer required correct text, owner, field and latest assignment as source. After preparing a shared history using the supplied write effect, **every method passed 80/100 pairs**. The [write audit](diagnostic.json), added after seeing that difference, counted correct writes on 200 initial statements. Direct stored 1, Complete 2, each learned map 166 and the supplied write effect 171. Every method stored 43 of 50 later corrections. All 200 initial statements use the same “By the way” frame. No initial statement or question matched the E38 training prompts verbatim, while 43 corrections did. This isolates an effect on retaining information under one phrasing family. It does not establish a uniquely VSA advantage or broad language generalization. These are the E48 policy and stricter source checks. Historical E42 scores use another policy.

**Reasoning.** All 912 trees reached an inference reply. The direct policy left 175 replies empty. Full search filled them, with zero gain on correctness. Even an ideal choice among all terminal paths leaves 457 questions unsolved under the current tools, inputs and response checks. A learned preference between those paths cannot recover the missing answers. Among the 457 cases, the supplied destination's inference status was ambiguous in 374, unknown in 74, refuted in 8 and unsupported in 1. These are observations on the executed path. Ambiguity can arise during interpretation inside the tool. Choosing a different path in this menu offers no additional disambiguating evidence.

**Catalog.** The same question over a different visible field or two records needed different behavior. All methods could inspect the returned view. The Local map lost 37 points [−47, −28] on triples. The VSA goal projection tied the search control. When reuse was disabled, the lookup path could still return all 100 correct answers, but 3 paths selected under the supplied goal failed. Conversely, removing lookup on a hidden field left all 100 questions unanswerable. In all 100 the VSA and complete-path controls reached the clarification “Which one?” despite there being a single item. No catalog claim was fabricated. This is a concrete failure of the destination representation. It treats a request for disambiguation and providing a fact as the same effect.

**SODA.** A follow-up question with its head word grounded in the input gained 1.67 points [0.33, 3.33] with either projection. In 285 of 300 cases there were both good and bad paths within the same effect. The supplied destination still missed 58 reachable matches. The social subset contains 235 thanks cases out of 273. The VSA projection lost 8.06 points [−12.45, −3.66] against complete-path search and Local lost 9.89 [−14.65, −5.13]. Giving the social group to the oracle effectively gives it the scoring label. Its 273 matches correspond to just 121 exact texts. These labels measure a selection property, with no human assessment of conversational usefulness.

## Try the VSA projection locally

Use the Spark Python and Node environment from [setup](../../spark/README.md), the sibling soplang-nlu and soplang-words-lib checkouts, and sop-llm-dataset for fitting. The [interactive experiment](chat.py) uses the frozen E48 ZIP and the VSA projection. No user-supplied destination enters the decision. The [95 KB projection](goal-vsa.npz) is included. The optional first command refits and saves a separate local copy. The second command always uses the included weights. End input with Ctrl-D.

```sh
export PYTHONPATH=.:experiments/e48_reasoning:experiments/e38_dialogue:experiments/e37_planning
export SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
export WIREVM_CACHE=../external-data/wirevm/e81/cache
E=experiments/e81_navigation
python "$E/chat.py" --fit
python "$E/chat.py" --explain
```

The VSA matrix and class metadata used 95,132 bytes (SHA-256 `389c662a98acebcae3df12e5f08a78975bbc54b764dd993e517d80d1e0fdf00e`) in `../external-data/wirevm/e81/goal-vsa.npz`, in addition to E48 and the reader. Every branch uses the same checked surface mechanism. Only the chosen route commits to session history. Direct and complete alternatives in the explanation use the same history as the chosen route, including its earlier commitments. The printed projection scores are uncalibrated. This local tool set contains no external changes. Running every branch against live services would require a separate simulator.

These two runs used actual rVSS readings outside scoring and the saved projection. No adaptation followed.

```sh
python "$E/chat.py" --explain --say 'By the way, my name is Ada.' \
  --say 'By the way, your name is Borel.' --say 'Do you know my name?' \
  --say 'Can you tell me your name?' --say 'Actually, my name is Iris.' \
  --say 'What is my name?' --say 'I started learning the piano.'
python "$E/chat.py" --explain --say 'My name is Ada. Your name is Borel. What is my name?' \
  --say 'What is your name?' --say 'And Borel?'
```

| User | Direct on this state | Best complete | Projected effect | Bot |
|---|---|---|---|---|
| By the way, my name is Ada. | What kind of Ada? | What kind of Ada? | Confirm and record | Got it. |
| By the way, your name is Borel. | What name? | I understand. | Confirm and record | I understand. |
| Do you know my name? | Ada. | Ada. | Value | Ada. |
| Can you tell me your name? | Borel. | Borel. | Value | Borel. |
| Actually, my name is Iris. | I see. | I see. | Confirm and record | I see. |
| What is my name? | Iris. | Iris. | Value | Iris. |
| I started learning the piano. | The piano? | The piano? | Follow-up | The piano? |

The first route was `resolve → note → vary → say → halt`. At correction time the highest projection was “value”, unavailable from that state. Search chose the next reachable effect, “confirm and record”.

In a fresh session the combined request “My name is Ada. Your name is Borel. What is my name?” produced “I don't know.” The highest projected effect was “confirm and record” and that route was unavailable. The next two turns got “I don't know.” and “What Borel?” respectively. A single destination and the present contract for resolving one statement cannot execute the conjunction.

## Reproduce the score

With the environment above, use the retained E38 `read.json`, E41 `fixtures.json` and E48 `test.json`, `social.csv` and `soda120.jsonl.gz` through `soda144.jsonl.gz` in the external working directory. Follow [E38](../e38_dialogue/README.md), [E41](../e41_route/README.md) and [E48](../e48_reasoning/README.md) for preparation. The panel fingerprints and checkpoint are verified before scoring. An existing E43 rVSS cache speeds replay. Extra readings go to a temporary directory. The test command uses only pinned training fixtures. All four navigation tests passed and the second run reproduced the full result file byte for byte. [The diagnostic](diagnostic.md) records both hashes and the added measurements.

```sh
python "$E/test_navigation.py"
WIREVM_CACHE=../external-data/wirevm/e43/cache python "$E/measure.py"
```
