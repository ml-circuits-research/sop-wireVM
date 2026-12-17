"""tool.rem: what is left over when a is split into groups of b (a mod b). Contract: schemas/teach/contracts/rem.sop.

  @t1 tool.rem a=$q1 b=$q2      24 apples, 5 to a box  ->  @r1 vm.num value=4 by=$t1

Defined for whole numbers a >= 0 and b >= 2; anything else is refused (no result), so the search and the
model never see a remainder of 7.5 by 0.3. The remainder is not a polynomial, so it has no exact counterpart in
the field of the fingerprints: fp treats it as an unknown function of its two arguments (a hash). Two traces
that apply tool.rem to the same functions get the same fingerprint; algebraic identities through tool.rem are not
seen, which can only make the search keep a few more equal traces, never merge two different ones. There is no
solve(): b is not determined by a and the remainder.
"""
import hashlib
import os

from .. import schema
from ..twires import P, register

schema.add_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'schemas', 'teach', 'contracts', 'rem.sop'))


def whole(v):
    return v is not None and abs(v - round(v)) < 1e-9


def rem(a, b):
    if not (whole(a) and whole(b)) or a < 0 or b < 2:
        return None
    return float(int(round(a)) % int(round(b)))


def uninterpreted(tag):
    """An unknown function of two field elements, the same for the same arguments."""
    def fp(a, b):
        digest = hashlib.blake2b(f'{tag}:{a}:{b}'.encode(), digest_size=8).digest()
        return int.from_bytes(digest, 'big') % P
    return fp


register('tool.rem', None, pure=rem, fp=uninterpreted('tool.rem'), tier=3)
