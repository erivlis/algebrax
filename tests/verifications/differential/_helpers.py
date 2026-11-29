"""Shared sparse/dense, path-closure, and SymPy polynomial adapters for differential tests."""

from __future__ import annotations

from fractions import Fraction
from typing import TYPE_CHECKING, Any

import algebrax as ax
from algebrax.semiring import Semiring
from algebrax.typing import SparseMatrix

if TYPE_CHECKING:
    import numpy as np
    import sympy as sp


def sparse_to_dense(m: dict[int, dict[int, float]], n: int, k: int | None = None) -> np.ndarray:
    """Convert an algebrax sparse dict matrix to a dense NumPy array of shape (n, k)."""
    import numpy as np

    cols = n if k is None else k
    res = np.zeros((n, cols), dtype=np.float64)
    for i, row in m.items():
        for j, val in row.items():
            res[i, j] = val
    return res


def dense_to_sparse(arr: np.ndarray, tol: float = 1e-12) -> dict[int, dict[int, float]]:
    """Convert a dense NumPy array to an algebrax sparse dict matrix."""
    res: dict[int, dict[int, float]] = {}
    n, m = arr.shape
    for i in range(n):
        row: dict[int, float] = {}
        for j in range(m):
            if abs(arr[i, j]) > tol:
                row[j] = float(arr[i, j])
        if row:
            res[i] = row
    return res


def semiring_kleene_closure(
    adj: SparseMatrix[int, float | bool],
    n: int,
    semiring: Semiring,
) -> SparseMatrix[int, float | bool]:
    """Compute Kleene star closure A* = (I (+) A)^(n-1) for an idempotent path semiring."""
    identity: SparseMatrix[int, float | bool] = {i: {i: semiring.one} for i in range(n)}
    step = ax.matrix.add(identity, adj, semiring=semiring)
    if n <= 1:
        return step
    return ax.matrix.power(step, n - 1, semiring=semiring)


def cmath_isclose(a: complex, b: complex, tol: float = 1e-12) -> bool:
    """Check closeness of two complex numbers."""
    return abs(a - b) <= tol


def sympy_rational_to_fraction(val: sp.Basic) -> Fraction:
    """Convert an exact SymPy Rational/Integer to Python's fractions.Fraction."""
    import sympy as sp

    rat = sp.Rational(val)
    return Fraction(int(rat.p), int(rat.q))


def dict_to_sympy_poly(elem: dict[int, int], x_sym: sp.Symbol, p: int) -> sp.Poly:
    """Convert an AlgebraX GF(p^m) sparse dict {deg: coeff} into a SymPy Poly over GF(p)."""
    import sympy as sp

    expr = sum((coeff * (x_sym**deg) for deg, coeff in elem.items()), sp.Integer(0))
    return sp.Poly(expr, x_sym, domain=sp.GF(p, symmetric=False))


def sympy_poly_to_dict(poly: sp.Poly, p: int) -> dict[int, int]:
    """Convert a SymPy Poly over GF(p) back to an AlgebraX canonical sparse dict {deg: coeff}."""
    res: dict[int, int] = {}
    for (deg,), coeff in poly.terms():
        c_mod = int(coeff) % p
        if c_mod != 0:
            res[int(deg)] = c_mod
    return res


def mpoly_to_sympy(poly: dict[tuple[int, ...], Any], syms: tuple[sp.Symbol, ...]) -> sp.Expr:
    """Convert an AlgebraX SparseMPoly over Fraction or int into a SymPy expression."""
    import sympy as sp

    expr: sp.Expr = sp.Integer(0)
    for mon, coeff in poly.items():
        sp_c = (
            sp.Rational(coeff.numerator, coeff.denominator)
            if isinstance(coeff, Fraction)
            else sp.Integer(int(coeff))
        )
        term: sp.Expr = sp_c
        for sym, exp in zip(syms, mon, strict=True):
            if exp:
                term *= sym**exp
        expr += term
    return sp.expand(expr)


def sympy_poly_to_mpoly_q(poly_sp: sp.Poly) -> dict[tuple[int, ...], Fraction]:
    """Convert a monic SymPy Poly over QQ to an AlgebraX SparseMPoly[Fraction]."""
    import sympy as sp

    out: dict[tuple[int, ...], Fraction] = {}
    for mon, coeff in poly_sp.terms():
        rat = sp.Rational(coeff)
        if rat != 0:
            out[tuple(int(e) for e in mon)] = Fraction(int(rat.p), int(rat.q))
    return out


def sympy_poly_to_mpoly_fp(poly_sp: sp.Poly, p: int) -> dict[tuple[int, ...], int]:
    """Convert a monic SymPy Poly over GF(p) to an AlgebraX SparseMPoly[int]."""
    out: dict[tuple[int, ...], int] = {}
    for mon, coeff in poly_sp.terms():
        val = int(coeff) % p
        if val != 0:
            out[tuple(int(e) for e in mon)] = val
    return out
