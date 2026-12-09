r"""
Harmonic Analysis & Non-Abelian Peter-Weyl Law Verification Oracles.

Verifies representation unitarity and the full Peter-Weyl / Plancherel duality axioms
over finite groups:
- Burnside dimension sum: $\sum_{\lambda \in \widehat{G}} d_\lambda^2 = |G|$
- Irrep unitarity: $\rho_\lambda(g)^\dagger \rho_\lambda(g) = I_{d_\lambda}$ for all $g \in G$
- Exact Peter-Weyl inversion on both test signals
- Convolution homomorphism against `MonoidAlgebra(StandardField(complex, tol=...), ...).mul`
  with `key_op=group.mul` and `zero_key=group.identity`
- Plancherel energy preservation (on both signals) and sesquilinear inner-product isometry
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Mapping
from typing import Any, TypeVar

from algebrax.algebra._field import StandardField
from algebrax.algebra._monoid_algebra import MonoidAlgebra
from algebrax.group.finite import FiniteGroup
from algebrax.harmonic._group import (
    Scalar,
    group_fourier_transform,
    group_spectral_convolve,
    inverse_group_fourier_transform,
    plancherel_energy,
    plancherel_inner_product,
)
from algebrax.rep.group import GroupRepresentation, _validate_tol, is_unitary_representation
from algebrax.typing import SparseVector
from algebrax.verification._common import _require_samples, semiring_elements_equal

G = TypeVar('G', bound=Hashable)
IrrepId = TypeVar('IrrepId')

__all__ = [
    'verify_peter_weyl_laws',
    'verify_representation_unitarity',
]


def _signals_equal(
    lhs: Mapping[G, Scalar],
    rhs: Mapping[G, Scalar],
    tol: float,
) -> bool:
    keys = set(lhs.keys()) | set(rhs.keys())
    return all(
        semiring_elements_equal(complex(lhs.get(k, 0.0)), complex(rhs.get(k, 0.0)), tol)
        for k in keys
    )


def verify_representation_unitarity(
    rep: GroupRepresentation[Any, G],
    group: FiniteGroup[G],
    *,
    tol: float = 1e-9,
) -> bool:
    r"""Verify that $\rho(g)^\dagger \rho(g) = I_d$ for every $g \in G$ within ``tol``.

    Enforces non-vacuity via `_require_samples(group.elements, min_count=1)`.

    Args:
        rep: Group representation to verify.
        group: Finite group $G$.
        tol: Non-negative absolute tolerance (default ``1e-9``).

    Returns:
        ``True`` if ``rep`` is unitary over ``group`` within ``tol``, else ``False``.

    Raises:
        TypeError: If ``tol`` is not a real number (or is a ``bool``), or ``rep.dimension`` is not an ``int``.
        ValueError: If ``group`` is empty, ``tol`` is negative/non-finite, or ``rep.dimension < 0``.
    """
    _validate_tol(tol)
    _require_samples(group.elements, min_count=1)
    return is_unitary_representation(rep, group, tol=tol)


def _validate_signal_precondition(signal: SparseVector[G, Scalar], name: str) -> dict[G, complex]:
    _require_samples(signal.keys(), min_count=1)
    out: dict[G, complex] = {}
    for g, v in signal.items():
        if isinstance(v, bool) or not isinstance(v, (int, float, complex)):
            raise TypeError(f'{name}[{g!r}] must be a numeric scalar, got {v!r}.')
        vc = complex(v)
        if not (math.isfinite(vc.real) and math.isfinite(vc.imag)):
            raise ValueError(f'{name}[{g!r}] must be finite, got {v!r}.')
        out[g] = vc
    return out


def verify_peter_weyl_laws(
    signal_a: SparseVector[G, Scalar],
    signal_b: SparseVector[G, Scalar],
    group: FiniteGroup[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify the complete Peter-Weyl and Plancherel duality laws for a finite group and irrep family.

    Evaluates each axiom independently (never short-circuiting) with non-vacuous sample guards
    and NaN-safe numeric predicates. Broken or non-finite representations return ``False`` for
    affected axioms rather than raising mid-verification.

    Args:
        signal_a: Non-empty first test signal $a \in \mathbb{C}[G]$.
        signal_b: Non-empty second test signal $b \in \mathbb{C}[G]$.
        group: Finite group $G$.
        irreps: Complete non-empty family of irreducible representations $\widehat{G}$.
        tol: Non-negative tolerance for numerical comparisons (default ``1e-9``).

    Returns:
        Dictionary mapping each axiom name to a boolean verdict:
        - ``'burnside_dimension_sum'``: $\sum_\lambda d_\lambda^2 = |G|$ with all $d_\lambda > 0$
        - ``'irreps_unitary'``: all irreps satisfy $\rho_\lambda(g)^\dagger \rho_\lambda(g) = I_{d_\lambda}$
        - ``'inversion_a'``: $\mathcal{F}_G^{-1}(\mathcal{F}_G(a)) = a$
        - ``'inversion_b'``: $\mathcal{F}_G^{-1}(\mathcal{F}_G(b)) = b$
        - ``'convolution_homomorphism'``: spectral convolution matches `MonoidAlgebra.mul(a, b)`
        - ``'plancherel_energy_a'``: $\sum_g |a(g)|^2 = \mathrm{plancherel\_energy}(\hat{a})$
        - ``'plancherel_energy_b'``: $\sum_g |b(g)|^2 = \mathrm{plancherel\_energy}(\hat{b})$
        - ``'plancherel_inner_product'``:
          $\sum_g a(g)\overline{b(g)} = \mathrm{plancherel\_inner\_product}(\hat{a}, \hat{b})$

    Raises:
        TypeError: If ``tol`` or signal entries have invalid types.
        ValueError: If ``group``, ``irreps``, ``signal_a``, or ``signal_b`` is empty,
            or ``tol`` / signal entries are non-finite.
    """
    _validate_tol(tol)
    elems = _require_samples(group.elements, min_count=1)
    _require_samples(irreps.keys(), min_count=1)
    a_complex = _validate_signal_precondition(signal_a, 'signal_a')
    b_complex = _validate_signal_precondition(signal_b, 'signal_b')

    order = len(elems)
    prune_tol = min(tol, 1e-12)

    dims_valid = all(
        isinstance(rho.dimension, int) and not isinstance(rho.dimension, bool) and rho.dimension > 0
        for rho in irreps.values()
    )
    burnside_ok = dims_valid and sum(rho.dimension**2 for rho in irreps.values()) == order

    try:
        unitary_ok = dims_valid and all(is_unitary_representation(rho, group, tol=tol) for rho in irreps.values())
    except (TypeError, ValueError):
        unitary_ok = False

    hat_a = None
    hat_b = None
    try:
        hat_a = group_fourier_transform(a_complex, irreps, tol=prune_tol)
    except (TypeError, ValueError):
        hat_a = None

    try:
        hat_b = group_fourier_transform(b_complex, irreps, tol=prune_tol)
    except (TypeError, ValueError):
        hat_b = None

    inversion_a_ok = False
    if hat_a is not None:
        try:
            rec_a = inverse_group_fourier_transform(hat_a, group, irreps, tol=prune_tol)
            inversion_a_ok = _signals_equal(a_complex, rec_a, tol)
        except (TypeError, ValueError):
            inversion_a_ok = False

    inversion_b_ok = False
    if hat_b is not None:
        try:
            rec_b = inverse_group_fourier_transform(hat_b, group, irreps, tol=prune_tol)
            inversion_b_ok = _signals_equal(b_complex, rec_b, tol)
        except (TypeError, ValueError):
            inversion_b_ok = False

    convolution_ok = False
    try:
        spec_conv = group_spectral_convolve(a_complex, b_complex, group, irreps, tol=prune_tol)
        group_algebra: MonoidAlgebra[G, complex] = MonoidAlgebra(
            StandardField(complex, tol=prune_tol),
            key_op=group.mul,
            zero_key=group.identity,
        )
        direct_conv = group_algebra.mul(a_complex, b_complex)
        convolution_ok = _signals_equal(spec_conv, direct_conv, tol)
    except (TypeError, ValueError):
        convolution_ok = False

    plancherel_energy_a_ok = False
    if hat_a is not None:
        try:
            spatial_energy_a = sum(abs(v) ** 2 for v in a_complex.values())
            spectral_energy_a = plancherel_energy(hat_a, order, irreps)
            plancherel_energy_a_ok = semiring_elements_equal(spatial_energy_a, spectral_energy_a, tol)
        except (TypeError, ValueError):
            plancherel_energy_a_ok = False

    plancherel_energy_b_ok = False
    if hat_b is not None:
        try:
            spatial_energy_b = sum(abs(v) ** 2 for v in b_complex.values())
            spectral_energy_b = plancherel_energy(hat_b, order, irreps)
            plancherel_energy_b_ok = semiring_elements_equal(spatial_energy_b, spectral_energy_b, tol)
        except (TypeError, ValueError):
            plancherel_energy_b_ok = False

    plancherel_inner_ok = False
    if hat_a is not None and hat_b is not None:
        try:
            common_keys = set(a_complex.keys()) & set(b_complex.keys())
            spatial_inner = sum(a_complex[g] * b_complex[g].conjugate() for g in common_keys)
            spectral_inner = plancherel_inner_product(hat_a, hat_b, order, irreps)
            plancherel_inner_ok = semiring_elements_equal(spatial_inner, spectral_inner, tol)
        except (TypeError, ValueError):
            plancherel_inner_ok = False

    return {
        'burnside_dimension_sum': burnside_ok,
        'irreps_unitary': unitary_ok,
        'inversion_a': inversion_a_ok,
        'inversion_b': inversion_b_ok,
        'convolution_homomorphism': convolution_ok,
        'plancherel_energy_a': plancherel_energy_a_ok,
        'plancherel_energy_b': plancherel_energy_b_ok,
        'plancherel_inner_product': plancherel_inner_ok,
    }
