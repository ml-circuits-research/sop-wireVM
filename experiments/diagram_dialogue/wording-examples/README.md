# Dialoguri din proba cu formulări noi

Modelul extins a încheiat corect 63 din 128 de dialoguri. Exemplele au fost alese după evaluare.<br>
Prima pereche păstrează aceleași obiecte și schimbă numai ultima comandă.<br>
Ultimele trei cazuri arată eșecuri. Desenul este rezultatul efectiv la oprire, inclusiv la un eșec.

## Aceleași nume, cerere de mărire

**Reușit** · `pair-0` · obj1 Juniper / grey · obj2 Delta / blue · obj3 Palm / teal

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| Would you create a node by the name of Stone for me? | `node(name=Stone)` | Added Stone. |
| Take an arrow out of the teal node and into Juniper. | `find(query=teal)` | Palm |
|  | `arrow(from=obj3,to=obj1)` | Palm → Juniper. |
| Could you enlarge Delta? | `set(target=obj2,property=size,value=large)` | Delta · size = large. |

![Aceleași nume, cerere de mărire](marire.svg)

## Aceleași nume, altă destinație

**Reușit** · `pair-1` · obj1 Juniper / grey · obj2 Delta / blue · obj3 Palm / teal

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| Would you create a node by the name of Stone for me? | `node(name=Stone)` | Added Stone. |
| Take an arrow out of the teal node and into Juniper. | `find(query=teal)` | Palm |
|  | `arrow(from=obj3,to=obj1)` | Palm → Juniper. |
| Could you redirect the arrow to Delta? | `redirect(edge=obj5,to=obj2)` | Palm → Delta. |

![Aceleași nume, altă destinație](destinatie.svg)

## Cerere WebMeet cu formulă de politețe

**Reușit** · `web-2` · obj1 Aster / teal · obj2 Mica / grey · obj3 cake / blue

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| One more node, if you will. Its name is Grovea. | `node(name=Grovea)` | Added Grovea. |
| I want Mica to receive an arrow from the teal node. | `find(query=teal)` | Aster |
|  | `arrow(from=obj1,to=obj2)` | Aster → Mica. |
| Please, make cake red. Thanks! | `set(target=obj3,property=colour,value=red)` | cake · colour = red. |

![Cerere WebMeet cu formulă de politețe](culoare.svg)

## Un comentariu fără editare

**Reușit** · `quiet-0` · obj1 Mars / red · obj2 Stone / grey · obj3 Juniper / blue

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| Would you create a node by the name of Bay for me? | `node(name=Bay)` | Added Bay. |
| Take an arrow out of the red node and into Stone. | `find(query=red)` | Mars |
|  | `arrow(from=obj1,to=obj2)` | Mars → Stone. |
| Thanks, looks good. | `stop()` | I couldn’t determine the edit. |

![Un comentariu fără editare](comentariu.svg)

## Cererea de tipărire a devenit etichetă

**Eșec** · `quiet-18` · obj1 Lotus / grey · obj2 Mars / red · obj3 Harbor / blue

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| One more node, if you will. Its name is Orion. | `node(name=Orion)` | Added Orion. |
| I want Lotus to receive an arrow from the red node. | `find(query=red)` | Mars |
|  | `arrow(from=obj2,to=obj1)` | Mars → Lotus. |
| Print two copies for me. | `set(target=obj5,property=label,value=copies)` | The label is now “copies”. |

![Cererea de tipărire a devenit etichetă](tiparire.svg)

## Asistentul întreabă de sursa deja precizată

**Eșec** · `pair-10` · obj1 Lotus / orange · obj2 Stone / red · obj3 Palm / grey

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| Can we get a new node called Delta on here? | `node(name=Delta)` | Added Delta. |
| For the arrow, use the orange node as the source. | `find(query=orange)` | Lotus |
|  | `ask(problem=from)` | Which node should the arrow start from? |

![Asistentul întreabă de sursa deja precizată](intrebare.svg)

## Operație bună, nume greșit

**Eșec** · `verb-3` · obj1 Bay / grey · obj2 Sable / purple · obj3 Rain / blue

| Mesaj primit | Apel ales | Rezultat |
|---|---|---|
| We need to append a new node named Lotus. | `node(name=Lotus)` | Added Lotus. |
| Route an arrow from the purple node to Bay. | `find(query=purple)` | Sable |
|  | `arrow(from=obj2,to=obj1)` | Sable → Bay. |
| Cluster Rain and Bay under the name Orion. | `group(members=('obj1', 'obj3'),name=name)` | name now contains Bay, Rain. |

![Operație bună, nume greșit](grup.svg)
