# A request from reader to result

Replayed with the portable editor. The model chose the city. The diagnostic changes only the field argument.

What is their name?

## Syntax from the reader

```
@x0 syntax.nominal head="What"
@x1 syntax.clause form=interrogative verb="is" complement=$x0 subject=$x2
@x2 syntax.nominal dependent="their" head="name"
```

## Current message and copyable values in the VM

```
@user dialog.turn speaker=user listener=assistant index=4 member=$u0.x0 member=$u0.x1 member=$u0.x2
@u0.x0 syntax.nominal head="What"
@u0.x1 syntax.clause form=interrogative verb="is" complement=$u0.x0 subject=$u0.x2
@u0.x2 syntax.nominal dependent="their" head="name"
@literal.What draw.value text="What" source=$u0.x0
@literal.is draw.value text="is" source=$u0.x1
@literal.name draw.value text="name" source=$u0.x2
@literal.their draw.value text="their" source=$u0.x2
@literal.their_20name draw.value text="their name" source=$u0.x2
@issue.to draw.issue source=$user field="to"
@issue.from draw.issue source=$user field="from"
@issue.which draw.issue source=$user field="which"
@issue.target draw.issue source=$user field="target"
@issue.name draw.issue source=$user field="name"
@issue.data draw.issue source=$user field="data"
```

## Complete saved world at the start of this turn

```
@canvas state.canvas serial=3 revision=$rev
@rev draw.revision number=0
@obj1 draw.node id="obj1" label="Client"
@view.obj1 draw.view object=$obj1 revision=$rev label="Client" colour="blue" size="medium" fill="" shape="rounded" style="solid" x=0 y=0 width=0 height=0
@obj2 draw.node id="obj2" label="API"
@view.obj2 draw.view object=$obj2 revision=$rev label="API" colour="teal" size="medium" fill="" shape="rounded" style="solid" x=320 y=0 width=0 height=0
@obj3 draw.node id="obj3" label="Cache"
@view.obj3 draw.view object=$obj3 revision=$rev label="Cache" colour="orange" size="medium" fill="" shape="rounded" style="solid" x=640 y=0 width=0 height=0
@entity.75736572 state.entity key="user"
@entity.757365722f61696465 state.entity key="user/aide" parent=$entity.75736572 role="aide"
@entity.757365722f626f6f6b state.entity key="user/book" parent=$entity.75736572 role="book"
@claim.0 state.claim subject=$entity.757365722f61696465 speaker=$entity.75736572 category="person" field="name" value="Ada" turn=0 polarity=positive
@claim.1 state.claim subject=$entity.757365722f626f6f6b speaker=$entity.75736572 category="object" field="colour" value="red" turn=2 polarity=positive
@mention.0 state.mention subject=$entity.757365722f61696465 field="name" turn=0
@mention.1 state.mention subject=$entity.757365722f626f6f6b field="colour" turn=2
@topic state.topic subject=$entity.757365722f626f6f6b
@clock state.clock turn=4 version=one last=""
@save17.frame state.checkpoint stack=initial member=$save17.canvas member=$save17.rev member=$save17.obj1 member=$save17.view.obj1 member=$save17.obj2 member=$save17.view.obj2 member=$save17.obj3 member=$save17.view.obj3
@save17.canvas state.canvas serial=3 revision=$save17.rev
@save17.rev draw.revision number=0
@save17.obj1 draw.node id="obj1" label="Client"
@save17.view.obj1 draw.view object=$save17.obj1 revision=$save17.rev label="Client" colour="blue" size="medium" fill="" shape="rounded" style="solid" x=0 y=0 width=0 height=0
@save17.obj2 draw.node id="obj2" label="API"
@save17.view.obj2 draw.view object=$save17.obj2 revision=$save17.rev label="API" colour="teal" size="medium" fill="" shape="rounded" style="solid" x=320 y=0 width=0 height=0
@save17.obj3 draw.node id="obj3" label="Cache"
@save17.view.obj3 draw.view object=$save17.obj3 revision=$save17.rev label="Cache" colour="orange" size="medium" fill="" shape="rounded" style="solid" x=640 y=0 width=0 height=0
```

## Active state projected for the wire policies

```
@rev draw.revision number=0
@obj1 draw.node id="obj1" label="Client"
@view.obj1 draw.view object=$obj1 revision=$rev label="Client" colour="blue" size="medium" fill="" shape="rounded" style="solid" x=0 y=0 width=156 height=86
@obj2 draw.node id="obj2" label="API"
@view.obj2 draw.view object=$obj2 revision=$rev label="API" colour="teal" size="medium" fill="" shape="rounded" style="solid" x=320 y=0 width=156 height=86
@obj3 draw.node id="obj3" label="Cache"
@view.obj3 draw.view object=$obj3 revision=$rev label="Cache" colour="orange" size="medium" fill="" shape="rounded" style="solid" x=640 y=0 width=156 height=86
@history draw.history undo=0 redo=0 last=""
@link0 talk.relation parent="user" role="aide" target="user/aide" category="person" turn=0
@link1 talk.relation parent="user" role="book" target="user/book" category="object" turn=2
@fact0 talk.fact subject="user/aide" category="person" field="name" content="Ada" turn=0 speaker="user" polarity="positive"
@fact1 talk.fact subject="user/book" category="object" field="colour" content="red" turn=2 speaker="user" polarity="positive"
@topic talk.topic target="user/book"
```

## Public predicates shared across sessions

```
@field.name talk.predicate name="name" confirm="{whose} name is {value}." label="name" question="What is {whose} name?"
@field.city talk.predicate name="city" confirm="{who} live{s} in {value}." label="home city" question="Where do{es} {who} live?"
@field.work talk.predicate name="work" confirm="{who} work{s} as {article} {value}." label="job" question="What do{es} {who} do for work?"
@field.hobby talk.predicate name="hobby" confirm="{whose} hobby is {value}." label="hobby" question="What do{es} {who} do for fun?"
@field.likes talk.predicate name="likes" confirm="{who} like{s} {value}." label="preference" question="What do{es} {who} like?"
@field.colour talk.predicate name="colour" confirm="{who} {be} {value}." label="colour" question="What colour is {who}?"
@field.age talk.predicate name="age" confirm="{who} {be} {value} years old." label="age" question="How old {be} {who}?"
@field.feeling talk.predicate name="feeling" confirm="{who} {be} feeling {value}." label="mood" question="How {be} {who} feeling?"
@field.goal talk.predicate name="goal" confirm="{who} want{s} to {value}." label="goal" question="What {be} {who} hoping to do?"
@field.place talk.predicate name="place" confirm="{who} {be} in {value}." label="location" question="Where is {who}?"
@field.time talk.predicate name="time" confirm="{who} is on {value}." label="time" question="When is {who}?"
@field.cause talk.predicate name="cause" confirm="{value} delayed {who}." label="reason" question="What was the reason for {who}?"
@field.companion talk.predicate name="companion" confirm="{who} is with {value}." label="companion" question="Who is joining {who}?"
@field.activity talk.predicate name="activity" confirm="{who} {be} {value}." label="activity" question="What {be} {who} doing?"
@field.type talk.predicate name="type" confirm="{who} is {article} {value}." label="kind" question="What kind of thing is {who}?"
```

## Executed wireVSS calls and results including the host stop

```
@t1 tool.dialog-resolve mention=$literal.their
@d1 talk.entity key="user/aide" category="person"
@d2 talk.binding entity=$d1 mention=$literal.their basis="unique" candidate="user/aide" turn=0
@t2 tool.dialog-field subject=$d1 field=$field.city
@d3 talk.address subject=$d1 field=$field.city
@t3 tool.dialog-read address=$d3
@d4 talk.finding subject="user/aide" field="city" status="unknown"
@t4 tool.dialog-report finding=$d4
@d5 draw.result by=$t4 revision=$rev status=answer text="I don’t know that yet."
@t5 tool.halt answer=$d5
```

## Same calls with the requested property supplied for diagnosis

```
@t1 tool.dialog-resolve mention=$literal.their
@d1 talk.entity key="user/aide" category="person"
@d2 talk.binding entity=$d1 mention=$literal.their basis="unique" candidate="user/aide" turn=0
@t2 tool.dialog-field subject=$d1 field=$field.name
@d3 talk.address subject=$d1 field=$field.name
@t3 tool.dialog-read address=$d3
@d4 talk.finding subject="user/aide" field="name" status="known" content="Ada" turn=0
@t4 tool.dialog-report finding=$d4
@d5 draw.result by=$t4 revision=$rev status=answer text="Ada."
@t5 tool.halt answer=$d5
```

## Text input that toolLLM would receive on the same world

```
<start_of_turn>user
Board
obj1 "Client" rounded medium 0,0 blue
obj2 "API" rounded medium 320,0 teal
obj3 "Cache" rounded medium 640,0 orange
relation user/aide (person) turn 0
relation user/book (object) turn 2
user/aide (person) name is "Ada" turn 0 speaker user
user/book (object) colour is "red" turn 2 speaker user
topic user/book
rev 0 undo 0 redo 0
Request What is their name?
Spelling $literal.What $literal.is $literal.their $literal.name<end_of_turn>
<start_of_turn>model
```
