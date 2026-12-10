r"""
Harmonic Analysis, Algebraic Signal Processing, NTT, and Boolean-Lattice Möbius Law Oracles.

Verifies:
- Representation unitarity and full Peter-Weyl / Plancherel duality over finite groups
- Exact cyclic and negacyclic Number-Theoretic Transform inversion and quotient-ring
  convolution homomorphism over prime finite fields $\mathbb{F}_p$
- Püschel-Moura algebraic signal model commutativity, associativity, and shift-matrix consistency
- Fast Boolean-lattice Zeta / Möbius inversion and join / meet convolution theorems
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Mapping
from typing import Any, TypeVar

from algebrax.algebra._field import ModularField, StandardField
from algebrax.algebra._ideals import PolynomialModulusIdeal
from algebrax.algebra._monoid_algebra import MonoidAlgebra
from algebrax.algebra._polynomial import CommPolynomialAlgebra
from algebrax.algebra._quotient import CommQuotientRing
from algebrax.algebra._ring import Ring
from algebrax.converters import make_zero_predicate
from algebrax.group.finite import FiniteGroup
from algebrax.harmonic._algebraic import AlgebraicSignalModel
from algebrax.harmonic._group import (
    Scalar,
    group_fourier_transform,
    group_spectral_convolve,
    inverse_group_fourier_transform,
    plancherel_energy,
    plancherel_inner_product,
)
from algebrax.harmonic._mobius import (
    _validate_bitmask_key,
    _validate_bitmask_params,
    fast_mobius_transform,
    fast_zeta_transform,
    lattice_join_convolve,
    lattice_meet_convolve,
)
from algebrax.harmonic._ntt import (
    _validate_int_positive,
    find_primitive_root_of_unity,
    intt,
    ntt,
    ntt_convolve,
)
from algebrax.rep.group import GroupRepresentation, _validate_tol, is_unitary_representation
from algebrax.typing import SparseVector
from algebrax.verification._common import _require_samples, semiring_elements_equal

G = TypeVar('G', bound=Hashable)
IrrepId = TypeVar('IrrepId')
V = TypeVar('V')

__all__ = [
    'verify_algebraic_signal_laws',
    'verify_boolean_mobius_laws',
    'verify_ntt_laws',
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


def _canonicalize_mod_signal(
    signal: SparseVector[int, int],
    n: int,
    prime: int,
    name: str,
) -> dict[int, int]:
    out: dict[int, int] = {}
    for k, v in signal.items():
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f'{name} index must be an int in [0, {n}), got {k!r}.')
        if k < 0 or k >= n:
            raise ValueError(f'{name} index {k} out of range for transform size n={n}.')
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError(f'{name}[{k}] must be an int, got {type(v).__name__}.')
        vm = v % prime
        if vm != 0:
            out[k] = vm
    _require_samples(out.keys(), min_count=1)
    return out


def verify_ntt_laws(
    a: SparseVector[int, int],
    b: SparseVector[int, int],
    n: int,
    prime: int = 998244353,
    *,
    negacyclic: bool = False,
) -> dict[str, bool]:
    r"""Verify exact cyclic or negacyclic Number-Theoretic Transform laws over $\mathbb{F}_p$.

    Checks independently with exact integer equality (`==`):
    - ``'inversion_a'``: $\mathrm{INTT}(\mathrm{NTT}(a)) = a \pmod p$
    - ``'inversion_b'``: $\mathrm{INTT}(\mathrm{NTT}(b)) = b \pmod p$
    - ``'convolution_homomorphism'``: ``ntt_convolve(a, b, n, prime, negacyclic=negacyclic)``
      equals multiplication in $\mathbb{F}_p[x]/\langle x^n - 1 \rangle$ (or $\langle x^n + 1 \rangle$
      when ``negacyclic=True``) via `CommQuotientRing(CommPolynomialAlgebra(ModularField(prime)), ...)`.
    """
    _validate_int_positive(n, 'n')
    if not isinstance(negacyclic, bool):
        raise TypeError(f'negacyclic must be a bool, got {type(negacyclic).__name__}.')
    if isinstance(prime, bool) or not isinstance(prime, int):
        raise TypeError(f'prime must be an int, got {type(prime).__name__}.')
    field = ModularField(prime)
    a_mod = _canonicalize_mod_signal(a, n, prime, 'a')
    b_mod = _canonicalize_mod_signal(b, n, prime, 'b')

    root_order = 2 * n if negacyclic else n
    root = find_primitive_root_of_unity(prime, root_order)

    inversion_a_ok = False
    try:
        rec_a = intt(ntt(a, n, prime, root, negacyclic=negacyclic), n, prime, root, negacyclic=negacyclic)
        inversion_a_ok = rec_a == a_mod
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        inversion_a_ok = False

    inversion_b_ok = False
    try:
        rec_b = intt(ntt(b, n, prime, root, negacyclic=negacyclic), n, prime, root, negacyclic=negacyclic)
        inversion_b_ok = rec_b == b_mod
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        inversion_b_ok = False

    convolution_ok = False
    try:
        ntt_conv = ntt_convolve(a, b, n, prime, negacyclic=negacyclic)
        poly_ring = CommPolynomialAlgebra(field)
        modulus = {n: 1, 0: 1} if negacyclic else {n: 1, 0: prime - 1}
        quotient = CommQuotientRing(poly_ring, PolynomialModulusIdeal(field, modulus))
        direct_conv = quotient.mul(a_mod, b_mod)
        convolution_ok = ntt_conv == direct_conv
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        convolution_ok = False

    return {
        'inversion_a': inversion_a_ok,
        'inversion_b': inversion_b_ok,
        'convolution_homomorphism': convolution_ok,
    }


def _values_equal_in_ring(a: Any, b: Any, ring: Any, tol: float) -> bool:
    if isinstance(a, float) and math.isnan(a):
        return False
    if isinstance(b, float) and math.isnan(b):
        return False
    eq_fn = getattr(ring, 'eq', None) if ring is not None else None
    if callable(eq_fn):
        return bool(eq_fn(a, b))
    return semiring_elements_equal(a, b, tol)


def _sparse_values_equal(
    lhs: Mapping[int, V],
    rhs: Mapping[int, V],
    ring: Any,
    tol: float,
) -> bool:
    """Strict canonical sparse equality: identical pruned key sets and equal values."""
    if set(lhs.keys()) != set(rhs.keys()):
        return False
    is_zero = make_zero_predicate(ring) if ring is not None else (lambda v: v == 0)
    for k in lhs:
        lv = lhs[k]
        rv = rhs[k]
        if is_zero(lv) or is_zero(rv):
            return False
        if not _values_equal_in_ring(lv, rv, ring, tol):
            return False
    return True


def verify_algebraic_signal_laws(
    model: AlgebraicSignalModel[V],
    filter_a: Mapping[int, V],
    filter_b: Mapping[int, V],
    signal: Mapping[int, V],
    *,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify Püschel-Moura algebraic signal processing module laws on ``model``.

    Checks independently:
    - ``'filter_commutativity'``: $h_a \cdot (h_b \cdot s) = h_b \cdot (h_a \cdot s)$
    - ``'filter_associativity'``: $(h_a * h_b) \cdot s = h_a \cdot (h_b \cdot s)$
    - ``'shift_matrix_consistency'``: $M_x \cdot s = \mathrm{filter\_signal}(\{1: 1\}, s)$
    """
    _validate_tol(tol)
    if not isinstance(model, AlgebraicSignalModel):
        raise TypeError(f'model must be an AlgebraicSignalModel, got {type(model).__name__}.')

    # Validate caller inputs upfront and reject zero/ideal-reduced samples to prevent vacuous passes
    fa_canon = model.ideal.reduce(dict(filter_a) if isinstance(filter_a, Mapping) else filter_a)  # type: ignore[arg-type]
    fb_canon = model.ideal.reduce(dict(filter_b) if isinstance(filter_b, Mapping) else filter_b)  # type: ignore[arg-type]
    s_canon = model.ideal.reduce(dict(signal) if isinstance(signal, Mapping) else signal)  # type: ignore[arg-type]
    _require_samples(fa_canon.keys(), min_count=1)
    _require_samples(fb_canon.keys(), min_count=1)
    _require_samples(s_canon.keys(), min_count=1)

    coeff_ring = model.ring.coeff_ring
    zero = coeff_ring.zero
    is_zero = make_zero_predicate(coeff_ring)

    commutativity_ok = False
    try:
        ab_s = model.filter_signal(filter_a, model.filter_signal(filter_b, signal))
        ba_s = model.filter_signal(filter_b, model.filter_signal(filter_a, signal))
        commutativity_ok = _sparse_values_equal(ab_s, ba_s, coeff_ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        commutativity_ok = False

    associativity_ok = False
    try:
        ab_poly = model.filter_algebra.mul(fa_canon, fb_canon)
        lhs_assoc = model.filter_signal(ab_poly, signal)
        rhs_assoc = model.filter_signal(filter_a, model.filter_signal(filter_b, signal))
        associativity_ok = _sparse_values_equal(lhs_assoc, rhs_assoc, coeff_ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        associativity_ok = False

    shift_ok = False
    try:
        shift_mat = model.shift_matrix()
        mat_vec_res: dict[int, V] = {}
        for row, cols in shift_mat.items():
            acc = zero
            has_term = False
            for col, m_val in cols.items():
                if col in s_canon:
                    term = coeff_ring.mul(m_val, s_canon[col])
                    acc = coeff_ring.add(acc, term) if has_term else coeff_ring.add(zero, term)
                    has_term = True
            if has_term and not is_zero(acc):
                mat_vec_res[row] = acc
        poly_shift_res = model.filter_signal({1: coeff_ring.one}, signal)
        shift_ok = _sparse_values_equal(mat_vec_res, poly_shift_res, coeff_ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        shift_ok = False

    return {
        'filter_commutativity': commutativity_ok,
        'filter_associativity': associativity_ok,
        'shift_matrix_consistency': shift_ok,
    }


def _direct_boolean_zeta(
    f: Mapping[int, V],
    size: int,
    *,
    direction: str,
    ring: Ring[V] | None,
) -> dict[int, V]:
    if ring is None:
        out: dict[int, Any] = {}
        for s in range(size):
            acc: Any = 0
            has_term = False
            for a, fa_raw in f.items():
                if (a & s) == a if direction == 'down' else (a & s) == s:
                    fa_val: Any = fa_raw
                    acc = acc + fa_val if has_term else fa_val
                    has_term = True
            if has_term and acc != 0:
                out[s] = acc
        return out

    is_zero = make_zero_predicate(ring)
    add_fn = ring.add
    zero = ring.zero
    rout: dict[int, V] = {}
    for s in range(size):
        racc: V = zero
        has_term = False
        for a, fa in f.items():
            if (a & s) == a if direction == 'down' else (a & s) == s:
                racc = add_fn(racc, fa) if has_term else add_fn(zero, fa)
                has_term = True
        if has_term and not is_zero(racc):
            rout[s] = racc
    return rout


def _direct_boolean_convolve(
    f: Mapping[int, V],
    g: Mapping[int, V],
    *,
    op: str,
    ring: Ring[V] | None,
) -> dict[int, V]:
    if ring is None:
        acc: dict[int, Any] = {}
        for a, fa_raw in f.items():
            fa_val: Any = fa_raw
            for b, gb_raw in g.items():
                gb_val: Any = gb_raw
                target = (a | b) if op == 'join' else (a & b)
                prod = fa_val * gb_val
                acc[target] = acc[target] + prod if target in acc else prod
        return {k: v for k, v in acc.items() if v != 0}

    is_zero = make_zero_predicate(ring)
    add_fn = ring.add
    zero = ring.zero
    racc: dict[int, V] = {}
    for a, fa in f.items():
        for b, gb in g.items():
            target = (a | b) if op == 'join' else (a & b)
            prod = ring.mul(fa, gb)
            racc[target] = add_fn(racc[target], prod) if target in racc else add_fn(zero, prod)
    return {k: v for k, v in racc.items() if not is_zero(v)}


def verify_boolean_mobius_laws(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    *,
    ring: Ring[V] | None = None,
    tol: float = 1e-9,
    max_bits: int = 20,
) -> dict[str, bool]:
    r"""Verify downward/upward Fast Zeta/Möbius transforms and join/meet convolution theorems on $2^{[n]}$.

    Requires ``n_bits >= 1`` and non-zero canonical supports for both ``f`` and ``g`` so no law
    can pass vacuously. Checks independently:
    - ``'downward_zeta_exact'`` and ``'upward_zeta_exact'`` against direct subset/superset sums
    - ``'downward_inversion_f'`` and ``'downward_inversion_g'``
    - ``'upward_inversion_f'`` and ``'upward_inversion_g'``
    - ``'join_convolution_theorem'`` against direct $\sum_{A \cup B = S} f(A) g(B)$
    - ``'meet_convolution_theorem'`` against direct $\sum_{A \cap B = S} f(A) g(B)$
    """
    _validate_tol(tol)
    size = _validate_bitmask_params(n_bits, max_bits, 'down')
    if n_bits < 1:
        raise ValueError(f'verify_boolean_mobius_laws requires n_bits >= 1 to avoid vacuous passes, got {n_bits}.')
    if ring is not None and not isinstance(ring, Ring):
        raise TypeError(f'ring must satisfy Ring protocol, got {type(ring).__name__}.')

    for k, v in f.items():
        _validate_bitmask_key(k, size, 'f')
        if ring is None and isinstance(v, bool):
            raise TypeError(f'f[{k}] cannot be bool when ring is None.')
    for k, v in g.items():
        _validate_bitmask_key(k, size, 'g')
        if ring is None and isinstance(v, bool):
            raise TypeError(f'g[{k}] cannot be bool when ring is None.')

    if ring is None:
        f_canon: dict[int, Any] = {k: v for k, v in f.items() if v != 0}
        g_canon: dict[int, Any] = {k: v for k, v in g.items() if v != 0}
    else:
        is_zero = make_zero_predicate(ring)
        add_fn = ring.add
        zero = ring.zero
        f_canon = {k: c for k, v in f.items() if not is_zero(c := add_fn(zero, v))}
        g_canon = {k: c for k, v in g.items() if not is_zero(c := add_fn(zero, v))}

    _require_samples(f_canon.keys(), min_count=1)
    _require_samples(g_canon.keys(), min_count=1)

    down_zeta_ok = False
    try:
        zf_down = fast_zeta_transform(f, n_bits, direction='down', semiring=ring, max_bits=max_bits)
        direct_down = _direct_boolean_zeta(f_canon, size, direction='down', ring=ring)
        down_zeta_ok = _sparse_values_equal(zf_down, direct_down, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        down_zeta_ok = False

    up_zeta_ok = False
    try:
        zf_up = fast_zeta_transform(f, n_bits, direction='up', semiring=ring, max_bits=max_bits)
        direct_up = _direct_boolean_zeta(f_canon, size, direction='up', ring=ring)
        up_zeta_ok = _sparse_values_equal(zf_up, direct_up, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        up_zeta_ok = False

    down_f_ok = False
    try:
        rec = fast_mobius_transform(
            fast_zeta_transform(f, n_bits, direction='down', semiring=ring, max_bits=max_bits),
            n_bits,
            direction='down',
            ring=ring,
            max_bits=max_bits,
        )
        down_f_ok = _sparse_values_equal(rec, f_canon, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        down_f_ok = False

    down_g_ok = False
    try:
        rec = fast_mobius_transform(
            fast_zeta_transform(g, n_bits, direction='down', semiring=ring, max_bits=max_bits),
            n_bits,
            direction='down',
            ring=ring,
            max_bits=max_bits,
        )
        down_g_ok = _sparse_values_equal(rec, g_canon, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        down_g_ok = False

    up_f_ok = False
    try:
        rec = fast_mobius_transform(
            fast_zeta_transform(f, n_bits, direction='up', semiring=ring, max_bits=max_bits),
            n_bits,
            direction='up',
            ring=ring,
            max_bits=max_bits,
        )
        up_f_ok = _sparse_values_equal(rec, f_canon, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        up_f_ok = False

    up_g_ok = False
    try:
        rec = fast_mobius_transform(
            fast_zeta_transform(g, n_bits, direction='up', semiring=ring, max_bits=max_bits),
            n_bits,
            direction='up',
            ring=ring,
            max_bits=max_bits,
        )
        up_g_ok = _sparse_values_equal(rec, g_canon, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        up_g_ok = False

    join_ok = False
    try:
        fast_join = lattice_join_convolve(f, g, n_bits, ring=ring, max_bits=max_bits)
        direct_join = _direct_boolean_convolve(f_canon, g_canon, op='join', ring=ring)
        join_ok = _sparse_values_equal(fast_join, direct_join, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        join_ok = False

    meet_ok = False
    try:
        fast_meet = lattice_meet_convolve(f, g, n_bits, ring=ring, max_bits=max_bits)
        direct_meet = _direct_boolean_convolve(f_canon, g_canon, op='meet', ring=ring)
        meet_ok = _sparse_values_equal(fast_meet, direct_meet, ring, tol)
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        meet_ok = False

    return {
        'downward_zeta_exact': down_zeta_ok,
        'upward_zeta_exact': up_zeta_ok,
        'downward_inversion_f': down_f_ok,
        'downward_inversion_g': down_g_ok,
        'upward_inversion_f': up_f_ok,
        'upward_inversion_g': up_g_ok,
        'join_convolution_theorem': join_ok,
        'meet_convolution_theorem': meet_ok,
    }

