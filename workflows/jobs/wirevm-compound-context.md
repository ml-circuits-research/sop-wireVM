# wirevm-compound-context

Test matched compound requests with distinct replayed histories.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/world_context/job.sh ${venv} compound
```

## resources

```json
{
  "cwd":"${root}",
  "mode":"exclusive",
  "memGiB":64,
  "stallMinutes":30,
  "progress":"^(?:wirevm |training |trained |evaluated |selected |toolVSS |wireVSS |[^ ]+-(?:toolVSS|wireVSS) ).{0,100}",
  "priority":"normal"
}
```

## inputs

```json
{"runner":"experiments/world_context/job.sh","trainer":"experiments/world_context/experiment.py","recipe":"experiments/world_context/continue_compound.py","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/compound.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/compound.json"}]
```
