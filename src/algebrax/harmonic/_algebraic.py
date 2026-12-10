r"""
Püschel-Moura Algebraic Signal Models and Orthonormal Discrete Cosine Transforms (DCT-II / DCT-III).

Provides:
- `AlgebraicSignalModel`: Unifies 1D algebraic signal processing models
  $(\mathcal{A} = R[x]/\langle P(x) \rangle, M_x)$ via `CommPolynomialAlgebra`,
  `PolynomialModulusIdeal`, and `CommQuotientRing`, with Stickelberger companion shift matrices
  and a clean bridge `.to_affine_variety()` into `algebrax.variety.AffineVariety`.
- `dct` / `idct`: Orthonormal Type-II / Type-III Discrete Cosine Transforms over unboxed sparse vectors.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from fractions import Fraction
from typing import Any, Generic, TypeVar, cast

from algebrax.algebra._field import Field
from algebrax.algebra._ideals import PolynomialModulusIdeal
from algebrax.algebra._polynomial import CommPolynomialAlgebra, MultivariatePolynomialAlgebra
from algebrax.algebra._quotient import CommQuotientRing
from algebrax.typing import SparseMatrix, SparseVector

V = TypeVar('V')


def _validate_tol(tol: float) -> None:
    if isinstance(tol, bool) or not isinstance(tol, (int, float)):
        raise TypeError(f'Tolerance tol must be a real number, got {type(tol).__name__}.')
    if not math.isfinite(tol) or tol < 0.0:
        raise ValueError(f'Tolerance tol must be finite and non-negative, got {tol!r}.')


def _validate_real_sparse_signal(
    signal: SparseVector[int, int | float | Fraction],
    n: int | None,
    name: str,
    max_n: int,
) -> tuple[int, list[tuple[int, float]]]:
    if isinstance(max_n, bool) or not isinstance(max_n, int):
        raise TypeError(f'max_n must be an int, got {type(max_n).__name__}.')
    if max_n < 1:
        raise ValueError(f'max_n must be >= 1, got {max_n}.')
    if n is not None:
        if isinstance(n, bool) or not isinstance(n, int):
            raise TypeError(f'Transform length n must be an int, got {type(n).__name__}.')
        if n < 1:
            raise ValueError(f'Transform length n must be >= 1, got {n}.')
        if n > max_n:
            raise ValueError(f'Transform length n={n} exceeds safety cap max_n={max_n}.')

    items: list[tuple[int, float]] = []
    max_idx = -1
    for k, v in signal.items():
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f'{name} index must be a non-negative int, got {k!r}.')
        if k < 0:
            raise ValueError(f'{name} index must be non-negative, got {k}.')
        if n is not None and k >= n:
            raise ValueError(f'{name} index {k} out of range for transform length n={n}.')
        if isinstance(v, bool) or not isinstance(v, (int, float, Fraction)):
            raise TypeError(f'{name}[{k}] must be a real numeric scalar, got {type(v).__name__}.')
        try:
            vf = float(v)
        except OverflowError as exc:
            raise ValueError(f'{name}[{k}] overflows IEEE-754 float64: {v!r}.') from exc
        if not math.isfinite(vf):
            raise ValueError(f'{name}[{k}] must be finite, got {v!r}.')
        if vf != 0.0:
            if k > max_idx:
                max_idx = k
            items.append((k, vf))

    length = n if n is not None else (max_idx + 1 if max_idx >= 0 else 0)
    if length > max_n:
        raise ValueError(f'Inferred transform length n={length} exceeds safety cap max_n={max_n}.')
    return length, items


class AlgebraicSignalModel(Generic[V]):
    r"""Püschel-Moura Algebraic Signal Model $(\mathcal{A} = R[x]/\langle P(x) \rangle, M_x)$.

    Algebraic Signature:
        $\langle \mathcal{A} = R[x]/\langle P(x) \rangle, M_x \rangle$ with $\deg P \ge 1$

    The monomial-basis companion matrix `shift_matrix()` encodes multiplication by $x$ on
    $\{1, x, \dots, x^{N-1}\}$ (sharing exact eigenvalues with the transform nodes, e.g.,
    $\cos\frac{(2k+1)\pi}{2N}$ for the Chebyshev polynomial $T_N(x)$, whereas the orthonormal
    DCT-II basis diagonalizes the symmetric Chebyshev-basis $\{T_k\}$ shift operator).
    """

    def __init__(self, ring: CommPolynomialAlgebra[V], modulus: Mapping[int, V]) -> None:
        if not isinstance(ring, CommPolynomialAlgebra):
            raise TypeError(
                f'AlgebraicSignalModel requires a CommPolynomialAlgebra, got {type(ring).__name__}.'
            )
        ideal = PolynomialModulusIdeal(ring.coeff_ring, modulus)
        if ideal.degree < 1:
            raise ValueError(f'AlgebraicSignalModel requires a modulus of degree >= 1, got degree {ideal.degree}.')
        self.ring: CommPolynomialAlgebra[V] = ring
        self.ideal: PolynomialModulusIdeal[V] = ideal
        self.filter_algebra: CommQuotientRing[Mapping[int, V]] = CommQuotientRing(ring, ideal)

    @property
    def dimension(self) -> int:
        r"""Return the signal space dimension $N = \deg P(x)$."""
        return self.ideal.degree

    def shift_matrix(self) -> SparseMatrix[int, V]:
        r"""Return the Stickelberger shift companion matrix $M_x$ on basis $\{1, x, \dots, x^{N-1}\}$."""
        n = self.ideal.degree
        one = self.ring.coeff_ring.one
        mat: dict[int, dict[int, V]] = {}
        for j in range(n - 1):
            mat.setdefault(j + 1, {})[j] = one
        rem = self.ideal.reduce({n: one})
        for row, coeff in rem.items():
            mat.setdefault(row, {})[n - 1] = coeff
        return mat

    def filter_signal(
        self,
        filter_poly: Mapping[int, V],
        signal: Mapping[int, V],
    ) -> dict[int, V]:
        r"""Apply polynomial shift filter $h(M_x) \cdot s$ via `CommQuotientRing` multiplication.

        Both `filter_poly` and `signal` are reduced as coset representatives in
        $R[x] / \langle P(x) \rangle$ (keys $\ge \deg P(x)$ are reduced modulo $P(x)$).
        """
        if not isinstance(filter_poly, Mapping):
            raise TypeError(f'filter_poly must be a Mapping[int, V], got {type(filter_poly).__name__}.')
        if not isinstance(signal, Mapping):
            raise TypeError(f'signal must be a Mapping[int, V], got {type(signal).__name__}.')
        red_h = self.ideal.reduce(dict(filter_poly))
        red_s = self.ideal.reduce(dict(signal))
        return cast(dict[int, V], self.filter_algebra.mul(red_h, red_s))

    def to_affine_variety(self) -> Any:
        r"""Bridge this 1D signal model into `algebrax.variety.AffineVariety`.

        Requires an exact `Field` coefficient carrier (excluding `float`/`complex` fields).
        """
        coeff_ring = self.ring.coeff_ring
        if not isinstance(coeff_ring, Field):
            raise TypeError(
                f'to_affine_variety requires a Field coefficient carrier, got {type(coeff_ring).__name__}.'
            )
        from algebrax.variety.affine import AffineVariety

        mpoly_ring: MultivariatePolynomialAlgebra[V] = MultivariatePolynomialAlgebra(
            coeff_ring,
            n_vars=1,
            order='lex',
        )
        lifted: dict[tuple[int, ...], V] = {(deg,): coeff for deg, coeff in self.ideal.modulus.items()}
        return AffineVariety(mpoly_ring, [lifted])

    def _repr_latex_(self) -> str:
        """Return LaTeX representation of the algebraic signal model."""
        ideal_inner = self.ideal._repr_latex_().strip('$')
        return rf'$$\mathcal{{A}} = R[x] / {ideal_inner}, \quad \dim = {self.ideal.degree}$$'


def dct(
    signal: SparseVector[int, int | float | Fraction],
    n: int | None = None,
    *,
    tol: float = 1e-12,
    max_n: int = 100_000,
) -> dict[int, float]:
    r"""Compute the orthonormal Type-II Discrete Cosine Transform (DCT-II) in $O(N \cdot \mathrm{nnz})$.

    $$X[k] = \alpha_k \sum_{j=0}^{N-1} x[j]\,\cos\!\left(\frac{\pi}{N}\left(j + \tfrac{1}{2}\right)k\right),
    \quad \alpha_0 = \sqrt{\frac{1}{N}}, \quad \alpha_k = \sqrt{\frac{2}{N}}\;(k > 0).$$

    Matches ``scipy.fft.dct(x, type=2, norm='ortho')`` on sparse mappings. Always pass an
    explicit ``n`` to both :func:`dct` and :func:`idct` for lossless round-trips (sparse
    trailing zeros are pruned and otherwise reduce inferred ``n``).
    """
    _validate_tol(tol)
    length, items = _validate_real_sparse_signal(signal, n, 'signal', max_n)
    if length == 0 or not items:
        return {}

    scale_0 = math.sqrt(1.0 / length)
    scale_k = math.sqrt(2.0 / length)
    pi_over_n = math.pi / length
    cos_fn = math.cos

    result: dict[int, float] = {}
    dc = scale_0 * sum(v for _, v in items)
    if abs(dc) > tol:
        result[0] = dc

    for k in range(1, length):
        k_factor = pi_over_n * k
        acc = 0.0
        for j, v in items:
            acc += v * cos_fn(k_factor * (j + 0.5))
        val = scale_k * acc
        if abs(val) > tol:
            result[k] = val
    return result


def idct(
    spectrum: SparseVector[int, int | float | Fraction],
    n: int | None = None,
    *,
    tol: float = 1e-12,
    max_n: int = 100_000,
) -> dict[int, float]:
    r"""Compute the orthonormal Inverse Discrete Cosine Transform (DCT-III) in $O(N \cdot \mathrm{nnz})$.

    $$x[j] = \sum_{k=0}^{N-1} \alpha_k X[k]\,\cos\!\left(\frac{\pi}{N}\left(j + \tfrac{1}{2}\right)k\right),
    \quad \alpha_0 = \sqrt{\frac{1}{N}}, \quad \alpha_k = \sqrt{\frac{2}{N}}\;(k > 0).$$

    Exact inverse of :func:`dct` matching ``scipy.fft.idct(X, type=2, norm='ortho')``.
    Always pass explicit ``n`` matching the forward transform for lossless sparse round-trips.
    """
    _validate_tol(tol)
    length, items = _validate_real_sparse_signal(spectrum, n, 'spectrum', max_n)
    if length == 0 or not items:
        return {}

    scale_0 = math.sqrt(1.0 / length)
    scale_k = math.sqrt(2.0 / length)
    pi_over_n = math.pi / length
    cos_fn = math.cos

    dc_term = 0.0
    ac_items: list[tuple[int, float]] = []
    for k, v in items:
        if k == 0:
            dc_term = v * scale_0
        else:
            ac_items.append((k, v * scale_k))

    result: dict[int, float] = {}
    for j in range(length):
        j_factor = pi_over_n * (j + 0.5)
        acc = dc_term
        for k, sv in ac_items:
            acc += sv * cos_fn(j_factor * k)
        if abs(acc) > tol:
            result[j] = acc
    return result


__all__ = [
    'AlgebraicSignalModel',
    'dct',
    'idct',
]
