"""tool.max: the larger of two numbers. Contract: schemas/teach/contracts/max.sop.

  @t1 tool.max a=$q1 b=$q2      Ana has 17, Ben has 23  ->  @r1 vm.num value=23 by=$t1

max is not a polynomial: in the field of the fingerprints it is an unknown symmetric function (a hash of the
two arguments in a fixed order). No solve(): when the target equals a, b is any smaller number.
"""
import hashlib
import os

from .. import schema
from ..twires import P, register

schema.add_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'schemas', 'teach', 'contracts', 'max.sop'))


def fp(a, b):
    a, b = sorted((a, b))
    return int.from_bytes(hashlib.blake2b(f'tool.max:{a}:{b}'.encode(), digest_size=8).digest(), 'big') % P


register('tool.max', None, pure=lambda a, b: max(a, b), fp=fp, commutative=True, tier=3)
