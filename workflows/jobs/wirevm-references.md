# wirevm-references

Audit, compare browser parity or run one paired fit on verified typed inputs. No language jobs or publication.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"},
  "stage": {"type":"enum:audit|parity|control|separate|linked|twice-parity|twice", "default":"audit"}
}
```

## command

```bash
exec bash experiments/references/job.sh ${stage} ${venv}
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
{"runner":"experiments/references/job.sh","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/${stage}.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/${stage}.json"}]
```
