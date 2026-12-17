# Candidate contracts

The recipes exercise supplied choices and the effects of running them.<br>
The driver compares the expected people, properties, replies and saved circuits after replay.<br>
A passing check establishes representability and execution only.

From the repository root, activate the project Python environment and set the sibling soplang-nlu path. With a clean temporary output directory, run the following commands.

```sh
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss PYTHONPATH="experiments/editor:$PYTHONPATH"
set -o pipefail
python tools/capabilities/sources.py | node tools/capabilities/verify.mjs | python tools/capabilities/publish.py identity /tmp/capabilities
diff -u ../sop-llm-dataset/dataset/assistant/editor-capabilities-v1/identity/manifest.csv /tmp/capabilities/identity/manifest.csv
```

The English templates select a known intent during fixture construction. Execution receives one call and the current request at a time. An uncopyable argument stops publication. The first and second person have distinct cities, both exclusion directions are tested and the last answer uses explicit clarification. Extra negative cases live in tests/js/identity.test.mjs.
