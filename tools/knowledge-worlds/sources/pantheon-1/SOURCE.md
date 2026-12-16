# Pantheon 1.0 PERSON

- URL: https://storage.googleapis.com/pantheon-public-data/legacy_pantheon.tsv.bz2
- Version: Pantheon 1.0, complete published primary PERSON table
- License: CC-BY-SA-4.0
- Attribution: Pantheon by Datawheel. Yu, A. Z., Ronen, S., Hu, T., and Hidalgo, C. Pantheon 1.0, a manually verified dataset of globally famous biographies. Scientific Data 3:150075 (2016).
- Import script: tools/import/pantheon.mjs

The file is linked by the publisher as Pantheon 1.0. The publisher licenses
its dataset under CC BY-SA 4.0. The scientific paper identifies Harvard
Dataverse DOI 10.7910/DVN/28201 as the original archive. The pinned bytes
were obtained from the dataset publisher. Direct Dataverse access did not
complete in this environment, so this import makes no claim of a byte
comparison with that mirror.
[Download listing](https://pantheon.world/data/datasets) · [Dataset license](https://pantheon.world/data/permissions) · [Data descriptor](https://doi.org/10.1038/sdata.2015.75)

The source is 643,495 bytes compressed and 2,176,393 bytes after expansion.
SHA-256 of the bzip2 file is `5d8f4dfc8c3989d6ac722495f999b9642adf8fb0f9bf6fa755ee1acbab82c019`.
SHA-256 of the unpacked TSV is `b5c7eb6830e66e796fe91b30a543041e24de7aeb794337dcd03eac786116284a`.

The import retains all 11,341 rows and original 23 columns. The two
additional source files contain per-language associations and monthly
pageview history. This world imports the PERSON table only, including the
aggregate metrics already present in it. It adds separately marked
display readings for place and year, retaining uncertainty and source
fields. Country labels and codes concern reported birthplace geography.
There is no implied claim about nationality, citizenship, ethnicity,
present boundaries or migration.
