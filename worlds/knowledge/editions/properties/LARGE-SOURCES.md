# Large sources kept outside the repositories

External datasets are never committed. The ones worth keeping are stored on the workspace machine in
`/home/salboaie/work/sopworlds/external-data/<source>/`, outside every repository; each folder holds only the
source's own files (its data and the source's own provenance records, such as `intake.json`). This page is the only
record of them: what each is, its version and licence, and how to read it. What a world takes from one of them is
imported by a script in `tools/import/` into small shards with `core.source` and the licence, like every other source.

Sizes are on disk. A sha256 is given where it was cheap to compute or the source's manifest records it.

## From the retired sop-to-action project (moved 2026-12-11)

sop-to-action ([FROM-SOP-TO-ACTION.md](FROM-SOP-TO-ACTION.md)) built a local knowledge pack from public dumps.
Its SQLite packs (`knowledge.sqlite`, 3.9 GB; `browser.sqlite` and `browser-v1.sqlite`, 0.9 GB each), the derived
`browser-inputs/*.sop.gz` and about 31 GB of build and evaluation caches were left: they are built from the sources
below. Duplicates of `wikidata5m` (the Netzschleuder CSV, the triplets and the aliases) were left too. Its SOP dumps
are one wire per line, `@<id> kb.record label=… relation=… value=… source=… source_id=…`; read them with
`zcat <file> | node -e '…parse…'` using `tools/sopworld/sopworld.mjs` line by line.

### `conceptnet-5.7/`

| field | value |
|---|---|
| file | `conceptnet-assertions-5.7.0.csv.gz`, 498.0 MB |
| sha256 | `accd65fe94038584295574ddc26e1500c1919c8c4532bf771811cafd0948af7e` |
| source | ConceptNet 5.7.0 (2019), https://s3.amazonaws.com/conceptnet/downloads/2019/edges/conceptnet-assertions-5.7.0.csv.gz |
| licence | CC-BY-SA-4.0 (each assertion records its own licence) |
| how to load | the raw file of `sources/conceptnet`: `node tools/import/conceptnet.mjs --in <this file>` |

### `disease-ontology-2026-11-30/`

| field | value |
|---|---|
| files | `doid.owl` 29.2 MB; `wikidata-doid-2026-12-02.tsv.gz` 0.07 MB (10,849 Wikidata item to DOID pairs) |
| sha256 | `doid.owl` `a42f526a780cbc7dcf3333c3c1e0f1f2c1a18818565a607e29947763c49742bb`; the pairs `75c5d2e4a45ef8115598834bd8beac6a5dadc4f8ee279b73f6631941876f4eb7` |
| source | Human Disease Ontology, release of 2026-11-30, https://raw.githubusercontent.com/DiseaseOntology/HumanDiseaseOntology/15b461c7805b044064c1fa436fa90c7bfb99bc00/src/ontology/releases/doid.owl ; the pairs from the Wikidata Query Service, 2026-12-02 |
| licence | CC0-1.0 (both) |
| how to load | OWL/RDF-XML: any RDF reader; the pairs are a TSV `?item ?doid`. No world here imports it yet (diseases, their kinds, definitions and synonyms) |

### `simplewiki-2023-11-01/`

| field | value |
|---|---|
| files | `simplewiki-20231101-train-00000-of-00001.parquet` 156.9 MB (the articles); `simplewiki.sop.gz` 28.4 MB (sop-to-action's first paragraph of each article) |
| records | 241,787 article leads in the SOP dump (sop-to-action manifest; sha256 of its SOP text `27f3bb65b1b79f1008f95fad01529399f848bbc8cbaff5e0ee506f8c0b89c1e7`) |
| sha256 | parquet `31bded16768a47c286becd292079122f5d7d4397a17b87d4250a00ccd581e6f0`; `simplewiki.sop.gz` `fda4dbbadd1cc4ec10fd04e31447166c6aa1799fd637b7c45e965ae5cc3275d3` |
| source | Simple English Wikipedia dump of 2023-11-01 as `wikimedia/wikipedia` on Hugging Face, revision `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`, `20231101.simple/train-00000-of-00001.parquet` |
| licence | CC-BY-SA-3.0 and GFDL (dataset metadata); attribution: Simple English Wikipedia contributors, each record links its article |
| how to load | parquet with DuckDB or pyarrow (`id`, `url`, `title`, `text`); the SOP dump as above, relation `description` |

### `enwiki-2023-11-01/`

| field | value |
|---|---|
| files | `enwiki-20231101-train-00000-of-00041.parquet` 420.3 MB (the first of 41 files of English Wikipedia); `enwiki.sop.gz` 5.6 MB (sop-to-action's 3,708 articles of it, full text) |
| sha256 | parquet `382e7f6f09e488b24793a7f7cfc659879d5a22da2cf2efec6491665f0c019677`; `enwiki.sop.gz` `95b6fd4ad5f7b22c5ee8b476d87870e0229aa9ecad5d8b7b23f78d72ac362535` |
| source | English Wikipedia dump of 2023-11-01 as `wikimedia/wikipedia` on Hugging Face, revision `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`, `20231101.en/train-00000-of-00041.parquet` |
| licence | CC-BY-SA-3.0 and GFDL (dataset metadata; some text CC BY-SA only); attribution: English Wikipedia contributors |
| how to load | as simplewiki; relation `article_text` in the SOP dump |

### `geonames-us-2026-12-02/`

| field | value |
|---|---|
| files | `US.zip` 71.1 MB (every GeoNames feature of the United States); `geonames_us.sop.gz` 124.1 MB (sop-to-action's SOP of it) |
| records | 8,874,312 records in the SOP dump (sop-to-action manifest; sha256 of its SOP text `2c53b1165911720228ae2efe6f0c26fa4ce2cce5378ab0c92cadcec324d6a5ae`) |
| sha256 | `US.zip` `376bef43548543ad0900f9b7a4fbeadece9a607fa62aedbcf383fa49c9194dc2`; `geonames_us.sop.gz` `da820346877925e483809c4c99da2736d1fbf2424f9847042bb69bee4be4faec` |
| source | GeoNames, https://download.geonames.org/export/dump/US.zip , snapshot 2026-12-02 |
| licence | CC-BY-4.0; attribution: GeoNames geographical database |
| how to load | `US.zip` holds `US.txt`, the GeoNames dump format (tab-separated, 19 columns, as `sources/geonames-cities-2026-12-10`); `k.city-records` has the world's cities over 15,000 people |

### `wikidata-english-2026-09-28/`

| field | value |
|---|---|
| files | `labels-en-part-0-of-2.parquet` 298.6 MB, `labels-en-part-1-of-2.parquet` 293.1 MB, `aliases-en-part-0-of-1.parquet` 142.4 MB |
| sha256 | `a8f8c0099165f170a681958a2e2ee42a994128b985cd0a36e08be708395f65cc`, `b418a70d1d7b1120e1f6a9308c97a438cb093b49e1cd598053b3e056581c62be`, `d38bc4cdca09ce44a9f9bf85880c46ccd6d9f8e2b2e9670953a8a0690b4be05b` |
| source | the English labels and aliases of all of Wikidata, snapshot 2026-09-28, published by permutans on Hugging Face (`permutans/wikidata-labels` revision `51005b1a1495beae6371838584ad73eaf170ebc9`, `permutans/wikidata-aliases` revision `6ac11164399601dc6cc24c39a65d03b90c4dccc7`, folder `en/`) |
| licence | CC0-1.0; Wikidata contributors |
| how to load | parquet with DuckDB or pyarrow (entity id, text). sop-to-action's Wikidata property names came from it; `k.kinds.wikidata_property` has the later names of `wikidata-schema` |

### `wordnet-3.1/`

| field | value |
|---|---|
| file | `wordnet31.sop.gz` 18.9 MB (sop-to-action's records of WordNet 3.1: definitions, hypernyms, hyponyms and the other relations of each sense) |
| records | 1,153,987 (sop-to-action manifest; sha256 of its SOP text `41d82fb79caba78eaed0458cf7390e4dc7ca72c7c1113f0105493acb9b60a1ee`) |
| sha256 | `6e8132dfee36de92f4ad80f800df9ef54eb1f59b634d92c0527fefc820d260ad` |
| source | Princeton WordNet 3.1, the same zip as `sources/wordnet` (nltk_data `550b6625`, sha256 `2a9e7da7…`) |
| licence | the WordNet licence (`WordNet-3.0` in shard headers) |
| how to load | the SOP dump as above; `k.words` imports WordNet 3.1 from the zip itself |

### `wildchat-1m/`

| field | value |
|---|---|
| files | `train-00000-of-00014.parquet` to `train-00013-of-00014.parquet`, 3,360.8 MB in all, and `tree.json` (Hugging Face's listing of the files with their LFS sha256) |
| source | WildChat-1M (`allenai/WildChat-1M` on Hugging Face): a million conversations of users with chat assistants, downloaded 2026-12-02 |
| licence | ODC-BY-1.0 (the dataset card); not knowledge: real user turns for evaluating readers |
| how to load | parquet with DuckDB or pyarrow; `local-data/soplang-nlu/sources/wildchat` links here |

## From the retired goal-to-tool project (copied 2026-12-11)

goal-to-tool (`sources/goal-to-tool`, commit `9ea294d`) kept two passage indexes in its repository; copies are here.

### `simple-wikipedia-leads/`

| field | value |
|---|---|
| files | 1,457 compressed shards (`p000.json.gz`…), `manifest.json.gz`, `ATTRIBUTION.txt`; 80.9 MB |
| sha256 | `manifest.json.gz` `2cb94b6c4f171b661df6d616cfee91e82b40694edad3cccf11a78786a0d3a820` (it holds the digest of every shard) |
| what | the first 1,250 characters of 241,787 Simple English Wikipedia articles as a lexical search index; each passage keeps its page id, URL, history URL and contributor credit |
| source | `wikimedia/wikipedia` on Hugging Face, `20231101.simple`, revision `3e1f92c331f318af862b87e2319ed5dc26d80f5d`; built by goal-to-tool `skills/passage-search/build.py` |
| licence | CC-BY-SA-3.0 (the dataset also lists GFDL); `ATTRIBUTION.txt` stays with the shards |
| how to load | goal-to-tool `skills/passage-search/` (on GitHub at `9ea294d`) reads them; each shard is gzip JSON of postings and passages |

### `natural-questions-passages/`

| field | value |
|---|---|
| file | `english-passages.zip` 25.0 MB: 883 search shards, a manifest and `ATTRIBUTION.txt` |
| sha256 | `df39f97bd5725e2b58c47c7eeb53270ada322ace29d2531fec6dd6827a810ee5`; manifest inside `cc74a8ac5b928a81928a65eb3f2d7fe26238482207b3fb4629de5ef8b178ea29` |
| what | one annotated prose excerpt from each of 47,463 English Wikipedia pages, with its exact revision, contributor history and token offsets; no questions or answers |
| source | Natural Questions v1.0 simplified training release, from the Hugging Face mirror `artefactory/natural-questions` at `749c02daef3e3124c440559868183e6495e41ff5` (input sha256 `1c76a71a9d5d31f2d15881b202b03241fa56140ffe05d42de5f3124413f92243`); built by goal-to-tool `skills/english-passages/build.py` |
| licence | CC-BY-SA-3.0 |
| how to load | unzip; goal-to-tool `skills/english-passages/` reads the shards with the same engine as the Simple English index |

## Kept before (moved from local-data)

### `yago-4.6/`

| field | value |
|---|---|
| files | `yago-4.6-facts.zip` 829.3 MB, `yago-4.6-labels.zip` 2,188.2 MB, `yago-4.6-meta.zip` 106.0 MB, `yago-4.6-taxonomy.zip` 41.5 MB, `yago-4.6-schema.zip` 0.02 MB, `zenodo-record.json`, `intake.json`, and work folders built from them (`full-sop-sqlite-v3`, `pilot-*`, `complete-census-v1`, `positive-scope-v1`, `vocabulary-bridge-review-v1`); 50.7 GB in all |
| sha256 | facts `f9b57f355f0b1f8bf5b968ac20f33778fce2b521c675c5a7d28f0afd4f1c14b1`; labels `aa189157fd48892a4b63d3063a838be03c09de65fe320374d774252bbee1774e`; meta `d551720dc88efa941378d0edf374e8308db62f0d87b2bf235d92dc202591c964`; taxonomy `6cc9f409ee96208dbba79d571e0471b69efc73d0f2384c3250e8b27942a95278`; schema `01a4f4fd80a04ce38375163993644e8370da3b6761b3e8cc703be97cc5a3d07a` (`intake.json`, checked against the published md5) |
| source | YAGO 4.6.0, YAGO team, Telecom Paris, https://yago-knowledge.org/downloads/yago-4-6 , Zenodo record 10949648; scope: the English-Wikipedia entities, facts and labels, the full taxonomy and schema, fact annotations |
| licence | CC-BY-4.0 |
| how to load | the zips hold Turtle-star files; `intake.json` and `zenodo-record.json` say what each holds. `full-sop-sqlite-v3` is goal-to-tool's complete SOP and SQLite build (its frozen builder in `full-sop-sqlite-v3/builder/`; the same importer in `tools/import/goal-to-tool/rdf/`, guide in `docs/import-guide.md`); the three `pilot-*` folders are superseded prefix builds |

### `wikidata5m/`

| field | value |
|---|---|
| files | `graph.txt.gz` 177.0 MB (21,354,359 triples over 828 relations), `aliases.tar.gz` 197.4 MB (`wikidata5m_entity.txt` 551.8 MB: 4,813,491 entities with 24,021,703 aliases; `wikidata5m_relation.txt`: 825 relations with 3,589 aliases, both also unpacked), `graph.sqlite` 4,399.4 MB (built from them), `members-positive-64-v1/` (a work folder), `intake.json`; 5.3 GB in all |
| sha256 | `graph.txt.gz` `a7ee770df8df494e92fc9b9ebdbf446663e3b2c30674fd3e4bf38616a1d8bacc`; `aliases.tar.gz` `0330f580c9f7a57cbad949ac380835fdd2a2e14d96cc0f13fc435401d6b463a8` |
| source | Wikidata5M (Wang et al., KEPLER, 2021), https://deepgraphlearning.github.io/project/wikidata5m ; the triples from the project's Dropbox link, the aliases from `intfloat/wikidata5m` revision `6b2b09672129e280c0c9da97ab58154e9d535e6b`; acquired 2026-12-10 |
| licence | the facts and names are Wikidata's (CC0-1.0); `intake.json` records no licence of the selection (the Netzschleuder copy states CC-BY-4.0) |
| how to load | tab-separated triples `Q… P… Q…`; aliases `Q…<TAB>alias<TAB>alias…`; its relations are Wikidata properties, described in `k.kinds.wikidata_property`. goal-to-tool's builder of `graph.sqlite` is `tools/import/goal-to-tool/knowledge-graph/build.mjs` |

### `wikidata-labels/`

| field | value |
|---|---|
| files | `entities.jsonl.gz` 220.7 MB (5,000,000 entities with English label, description and Wikipedia title), `intake.json` |
| sha256 | `f0cad6777333be60e662bb20a59e614a5a2ca82148dc84e013058b80172a1450` |
| source | `dhruv-anand-aintech/en_wikidata_5M_entities` on Hugging Face, revision `e9fa22e37d9efb16f28115a6981fb7d8107860e9`, acquired 2026-12-10 |
| licence | Wikidata labels and descriptions are CC0-1.0; `intake.json` records no licence of the dataset |
| how to load | one JSON object per line (`qid`, `label`, `description`, …) |

### `wikidata-schema/`

| field | value |
|---|---|
| files | `2026-12-11/`: `vocabulary.json` 43.5 MB (121,567 rows: 14,127 properties over the schema predicates), `properties.json` 8.0 MB (14,629 rows: each property's label, description, datatype and equivalents), `direct-claims.json` 3.4 MB, the SPARQL queries (`*.rq`) and `intake.json`, `direct-claims-intake.json`; work folders `property-pack-v1/`, `property-pack-checked-v1/`; 295.2 MB in all |
| sha256 | `vocabulary.json` `64f3fb5369722a2865c83ab0225716f4eac17e45dc6a5dc06f95573137cd644a`; `properties.json` `0aedca10947754a03c69931178a887612fbd8713e21c90bafbc4b97404c511a2` |
| source | live queries of the Wikidata Query Service, https://query.wikidata.org/sparql , 2026-12-10 and 11 (not an atomic snapshot; the constraint query failed, `intake.json`) |
| licence | CC0-1.0 |
| how to load | SPARQL JSON results (`head.vars`, `results.bindings`); `node tools/import/wikidata-properties.mjs` turns `vocabulary.json` into `k.kinds/shards/wikidata-properties-NN` (`sources/wikidata-schema`). The property packs are goal-to-tool's SQLite and SOP build of the same exports (`tools/import/goal-to-tool/wikidata-property/`) |

### `finqa/`

| field | value |
|---|---|
| files | `0f16e2867befa6840783e58be38c9efb9229d742/`: `dataset/train.json` 78.2 MB (6,251 questions over financial reports with their programs), `code/` (the operation list and the evaluator), `README.md`, `LICENSE`, `intake.json`, `train-audit.json` |
| sha256 | `dataset/train.json` `49f237eb9779b569473b26b08048867d04635a7cc39ad6a7a5664c55bb428db6` (`intake.json` has every file) |
| source | FinQA (Chen et al., EMNLP 2021), https://github.com/czyssrs/FinQA at commit `0f16e2867befa6840783e58be38c9efb9229d742`, train split, retrieved 2026-12-11; brought in for goal-to-tool |
| licence | MIT (`LICENSE`, Copyright (c) 2021 Zhiyu Chen) |
| how to load | JSON list; each item has `pre_text`, `table`, `post_text` and `qa` (`question`, `program`, `exe_ans`); not knowledge: a question and answer collection for evaluation |
