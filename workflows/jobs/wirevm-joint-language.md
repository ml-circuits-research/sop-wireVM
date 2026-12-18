# wirevm-joint-language

Test two-part turns against repeats over exactly the same long prefixes, with common rewordings.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/world_context/language_job.sh ${venv}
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
{"runner":"experiments/world_context/language_job.sh","trainer":"experiments/world_context/experiment.py","recipe":"experiments/world_context/language_trial.py","materializer":"experiments/world_context/language_bank.py","parents":"experiments/world_context/detour_trial.py","prior":"experiments/world_context/steps.py","baseline":"experiments/world_context/retention.py","inputs":"experiments/world_context/results/language-input.json","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/language.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/language.json"}]
```
