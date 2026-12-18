# wirevm-referents-context

Replay unchanged reference tasks inside checked drawing and factual histories.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/world_context/job.sh ${venv} referents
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
{"runner":"experiments/world_context/job.sh","trainer":"experiments/world_context/experiment.py","recipe":"experiments/world_context/referents.py","materializer":"experiments/world_context/referent_data.py","prior":"experiments/world_context/steps.py","baseline":"experiments/world_context/retention.py","inputs":"experiments/world_context/results/referents-input.json","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/referents.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/referents.json"}]
```
