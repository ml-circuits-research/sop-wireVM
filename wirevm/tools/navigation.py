"""Shortest guaranteed route in a finite, partially observed transition system.

This planner takes a supplied map and target regions. It cannot read the hidden
current position at decision time. The only runtime input after an action is a
public observation. Crossing any point in a region satisfies that obligation.
"""
from collections import defaultdict, deque
from math import inf


class MapLimit(Exception):
    """Incomplete exploration says nothing about reachability."""


class Navigation:
    def __init__(self, moves, observations, starts, regions, *, limit):
        """moves[x][a] gives all possible destinations after applying a at x.

        The observation function must include anything publicly visible,
        including a menu if availability itself is visible. A move must be
        executable from every remaining possibility. Each move costs one.
        Regions are conjunctive, the points within each region are alternatives.
        """
        transitions = {s: {a: frozenset(ys) for a, ys in choices.items()}
                       for s, choices in moves.items()}
        origins = frozenset(starts)
        if not origins or not origins.issubset(transitions) or transitions.keys() != observations.keys():
            raise ValueError('need known positions, starts and observations')
        if len({observations[x] for x in origins}) != 1:
            raise ValueError('condition initial positions on the public observation')
        if any(not ys or not ys.issubset(transitions)
               for choices in transitions.values() for ys in choices.values()):
            raise ValueError('transitions must have known outcomes')
        hits = dict.fromkeys(transitions, 0)
        pending = 0
        for i, region in enumerate(regions):
            pending |= 1 << i
            for x in region:
                if x not in hits:
                    raise ValueError('unknown target point')
                hits[x] |= 1 << i

        # Progress belongs to each possible trajectory. Two histories at the
        # same physical point may have visited different regions.
        self.start = frozenset((x, pending & ~hits[x]) for x in origins)
        self._edges = {}
        self._distance = {}
        self._best = {}
        queue = deque([self.start])
        seen = {self.start}
        if limit < 1:
            raise MapLimit(limit)
        predecessors = defaultdict(list)
        missing = {}
        solved = deque()
        while queue:
            b = queue.popleft()
            self._edges[b] = {}
            if all(mask == 0 for _, mask in b):
                self._distance[b] = 0
                solved.append(b)
                continue
            choices = set.intersection(*(set(transitions[x]) for x, _ in b))
            for a in choices:
                groups = defaultdict(set)
                for x, mask in b:
                    for y in transitions[x][a]:
                        groups[observations[y]].add((y, mask & ~hits[y]))
                outcomes = {o: frozenset(group) for o, group in groups.items()}
                self._edges[b][a] = outcomes
                children = set(outcomes.values())
                missing[b, a] = len(children)
                for nxt in children:
                    predecessors[nxt].append((b, a))
                    if nxt not in seen:
                        if len(seen) >= limit:
                            raise MapLimit(limit)
                        seen.add(nxt)
                        queue.append(nxt)

        # Unit costs imply nondecreasing distance in this queue. An action
        # becomes safe only when its LAST possible child has a finite distance.
        while solved:
            child = solved.popleft()
            d = self._distance[child] + 1
            for b, a in predecessors[child]:
                missing[b, a] -= 1
                if missing[b, a]:
                    continue
                if b not in self._distance:
                    self._distance[b] = d
                    self._best[b] = set()
                    solved.append(b)
                if self._distance[b] == d:
                    self._best[b].add(a)

    def distance(self, position):
        if position not in self._edges:
            raise ValueError('unknown position')
        return self._distance.get(position, inf)

    def optimal(self, position):
        """All tied optimal moves. Empty at success or if no guarantee exists."""
        self.distance(position)
        return frozenset(self._best.get(position, ()))

    def advance(self, position, action, observation):
        """Update only from the real observation, even after a suboptimal move."""
        try:
            return self._edges[position][action][observation]
        except KeyError as e:
            raise ValueError('observation or move outside the map') from e

    def positions(self):
        """Every reachable information state, including losing states."""
        return iter(self._edges)

    def transitions(self, position):
        """One successor per (action, public outcome) from this position."""
        for action, outcomes in self._edges[position].items():
            for observation, nxt in outcomes.items():
                yield (action, observation), nxt
