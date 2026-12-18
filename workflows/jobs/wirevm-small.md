# wirevm-small

Run the small models together through the host launcher. The default probe runs one real batch with gradients disabled. The train and continue stages require the reviewed comparison artifacts. They never start a language fit or publish a site.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"},
  "stage": {"type":"enum:probe|check|train|continue", "default":"probe"}
}
```

## command

```bash
exec bash experiments/compare/worker.sh ${stage} ${venv}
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
{"runner":"experiments/compare/worker.sh","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/compare/worker/${stage}.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/compare/worker/${stage}.json"}]
```
