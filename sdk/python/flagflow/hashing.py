"""MurmurHash3 consistent bucketing — matches the server evaluation engine."""
from __future__ import annotations
import struct

BUCKET_SPACE = 10_000


def _mmh3_32(data: bytes) -> int:
    h = 0xDEADBEEF
    length = len(data)
    nblocks = length // 4
    for i in range(nblocks):
        k = struct.unpack_from("<I", data, i * 4)[0]
        k = (k * 0xCC9E2D51) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * 0x1B873593) & 0xFFFFFFFF
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xE6546B64) & 0xFFFFFFFF
    return (h ^ length ^ (h >> 16)) % BUCKET_SPACE


def bucket(flag_key: str, user_key: str) -> int:
    return _mmh3_32(f"{flag_key}:{user_key}".encode())


def in_rollout(flag_key: str, user_key: str, pct: int) -> bool:
    return bucket(flag_key, user_key) < (pct * 100)
