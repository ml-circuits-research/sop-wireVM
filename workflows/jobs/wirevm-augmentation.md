# wirevm-augmentation

Resume both local policies with the same slots replaced by independently replayed simulation turns or original examples.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"},
  "edition": {"type":"enum:terra-pilot|reviewed-steps|open-first", "default":"terra-pilot"}
}
```

## command

```bash
exec bash experiments/augmentation/job.sh ${venv} ${edition}
```

## resources

```json
{
  "cwd":"${root}",
  "mode":"exclusive",
  "memGiB":48,
  "stallMinutes":30,
  "progress":"^(?:wirevm |training |trained |evaluated |selected |toolVSS |wireVSS |[^ ]+-(?:toolVSS|wireVSS) ).{0,100}",
  "priority":"normal"
}
```

## inputs

```json
{"runner":"experiments/augmentation/job.sh","trainer":"experiments/augmentation/paired.py","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/augmentation/${edition}/completed.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/augmentation/${edition}/completed.json"}]
```
