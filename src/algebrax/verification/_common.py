"""Shared equality helpers and sample guards for the verification engine."""

from __future__ import annotations

import cmath
import math
from collections.abc import Iterable, Mapping
from decimal import Decimal
from typing import Any


def _is_nan_scalar(x: Any) -> bool:
    if isinstance(x, bool):
        return False
    if isinstance(x, float):
        return math.isnan(x)
    if isinstance(x, complex):
        return cmath.isnan(x)
    if isinstance(x, Decimal):
        return x.is_nan()
    return False


def _contains_nan(x: Any) -> bool:
    if _is_nan_scalar(x):
        return True
    if isinstance(x, (tuple, list, set, frozenset)):
        return any(_contains_nan(item) for item in x)
    if isinstance(x, Mapping):
        return any(_contains_nan(k) or _contains_nan(v) for k, v in x.items())
    return False


def _float_equal(a: float, b: float, tol: float) -> bool:
    if math.isnan(a) or math.isnan(b):
        return False
    if math.isinf(a) and math.isinf(b):
        return (a > 0) == (b > 0)
    return math.isclose(a, b, rel_tol=tol, abs_tol=tol)


def _mapping_equal(a: Mapping[Any, Any], b: Mapping[Any, Any], tol: float) -> bool:
    if len(a) != len(b):
        return False
    if any(_contains_nan(k) for k in a) or any(_contains_nan(k) for k in b):
        return False
    if set(a.keys()) != set(b.keys()):
        return False
    return all(semiring_elements_equal(a[k], b[k], tol) for k in a)


def semiring_elements_equal(a: Any, b: Any, tol: float = 1e-7) -> bool:
    """
    Compare two semiring values for algebraic equality, supporting exact,
    floating-point tolerance, complex tolerance, sequence, set, and sparse mapping comparisons.

    NaN values never compare equal, even inside identical container objects.
    """
    if isinstance(a, tuple) and isinstance(b, tuple):
        if len(a) != len(b):
            return False
        return all(semiring_elements_equal(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(semiring_elements_equal(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, Mapping) and isinstance(b, Mapping):
        return _mapping_equal(a, b, tol)
    if isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset)):
        if _contains_nan(a) or _contains_nan(b):
            return False
        return bool(a == b)
    if (
        isinstance(a, (int, float, complex))
        and isinstance(b, (int, float, complex))
        and not isinstance(a, bool)
        and not isinstance(b, bool)
    ):
        if isinstance(a, int) and isinstance(b, int):
            return a == b
        if isinstance(a, complex) or isinstance(b, complex):
            ca, cb = complex(a), complex(b)
            if cmath.isnan(ca) or cmath.isnan(cb):
                return False
            if cmath.isinf(ca) or cmath.isinf(cb):
                return _float_equal(ca.real, cb.real, tol) and _float_equal(ca.imag, cb.imag, tol)
            return cmath.isclose(ca, cb, rel_tol=tol, abs_tol=tol)
        return _float_equal(float(a), float(b), tol)
    if _is_nan_scalar(a) or _is_nan_scalar(b):
        return False
    return bool(a == b)


def _require_samples(samples: Iterable[Any], min_count: int = 3) -> list[Any]:
    if min_count < 1:
        raise ValueError(f"min_count must be at least 1, got {min_count}.")
    el = list(samples)
    if len(el) < min_count:
        raise ValueError(
            f"Axiom verification requires at least {min_count} sample elements to test non-trivial laws, got {len(el)}."
        )
    return el
