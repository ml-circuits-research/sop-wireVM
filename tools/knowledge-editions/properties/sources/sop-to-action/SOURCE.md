# sop-to-action: the knowledge of the retired sop-to-action project

- **What:** the general knowledge in the `knowledge/` folder of sop-to-action, an English symbolic assistant of
  this project (syntax to plan, plan to tool, result to reply), retired on 2026-12-11: question phrases,
  possessive words, quantifier determiners and arithmetic signs (its Wikidata property names were compared with
  `k.kinds.wikidata_property`, which already had them). Its pipeline rules, own types, reply wording, tests and question and answer collections are
  not taken.
- **Origin:** https://github.com/ml-circuits-research/sop-to-action, files
  `knowledge/data/wikidata5m/property-names.sop`, `knowledge/stages/relation-evidence/lexicon.sop`,
  `knowledge/stages/information-demands/catalog.sop`, `knowledge/stages/conversation-roles/catalog.sop`,
  `knowledge/stages/nominal-quantifiers/lexicon.sop`, `knowledge/preferences/defaults/expression-grammar.sop` (and,
  compared only, the discourse, document-layout, creative-planning and story files).
- **Version:** commit `5c08342` (`core.source="sop-to-action 5c08342"`).
- **License:** MIT (the repository's licence, Copyright (c) 2026 ml-circuits-research).
- **Attribution:** none needed beyond the MIT notice for the hand-written part.
- **How to fetch:** a checkout of sop-to-action at `5c08342`; then `node tools/import/sop-to-action.mjs --from <checkout>`.
- **What is kept:** `docs/worlds/FROM-SOP-TO-ACTION.md` (generated) lists, folder by folder, what was taken into
  which world, what was left and why, and where the two disagree. The large data it built from public dumps is
  kept outside the repositories: `docs/worlds/LARGE-SOURCES.md`.
