# Trasee complete și desenele livrate

Căutarea este internă. Mesajele asistentului sunt confirmări sau întrebări ale editorului. Am ales exemplele după evaluare, ca să se poată vedea și greșelile.

## O destinație lipsă

Identificator `held0-0-standard`

obj1 Cedar / teal · obj2 Harbor / green · obj3 Dune / purple · obj4 Brook / red

| Cerere | Alegere | Rezultat public |
|---|---|---|
| Put Cedar and Dune in a group named Hazel. | `group(members=('obj1', 'obj3'),name=Hazel)` | Hazel now contains Cedar, Dune. |
| Draw an arrow from the green node. | `find(query=green)` | Harbor |
|  | `ask(problem=to)` | Which node should the arrow point to? |
| The destination is Cedar. | `arrow(from=obj2,to=obj1)` | Harbor → Cedar. |
| Label the arrow Iris. | `set(target=obj6,property=label,value=Iris)` | The label is now “Iris”. |
| Enlarge Dune. | `set(target=obj3,property=size,value=large)` | Dune · size = large. |

**Reușit**

![O destinație lipsă](grup.svg)

## Un singur nod albastru

Identificator `held6-0-standard`

obj1 Nova / teal · obj2 Maple / orange · obj3 Dune / blue · obj4 Brook / green

| Cerere | Alegere | Rezultat public |
|---|---|---|
| Add a new node named Sky. | `node(name=Sky)` | Added Sky. |
| Draw an arrow from the blue node to Brook. | `find(query=blue)` | Dune |
|  | `arrow(from=obj3,to=obj4)` | Dune → Brook. |
| No, change the destination of that arrow to Maple. | `redirect(edge=obj6,to=obj2)` | Dune → Maple. |
| Rename Maple to Iris. | `rename(target=obj2,name=Iris)` | Renamed it to Iris. |

**Reușit**

![Un singur nod albastru](unul.svg)

## Aceeași cerere cu două noduri albastre

Identificator `held6-1-standard`

obj1 Nova / blue · obj2 Maple / orange · obj3 Dune / blue · obj4 Brook / green

| Cerere | Alegere | Rezultat public |
|---|---|---|
| Add a new node named Sky. | `node(name=Sky)` | Added Sky. |
| Draw an arrow from the blue node to Brook. | `find(query=blue)` | Nova, Dune |
|  | `ask(problem=which)` | Which of these nodes do you mean? Nova or Dune? |
| I mean Nova. | `arrow(from=obj1,to=obj4)` | Nova → Brook. |
| No, change the destination of that arrow to Maple. | `redirect(edge=obj6,to=obj2)` | Nova → Maple. |
| Rename Maple to Iris. | `rename(target=obj2,name=Iris)` | Renamed it to Iris. |

**Reușit**

![Aceeași cerere cu două noduri albastre](doua.svg)

## WebMeet · conexiune reușită

Identificator `c22b9a7591b1d74f8ebd2c671bf3637cfce4d40f4e08ecc432ea96d44537e64f`

obj1 Relay / purple · obj2 Quartz / teal · obj3 Database / red · obj4 API / grey

| Cerere | Alegere | Rezultat public |
|---|---|---|
| Add a new node named Jet. | `node(name=Jet)` | Added Jet. |
| Draw an arrow from the teal node. | `find(query=teal)` | Quartz |
|  | `ask(problem=to)` | Which node should the arrow point to? |
| The destination is Relay. | `arrow(from=obj2,to=obj1)` | Quartz → Relay. |
| Label the arrow Signal. | `set(target=obj6,property=label,value=Signal)` | The label is now “Signal”. |
| I need you to connect API to Database. I appreciate it. | `arrow(from=obj4,to=obj3)` | API → Database. |

**Reușit**

![WebMeet · conexiune reușită](conexiune.svg)

## WebMeet · grup creat în locul unei săgeți

Identificator `d66de27e7142dfaf45f48bb21dd4cb9807c89604a7af2412c9b2dabd30a8d9e4`

obj1 Relay / purple · obj2 Quartz / teal · obj3 API / grey · obj4 Database / red

| Cerere | Alegere | Rezultat public |
|---|---|---|
| Add a new node named Jet. | `node(name=Jet)` | Added Jet. |
| Draw an arrow from the teal node. | `find(query=teal)` | Quartz |
|  | `ask(problem=to)` | Which node should the arrow point to? |
| The destination is Relay. | `arrow(from=obj2,to=obj1)` | Quartz → Relay. |
| Label the arrow Signal. | `set(target=obj6,property=label,value=Signal)` | The label is now “Signal”. |
| Please, connect API to Database. Thanks! | `group(members=('obj3', 'obj4'),name=Thanks)` | Thanks now contains API, Database. |

**Eșec**

![WebMeet · grup creat în locul unei săgeți](greseala.svg)
