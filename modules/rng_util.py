# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: modules/rng_util.py - Shared mulberry32 RNG and 0.1 km rounding
# ------------------------------------------------------------

"""Random numbers that match the HTML mockup.

The mockup uses mulberry32, not Python's random module. Search, TSP,
the game and the ML dataset in that mockup were all checked with this
generator. Using the same generator here makes the Python results match
those worked examples.
"""

import math


def _to_int32(value: int) -> int:
    """Keep the low 32 bits and read them as a signed integer, like JavaScript."""
    value = int(value) & 0xFFFFFFFF
    if value >= 0x80000000:
        value -= 0x100000000
    return value


def _to_uint32(value: int) -> int:
    return int(value) & 0xFFFFFFFF


def _imul(left: int, right: int) -> int:
    """JavaScript Math.imul: multiply two 32-bit integers."""
    return _to_int32(_to_int32(left) * _to_int32(right))


def _unsigned_shift(value: int, bits: int) -> int:
    """JavaScript >>> (unsigned right shift)."""
    return _to_uint32(value) >> bits


def mulberry32(seed: int):
    """Return a function that produces floats in [0, 1), same as the prototype."""
    state = _to_int32(seed)

    def rng() -> float:
        nonlocal state
        state = _to_int32(state + 0x6D2B79F5)
        mixed = _imul(state ^ _unsigned_shift(state, 15), 1 | state)
        mixed = _to_int32((mixed + _imul(mixed ^ _unsigned_shift(mixed, 7), 61 | mixed)) ^ mixed)
        return _to_uint32(mixed ^ _unsigned_shift(mixed, 14)) / 4294967296

    return rng


def gauss(rng) -> float:
    """One standard-normal sample (Box-Muller), same calls to rng as the prototype."""
    uniform_u = 0.0
    while uniform_u == 0.0:
        uniform_u = rng()
    uniform_v = rng()
    return math.sqrt(-2.0 * math.log(uniform_u)) * math.cos(2.0 * math.pi * uniform_v)


def fisher_yates(items: list, rng) -> list:
    """Shuffle a copy. j = floor(rng() * (i + 1)), walking from the end."""
    copied = list(items)
    for i in range(len(copied) - 1, 0, -1):
        j = int(rng() * (i + 1))
        copied[i], copied[j] = copied[j], copied[i]
    return copied


class MulberryRandom:
    """Small adapter so code can call .random() like random.Random."""

    def __init__(self, seed: int) -> None:
        self._rng = mulberry32(seed)

    def random(self) -> float:
        return self._rng()


def round1(value: float) -> float:
    """Round to 0.1 km the way the prototype does (half up, for positive numbers)."""
    if value == math.inf or value == -math.inf:
        return value
    if value >= 0:
        return math.floor(value * 10.0 + 0.5) / 10.0
    return -math.floor(-value * 10.0 + 0.5) / 10.0
