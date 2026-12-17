# What the library can do

By job, not by API. Each job has a paragraph, an example that runs (every example on this
page is run in CI and must print what is shown), the module and the version it came in,
and its limits. Where a job is not done yet, it says so. API details:
[api](api.md), [reference](reference.md); how worlds combine: [patterns](patterns.md).

Three kinds of worlds are named throughout (see the [glossary](glossary.md#the-three-kinds-of-worlds)): a **world schema**
says what a kind of world is, a **knowledge world** holds facts true for everyone, and a
**live world** is one running instance of a schema in a session, reading knowledge
worlds. Each job below says which kind it works on; what each kind may contain and where
code lives is on [kinds of worlds](kinds-of-worlds.md).

## Describe a world

*In core: `core.type`, `core.slot`; since 0.1.*
*Works on: a world schema (its types and slots).*

Kinds of things are types; their attributes are slots with kinds, value lists, ranges,
defaults and questions to ask when they are missing. Everything told is checked against
them at once. **Limits:** one value per key unless the slot says
`many`; a missing required key is an open question, not a refusal.

```js run
const w = new World();
w.load(`@k1 core.slot of=room key=name id=true
  @k2 core.slot of=room key=size kind=number min=4 max=40
  @k3 core.slot of=room key=use enum=sleep enum=cook enum=work required=true ask="What is it for?"`);
print(w.tell('@r1 room name=kitchen size=12 use=cook').ok, w.tell('@r2 room name=hall size=90').violations[0].kind);
w.tell('@r3 room name=study size=10');
print(w.open().map((o) => o.ask));
```

```output
true domain
["What is it for?"]
```

## State facts and rules

*In core: `core.rule`, `core.deny`; since 0.1.*
*Works on: any world: a world schema's rules, a knowledge world's facts, a live world's state.*

Rules derive wires from wires; a conclusion goes when what it rests on goes. Denies
refuse a change that breaks them; soft denies only advise. **Limits:**
no rule may negate or aggregate what its own conclusions produce (stratified).

A rule joins two things through a reference by naming the other pattern
(`@r line order=$o qty=?q` with `@o order ...`): a variable (`order=?x`) would join
nothing.

```js run
const w = new World();
w.load(`@p person name=?n age=?a
  @adult core.check fn=gte args=?a args=18
  @t person core.on=$p adult=yes
  @r core.rule when=$p if=$adult then=$t`);
w.tell('@a person name=ana age=30  @b person name=bo age=9');
print(w.get('a').attrs.adult, w.get('b').attrs.adult);
w.retract('a');
print(w.ofType('person').length);
```

```output
["yes"] undefined
1
```

## Ask and explain

*In `world.query`, `world.why`; since 0.1.*
*Works on: any world; `why` on a live world.*

`query` answers with a status (`yes`, `no`, `unknown`, `supported`, ...) and what the
answer rests on; `why` gives the chain behind a wire or a value, back to what was told
(the rule, the act, the tier, the source).

```js run
const w = new World();
w.load(`@b box h=?h
  @c core.calc out=?y fn=sub args=100 args=?h
  @t box core.on=$b y=?y
  @r core.rule when=$b with=$c then=$t`);
w.tell('@a box h=90');
print(w.query({ about: 'a', seek: 'y' }).value, w.why('a', 'y').steps.map((s) => [s.id, s.how, s.rule ?? null]));
```

```output
10 [["a","rule","r"],["a","told",null]]
```

## Act, undo, groups

*In `world.act`, `world.undo`; since 0.5.*
*Works on: a live world.*

Actions change the world in one transaction (declared in SOP Lang, or a host function);
several requests of one sentence go together or not at all and are one undo step; every
action returns its difference.
**Limits:** a collection replaced with `world.sync` is not given back by `undo` (take a `mark()`).

```js run
const w = new World();
w.load(`@k core.slot of=item key=name id=true
  @it item name=?x
  @to item core.on=$it place=?q
  @move core.action name=move param=x param=q when=$it set=$to`);
w.tell('@a item name=cup place=table  @b item name=pen place=table');
const r = w.act([{ action: 'move', args: { x: 'cup', q: 'shelf' } }, { action: 'move', args: { x: 'pen', q: 'shelf' } }]);
print(r.ok, r.results[0].diff.changed);
w.undo();
print(w.get('a').attrs.place, w.get('b').attrs.place);
```

```output
true [{"id":"a","key":"place","from":"table","to":"shelf","toTier":"told"}]
["table"] ["table"]
```

## Worlds that do things, as data; refuse with alternatives

*In `std.schema`, `std.acts`; since 0.18.*
*Works on: a world schema (`std.schema`) and the live world it runs (`std.acts`).*

A world is a schema (`std.schema`): kinds, attributes, which acts apply. The acts
(`std.acts`: make, remove, change, place, connect, group, pick, ask, copy, send, save,
load, undo, redo, show, teach, forget) are the same everywhere; a new world needs no rule.
A refusal says what is allowed and where.  **Limits:** `place` writes a
position key; relations are std.relations' job.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @plan std.schema.world name=plan
  @t core.type of=chair extends=std.schema.thing closed=true
  @s core.slot of=chair key=colour enum=red enum=blue default=blue
  @k std.schema.kind of=chair world=plan acts=make acts=change`);
w.act({ action: 'make', args: { kind: 'chair' } });
const r = w.act({ action: 'change', args: { thing: 'chair', attr: 'size', value: 3 } });
print(r.violations[0].why, r.violations[0].reason.attrs, r.violations[0].reason.allowed);
```

```output
a chair has no size ["colour"] ["make","change"]
```

## Drive a world whose state is not wires

*In `std.schema.effect`; since 0.28.*
*Works on: a live world whose state is partly the host's.*

One act on one kind can be given to the host (a drawing board, a diagram engine, a face):
the act still checks the schema, its result and difference come back like any act's, and
a refused sentence undoes the effects done before the refusal. **Limits:** `world.undo`
of an effect act takes back its wires only; the host keeps its own history.

```js run
const board = [];
const w = new World({ actions: { draw: (ctx, args) => { board.push(args.kind); return { thing: `s${board.length}`, diff: { added: [`s${board.length}`] }, undo: () => board.pop() }; } } });
w.load(`@acts core.use world=std.acts
  @b std.schema.world name=board
  @t core.type of=circle extends=std.schema.thing
  @k std.schema.kind of=circle world=board acts=make
  @e std.schema.effect of=circle act=make action=draw`);
print(w.act({ action: 'make', args: { kind: 'circle' } }).diff.effects, w.act([{ action: 'make', args: { kind: 'circle' } }, { action: 'make', args: { kind: 'kite' } }]).ok, board);
```

```output
[{"added":["s1"]}] false ["circle"]
```

## Fill gaps from other worlds

*In `std.fill`, `std.know`; since 0.17.*
*Works on: a live world, filled from knowledge worlds.*

When a request leaves a key out, other modules offer values in named tiers (`std.fill`:
user, focus, scene, taught, knowledge, default); the best tier wins, the source is kept,
a tie is advice. `std.know` offers from a knowledge catalog.

```js run
const w = new World();
w.load(`@u core.use world=std.fill
  @g req thing=?t core.absent=place
  @gn std.fill.need for=$g key=place
  @gr core.rule when=$g then=$gn
  @q req thing=?t
  @n std.fill.need for=$q key=?k
  @us usual thing=?t value=?v
  @o std.fill.offer for=$n value=?v tier=knowledge source=usual
  @r core.rule when=$q when=$n when=$us then=$o`);
w.tell('@u1 usual thing=cup value=table  @q1 req thing=cup');
const n = w.ofType('std.fill.need')[0];
print(n.attrs.value, n.attrs.tier);
```

```output
["table"] ["knowledge"]
```

## Keep focus in a dialogue

*In `std.focus`, `std.dialogue`; since 0.17.*
*Works on: a live world.*

`std.focus` keeps what a dialogue is about after each turn (thing, action, place, world);
a request that leaves out its thing or action is completed from the turn before, and
earlier turns keep theirs. `std.dialogue` (0.47) gives each turn its kind (why, correction, continuation, list,
ellipsis, answer, request) from the host's cue phrases, with `dialogueTurn` and `focusLog`.
**Limits:** a value chosen by std.fill is not a
mention.

```js run
const w = new World();
w.load(`@u core.use world=std.focus
  @any req
  @turn std.focus.turn of=$any in=main
  @r1 core.rule when=$any then=$turn
  @sd req thing=?v
  @m std.focus.mention of=$sd kind=thing value=?v
  @r2 core.rule when=$sd then=$m
  @gap req core.absent=thing
  @n std.fill.need for=$gap key=thing
  @r3 core.rule when=$gap then=$n`);
w.tell('@q1 req thing=cup'); w.tell('@q2 req colour=red');
print(w.ofType('std.fill.need')[0].attrs.value);
```

```output
["cup"]
```

## Relate and place things

*In `std.relations`, `std.boxes`, `placeFor`, `arrange`, `outlineOf`, `boxesOf`, `relationsOf`; since 0.16.*
*Works on: a live world.*

`std.relations`: on, in, next to, above, in front of, kept: when the other thing moves,
the place follows; rows; the first; one per place. `std.boxes` has the geometry
functions. `placeFor` (0.62) gives the spot for one thing (next to another, in a region, a default
spot) avoiding overlaps; relation kinds are declared with `std.schema.relation`.
`placeFor` (0.62) gives the spot for one thing (next to another, in a region, a default
spot) avoiding overlaps; relation kinds are declared with `std.schema.relation`.
**Limits:** boxes only; a row assumes equal widths.

```js run
const w = new World();
w.load('@u core.use world=std.relations');
w.tell(`@t std.relations.box kind=table w=100 h=20  @ta std.relations.at thing=$t x=0 y=80
  @b std.relations.box kind=book w=20 h=10  @kb std.relations.keep thing=$b rel=on ref=$t`);
w.revise('ta', { x: 50 });
print(w.get('b').attrs.x, w.get('b').attrs.y);
```

```output
["90"] ["70"]
```

## Share things between views; teach facts

*In `std.schema` views, `show`, `teach`, `complete`; since 0.21.*
*Works on: a live world and its views; taught facts join it at the tier `taught`.*

Several views read the same things; a view shows some aspects; showing a thing that lacks
one is refused with the reason. Facts the user teaches sit at their own tier and say who
taught them; the act `complete` applies defaults learnt later to things already made.
**Limits:** one value per key for all views (a view restyles
in its renderer).

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @z std.schema.world name=zoo
  @a std.schema.aspect name=place keys=place doc="place on Earth"
  @t core.type of=table extends=std.schema.thing closed=true
  @k std.schema.kind of=table world=zoo acts=make acts=show
  @v std.schema.view name=map shows=place`);
w.act({ action: 'make', args: { kind: 'table' } });
print(w.act({ action: 'show', args: { thing: 'table', view: 'map' } }).violations[0].why);
```

```output
a table has no place on Earth
```

## Generate cards, examples, replies, a coverage grid and tests

*In `schemaCard`, `schemaExamples`, `actReply`, `schemaGrid`, `gridTests`; since 0.19.*
*Works on: a world schema (cards, examples, grid, tests); a live world (replies).*

From a schema: the card of a world (kinds, attributes, acts, words), example sentences per
act with their requests, the plain-English reply for a done act or a refusal, a coverage
grid (every world × kind × act case run, with its expected difference; the holes are the
cases not done) and a node:test file from the grid. **Limits:**
English only (hosts translate).

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @face std.schema.world name=face
  @t core.type of=eye extends=std.schema.thing closed=true
  @s core.slot of=eye key=colour enum=brown enum=blue default=brown
  @k std.schema.kind of=eye world=face acts=make acts=change`);
const req = { action: 'make', args: { kind: 'eye' } };
print(schemaExamples(w).map((e) => e.text), actReply(w, req, w.act(req)));
```

```output
["make an eye","make the colour of the eye blue"] I made an eye (eye1).
```

## Drop readings the present state would refuse

*In `world.score`; since 0.13.*
*Works on: a live world.*

`score` judges candidate readings of one sentence without applying anything: which would
be refused and why, which lack something and what to ask.

```js run
const w = new World();
w.load(`@g game name=hangman state=running
  @gs game core.on=$g guess=?l
  @guess core.action name=guess param=l when=$g set=$gs`);
const r = w.score([{ action: 'guess', args: { l: 'a' } }]).candidates[0];
print(r.ok, r.violations[0].why);
```

```output
false nothing matches game name=hangman state=running
```

## Measure reuse

*In `tools/reuse.mjs`, option `advise`; since 0.21.*
*Works on: world schemas.*

`tools/reuse.mjs` finds candidates for shared modules across worlds (types and rules of
the same shape, shared words, parameterised worlds) and a reuse number per world; the
option `advise` gives the same advice to an author at load.

```js run
const w = new World({ advise: true, library: { shapes: '@s core.module name=shapes\n@b1 core.slot of=shapes.box key=x kind=number\n@b2 core.slot of=shapes.box key=y kind=number' } });
w.load('@m core.module name=app imports=shapes\n@a1 core.slot of=card key=x kind=number\n@a2 core.slot of=card key=y kind=number');
print(w.warnings[0].why);
```

```output
kind card here has the shape of shapes.box in module shapes: import it?
```

## Load knowledge by lookup

*In `createCatalog`, `bundleReader`, `bundleThenRead`, `listOf`, `loadBundles`; since 0.23.*
*Works on: knowledge worlds, loaded into a live world.*

A catalog (an index of worlds with their schemas, dependencies and shards, and a
vocabulary from words to shards) finds what a word needs, reads each shard once through
the host's `read` (a file, `fetch`, a bundle), caches it, and tells it into a world with
the schemas first. `tools/build-bundle.mjs` writes an offline bundle for a list of words
that `bundleReader` reads with the same code. `bundleThenRead` (0.49) answers from a
bundled subset first and the catalog after, with `reachable()`; `listOf` lists loaded
facts of a type; `loadBundles` tells a world's declared bundle once. **Limits:** the lemma of a
word is the host's (`lemma` option); the library knows no language.

```js run
const index = { worlds: [{ id: 'k.things', schema: 'k.things/schema.sop', shards: [{ id: 'k.things/s1', path: 'k.things/s1.sop' }] }] };
const files = { 'k.things/schema.sop': '@k core.slot of=k.thing key=name id=true', 'k.things/s1.sop': '@cup k.thing name=cup usual=table' };
const cat = createCatalog({ index, vocab: { cup: ['k.things/s1'] }, read: bundleReader({ files }) });
const w = new World();
print(cat.intoSync(w, 'cup').told, w.get('cup').attrs.usual);
```

```output
["k.things/schema.sop","k.things/s1.sop"] ["table"]
```

## Handle one request end to end

*In `turn`; since 0.24.*
*Works on: a live world.*

`turn` takes the candidate readings of one message, tries each on a fork, applies the
first the world takes as one sentence, and gives back the difference, the why of each
changed value, the guesses it made and the replies; when none is taken, a graded
fallback: one question, "not here but there", or the best guess named. The host reads
text into readings and renders. **Limits:** the readings are the host's;
replies are plain English unless the host passes `reply`.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @plan std.schema.world name=plan
  @t core.type of=chair extends=std.schema.thing closed=true
  @s core.slot of=chair key=colour enum=red enum=blue default=blue
  @k std.schema.kind of=chair world=plan acts=make acts=change`);
w.act({ action: 'make', args: { kind: 'chair' } });
const t = turn(w, [{ action: 'change', args: { thing: 'chair', attr: 'colour', value: 'red' } }]);
print(t.replies, t.why[0].steps[0].action);
```

```output
["I changed the colour of the chair (chair1) from blue to red."] change
```

## Change the path of a request by telling facts

*In `std.turn`, `turnFlow`, `TURN_STAGES`; since 0.26.*
*Works on: a live world (its pipeline is a world schema of its own, `std.turn`).*

The stages of `turn` are declared with `std.turn`: an application adds a stage (a
confirmation before removing many things, a permission check), gives a stage a second
provider ranked by tier (a second reader), or skips one, by telling wires; `turnFlow` runs
the declared path and gives a trace of every stage taken. **Limits:** what a stage does is
a function; candidates are tried one after the other, not in parallel.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @t core.use world=std.turn
  @plan std.schema.world name=plan
  @c core.type of=chair extends=std.schema.thing closed=true
  @k std.schema.kind of=chair world=plan acts=make
  @p2 std.turn.provider stage=read name=second tier=2`);
const t = turnFlow(w, [{ action: 'make', args: { kind: 'sofa' } }], { providers: { second: () => [{ action: 'make', args: { kind: 'chair' } }] } });
print(t.status, t.reading, t.replies);
```

```output
done 1 ["I made a chair (chair1)."]
```

## Choose a world for a request

*In `arbitrate`; since 0.24.*
*Works on: world schemas (which one a request is for).*

`arbitrate` gives each world a verdict for a request: `own`, `decline` (it has no use for the
kind: the library's rule) or `refuse` (it has the kind but not the act, or its dry run refuses;
only in the exact pass), with a `resolves` hook for ties. Among several owners, std.decide kind
`world` chooses: the coverage of the request's words, then the world's priority; an
application's own criterion (the open tab) is the host's.
**Limits:** no reading of text: the request comes from the host.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
  @a std.schema.world name=garden
  @t core.type of=rose extends=std.schema.thing closed=true
  @k std.schema.kind of=rose world=garden acts=make`);
print(arbitrate(w, { action: 'make', args: { kind: 'rose' } }).owner);
```

```output
garden
```

## Tools for authors

*In `tools/validate.mjs`, `tools/ledger.mjs`, `ledgerGroups`; since 0.25.*
*Works on: world schemas and knowledge worlds.*

Validate a world in one command (what is refused, what is noted, the grid's holes); keep
a failure ledger (append-only, grouped by the pipeline stage where a case failed and by
cause signals the host plugs in); find reuse; measure with the benches in `bench/`.
**Limits:** the cause signals and the replay of the sources are the host's.

```js run
const g = ledgerGroups([{ text: 'remove eyeglasses', source: 'logs', stage: 'routing', class: 'kind' }, { text: 'delete the box', source: 'logs', stage: 'routing', class: 'kind' }]);
print(g.map((x) => [x.key, x.count]), stageOf({ status: 'ask' }));
```

```output
[["routing / kind / other",2]] filling
```

## Read noun phrases with a language's knowledge world

*In `parseText`, `nounPhrase`; since 0.29.*
*Works on: a knowledge world about a language (the grammar); `resolve` then reads a live world.*

A language is a world of facts (its lexicon, its rules, its coordinating words); the
library's parser reads text with it into noun phrases with determiners, numbers,
modifiers and a prepositional phrase, and coordinations, every parse best first. **Limits:**
noun phrases only for now (verbs and frames next); the grammar of a real language lives in
sop-knowledge-worlds, not here.

```js run
const w = new World();
w.tell(`@a g.word text=ko lemma=cup cat=N  @b g.word text=mi lemma=red cat=Adj  @r g.rule lhs=NP rhs=N rhs=Adj*`);
print(nounPhrase(parseText(w, 'ko mi', { start: 'NP' })[0].tree));
```

```output
{"span":[0,2],"rule":"r","mods":["red"],"head":"ko","lemma":"cup"}
```

## Resolve what a phrase refers to

*In `resolve`; since 0.31.*
*Works on: a live world, with a grammar (a knowledge world about a language).*

The things a noun phrase names, and how sure the reading is (`user`, `scene`, `focus`,
`slip`), with each step in `how`. It handles synonyms through `core.word`, modifiers,
names, ordinals, numbers, sets, coordination (a choice is asked), relations, pronouns and
the focus, "the other one", and parts of a set. **Limits:** time phrases wait for an order
in time; the words come from the grammar and `core.word`, so there is no language here.

```js run
const w = new World();
w.tell(`@d x.det text=the  @r x.rule lhs=NP rhs=DET? rhs=MOD* rhs=N
  @t1 std.schema.thing kind=cup colour=red  @t2 std.schema.thing kind=cup colour=blue`);
const opt = { grammar: { types: { rule: 'x.rule' }, classes: { DET: 'x.det' }, lexicon: { cup: { cat: 'N' }, blue: { cat: 'MOD' } } }, cats: { det: 'DET', mod: 'MOD', head: 'N' } };
print(resolve(w, 'the blue cup', opt).ids, resolve(w, 'the cup', opt).which);
```

```output
["t2"] ["t1","t2"]
```

## Fill any key from a catalog

*In `std.know` (`std.know.fill`); since 0.35.*
*Works on: a live world, filled from knowledge worlds.*

One line says which keys a catalog type gives when `make` leaves them out:
`std.know.fill from=<type> match=<key> key=<key> ...`. The value comes at tier `knowledge`
with its source, and a choice at a better tier wins. **Limits:** only on `make`;
`complete` applies what std.fill chose later.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts  @know core.use world=std.know  @home std.schema.world name=home
  @any std.schema.kinds world=home from=k.furniture acts=make  @kf std.know.fill from=k.furniture key=w`);
w.tell('@f k.furniture name=sofa w=200 core.source="shop list"');
print(w.act({ action: 'make', args: { kind: 'sofa' } }).result.filled);
```

```output
[{"key":"w","value":"200","tier":"knowledge","source":"shop list"}]
```

## Say what must be loaded first

*In `std.schema.needs`, `needsOf`, `turn({ load })`; since 0.39.*
*Works on: a live world and the world schemas or views it follows.*

A world or a view says which types it needs loaded before acting. An act there is
refused with the list until they are; `turn` asks the host to load them and dry-runs
again. **Limits:** "loaded" means some wire of the type exists; what to load is the
host's.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts  @home std.schema.world name=home
  @t core.type of=lamp extends=std.schema.thing  @k std.schema.kind of=lamp world=home acts=make
  @n std.schema.needs of=home type=k.furniture`);
print(needsOf(w), w.act({ action: 'make', args: { kind: 'lamp' } }).violations[0].why);
```

```output
[{"of":"home","type":"k.furniture","loaded":false}] needs k.furniture loaded first
```

## Act on a view itself

*In `std.schema.view state=`; since 0.37.*
*Works on: a live world's view.*

A view's own attributes (zoom, the layer shown) live on one thing of a declared kind,
made on first use with its defaults. "Zoom in" names no thing: the view whose state has
the attribute is meant. **Limits:** one state thing per view.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts  @geo std.schema.world name=geo
  @t core.type of=map.state extends=std.schema.thing  @z core.slot of=map.state key=zoom kind=integer min=1 max=10 step=1 default=3
  @k std.schema.kind of=map.state world=geo acts=change  @v std.schema.view name=map state=map.state`);
print(w.act({ action: 'change', args: { attr: 'zoom', by: 1 } }).result.value);
```

```output
4
```

## Ask over attributes and relations

*In `std.acts` (`ask`); since 0.38.*
*Works on: a live world and the knowledge worlds loaded in it.*

`ask` answers with the shape of the answer: a number with its unit, a value, a list, or
yes / no. It takes a thing or a knowledge fact by name, a relation either way round,
"which" and "how many" of a kind. **Limits:** one relation per question; no chains.

```js run
const w = new World();
w.load('@acts core.use world=std.acts');
w.tell('@fr k.country name=france population=68000000people borders=spain  @es k.country name=spain borders=france');
const ask = (args) => w.act({ action: 'ask', args }).result;
print(ask({ thing: 'france', attr: 'population' }).unit, ask({ kind: 'k.country', rel: 'borders', of: 'france' }).names, ask({ thing: 'spain', rel: 'borders', of: 'france' }).answer);
```

```output
people ["spain"] true
```

## Read several knowledge repositories

*In `createCatalogs`; since 0.43.*
*Works on: knowledge worlds from several repositories, loaded into a live world.*

Several catalogs in an order of precedence. Each fact keeps its catalog in its source,
and a thing two catalogs define differently is reported while the first version stays.
**Limits:** a conflict is found by id, or by type and `name`.

```js run
const cat = (name, text) => ({ name, index: { worlds: [{ id: 'k.f', shards: [{ id: 'k.f/s', path: 'k.f/s.sop' }] }] }, vocab: { sofa: ['k.f/s'] }, read: bundleReader({ files: { 'k.f/s.sop': text } }) });
const w = new World();
const r = createCatalogs([cat('one', '@a k.f name=sofa w=200'), cat('two', '@b k.f name=sofa w=210')]).intoSync(w, 'sofa');
print(r.conflicts.length, w.ofType('k.f').map((x) => x.attrs.w[0]));
```

```output
1 ["200"]
```

## Cut a message into clauses

*In `segment`, `actWords`; since 0.46.*
*Works on: a language's knowledge world (its joiners and frame leads) and the live world's acts.*

One segmenter that knows the act forms: a joiner cuts where an act word follows it, lists
and coordinations stay whole, a run of joiners is one, and a comma after a frame lead stays.
Hosts need no clause encoder. **Limits:** "it" in the second clause is resolved later (by
`resolve` and the focus), not here; corrections ("no wait") are `std.dialogue`'s.

```js run
const w = new World();
w.load('@acts core.use world=std.acts  @j g.joiner text=and card_cut=yes  @f g.frame_lead text="from now on"  @k g.joiner text="," card_cut=yes');
print(segment(w, 'from now on, make blue boxes and remove the red one').map((c) => c.text));
```

```output
["from now on, make blue boxes","remove the red one"]
```

## Inflect and analyse the words of any language

*In `morphOf`, `generate`, `analyse`, `fold`, `splitClitics`, `dictionary`, `realise`, `templateFor`; since 0.52.*
*Works on: a language's knowledge world (its paradigm classes, folds and templates) and its external dictionary.*

A language world is compact rules plus a dictionary: paradigm classes (a stem rule and the
endings per feature cell, inheritance with overrides, alternations), irregulars, spelling
folds, clitic joiners and realisation templates. The library generates and analyses forms
with the same declarations (a suffix index, no form lists) and realises a template with
agreement. **Limits:** one suffix per cell (no prefixes or infixes yet); syntax-level
agreement in the parser is still to come; `w.lang.ro` is not published yet, so the
Romanian measurements wait.

```js run
const w = new World();
w.tell('@c m.class name=n1 alt=a>e  @e1 m.ending class=n1 num=sg suffix=_  @e2 m.ending class=n1 num=pl suffix=i alt=yes');
const m = morphOf(w);
print(generate(m, 'bak', 'n1', { num: 'pl' }), analyse(m, 'beki').some((r) => r.lemma === 'bak'));
```

```output
beki true
```

## Change states over time by rules

*In `readMotion`, `planMotionFacts`, `splitText`, `motionRun`; since 0.54.*
*Works on: a live world's view (a face, a drawing, a diagram) and the rules a world schema gives it.*

Rules as data: on an event (with a condition on its fields), or repeated idly, a sequence
of steps sets keys of a state for durations. Priorities hold a key, and a new event
cancels the rest of the earlier one. A step can play one state per unit of a stream (the
generic form of lip sync). The plan is pure and seeded; the host plays it. The rules are the
knowledge repository's format (`k.motion`: layers, during, until, emits, holds until an event,
conditions on features, via, splitters as facts). **Limits:** the
steps of one rule run in sequence (no parallel branches inside a rule); durations are
whole milliseconds.

```js run
const w = new World();
w.tell(`@l k.motion.layer name=idle priority=1 key=eyes about=x
  @r k.motion.rule name=blink about=x layer=idle repeat_min=3000 repeat_max=3000
  @s k.motion.step rule=blink n=1 about=x onset_min=0 onset_max=0 hold_min=150 hold_max=150 back_min=0 back_max=0
  @v k.motion.set rule=blink step=1 key=eyes value=closed`);
print(planMotionFacts(readMotion(w), { end: 7000, base: { eyes: 'open' } }).changes.map((c) => [c.t, c.value]));
```

```output
[[0,"open"],[3000,"closed"],[3150,"open"],[6150,"closed"],[6300,"open"]]
```

## Reach a goal by methods that are knowledge

*In `planner`, `factStore`, `PlanLive`, `readMethods`, `PLAN_LIMITS`; since 0.55.*
*Works on: a knowledge world of methods (`k.procedures`) and a live world.*

Complex and planned actions come from knowledge and orchestration, not from code in live
worlds. A goal ("a person sitting on a swing", "set a table for four") is reached by
the methods of a knowledge world. The planner chooses among alternatives by fit, world,
preconditions and rank. It decomposes steps into further methods, fills roles from the
goal, earlier steps, the live world, history and knowledge, and explains each step in
one line. **Limits:** depth 3, 200 acts. The requests are named by k.actions roles: the
table that maps them onto std.acts arguments (Q44 a) and a one-call apply come next, so
for now the host applies `requests` with that mapping.

```js run
const store = factStore([{ id: 'k.procedures', schemaText: '@s core.slot of=k.procedures.method key=name id=true', shards: [{ text: '@m k.procedures.method name=x about=y act=make' }] }, { id: 'k.actions', schemaText: '', shards: [] }]);
print(planner(store).plan({ act: 'make', roles: { kind: 'cup' } }, new PlanLive({ store })).method);
```

```output
x
```

## Suggest random commands that work

*In `sample`, `diversity`; since 0.59.*
*Works on: a live world, its world schemas and the knowledge they join.*

Randomness as a mechanism, with no example lists: small commands chosen from what the
worlds allow in the current state, with values legal for their slots and kinds from the
catalogs the worlds join. Recency and novelty weigh in, it is seeded, and every
suggestion is checked by a dry run (and, with the host's language world, by reading it
back). **Limits:** `place` is not suggested (it needs a space the host knows); the
sentences come from the host's realiser until the generation templates of Round 30 land.

```js run
const w = new World();
w.load('@acts core.use world=std.acts  @zoo std.schema.world name=zoo  @any std.schema.kinds world=zoo from=k.animal acts=make  @a k.animal name=owl');
print(sample(w, { mode: 'one', seed: 1 }).frames[0].args);
```

```output
{"kind":"owl"}
```

## Summarise a log or a text

*In `actsOf`, `summarizeLog`, `summarizeText`, `overlap`; since 0.61.*
*Works on: a live world's history; any text.*

A history of acts becomes a few frames: acts and kinds counted, siblings generalised up
the chain of kinds, failures kept, the most salient first, for the language world to
render. A text gets an extractive summary by centrality, information and position, with
nothing said twice and every sentence from the source. **Limits:** text summaries are
extractive; regenerating sentences from frames waits for the language worlds'
generation; the reference set is small and written for the tests.

```js run
print(summarizeText('Owls hunt at night. Their eyes are large. An owl can turn its head about 270 degrees. Some owls live in barns.', { n: 1 }).picked);
```

```output
["Owls hunt at night."]
```

## Compose a text from knowledge

*In `compose`, `discourseRealiser`, `discourseTemplates`, `joinList`, `clauseOf`, `phraseOf`, `narrationOf`, `realiseFrame`, `paraphrasesOf`, `actSentence`, `renderFrames`, `inflectBy`, `articleFor`, `writeDocument`, `readDocument`, `solveChoices`, `readStory`, `storyPlan`, `STORY_RELATIONS`, `interestOf`, `measuresOf`, `shapeShare`, `interestModel`; since 0.64.*
*Works on: knowledge worlds (facts about a topic, genres, interest features).*

A composition with the moves of a genre: an outline from the topic's relations across the
worlds, chosen by interest (the published `k.interest`: appraisals and features over measures computed from facts, each score explained), facts that each cite
their wire and never repeat, and an exact size or a list of what the knowledge lacked.
With the published `k.genres`, the layout follows the genre's parts, steps and register,
and its choice points are solved jointly. A story is planned from `k.story`: its elements
are solved jointly under its constraints over the catalog. **Limits:** measures of words
and sentences (word band, concreteness, words over the register's maximum) come from the
host. The sentences come from the language world's discourse templates when it has them
(the clause of a fact is the host's). A composition is written as a `w.document` live world (`writeDocument`) and read
back in order (`readDocument`). The procedures of `k.procedures` come next. The sentences come from
the host's realiser.

```js run
const w = new World();
w.tell('@owl k.animal name=owl  @f1 k.fact about=owl eggs=4');
print(compose(w, 'owl', { size: { chapters: 1, sections: 1, sentences: 2 } }).chapters[0].sections[0].sentences.map((x) => x.cites));
```

```output
["owl","f1"]
```

## Read a question by the types of its words

*In `readText`, `moodOf`, `confidentTypo`, `READERS`, `readByTypes`, `typedLexicon`, `nearWords`, `normalise`, `alternationsOf`, `wordClassesOf`, `canonicalise`, `readCanonical`, `splitRunOn`, `fillersFrom`, `storyState`, `readEnsemble`, `defaultReaders`, `riskCoverage`, `calibrate`, `signatureOf`, `chunk`, `minePatterns`, `patternReader`, `resolveEllipsis`; since 0.72.*
*Works on: any world with facts (names, keys, values) and acts.*

"what sound does a cow make", "a cow makes which sound" and "cow sound?" read to one frame,
the attribute `sound` of the thing `cow`, because the words are typed through the world's
own facts and order only ranks. Inverse questions ("which animal says moo") and acts with
arguments by type are read too.
An unknown word is read as its nearest known word through k.words senses (a synonym,
a kind), with a cost. Variants (passive, "could you", "please", dative shift) are brought
back to the canonical form by the language world's alternation rules, written once.
`readCanonical` puts the inverse operators in front of the reader: clauses split, fillers
dropped, alternations undone. `readEnsemble` runs several readers as voices and returns a
frame with a confidence, or a question back when they disagree. A
question after a word problem's story is answered from the story's quantities
(`storyState`).
**Limits:** a first version. The alternation rules are a toy set until the language world
publishes them; induced rules are the next item (questions.md Q54).

```js run
const w = new World();
w.tell('@cow k.animal name=cow sound=moo  @dog k.animal name=dog sound=woof');
print(readByTypes(w, 'which animal makes woof', { question: ['which'] }).best.answer);
```

```output
["dog"]
```

## Judge a fix on the related cases of its case

*In `relatedCases`, `ancestorsOf`, `kindChain`, `judgeOnRelated`, `learnRules`, `learnFormOperators`, `formOperator`, `formEdits`, `learnFormEdits`, `familyOf`, `delexicalise`; since 0.73.*
*Works on: worlds with kinds (kind, class, is, is_a) and facts with keys.*

A failing case is expanded into its related cases: perturbations along named axes, as in
metamorphic testing (up the kinds, then down to other members), valid ones only. A fix is
then judged on the case and on its related cases by distance, which measures how general it
is. `learnRules` induces reading rules from cases (the library's `induce`, fillers lifted to
their kind) and admits them only on held-out cases and related cases. `learnFormOperators`
extracts the few operators of form (wrappers, fillers, passive) from aligned pairs and counts
how many cover 80 % and 95 % of them. Each generates related cases and is a normalisation
rule.
**Limits:** the axes are fillers, keys and wording (operators, alternations, published
paraphrases). Act families and world structure kinds come with the items of Q54. A filler
related case's wording is the case's text with the filler replaced.

```js run
const w = new World();
w.tell('@cow k.animal name=cow kind=bovine sound=moo  @yak k.animal name=yak kind=bovine sound=grunt');
const kase = { text: 'cow sound', frame: readByTypes(w, 'cow sound').best };
print(judgeOnRelated((t) => (t === 'cow sound' ? ['moo'] : null), kase, relatedCases(w, kase)).share);
```

```output
0
```

## Read a language by its frames

*In `readFrames`, `senseOf`; since 0.115.*
*Works on: a language world with frames, parts, closed classes and std.morph morphology (w.lang.ro), and its lemma dictionary.*

A request in another language is read straight into the act and roles of the reference
language: "deseneaza doua case" is `make`, amount 2, thing house. The parts are matched in
order, verbs by the act of their lemma's sense, nouns and adjectives through the morphology
and the dictionary, so forms typed without diacritics read too.
**Limits:** a word missing from the language's dictionary stays as typed; lists ("a house and
three clouds") are one role. On PSys2's 161 real Romanian turns glossed by hand (`node
tools/bench-ro-frames.mjs`): 65 % read by a frame; of the 121 glosses with an act, 75 % read
with the right act and 68 % with the right act and thing (40 glosses have no verb to compare).

```js run
const w = new World();
w.tell('@f ex.frame name=x.make act=make priority=1\n@a ex.part frame=x.make at=1 is=word word=zap\n@b ex.part frame=x.make at=2 is=role role=thing takes=words');
print(readFrames(w, 'zap a tree', { lang: 'ex' }).best.act);
```

```output
make
```

## Read, revise, plan and say a request from what a world declares

*In `readRequest`, `requestWires`, `reviseRequest`, `planRequest`, `runPlan`, `capabilitiesOf`, `canBe`, `declares`, `honoursKind`, `joinedKinds`, `sayRequest`, `ASSUMED_SAY`, `ASSUMED_MAX`, `REQUEST_SOURCES`, `REQUEST_KEYS`, `VALUE_TYPES`; since 0.149.*
*Works on: the published w.request, w.dialogue (its revision facts), k.expect and the w.lang.en cues; any live world that declares `std.schema.honours`.*

What was asked is a world: "draw a sketch, not circles" is a w.request with act make, target picture and a
constraint kind circle not wanted; "5-10 nodes", "a few", "about 7", "a small pond", "in a corner", "with water
plants and a duck", "about bees", "of 3 chapters" are constraints; every other content word is unread. A reaction
("too many", "no", "again", "put it back", "not all circles, better layout") revises the last request by the
w.dialogue revision facts, and the result replaces the last one. A live world plans the request from what it
declares (`std.schema.honours act=make on=kind on=count ... of=picture`, its kinds, its slots, its own k.expect
facts), fills each gap from the sources in order (said > dialogue > induced > world > the catalog's k.expect > sampled; random
varies within the typical range, never the minimum) and names what it assumed and what it does not honour. A new
world gets this by declaring its capabilities and nothing else: `examples/request-app.mjs` runs two invented
worlds (shapes on a page, short notes) through one session with no code per world, and `test/request.test.mjs`
runs the properties P1-P8 over each, reading what it declares.

```js run
const toy = new World();
toy.load(`@acts core.use world=std.acts
@w std.schema.world name=toy
@t.box core.type of=box extends=std.schema.thing closed=true
@k std.schema.kind of=box world=toy acts=make
@h std.schema.honours act=make on=count of=box`);
const p = planRequest(toy, { act: 'make', target: 'box', text: 'two red boxes', unread: [], constraints: [{ on: 'count', want: 'yes', number: 2, words: '2' }, { on: 'attribute', want: 'yes', attribute: 'colour', value: 'red', words: 'red' }] });
print(p.steps.length, p.notHonoured.map((x) => `${x.words}: ${x.why}`));
```

```output
2 ["red: this world does not take attribute for make"]
```

## Place, schedule or choose under constraints, with a proof when it cannot be done

*In `solveProblem` and `compileRequest` (`std.problem`), `node/smt-z3.mjs`, `smt-z3.mjs` (browsers, since 0.228); since 0.226.*
*Works on: any packet of variables with declared domains, boxes and spans, and constraints over the fixed predicates.*

One problem is solved at once: a new house near the tree, off the lake and on the page is one decision, not
four. The built-in search runs anywhere and says `exhausted` when no grid point holds; the optional Z3 provider
proves `unsatisfiable` and names the conflicting constraints. In Node it comes from the z3-solver package; in a
browser `smt-z3.mjs` loads Z3 on the first problem from the library's site, on a cross-origin isolated page, and
otherwise declines so the built-in search answers (`provider=internal`).

```js run
const w = new World();
const text = w.compileRequest(`@p std.problem.request var=$s span=$m span=$busy constraint=$free constraint=$late
@s std.problem.var name=start min=0 max=480 step=30
@m std.problem.span name=meeting start=start length=60
@busy std.problem.span name=busy start=0 length=240
@free std.problem.constraint name=free predicate=disjoint a=meeting b=busy
@late std.problem.constraint name=late predicate=minimise a=start strength=soft weight=1`);
print(parse(text).find((r) => r.type === 'std.problem.assignment').attrs.value);
```

```output
["240"]
```

## Turn "big", "smaller" or "twice as big" into the number a tool takes

*In `compileRequest` (`std.capability.degree`, `std.capability.base`); since 0.230.*
*Works on: any request condition with `operator=degree` or `operator=factor baseline=before` whose property binds a numeric parameter.*

A degree word has no number of its own: a big sun is bigger than the sun the tool would draw, and a bigger house
is bigger than the house as it is. The world declares the scale once per concept (`std.capability.degree concept=size
label="big" factor=1.4`), and the compiler multiplies the value the tool would otherwise choose (a
`std.capability.base` the host measured, an argument already bound, the declared default) or the target's observed
value. Nothing names a word or a tool in code; an undeclared word stays unapplied and is reported.

```js run
const w = new World();
w.use('std.capability');
w.load(`@scope std.capability.scope instance="toy" version="1"
@mode std.capability.mode act=make target=new
@op std.capability.operation scope=$scope name="lamp.make" act=make on="lamp" order=0 eligible=true
@p std.capability.parameter operation=$op name="glow" kind=number default=40
@t std.capability.target scope=$scope canonical=toy.lamp label="lamp" operation=$op
@prop std.capability.property scope=$scope concept=glow on="lamp" parameter="glow" order=0
@bright std.capability.degree concept=glow label="bright" factor=1.5`);
const out = w.compileRequest(`@s std.request.source text="a bright lamp"
@r std.request act=make mood=do source=$s
@l std.request.target request=$r mode=new kind=toy.lamp
@c std.request.constraint request=$r target=$l concept=glow operator=degree value=bright polarity=positive character=requirement
@x std.capability.context request=$r scope=$scope`);
print(parse(out).find((r) => r.type === 'std.capability.arg' && str(r.attrs.name[0]) === 'glow').attrs.value);
```

```output
["60"]
```

## Bind a live world to its tool by wires, and run its plans with a timeline

*In `runPlan`, `runWorldPlan`, `toolBindings`, `toolTimeline`, `toolSession`, `toolCapabilities`, `askWorld`, `nearestAccepted`, `readView`, `stateDiff`, `mirrorState`, `stateIds`, `TOOL_ARG_SOURCES`, `WORLD_QUESTIONS`, `STATE_FEW`, `kindLineage`, `expectedValue`, `cutToCount`, `fillToCount`, `notAllOneKind`, `EXPECT_TYPES`; since 0.152.*
*Works on: any live world that declares `std.tool.op` / `std.tool.param` / `std.tool.bind` (and `std.tool.custom`), the published k.expect.scale, w.lang.en cues and replies.*

The link between a live world and the generic mechanisms is wires: a world declares its tool's operations with their
typed parameters and accepted values, binds each act of a plan to one of them with the source of every argument, and
names its custom constraints and searches. The library fills the arguments (said, revised, the plan's values,
conditional expectations `k.expect.when`), translates what the tool does not take by knowledge (the nearest grade of
k.expect.scale, the nearest kind of the lineage or what `std.schema.drawn` says), checks preconditions, calls the
primitive, reads the view before and after and says the diff ("I added 2 atlases", "Nothing changed. That is what is
there already."). It keeps the timeline: one plan is one undo step, a revision replaces it, a question is no step. A
question about the world ("what can you do here?", "how many novels?") is answered from its declarations and its view.
`examples/tool-app.mjs` declares two invented worlds (books on a shelf, beads on a necklace) by wires and a few
primitives, and runs them through `toolSession` with no code per world; `test/tool.test.mjs` runs properties over both.

Since 0.153 (`test/acts-on-things.test.mjs`): a revision is said as its net change ("too many" → "I removed the
novel.", not every book removed and added again; a place the tool computes is not said); "make the comic blue" and
"make it green" change what is there, decided by reference over the view (a definite kind with things of it, the last
result), while "make a red comic" makes one; "remove everything", "remove the shelf" and, in the sketch, "delete the
drawing" act on the whole world; a move says its place ("I moved the atlas to the left."); kinds said together keep
each its own count, size and values ("a tiny novel and a big atlas", "a novel and a comic": one of each); a plural
kind with no number takes its count from the expectations (`k.expect.value of=book on=count when.plural=yes`); a whole
of the expectations whose parts the world cannot make is made as one thing (`plan.asOne`).

Since 0.154 (`test/references-fragments.test.mjs`, `stateIds`): the things of an act are the things of the state, never
declaration rows ("remove everything" leaves every `std.schema.drawn` row); a thing's name or label is the object of
any act ("move summary to the left", "connect start to end"), with the question when two things share it; a message
with no verb that wants a kind ("a sun" after "draw a fish") continues the last act as a new request, never when it
is a reaction or a question; "remove the atlases" takes every atlas, "remove the atlas" with two asks which; a turn
read only in part never revises or keeps the last result; "bigger" steps the size and keeps the count; a revision
that changes no key it set says "Nothing changed."; "how many beads?" counts the beads only; `when.in=none` in an
expectation; `std.tool.value` gives a tool its own name for a value of the world; "draw a boat" says one boat as said,
and the reply names an assumption by its source (`ASSUMED_SAY`, data), not a tool parameter's default.

```js run
const p = { name: 'size', type: 'ex.scale', by: 'step', accepts: ['small', 'big'] };
const scale = new World();
scale.load('@a ex.scale step=tiny order=1\n@b ex.scale step=small order=2\n@c ex.scale step=big order=3\n@d ex.scale step=huge order=4');
print(nearestAccepted('tiny', p, { catalog: [scale] }).value, nearestAccepted('huge', p, { catalog: [scale] }).value);
```

```output
small big
```

## Reason a little on the state of a live world before acting

*In `planRequest` (its reasoning cycle), `factsOf`, `kindFactsOf`, `deduceState`, `induceStyle`, `induceCorrections`, `REASONING`, `KIND_FACTS`, `REASON_RULES`; since 0.150.*
*Works on: any live world (its schema gives the view); the catalog's k.commonsense, k.scenes and k.kinds parents for what a kind expects.*

The gap filler reasons a little, shallow and bounded, on the state of the concrete world, the same for every world.
`factsOf(world)` is one flat view of any world as `(thing, attribute, value)` and `(thing, relation, thing)`, kept
per version and built from the last view by the changes since (also on a fork). `planRequest` proposes at most five
candidates (where the things could go, a reference word such as "there"), runs each on a fork (generate-and-test),
deduces on the simulated state by forward chaining to depth 2 (what the world refuses, a relation to nothing, the
request's own bounds are hard; what the catalog expects of the kinds present is soft: a fish is at water, and a pond
is a thing made of water), and keeps the cheapest survivor by weighted abduction (Hobbs et al. 1993: the
assumptions weighted by their source; the shorter chain of inference is cheaper). Before that, one step of
anti-unification (Plotkin 1970) over the world's things of a kind and over the session's corrections gives soft
defaults that rank before the world's own facts and k.expect: after three blue circles a fourth is blue unless
told otherwise; "too many" twice makes the next picture smaller. The plan says what it assumed, what it rejected
and why, and what it cannot do. `examples/request-app.mjs` adds an invented garden (animals in areas, a pond with
room for one fish): "add a fish" goes to the pond with room, "add a bird" to the tree, "add 9 fish in the pond"
cannot be done and says why; `test/request.test.mjs` runs P9-P11 over every example world by its declarations.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
@w std.schema.world name=toy
@t.box core.type of=box extends=std.schema.thing closed=true
@s.room core.slot of=box key=room kind=integer
@t.ball core.type of=ball extends=std.schema.thing closed=true
@s.in core.slot of=ball key=in type=box
@k1 std.schema.kind of=box world=toy acts=remove
@k2 std.schema.kind of=ball world=toy acts=make
@cap std.schema.capacity of=box key=room holds=ball via=in
@h std.schema.honours act=make on=kind on=count on=place of=ball
@b1 box kind=box world=toy room=1
@b2 box kind=box world=toy room=3
@x ball kind=ball world=toy in=$b2`);
const q = { act: 'make', target: 'ball', text: 'two balls there', unread: [], constraints: [{ on: 'count', want: 'yes', number: 2, words: '2' }, { on: 'place', want: 'yes', value: null, ref: 'there', words: 'there' }] };
const p = planRequest(w, q, { dialogue: { lastRun: { made: ['b1'] } } });
print(p.steps.map((s) => s.args.in), p.rejected.map((r) => `${r.label}: ${r.why[0]}`));
```

```output
["$b2","$b2"] ["in b1: b1 has room for 0 more balls (room 1)"]
```


## Repair a near-miss word by the words of the live worlds

*In `repairWords`, `editCost`, `worldWords`, `languageWords`, `SPELL`, `SPELL_SOURCES`, `SPELL_COSTS`, and `readRequest` with `spell`; since 0.151.*
*Works on: any live world (its facts, kinds, words and actions), the dialogue's words, the language world's words.*

A typo is repaired from context, not by a global dictionary alone: the open world's words rank first, then the other
live worlds', then the dialogue's, then the language's (the order is data, `SPELL_SOURCES`). The cost is a keyboard-aware
edit distance; a word is changed only on a unique best within the threshold, otherwise `asks` lists candidates.

```js run
const w = new World();
w.load(`@acts core.use world=std.acts
@t.gadget core.type of=gadget extends=std.schema.thing closed=true
@s.label core.slot of=gadget key=label kind=string
@g1 gadget label="turbine"`);
const r = repairWords(['show', 'the', 'trubine'], { worlds: [w] });
print(r.tokens.join(' '), r.repairs[0].source);
```

```output
show the turbine world
```

## Run an application's worlds with the host kit

*In `loadWorldSet`, `readTurn`, `turnScope`, `openSession`, `replyFrom`, `referentOf`, `countClass`, `clauses`, `cutPoints`, `chooseRewrite`, `snapshotSet`, `restoreSet`, `whyTurn`, `KIT_REPLIES`; since 0.130.*
*Works on: published world schemas (w.list, w.tasks, ...), a language world's frames, the knowledge the worlds join.*

An application loads its worlds and reads each message: "make a shopping list", "add 2 apples to
my shopping list" act; "make a purple dragon" is not understood and the reply names "purple" and
"dragon"; "I have two kids" is a statement, not a request. Each world runs in its own World (w.tasks reads the
w.list it imports), and a world with no kind of its own is refused. Every role a frame fills is used or named: "add a
guest called Ann at table 1" on w.seating says "A guest has no place at a table." instead of naming her "ann at table 1". Only complete readings act, and a turn
changes only the world it addresses. A session keeps the open question: "make a list" asks "What name?" and
"groceries" names it; "There is no party list yet. Shall I make it?" is answered by yes; undo and redo step the
world back and forward. Replies come from the language world's reply facts, in English or Romanian ("Am adăugat
o casă."), with the plural class of the number by its CLDR rules. "add a table called one and add a table called two" is
two requests; "remove the second table" and "remove it" name things; a host plugs in its own reader and takes
navigation through a hook. "why?" answers from the last turn's facts ("The shape is round by default."), and a
session saved as data comes back with its undo and redo. `examples/lists-app.mjs` is a whole application in a page.
**Limits:** replies use the library's English act replies (a language world's reply templates
are a knowledge ask); the binding of a frame's needs to a world's entry keys is given by the host;
the session (pending questions, timeline) is the next part of the kit.

## Step round a cycle, read a clock, say what sets a kind apart

*In `cycleOf`, `cycleAdd`, `cycleDiff`, `statedDay`, `readClock`, `writeClock`, `expandRecurrence`, `contrastOf`; since 0.128.*
*Works on: k.time's ordered members (weekdays, months, seasons, parts of the day), any kinds with parents (k.shapes).*

"Today is Friday", then "what day is tomorrow" (Saturday); "how many days until Friday"; "3
o'clock plus 2 hours" (5 o'clock); "how is a circle different from other shapes" (no corners and
no sides, round). Cycles are arithmetic over the knowledge's members, not a calendar in code.
**Limits:** no dates and no time zones; the clock words are English until the language world has
them.

```js run
const w = new World();
w.tell('@a ex.day name=Thu cycle=wk n=1  @b ex.day name=Fri cycle=wk n=2  @c ex.day name=Sat cycle=wk n=3');
print(cycleAdd(w, statedDay(w, 'today is Fri', { cycle: 'wk', type: 'ex.day' }), 1, { type: 'ex.day' }));
```

```output
Sat
```

## Learn about the user from what they say

*In `readStatement`, `tellStatement`, `describeThing`, `readAboutSelf`; since 0.127.*
*Works on: a person type's keys and their words (w.person when published), a live world's session.*

"I have two kids", "I am 40", "I like cats, dogs and horses", "my name is Ana" become facts on
the user's thing, read by the keys' types; a list grows, a single value is replaced. "How many
kids do I have" reads back through the same keys, and "what do you know about me" describes the
thing. Only statements are read so: a request is not.
**Limits:** one key per sentence; a statement whose key the person type has no word for is
said, not guessed ("I am happy" without a mood key).

```js run
const w = new World();
w.load('@p core.type of=ex.person  @l core.slot of=ex.person key=likes many=true  @w core.word text=like means=likes');
tellStatement(w, 'I like cats and dogs', { type: 'ex.person' });
print(w.get('me').attrs.likes);
```

```output
["cats","dogs"]
```

## Sum a list: total, change, what is left

*In `listSums`, `listMeant`; since 0.126.*
*Works on: a list world (w.list) and an application's prices.*

A shopping list's total (quantity × price per entry), the change from the money handed over,
what is short, what is left of a budget, and whether it can be bought, all computed when asked
and never stored. A request that names no list means the one made last. Real turns: "I want a
puzzle and I pay 10 lei. What is the change?", "I want 2 pencils and I give the cashier 10 lei".
**Limits:** prices are the application's (no knowledge world holds prices); an entry with no
price leaves the total unknown, never guessed.

```js run
const w = new World();
w.tell('@l lst name=shop tendered=20\n@a ent text=ball list=$l price=9\n@b ent text=pencil list=$l price=2');
print(listSums(w, 'l', { itemType: 'ent' }).change);
```

```output
9
```

## Build the typed world of a world

*In `typedWorldFor`, `schemaOf`, `fitsSlot`, `freeTextType`; since 0.114.*
*Works on: a world's schema (a World, or a host's description of its kinds and keys) and the knowledge its slots join.*

The typed readers need typed facts. A world made of patterns and a matrix gets them from its
schema and the knowledge it joins: kinds and keys with their words, closed sets, the joined
things, the session's things, and a type for every free-text slot. A slot then refuses words
that do not fit it, such as a relation read as an instrument's name.
**Limits:** a free-text slot's type is guessed from its key unless the host names it; a join
must be named by the schema or the host.

```js run
const t = typedWorldFor({ kinds: [{ type: 'ex.room', keys: [{ key: 'light', enum: ['on', 'off'] }] }] });
print(fitsSlot(t, 'ex.room', 'light', 'dim').ok);
```

```output
false
```

## Compose a diagram from knowledge

*In `composeDiagram`, `sampleDiagram`, `diagramTopics`, `diagramKinds`, `arrangementOf`; since 0.112.*
*Works on: k.diagrams (kinds, fills, shapes) and the knowledge its fills name; w.diagram for the result.*

A diagram kind × a topic whose knowledge has the kind's structure: a cycle of the seasons from
their `next=` facts, a tree of kinds from `is_a=`, a mind map of a bee from its parts, a Venn
diagram of the kinds under a kind, a network of a country's neighbours. The nodes, edges and
groups are w.diagram wires, shaped by k.diagrams shapes and laid out by the kind's layout with
`arrange`. An arrangement request ("in a circle", "from right to left") is read by the language
world's phrases and changes the layout. `sampleDiagram` draws a random kind × topic.
**Limits:** a topic with no knowledge of the kind's structure gets a reason, not a diagram (a
flowchart of making tea needs a procedure for it). A tree goes down breadth first, up to `max`
nodes.

```js run
const w = new World();
w.tell(`@k k.diagrams.kind name=cycle form=cycle layout=circular edges=directed role=stage
@f k.diagrams.fill kind=cycle type=ex.stage key=next gives=edges topic=cycle
@a ex.stage name=egg cycle=moth next=larva  @b ex.stage name=larva cycle=moth next=moth
@c ex.stage name=moth cycle=moth next=egg`);
print(composeDiagram(w, { kind: 'cycle', topic: 'moth' }).edges.length);
```

```output
3
```

## Align two worlds by structure

*In `alignWorlds`; since 0.77.*
*Works on: any two world schemas.*

A seating world and a timeline world align: table to day, seat to slot, guest to event.
Types are paired by the shape of their slots and references, not by their names. What one
has and the other lacks (a default, a closed set of choices, a required slot) is offered
with the map, never told.
**Limits:** the offers are defaults, choices and required slots. Rules, procedures and
question forms come next. The pairing is greedy (the best pairs first).

```js run
const a = new World(); a.load('@s core.type of=seat  @s1 core.slot of=seat key=n kind=number default=1');
const b = new World(); b.load('@s core.type of=slot  @s1 core.slot of=slot key=hour kind=number');
print(alignWorlds(a, b).map);
```

```output
{"seat":"slot"}
```

## Measure what a mechanism buys

*In `experiment`, `ablation`; since 0.96.*
*Works on: any host function and a set of cells with expectations.*

Cells with expectations become ledger rows. An ablation runs every configuration on every
set and reports a table, the cells each mechanism gains or loses against the baseline, and
the failures grouped by cause.
**Limits:** the host's `run` and `judge` decide what a pass is. The rows are in memory: a
host appends them to its ledger with `ledgerAppend`.

```js run
const cells = [{ id: 'a', input: 'Um yes', expect: 'yes' }];
print(ablation(cells, (t, c) => (c.strip ? t.replace(/^um /i, '') : t), { plain: {}, strip: { strip: true } }).buys.strip.gains);
```

```output
["a"]
```

## Learn worlds from use (agent skills)

*In `archive/sopworld/skills/`; since 0.97.*
*Works on: an application, its failures and held-out rows, and the knowledge repositories in `repos.pin`.*

Eight skills turn the library's tools into steps an agent follows, always generically. A failing turn
is triaged by its request evidence to the generic piece it needs (a declaration, a knowledge fact, a
language word, a composition, a method, a library mechanism). The piece is built, or the turn stays on the
honest list as "needs <generic piece>". The skills are: improve worlds from failures, propose a generic
method (with the patch-smell checklist), author a live world, learn a world from examples, learn language
rules, audit knowledge, expand and test a case, and consolidate. The gates are properties generated from
the declared worlds, fresh probes and the honest list shrinking, with a two-phase acceptance rule. Each
skill has a dry run, listed in archive/sopworld/skills/README.md.
**Limits:** the dry runs read psys2's form pairs and the pinned catalog. A host's own run
needs its adapter: the reader and the answers.

## Building blocks

*In the core exports; since 0.1 (each as listed).*
*Works on: any world.*

The functions and constants the jobs above are made of, for hosts and tools that need
them directly. Each is in [api](api.md) or [reference](reference.md) with its example.

| Export | What it is for | Since |
| --- | --- | --- |
| `parse`, `serialize`, `tokenize`, `quote`, `str`, `valueText`, `readValue`, `writeValue`, `SopError` | read and write SOP Lang text and values (`str`: a value token as plain text) | 0.1 |
| `unify`, `walk`, `PatternIndex` | match patterns against wires | 0.1 |
| `builtins`, `quantity` | the standard function pack; numbers with units | 0.1 |
| `solvers`, `Problem`, `Sat`, `toDimacs`, `toASP` | search: pluggable solvers and exports for outside ones | 0.3 |
| `abduce`, `adopt` | what would have to be true; taking one explanation | 0.4 |
| `induce`, `induceRule`, `induceSlots` | rules and slots from examples | 0.5 |
| `genreOf`, `topicIndex`, `randomTopics`, `judgeReply`, `tabulate`, `tableText` | general host code taken in (genres and topics, a typed world from a session, judging replies and tabulating related cases) | 0.103 |
| `aggregates`, `rank`, `RANKING`, `choose`, `rankingOf`, `learnRanking` | aggregates; ranking readings with reasons; vetoes; one way to choose at every choice point (std.decide criteria as data, docs/decisions.md) | 0.13; choose 0.92 |
| `GRAMMAR`, `MODIFIERS`, `SCHEMA_TYPES` | what each matrix wire type reads (the reference is checked against them) | 0.6 |
| `grammarOf`, `grammarView`, `viewDiff`, `grammarCheck` | the grammar a world holds; the views of a closed class and where two differ; checks of a grammar | 0.29, 0.30, 0.58 |
| `ledgerAppend`, `ledgerGroups`, `ledgerKey`, `stageOf`, `STAGES` | the failure ledger: rows, groups, keys, pipeline stages | 0.25 |
| `needsOf` | the typed needs of a world or view | 0.39 |
| `coordinationParts` | coordinated noun phrases of one request as request texts of their own, with the shared head and tail; the language's words from the caller | 0.250 |
| `stripPhrase`, `splitPhrase`, `readLexicalPhrase`, `readNumberSpan`, `unitConversion`, `decodeCode`, `nearestName` | a span of said text read against a declared space: declared edge words removed, a listing phrase split, the declared entry a phrase names (forms, avoided class, declared spelling tolerance), the number a span spells from declared number words and unit conversions, the declared name nearest a channel code | 0.245 |

```js run
const [w1] = parse('@cup thing size=2kg');
print(serialize([w1]).trim(), quantity('2kg'), STAGES.length > 3);
```

```output
@cup thing size=2kg {"n":2,"unit":"kg"} true
```

## Not done yet

- **The other PSys2 hand-over packages** (acts, space, session.things, session.dialogue,
  common.sense) are compared with std.acts, std.relations, the views and std.focus as they
  are taken; until then those jobs are done by the modules above, with their limits.

## Taken over from PSys2

General modules PSys2 hands over (its `handover/` folder) land here; what is general is
taken, what is about one language, one interface or one application is refused.

| PSys2 package | here | PSys2 lines it replaces | refused (stays in the host) | since |
| --- | --- | --- | --- | --- |
| knowledge-loader | `createCatalog`, `bundleReader`, `tools/build-bundle.mjs` | 254 (catalog 105, cache 52, source 20, bundle loader 20, bundle generator 57) | English lemma rules (the host passes `lemma`), decoding k.objects parts for drawing, the avatar's faces, the evaluation-set generator; taught facts are the act `teach` | since 0.23 |
| turn-pipeline | `turn` (dry run on a fork, all or nothing, diff, why, guesses, replies, graded fallback) | the dry-run protocol, all-or-nothing holds and graded fallback (estimated 120 + 350 of its 900 general lines) | the reading of English, the per-turn tick budget wiring (the library has its own budgets), translation, the encoder accept rule | since 0.24 |
| meta.worlds | `route` (cards, referents, a dry run, a host signal) | its routing rules (the cards stay generated by the host) | the tab registry and the generated cards of one application | since 0.24 |
| failure-ledger | `ledgerAppend`, `ledgerGroups`, `stageOf`, `tools/ledger.mjs` | the format, append and counting (of its 160 generator lines) | its cause-signal list and the replay of its own evaluation scripts | since 0.25 |
| acts, session.things, session.dialogue, common.sense, space | compared (questions.md Q30): already covered by std.schema, std.acts, views, std.focus, `turn`, `createCatalog`; missing: a per-kind act hook, space selection and layouts, overlap enforcement, a turn log, pieces | — | English forms and readers, its tabs' words, facts (to sop-knowledge-worlds) | — |
