# wirevm-steps-context

Train on each multipart setup step with a matched presentation budget.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/world_context/job.sh ${venv} steps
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
{"runner":"experiments/world_context/job.sh","trainer":"experiments/world_context/experiment.py","recipe":"experiments/world_context/steps.py","materializer":"experiments/world_context/step_data.py","baseline":"experiments/world_context/retention.py","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/steps.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/steps.json"}]
```
