# Schema vocabulary

This world contains Schema.org 30.1's complete published all-HTTPS vocabulary,
including attic terms, extension status, enumeration values and reference
records for external vocabulary. Every imported line carries the same
versioned source. Attribution and the verified official download are in
[the source record](../../../sources/schema-org/SOURCE.md).

The snapshot holds the source identity, SHA-256 and byte count. A term stores
its raw identifier, expanded IRI and original ordinal. Its immediate values
give each source predicate. Nested values preserve original member keys and
ordered list elements with typed value modes. The original context, datatype
and language metadata can therefore be read from the same graph. Term identity
is already represented by the term wire's identifier and ordinal. No domain
and range relations are inferred by the world. Schema.org domain and range
includes are vocabulary guidance, and classes or properties describe possible
representations of data. External declarations and links remain external
identifiers even when they occur in a published source graph.

Schema and instances are SOP. Stable IRI hashes name terms. Shards group
Schema.org terms by first letter and isolate external declarations. For
immutable distribution and reconstruction, see the importer instructions.

The lossless view contains 3,259 terms, 15,926 source predicates and 26,898
value wires. An additional 11,482 mechanically derived relation wires bind
the subject term and referenced object through SOP references. A referenced
IRI has a stable identity anchor, including whether its record is in the
snapshot. Shards repeat identical anchors so that a relation is queryable
when its source shard is loaded independently. There are 5,031 anchor wires
across the 76 shards. All 46,671 wires are attributed to the same release.
