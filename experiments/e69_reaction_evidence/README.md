We fitted a supplementary reaction classifier on 418,058 SODA observations using E66 as the control.<br>
It matched 785/4,081 reaction families versus 555, but all 46 direct changes on 500 rVSS replays were positive.<br>
The owner stopped routing experiments. Keep E66 on E63 for local use. No additional comparison or deployment is planned.

# E69 · Archived reaction evidence

[Initial diagnostic](baseline.json) · [Protocol](protocol.md) · [Sources](source.json) · [Fit](training.json) · [Calibration](calibration.csv) · [ZIP digest](model.json)

The training labels refer to frequent openings of the next turn in E51. Of 418,058 observations, 168,152 were in positive families, 15,795 in negative families and 234,111 in other families. The model fitted a regularized multinomial linear score from terms, roles, local value pairs and predicate links. It left the original tone priority in place. The new score only competed with four generic actions when the detector abstained. The eligibility rule and which actions could be replaced were design decisions. The fit did not use human preferences or generate text. The threshold of 0.30 was selected on 39,451 SODA openings with additional checks on GoEmotions development comments.

[Selected cases](primary.json) · [Families](families.csv) · [Replays](replay.json) · [Blind scripts](review-20.md) · [Tone](toolVSS-e69.json) · [Direct calls](intents.json) · [Memory](../e55_session/toolVSS-e69.json) · [rVSS results](rvss-soda.json) · [Changed outputs](rvss-changes.csv)

There were 230 gained and 16 lost family matches on 10,434 selected inputs with archived readings. Opposite reactions on 2,933 polarized GoEmotions comments rose from 42 to 48. On 1,992 replayed messages using archived readings, 47 of 48 direct changes were positive. Re-reading those same messages with rVSS yielded 46 direct changes and another 35 differences downstream. The additional comparison on the larger isolated rVSS panel was interrupted at the owner's request. No result is claimed for it. The classifier was not promoted. See [SODA inputs](https://github.com/ml-circuits-research/sop-llm-dataset/tree/28024e2a3bd8651154b5d3d388cfc3420f04a14e/dataset/toolVSS) and the [E62 credits](../e62_context/README.md).

Run from the repository root with the E67 training environment, the E51 training caches and the E65 and E62 evaluation inputs. The archive assembler alone needs the committed tables and NumPy.

```bash
python -m experiments.e69_reaction_evidence.assemble_evidence
D=experiments/e69_reaction_evidence
export PYTHONPATH="$PYTHONPATH:experiments/e68_roles:$D"
export E69_WORK=../external-data/wirevm/e69
for stage in baseline react_data fit_reactions calibrate_reactions assemble_evidence controls paired_reactions; do
  python "$D/$stage.py" || exit 1
done
python experiments/e55_session/audit.py "$E69_WORK/toolVSS-e69.zip"
python -c 'from readers import compare_500, Readings; print(compare_500(Readings("rvss")))'
```
