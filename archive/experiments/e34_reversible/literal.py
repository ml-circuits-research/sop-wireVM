"""Reversible, distributed bipolar literals. No text lookup at decoding."""
from binascii import crc_hqx
from hashlib import shake_256
import numpy as np


class ByteCode:
    # One length byte, up to 13 payload bytes and two integrity bytes.
    capacity = 13

    def __init__(self, dim):
        if dim % 16 or dim < 1024:
            raise ValueError('expected a multiple of 16, at least 1024')
        self.dim = dim
        rng = np.random.default_rng(3401)
        self.axes = rng.permutation(dim)
        self.table = rng.choice(np.array([-1, 1], 'f'), size=(16, 256, dim // 16))
        self.positions = np.arange(16)
        for row in self.table:
            if len(np.unique(row, axis=0)) != 256:
                raise ValueError('byte code collision')

    def encode(self, text):
        raw = text.encode()
        if len(raw) > self.capacity:
            raise ValueError('literal exceeds one code block')
        payload = bytes([len(raw)]) + raw
        crc = crc_hqx(payload, 65535).to_bytes(2, 'big')
        # Avoid shared zero suffixes on all short strings.
        packet = payload + shake_256(payload).digest(self.capacity - len(raw)) + crc
        out = np.empty(self.dim, 'f')
        out[self.axes] = self.table[self.positions, np.frombuffer(packet, 'u1')].ravel()
        return out

    def decode(self, point):
        parts = point[self.axes].reshape(16, -1)
        scores = np.einsum('ijk,ik->ij', self.table, parts)
        raw = scores.argmax(1).astype('u1').tobytes()
        n = raw[0]
        if n > self.capacity or crc_hqx(raw[:n+1], 65535) != int.from_bytes(raw[-2:], 'big'):
            return None
        try:
            return raw[1:n+1].decode()
        except UnicodeDecodeError:
            return None
