# Candidate contracts

The recipes exercise supplied choices and the effects of running them.<br>
The driver compares the expected people, properties, replies and saved circuits after replay.<br>
A passing check establishes representability and execution only.

From the repository root, activate the project Python environment and set the sibling soplang-nlu path. With a clean temporary output directory, run the following commands.

```sh
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss PYTHONPATH="experiments/editor:$PYTHONPATH"
set -o pipefail
npm run build:knowledge
npm run test:knowledge
python tools/capabilities/knowledge.py | node tools/capabilities/verify.mjs --library | python tools/capabilities/publish.py knowledge /tmp/capabilities
diff -u ../sop-llm-dataset/dataset/assistant/editor-capabilities-v1/knowledge/manifest.csv /tmp/capabilities/knowledge/manifest.csv
python tools/capabilities/sources.py | node tools/capabilities/verify.mjs --library | python tools/capabilities/publish.py identity /tmp/capabilities
diff -u ../sop-llm-dataset/dataset/assistant/editor-capabilities-v1/identity/manifest.csv /tmp/capabilities/identity/manifest.csv
```

The English templates select a known intent during fixture construction. Execution receives one call and the current request at a time. An uncopyable argument stops publication. The first and second person have distinct cities, both exclusion directions are tested and the last answer uses explicit clarification. Extra negative cases live in tests/js/identity.test.mjs.

The knowledge module covers alphabetic single-word query handles on complete animal, country and weekday records. The source declares the expected field, at least one required value and the source wire ID. A match requires all three and a citation. Plural prompts use the first declared form in the original vocabulary instead of later synonyms from additional shards. Hashing the domain and subject reserves one residue out of ten each for development and test. Contrasts keep personal facts across a library request. The generated field label is never passed to the observation tool.

The `board` and `calls` maxima count the actual two parts of the one-shot FunctionGemma interface. The diagnostic `search` adds calls and public observations up to the search, and `observed` also adds the final read and answer. Both are deliberately measured even when oversized. For positions we include each decision marker and published result. The typed view emits every value for the authorized fields and retains the native record through its evidence handle. Raw SQLite records and file hashes remain in the transaction snapshot.

For an end-to-end check of the published files, use `WIREVM_READER=rvss python tools/capabilities/check-edition.py` with the same environment. It checks the two manifest hashes, every uncompressed CSV digest, line limits, partition sizes and a shared schema and menu. It regenerates both modules in a temporary directory and compares their manifests and measured sizes to [identity](identity.json) and [knowledge](knowledge.json). The type lookup table is verified against the signed build record. Run `WIREVM_READER=rvss python tools/capabilities/read-fixtures.py` only to regenerate reader fixtures used in the boundary tests.

The additional identity and knowledge sessions use the same partitions and executor. Replay all four modules with the following command after setting the environment above.

```sh
python tools/capabilities/check-edition.py
```

The implicit sessions compare a new name against an existing name for the same role. The paired sessions contrast general habitat and personal location using the same verb. The 4,096 token budget includes a 384 token reservation for the program.
