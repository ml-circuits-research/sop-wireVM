# Starting a session

1. Read [AGENTS.md](AGENTS.md) and the [specification index](docs/specs/README.md).
2. Start with the [review and open experiments in DS34](docs/specs/DS/DS34-chat.md).
   Use [E11](experiments/e11_scale/README.md) for the current VSA-only experiment. [DS35](docs/specs/DS/DS35-assistant.md) describes the earlier E10 controls.
   The immediate test is a conversation in which the predictor receives and predicts VSA points.
   The main goal remains planning and using tools.
3. Follow [the Spark setup and commands](spark/README.md) in order. Test the current checkout before
   changes. Use the committed CSVs for a reproducible run. Keep raw data, caches and training artifacts
   under `../external-data/wirevm`.
4. Compare wireVSS, circuitVSS and searchVSS using the same splits and decodeNL. Check the representation
   and repeated-key recovery on unseen wires separately from the predictor before interpreting free dialogue failures. Record the
   commands, measurements and limitations. Preserve previous runs when trying a different configuration.
5. Once the chat test passes, prepare a compact release and a JavaScript port for nlu-demo. Then test
   domain tools, session context and external knowledge with dialogue regression tests.

[DS08](docs/specs/DS/DS08-plan.md) also records the earlier tool experiments.
