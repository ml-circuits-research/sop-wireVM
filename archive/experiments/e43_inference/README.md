We tested directed classification from rVSS circuits using the same engine with WordNet edges on and off.<br>
The engine supported the forward direction and left the reverse unknown for 99/100 controlled pairs with edges, 0/100 without.<br>
Use this component for [offline answer discovery](../e44_discovery/README.md). The deployed chat weights have no deduction action.

## E43 · Which facts justify the answer?

Consider “Mia owns Rex. Dan owns Leo. Rex is a poodle. Leo is a bicycle.
Who owns a mammal?” The [recorded execution](proof.json) contains the reader
circuits, their references, the premises, the proof and the realized answer.
The subject linked to Rex is Mia. The poodle sense reaches mammal through
dog, canine, carnivore and placental. Each edge has the original two noun
offsets. Swapping the types of Rex and Leo changes the answer to Dan.
Removing the classification leaves the result unknown. A negated assertion
does not create positive evidence. These are controlled examples.

[Inference](../../wirevm/tools/ontology.py) consumes selected, trusted
syntax circuits. It follows clause references, verifies the supported
shape, keeps repeated dependents together and separates entities from
classes. It looks up noun senses and retrieves one shortest proof per
ancestor. An early attempt to saturate the full graph in sopworld hit
its depth limit of 12. The graph walk now keeps up to 256 nodes per
starting sense and passes relevant ancestor facts into the engine.
[The SOP rules](../../worlds/dialogue/inference.sop) combine those facts
with assertions and explicit universal statements from the session.
Predicates and function words are [data](../../worlds/dialogue/inference.csv).
The VM adapter for `tool.deduce` returns a [verdict](../../schemas/tools/inference.sop)
and the proof. The lexicon and rules do not specify any animal or person.

| Mechanism | Status |
|---|---|
| Class hierarchy | Only isA edges compose transitively. Multiple parents are allowed. |
| Membership | A named individual's type propagates to ancestors. Binding a world individual such as Madrid requires explicit caller authorization. |
| Universal statement | An explicit “Every mammal needs water” can be applied to a proven mammal. |
| Exclusion | A disjointness statement or explicit negative can refute membership. Missing links leave the verdict unknown. |
| Relation join | Match a verb and a shared entity, then test the object's type. Return the supported subjects. |
| Part, collection membership, substance | Stored as distinct direct links. They cannot prove isA. General questions about these links remain outside the pilot. |

The [tests](../../tests/test_ontology.py) cover conflicting membership,
ambiguous nouns, uncertainty, negation, swapped individuals and forged paths.
This is a restricted English fragment. The caller scopes the premises and
ensures distinct identities. It does not solve pronouns, aliases, time,
reported speech or general contradictions. Unsupported and ambiguous readings
block a conclusion. The same surface name within a case denotes one entity.
The graph does not certify real-world truth or identify the intended sense
of a polysemous word. No automatic tool selection is measured.

## Source, size and reproduction

The [archive](../../worlds/dialogue/wordnet31-nouns.zip) contains 82,192
noun senses from Princeton WordNet 3.1, Copyright 2011 by Princeton
University. All rights reserved. It includes the source notice and LICENSE.
The [builder](../../wirevm/importers/wordnet.py) checks the source SHA-256.
It keeps both noun offsets, all aliases and five directed pointer kinds.
A label-only projection could join different senses of the same word.
The archive, lexicon and rules total 1,307,709 bytes on disk. Python, Node,
the reader, runtime memory and browser code are outside that figure.

[Results](results.json) use 100 monosemous label pairs selected with
inverse hyponym pointers from the same source, with tagged, single-word
labels and three to six edges. Testing both directions catches accidental
reversal. A reverse query earns credit only for an unknown verdict.
One forward prompt, “Is every bracing an artifact?”, was unsupported.
rVSS attached “bracing” as a modifier and used “every” as the subject.
No case was dropped. This checks graph use on simple question forms,
not the accuracy of a chatbot on arbitrary questions.

Use the same WordNet archive as sop-knowledge-worlds. Without that checkout,
download it into external storage and pass the same path to both commands.

```sh
export PYTHONPATH=. SOPWORLD_ROOT=../soplang-words-lib SOPLANG_NLU_ROOT=../soplang-nlu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 WIREVM_CACHE=../external-data/wirevm/e43/cache
src=../external-data/wordnet-3.1/wordnet31.zip
mkdir -p "$(dirname "$src")"
curl -fL https://raw.githubusercontent.com/nltk/nltk_data/550b6625bcef1f2abff2ff770a5a0d272c9c6b2a/packages/corpora/wordnet31.zip -o "$src"
python -m wirevm.importers.wordnet --source "$src"
python experiments/e43_inference/run.py --source "$src"
python -m unittest discover -s tests -p test_ontology.py
```
