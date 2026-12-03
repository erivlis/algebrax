"""
Verification oracles for Strassen multipartite spectral-point laws and exterior CAR operators.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, TypeVar

from algebrax.algebra import Field, Ring
from algebrax.clifford import exterior_wedge, interior_contraction
from algebrax.tensor.multipartite import (
    diagonal_tensor,
    flattening_rank,
    party_direct_sum,
    party_kronecker,
)
from algebrax.verification._common import _float_equal, semiring_elements_equal

V = TypeVar('V')

__all__ = [
    'verify_exterior_car_laws',
    'verify_flattening_spectral_point_laws',
]


def _validate_proper_cut(row_axes: Iterable[int], arity: int) -> tuple[int, ...]:
    """Validate a proper non-empty bipartition subset of 0..arity-1."""
    axis_tuple = tuple(row_axes)
    seen: set[int] = set()
    for ax in axis_tuple:
        if ax < 0 or ax >= arity:
            raise ValueError(f'Party axis {ax} out of range for {arity}-party tensor (0..{arity - 1}).')
        if ax in seen:
            raise ValueError(f'Duplicate party axis {ax} in {axis_tuple}.')
        seen.add(ax)
    if len(axis_tuple) == 0 or len(axis_tuple) == arity:
        raise ValueError(
            f'Spectral-point cut row_axes must be a proper non-empty subset of 0..{arity - 1}, got {axis_tuple}.'
        )
    return axis_tuple


def verify_flattening_spectral_point_laws(
    tensor_a: Any,
    tensor_b: Any,
    row_axes: Iterable[int] | None = None,
    *,
    arity: int,
    field: Field[Any] | None = None,
    tol: float = 1e-9,
    functional: Callable[[Any], float] | None = None,
) -> dict[str, bool]:
    r"""Verify Strassen's asymptotic-spectrum homomorphism laws for a cut-rank or candidate functional.

    Algebraic Signature:
        $F(\mathbf{0}) = 0,\quad F(\Delta_J(1)) = 1,\quad F(\Delta_J(3)) = 3,$
        $F(A \oplus_J B) = F(A) + F(B),\quad F(A \otimes_J B) = F(A) \cdot F(B)$

    Args:
        tensor_a: First non-empty `arity`-party tensor sample.
        tensor_b: Second non-empty `arity`-party tensor sample.
        row_axes: Proper non-empty bipartition subset $A \subsetneq J$ ($1 \le |A| < \text{arity}$).
            Required when `functional` is `None`; optional when a custom `functional` is supplied.
        arity: Party count $|J| \ge 2$.
        field: Optional `Field[V]` used for exact `flattening_rank` and semiring arithmetic.
        tol: Comparison tolerance for floating-point functionals (default `1e-9`).
        functional: Optional custom tensor functional `Callable[[tensor], float]` to audit
            (e.g., to falsify non-additive candidate functionals); defaults to `flattening_rank`.

    Returns:
        Dictionary mapping each Strassen spectral-point law name to `bool`.
    """
    if arity < 2:
        raise ValueError(f'Spectral-point verification requires arity >= 2, got {arity}.')
    if len(tensor_a) == 0 or len(tensor_b) == 0:
        raise ValueError('Spectral-point verification requires non-empty tensor_a and tensor_b operands.')

    if functional is None:
        if row_axes is None:
            raise ValueError('row_axes is required when functional is None.')
        row_tuple = _validate_proper_cut(row_axes, arity)

        def _default_rank(t: Any) -> float:
            return float(flattening_rank(t, row_tuple, arity=arity, field=field, tol=tol))

        eval_fn: Callable[[Any], float] = _default_rank
    else:
        if row_axes is not None:
            _validate_proper_cut(row_axes, arity)
        eval_fn = functional

    sr = field if field is not None else None
    zero_t = diagonal_tensor(arity, 0, semiring=sr)
    unit_t = diagonal_tensor(arity, 1, semiring=sr)
    diag3_t = diagonal_tensor(arity, 3, semiring=sr)
    dsum_ab = party_direct_sum(tensor_a, tensor_b, arity=arity, semiring=sr)
    kron_ab = party_kronecker(tensor_a, tensor_b, arity=arity, semiring=sr)

    fa = float(eval_fn(tensor_a))
    fb = float(eval_fn(tensor_b))

    return {
        'zero_normalization': _float_equal(float(eval_fn(zero_t)), 0.0, tol),
        'unit_normalization': _float_equal(float(eval_fn(unit_t)), 1.0, tol),
        'diagonal_calibration': _float_equal(float(eval_fn(diag3_t)), 3.0, tol),
        'direct_sum_additivity': _float_equal(float(eval_fn(dsum_ab)), fa + fb, tol),
        'kronecker_multiplicativity': _float_equal(float(eval_fn(kron_ab)), fa * fb, tol),
    }


def _is_zero_coeff(val: Any, ring: Ring[Any] | None, tol: float) -> bool:
    """Check whether a multivector coefficient vanishes over `ring` or tolerance `tol`."""
    if ring is not None:
        pred = getattr(ring, 'is_zero', None)
        if callable(pred):
            return bool(pred(val))
        if isinstance(val, (float, complex)):
            return abs(val) <= tol
        return bool(val == ring.zero)
    if isinstance(val, (float, complex)):
        return abs(val) <= tol
    return bool(val == 0)


def _clean_multivector(
    mv: Mapping[tuple[int, ...], V],
    ring: Ring[V] | None,
    tol: float,
) -> dict[tuple[int, ...], V]:
    """Canonicalize a multivector over `ring` (or native arithmetic) and prune zeros."""
    out: dict[tuple[int, ...], Any] = {}
    for blade, coeff in mv.items():
        val = ring.add(ring.zero, coeff) if ring is not None else coeff
        if not _is_zero_coeff(val, ring, tol):
            out[blade] = val
    return out


def _add_multivectors(
    mv_a: Mapping[tuple[int, ...], V],
    mv_b: Mapping[tuple[int, ...], V],
    ring: Ring[V] | None,
    tol: float,
) -> dict[tuple[int, ...], V]:
    """Add two sparse multivectors over `ring` (or native arithmetic) with zero pruning."""
    out = _clean_multivector(mv_a, ring, tol)
    for blade, coeff in mv_b.items():
        val = ring.add(ring.zero, coeff) if ring is not None else coeff
        if _is_zero_coeff(val, ring, tol):
            continue
        comb = (ring.add(out[blade], val) if ring is not None else out[blade] + val) if blade in out else val
        if _is_zero_coeff(comb, ring, tol):
            out.pop(blade, None)
        else:
            out[blade] = comb
    return out


def verify_exterior_car_laws(
    generators: Sequence[int],
    samples: Sequence[Mapping[tuple[int, ...], V]],
    *,
    ring: Ring[V] | None = None,
    tol: float = 1e-9,
    wedge_fn: Callable[[int, Mapping[tuple[int, ...], V]], Mapping[tuple[int, ...], V]] | None = None,
    contraction_fn: Callable[[int, Mapping[tuple[int, ...], V]], Mapping[tuple[int, ...], V]] | None = None,
) -> dict[str, bool]:
    r"""Verify canonical anticommutation relations (CAR) for exterior wedge and contraction operators.

    Algebraic Signature:
        $L_i^2 = D_i^2 = 0,\quad L_i L_j + L_j L_i = D_i D_j + D_j D_i = 0,\quad D_j L_i + L_i D_j = \delta_{ij} I$

    Checks nilpotency ($L_i^2 = 0$, $D_i^2 = 0$) directly when $i = j$ so characteristic-2 rings
    (where $x + x = 0$ identically) cannot hide non-nilpotent operators.

    Args:
        generators: Non-empty sequence of generator indices to audit.
        samples: Non-empty sequence of sample multivectors (containing at least one non-zero sample).
        ring: Optional `Ring[V]` instance for coefficient arithmetic; uses native Python arithmetic if `None`.
        tol: Numerical tolerance for floating-point coefficient comparison (default `1e-9`).
        wedge_fn: Optional custom wedge operator `L_i` (defaults to `exterior_wedge`).
        contraction_fn: Optional custom contraction operator `D_j` (defaults to `interior_contraction`).

    Returns:
        Dictionary mapping `'wedge_anticommutation_and_nilpotency'`,
        `'contraction_anticommutation_and_nilpotency'`, and
        `'canonical_anticommutation_relation'` to `bool`.
    """
    if not generators:
        raise ValueError('CAR verification requires at least one generator index.')
    if not samples:
        raise ValueError('CAR verification requires at least one sample multivector.')

    cleaned_samples = [_clean_multivector(s, ring, tol) for s in samples]
    if not any(cleaned_samples):
        raise ValueError('CAR verification requires at least one non-zero sample multivector.')

    l_op = wedge_fn if wedge_fn is not None else (lambda idx, mv: exterior_wedge(idx, mv, ring=ring, tol=tol))
    d_op = (
        contraction_fn
        if contraction_fn is not None
        else (lambda idx, mv: interior_contraction(idx, mv, ring=ring, tol=tol))
    )

    wedge_ok = True
    contract_ok = True
    car_ok = True

    for i in generators:
        for j in generators:
            for raw_v, clean_v in zip(samples, cleaned_samples, strict=True):
                if i == j:
                    if _clean_multivector(l_op(i, l_op(i, raw_v)), ring, tol):
                        wedge_ok = False
                    if _clean_multivector(d_op(i, d_op(i, raw_v)), ring, tol):
                        contract_ok = False
                else:
                    if _add_multivectors(l_op(i, l_op(j, raw_v)), l_op(j, l_op(i, raw_v)), ring, tol):
                        wedge_ok = False
                    if _add_multivectors(d_op(i, d_op(j, raw_v)), d_op(j, d_op(i, raw_v)), ring, tol):
                        contract_ok = False

                dl_ld = _add_multivectors(d_op(j, l_op(i, raw_v)), l_op(i, d_op(j, raw_v)), ring, tol)
                expected = clean_v if i == j else {}
                if not semiring_elements_equal(dl_ld, expected, tol=tol):
                    car_ok = False

    return {
        'wedge_anticommutation_and_nilpotency': wedge_ok,
        'contraction_anticommutation_and_nilpotency': contract_ok,
        'canonical_anticommutation_relation': car_ok,
    }
