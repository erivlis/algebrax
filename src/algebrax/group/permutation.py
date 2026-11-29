"""
Permutation mapping operations: composition, inversion, and cycle parity.

Provides sparse-mapping utilities for finite permutations over native Python dicts,
including permutation composition, bijection inversion, and cycle signature parity.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from algebrax.typing import K, V


def compose(m1: Mapping[K, V], m2: Mapping[V, Any]) -> dict[K, Any]:
    """Compose two mappings (permutations): result[k] = m2[m1[k]].

    Args:
        m1: The first mapping (inner function).
        m2: The second mapping (outer function).

    Returns:
        A new dictionary representing the composition m2(m1(x)).
    """
    return {k: m2[v] for k, v in m1.items() if v in m2}


def invert(mapping: Mapping[K, V]) -> dict[V, K]:
    """Invert a mapping (swap keys and values).

    Useful for finding the inverse of a permutation.
    If the mapping is not injective, keys will be overwritten.

    Args:
        mapping: The input mapping.

    Returns:
        A new dictionary with keys and values swapped.
    """
    return {v: k for k, v in mapping.items()}


def signature(mapping: Mapping[K, K]) -> int:
    """Compute the signature (parity) of a permutation.

    Args:
        mapping: A mapping representing a permutation (must be bijective on its domain).

    Returns:
        1 if the permutation is even, -1 if it is odd.

    Raises:
        ValueError: If the mapping is not a valid bijection on its domain.
    """
    keys = set(mapping.keys())
    vals = set(mapping.values())
    if keys != vals:
        raise ValueError(
            f'Mapping is not a valid bijective permutation: domain keys {keys!r} != image values {vals!r}.'
        )

    _missing = object()
    visited: set[K] = set()
    cycles = 0

    for k in keys:
        if k in visited:
            continue

        cycles += 1
        curr: Any = k
        while curr not in visited:
            visited.add(curr)
            prev = curr
            curr = mapping.get(curr, _missing)
            if curr is _missing:
                raise ValueError(f"Mapping is not a complete permutation: broken cycle at {prev!r}")

    n = len(keys)
    return -1 if (n - cycles) % 2 else 1


__all__ = [
    'compose',
    'invert',
    'signature',
]
