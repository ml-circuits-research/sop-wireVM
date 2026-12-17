# Reference categories

A deterministic projection keeps 52,555 nouns whose WordNet 3.1 senses agree on a dialogue category.<br>
It preserves the coverage of the former noun table, including infrequent words outside the gloss shards.<br>
The role tool uses this index during execution. No role dictionary enters an encoder.

The local shards and this projection belong to the same knowledge module. The importer manifest still describes the original shards. The editor holds no second WordNet tree. The upstream license is retained here.

To verify against the original input, extract `data.noun.gz` and `lexnames` from `f1b054fc:worlds/editor/wordnet/` into a temporary directory. Run `PYTHONPATH=. python tools/compile-roles.py /path/to/source`. The builder checks both source digests, reads [categories.sop](categories.sop) and rejects ambiguous or unmapped senses. The loader verifies both the mapping and uncompressed TSV checksum.
