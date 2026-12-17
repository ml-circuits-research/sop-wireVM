# GeoNames city records

The pinned GeoNames 2026-12-10 `cities15000.zip` and `countryInfo.txt` snapshot preserves 34,272 city rows and 252 country records, including all 19 original columns in each table. The city extract includes records the publisher selects by population and seat status. It covers neither all settlements nor independently verified census boundaries. Blank source values remain blank.

Immutable GeoNames city IDs distinguish aliases and duplicate names. The primary city country label is looked up by the unmodified source country code in the companion country table. Secondary country codes remain separate. The public numeric population belongs to the source snapshot and the record's boundaries. The source modification date is a record date, not necessarily a census date. A zero population is not asserted as a known population. Elevation in metres comes from the source elevation column; the independent digital elevation model field is retained separately. The time zone is a named source value.

Source attribution, fingerprints and reproducible import instructions appear in [the source record](../../../sources/geonames-cities-2026-12-10/SOURCE.md) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
