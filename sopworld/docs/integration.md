# Putting a system on sopworld

How a system that already has its own schema, its own questions and its own operations
can sit on the library, without the library knowing anything about it. The steps are
general. The worked example at the end is `archive/sopworld/compat/psys2/`, a dialogue system whose three
sample worlds were rebuilt this way.

The idea in one sentence: your wires go in unchanged, a small matrix says what they
mean, and the answers come from `world.query` and `world.act`.

## 1. Schema: declare it, or map the one you have

If you start fresh, write `core.type` and `core.slot` wires (SPEC 3.1, 3.2, 3.8, 3.9).

If you already have schema wires in another notation, do not translate them. Tell the
world how to read them, once, with `core.schema.map` wires, then load your schema as it
is:

```
# wires of type `field` declare a key of the type and key named by their id (book.title)
@m1 core.schema.map from=field owner=id.prefix key=id.suffix
    value=is many=multi:yes required=must ask=prompt default=usually
# wires of type `class` declare a type
@m2 core.schema.map from=class as=type name=id extends=parent closed=sealed:yes root=object
# wires of type `package` are modules with imports
@m3 core.schema.map from=package as=module name=name imports=needs
```

Check: every schema file loads with `tell(...).ok === true`, and `world.schema(type)`
shows the keys you expect.

Bookkeeping keys (source, sequence number, provenance) belong in an open namespace:
`core.` is one, `@n core.namespace prefix=audit. open=true` declares another. They are
accepted on closed types and are not validated unless a slot declares them.

## 2. Facts: tell them as they are

`world.tell(text)` takes your wires with your ids. Three declarations make them behave:

| You have | Declare | Effect |
| --- | --- | --- |
| A key that says "this is the same thing" | `core.slot ... id=true` | Telling it again completes the same wire; the old id becomes an alias |
| A key that carries the order of events | `core.sequence key=<key>` | `before`, `after`, `core.select=latest`, `asOf` and states use it |
| A value that changes over time | `core.fluent`, `core.effect` | The wire shows the current value; events and later statements move it |

A change that the matrix does not allow is refused whole, with the reason and the wires
it rests on. Your system decides what to say to its user; the world stays as it was.

## 3. Questions: `world.query`

A question is `{ type, seek, where }` or a wire of the same shape
(`@q core.question type=item seek=stock where.name=bolt`). The answer has a status:
`supported`, `conflicting`, `missing`, `refused`, `no`, `unknown`, `budget` (SPEC 4.10).
Map them to what your system calls them; a `missing` answer carries the question to ask.

If your wire types or key names differ, pass them: `new World({ vocabulary: { question,
answer, request, type, seek, where, status, ... } })`.

## 4. Operations: rules first, functions last

Most "operations" compute a value from facts. Write them as rules, in this order of
preference:

1. **A rule that fills a key on the thing asked about.** The question type is a wire
   type; when no such wire exists the world supposes one with the question's keys, runs
   the rules, reads the answer and undoes it. Use `core.on=$pattern` to put the result
   on the supposed wire:

   ```
   @q quote item=?i count=?n
   @p price item=?i cost=?c
   @c core.calc out=?t fn=mul args=?n args=?c
   @a quote core.on=$q total=?t
   @r core.rule when=$q when=$p with=$c then=$a
   ```

   `world.query({ type: 'quote', seek: 'total', where: { item: 'pen', count: 3 } })`
   answers with the total, `missing` when the price is unknown, and nothing is recorded.
2. **A deny for what cannot be.** "Paid less than the cost" is a `core.deny` over the
   supposed wire: the answer is `refused`, with your `why`.
3. **A state** (`core.fluent`) for anything that is replayed today: balances, counts,
   progress. Undo is `retract`; the past is `asOf`.
4. **An aggregate** (`over=`) for totals, counts, the largest of a group.
5. **`core.absent=<key>`** for "when this was not given": on a pattern, in `ask` text,
   on a `core.question` wire, and as `absent: ['key']` in the object form of `query`
   and `score` (a wire that has no value for that key).
6. **A producer** (`core.producer`) for a value that only a function can compute.
7. **An action** (`core.action`) for an operation that changes the world: written as
   wires where it is "check, then update", else a function registered under `actions`
   (its own registry: an action named `add` does not replace the arithmetic) that runs in one transaction with `find`, `val`, `tell`, `fill`, `replace`,
   `retract`. Declare its required arguments and the question for each; a call without
   them returns `missing` with those questions.

What stays outside the matrix: turning text into wires, wording of replies, string
handling (splitting "milk, eggs and bread"). Keep those in your own code or in actions.

## 5. Sessions, what-if, persistence

- One `World` per session or per device. Build one with the schema and matrix loaded,
  and `fork()` it for each session: a fork copies nothing until it changes.
- `world.trial(fn)` and `{ dry: true }` try a change and undo it. `world.asOf(at, fn)`
  reads the past.
- `world.toJSON()` and `World.fromJSON(data, options)` save and restore.
- `world.on(listener)` receives the committed events.

## 5a. Worlds as modules: needs, offers, an order, a source

A world can let other worlds fill what a request leaves open, with what the language
already has (`examples/delegation.mjs`, tested in `test/delegation.test.mjs`):

- **The need** is a request with an absent key: `@gap draw.request thing=?t core.absent=place`.
- **An offer** is a wire another module derives for that request:
  `draw.offer for=$gap value=?p source=know rank=4`, from its own facts. A module offers
  only what it knows; nothing is asked of a module that has nothing.
- **The order** of fillers is the `rank` each module states (1 the user, 2 the dialogue
  focus, 3 the scene, 4 knowledge, 5 the world's own default); an aggregate takes the best
  rank per request and counts the offers at each rank.
- **The choice** is a rule: the offer of the best rank, when it is alone at that rank,
  fills the request (`use_place`) with its `source`; two offers at the best rank raise a
  soft issue and fill nothing. The user's own value comes first by a rule of its own.
- **The source** is on the filled wire (`place_source`), and `query` names the rule that
  filled it (`via`).

When a better offer comes or goes, the choice follows. The standard pack ships the
pattern: `std.fill` (named tiers, one need per key; `examples/fill.mjs`) and `std.focus`
(the dialogue focus per turn, offered in tier `focus`; `examples/focus.mjs`); see the
[reference](reference.md#stdfill-a-value-for-a-key-a-request-left-out).

## 5b. Readings the present state would refuse

A router with several readings of one sentence ("hangman cat": a guess, a new word for
the game, a drawing of a cat) gives them all to `world.score` and drops the ones that are
not `ok` before it chooses; nothing is applied or recorded. Each says why: `judgedBy` is
what refused (`action`: a declared action's guard, which names the pattern nothing
matches, as in `nothing matches game name=hangman state=running`; `denies`: a deny on the
wire a host action would be; `slots`; `referents`), and `violations[0].why` is the
reason. A reading that is not refused but incomplete has `lacks`, with the question to
ask. `examples/refusal.mjs` sifts readings this way; `node bench/refusal.mjs` measures the
cost per reading (tens of microseconds, not growing with unrelated facts).

## 6. Limits

Every call takes `{ budget: { steps, ms } }` (SPEC 4.11). A call that runs out returns a
`budget` result and leaves the world as it was. Set a default for all calls with
`new World({ budget })`. `world.stats()` says where the steps of the last call went.

## 7. Prove it: a runner over your own tests

Take the dialogues or transactions your system already tests, dump for each turn the
wires it produced and the answers it gave, and write a small runner: tell the wires,
`query` each question, `act` each request, compare status and value. Keep every
failure in the report with its reason. A failure is usually one of three things: a rule
still to write, a convention of the old system that is not a fact (worth dropping), or
logic that rules do not express (keep it in an action, and say so).

## Archived consumer integration: `archive/sopworld/compat/psys2/reader/`

The owner retired the old PSys2 execution path. Its legend-dialect adapter,
legacy dialogue matrices, recorded answer fixtures and replay runner are no longer
maintained or shipped as compatibility checks. Historical measurements remain in
Git and worker-log.md; they are not acceptance criteria for the new application.

The active reader integration uses declarations from the pinned knowledge repository,
explicit request profiles and the public request schema. The application resolves
validated requests against observed instances, executes declared tools, and supports
replies with retained evidence. See `archive/sopworld/compat/psys2/reader/README.md` for corpus and
provenance boundaries, and `test/reader-overlay-integration.test.mjs` for the published
knowledge integration. Generic schema mapping remains a library capability; removing
one retired consumer adapter does not remove that mechanism.
