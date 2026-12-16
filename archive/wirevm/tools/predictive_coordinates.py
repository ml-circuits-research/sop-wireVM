"""Exact binary coordinates for a finite observable transition graph.

A feature is a yes/no test on every position: can a particular sequence
of (action, observation) pairs occur, optionally ending at the goal?
A dimension is kept iff linearly independent over GF(2). Only the map
and an observable stop predicate are required. No best move is provided.
"""
from collections import defaultdict


class Coordinates:
    def __init__(self, positions, transitions, finished):
        # Pack one test column across all possible positions as an integer.
        nodes = tuple(positions)
        index = {x:i for i,x in enumerate(nodes)}
        if not nodes or len(index) != len(nodes):
            raise ValueError('need distinct positions')
        by_label = defaultdict(list)
        for i,x in enumerate(nodes):
            seen = set()
            for label,y in transitions(x):
                if label in seen or y not in index:
                    raise ValueError('each public event must give one known successor')
                seen.add(label)
                by_label[label].append((i,index[y]))

        # An order over public labels fixes the basis even when discovery
        # order changes. For reproducibility use scalar, stable event IDs.
        by_label = dict(sorted(by_label.items(), key=lambda item: repr(item[0])))
        columns = []
        tests = []
        pivots = {}

        def include(column, test):
            # A row-reduced lookup stores XORs in terms of original tests.
            residual, coeff = column, 0
            while residual:
                pivot = residual.bit_length()-1
                if pivot not in pivots:
                    bit = 1 << len(columns)
                    pivots[pivot] = (residual, coeff ^ bit)
                    columns.append(column)
                    tests.append(test)
                    return bit
                basis, expr = pivots[pivot]
                residual ^= basis
                coeff ^= expr
            return coeff

        include((1 << len(nodes))-1, ('possible', ()))
        stop = include(sum(1 << i for i,x in enumerate(nodes) if finished(x)),
                       ('finished', ()))
        # The pullback of every independent column by every observable event
        # must be in the span. Process new columns until that span is closed.
        matrices = {key:[] for key in by_label}
        k = 0
        while k < len(columns):
            kind, suffix = tests[k]
            for event, edges in by_label.items():
                before = sum(1 << i for i,j in edges if (columns[k] >> j) & 1)
                matrices[event].append(include(before, (kind, (event,)+suffix)))
            k += 1

        self.tests = tuple(tests)
        self._matrices = matrices
        self._stop = stop
        self._encode = {x:sum(1 << k for k,c in enumerate(columns) if (c >> i) & 1)
                        for i,x in enumerate(nodes)}
        self.vectors = frozenset(self._encode.values())

    def encode(self, position):
        return self._encode[position]

    def finished(self, vector):
        if vector not in self.vectors:
            raise ValueError('unknown position')
        return bool((self._stop & vector).bit_count() & 1)

    def transitions(self, vector):
        if vector not in self.vectors:
            raise ValueError('unknown position')
        for event, matrix in self._matrices.items():
            # Coordinate zero is the always-true test. A zero there means the
            # observation is impossible after this action in this position.
            if (matrix[0] & vector).bit_count() & 1:
                yield event, sum(1 << i for i,m in enumerate(matrix)
                                 if (m & vector).bit_count() & 1)

    def advance(self, vector, action, observation):
        try:
            return dict(self.transitions(vector))[action,observation]
        except KeyError as e:
            raise ValueError('event outside the predictive map') from e

    def policy(self):
        """Reconstruct the cost and all optimal moves from the vectors alone."""
        from math import inf
        d = {z: 0 if self.finished(z) else inf for z in self.vectors}
        moves = {}
        for z in self.vectors:
            branches = defaultdict(set)
            for (action, _), child in self.transitions(z):
                branches[action].add(child)
            moves[z] = branches
        best = {z:frozenset() for z in self.vectors}
        frontier = {z for z in self.vectors if d[z] == inf}
        for depth in range(1, len(self.vectors)+1):
            won = set()
            for z in frontier:
                choices = frozenset(a for a,children in moves[z].items()
                                    if all(d[y] < depth for y in children))
                if choices:
                    best[z] = choices
                    won.add(z)
            if not won:
                break
            for z in won:
                d[z] = depth
            frontier -= won
        return {z:(d[z], best[z]) for z in self.vectors}
