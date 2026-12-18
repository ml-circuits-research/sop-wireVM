# SODA speaker replay

The user messages come from the training partition of [SODA by Kim et al., Allen Institute for AI](https://huggingface.co/datasets/allenai/soda/tree/fdc848ab0183208ea7808206c91c724414d0a071), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
We joined sentence fragments with spaces and replayed the first speaker in original order. The other participant was replaced by the indicated policy and the SOP executor.
There is no intended final outcome. One committed request suffices to archive a session. The teacher selects the calls. Only replayable committed programs with visible arguments are eligible for training. This does not establish the quality of the replies.

The objectives table records source module, dialogue ID, original turn and SHA-256 of the reconstructed utterance. The role named human is a dataset reader. No answer text from the other speaker or future utterance enters an assistant decision. Each request starts from the previous committed state. Rollbacks leave the state unchanged.

The other tables follow the SimulatedConversation format. See edition.json for reader, model, usage and protocol=single-sop-wire. Session counts describe replay coverage only. Keep this module out of development and test.
