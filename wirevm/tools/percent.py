"""An example plugin: one more TWire that computes. Nothing in the core changes; the trace search and the
type mask pick it up from the registry.

  @t1 tool.pct a=$q1 b=$q2      a percent of b:  a * b / 100
"""
from ..twires import P, register

INV100 = pow(100, P - 2, P)
register('tool.pct', None, pure=lambda a, b: a * b / 100.0, fp=lambda a, b: a * b % P * INV100 % P,
         solve=lambda a, t: 100.0 * t / a if a else None, commutative=True, tier=3)
