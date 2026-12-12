#!/usr/bin/env python3
"""Why decomposition helps a long task, in numbers: a model, not a measurement.

A task of n steps; each step right with probability p. Flat: the whole chain is right with p**n, and a search
that backtracks over b candidates per step explores up to b**n paths. Decomposed: n/m subproblems of m steps.
Each subproblem's result is checked locally; a check catches a wrong result with probability c (checks are
imperfect); a caught result is retried, up to k attempts. Attempts are treated as independent, which is
optimistic: retries by the same model are correlated.

    python3 experiments/e1_toy/decomposition_math.py
"""


def sub_success(q, c, k):
    """P(the accepted result of one subproblem is right): attempt i is reached if all earlier ones were wrong
    and caught; a wrong, uncaught attempt is accepted and fails."""
    total, reach = 0.0, 1.0
    for _ in range(k):
        total += reach * q
        reach *= (1 - q) * c
    return total


def main():
    print('n steps, p per step | flat chain | decomposed m=3: c=0.0 k=1 | c=0.9 k=3 | c=0.99 k=3 | search paths flat / decomposed (b=3)')
    for n in (6, 12, 24):
        for p in (0.95, 0.99):
            m = 3
            q = p ** m
            parts = n // m
            row = [p ** n] + [sub_success(q, c, k) ** parts for c, k in ((0.0, 1), (0.9, 3), (0.99, 3))]
            print(f'{n:3d} steps, p={p:.2f} | ' + ' | '.join(f'{100 * x:5.1f}%' for x in row) +
                  f' | {3 ** n:,} / {parts * 3 ** m:,}')


if __name__ == '__main__':
    main()
