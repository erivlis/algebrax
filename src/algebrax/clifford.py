"""
Clifford Geometric Algebra Cl(p, q, r), Generalized & Quantum Clifford Algebras, and Multivector Rotors.

Summary:
    3D & Spacetime Geometric Rotations — rotates vectors using multivector rotors
    without matrix conversions or gimbal lock.

This module provides multivector geometric product AB = A . B + A ^ B over Clifford blade keys,
generalized clock-and-shift algebras, braided quantum Clifford algebras, spatial/spacetime
rotor transformations (`rotor_rotation`), and relativistic Minkowski boosts (`lorentz_boost`).
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Iterable, Mapping
from typing import Any, TypeVar

from algebrax.algebra._monoid_algebra import QuotientMonoidAlgebra
from algebrax.algebra._ring import Ring
from algebrax.semiring.arithmetic import StandardSemiring
from algebrax.typing import SparseVector

V = TypeVar('V')

__all__ = [
    'CliffordAlgebra',
    'GeneralizedCliffordAlgebra',
    'QuantumCliffordAlgebra',
    'exterior_wedge',
    'gca_product',
    'geometric_product',
    'interior_contraction',
    'lorentz_boost',
    'quantum_clifford_product',
    'rotor_rotation',
]


def _clifford_blade_mul(
    k1: tuple[int, ...], k2: tuple[int, ...], p: int = 3, q: int = 0, r: int = 0
) -> list[tuple[tuple[int, ...], float]]:
    """
    Canonical blade reduction for Clifford Algebra Cl(p, q, r) using 1-based generator indices.
    e_i^2 = +1 (1 <= i <= p), -1 (p < i <= p+q), 0 (p+q < i <= p+q+r).
    """
    dim = p + q + r
    combined = list(k1 + k2)
    for idx in combined:
        if idx < 1 or idx > dim:
            raise ValueError(
                f'Generator index {idx} out of range for Clifford algebra Cl({p}, {q}, {r}) '
                f'with 1-based indices 1..{dim}.'
            )
    n = len(combined)
    sign = 1.0

    # Insertion sort to count inversions (sign flips)
    for i in range(n):
        for j in range(i + 1, n):
            if combined[i] > combined[j]:
                combined[i], combined[j] = combined[j], combined[i]
                sign = -sign

    # Reduce adjacent pairs (e_i * e_i)
    canonical: list[int] = []
    i = 0
    while i < len(combined):
        if i + 1 < len(combined) and combined[i] == combined[i + 1]:
            idx = combined[i]
            if idx <= p:
                sign *= 1.0
            elif idx <= p + q:
                sign *= -1.0
            else:
                return []  # e_k^2 = 0 degenerate generator
            i += 2
        else:
            canonical.append(combined[i])
            i += 1

    return [(tuple(canonical), sign)]


class CliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], float]):
    r"""The Clifford Geometric Algebra $\mathcal{C}\ell(p, q, r)$ over $\mathbb{R}$.

    Algebraic Signature:
        $\langle \mathcal{C}\ell(p, q, r), +, \wedge_{\mathcal{C}\ell}, \emptyset, \{(): 1.0\} \rangle$

    Carrier:
        `dict[tuple[int, ...], float]` (Sparse multivectors mapping sorted basis blades to real coefficients).

    Operations:
        - Addition ($+$): Elementwise multivector addition.
        - Multiplication ($\wedge_{\mathcal{C}\ell}$): Geometric product with basis blade reduction $e_i^2 = +1, -1, 0$.
        - Negation ($-a$): Blade-wise sign flip.
        - Subtraction ($a - b$): Direct elementwise difference with zero-cleaning.
        - Scalar Multiplication ($r \cdot m$): Real scalar scaling.
        - Zero Element ($\mathbb{0}$): `{}` (empty multivector).
        - One Element ($\mathbb{1}$): `{(): 1.0}` (scalar unit blade).

    Properties:
        Associative, non-commutative graded geometric algebra, distributive, satisfies Ring and Algebra protocols.

    Applications:
        Rotations and reflections, computer vision, robotics, relativistic physics.
    """

    def __init__(self, p: int = 3, q: int = 0, r: int = 0):
        self.p = p
        self.q = q
        self.r = r
        super().__init__(
            coeff_semiring=StandardSemiring[float](),
            key_op=self._key_op,
            zero_key=(),
            quotient_fn=self._quotient_fn,
        )

    @staticmethod
    def _key_op(k1: tuple[int, ...], k2: tuple[int, ...]) -> tuple[int, ...]:
        return k1 + k2

    def _quotient_fn(self, key: tuple[int, ...], coeff: float) -> Iterable[tuple[tuple[int, ...], float]]:
        reds = _clifford_blade_mul(key, (), p=self.p, q=self.q, r=self.r)
        return [(k, c * coeff) for k, c in reds]

    def neg(self, a: SparseVector[tuple[int, ...], float]) -> SparseVector[tuple[int, ...], float]:
        """Additive inverse of a multivector with zero-cleaning."""
        return {k: -v for k, v in a.items() if abs(v) > 1e-14}

    def sub(
        self,
        a: SparseVector[tuple[int, ...], float],
        b: SparseVector[tuple[int, ...], float],
    ) -> SparseVector[tuple[int, ...], float]:
        """Direct elementwise difference: a - b."""
        result = dict(a)
        for k, v in b.items():
            diff = result.get(k, 0.0) - v
            if abs(diff) > 1e-14:
                result[k] = diff
            elif k in result:
                del result[k]
        return result

    def smul(self, r: float, m: SparseVector[tuple[int, ...], float]) -> SparseVector[tuple[int, ...], float]:
        """Scalar multiplication: r * m."""
        if abs(r) <= 1e-14:
            return {}
        return {k: r * v for k, v in m.items() if abs(r * v) > 1e-14}

    def _validate_generator_index(self, idx: int) -> None:
        dim = self.p + self.q + self.r
        if idx < 1 or idx > dim:
            raise ValueError(
                f'Generator index {idx} out of range for Clifford algebra Cl({self.p}, {self.q}, {self.r}) '
                f'with 1-based indices 1..{dim}.'
            )

    def _validate_mv_bounds(self, mv: SparseVector[tuple[int, ...], float]) -> None:
        for blade in mv:
            for gen_idx in blade:
                self._validate_generator_index(gen_idx)

    def exterior_wedge(
        self,
        idx: int,
        mv: SparseVector[tuple[int, ...], float],
    ) -> SparseVector[tuple[int, ...], float]:
        r"""Left exterior multiplication $L_{\text{idx}}(m) = e_{\text{idx}} \wedge m$ on 1-based blades."""
        self._validate_generator_index(idx)
        self._validate_mv_bounds(mv)
        return exterior_wedge(idx, mv)

    def interior_contraction(
        self,
        idx: int,
        mv: SparseVector[tuple[int, ...], float],
    ) -> SparseVector[tuple[int, ...], float]:
        r"""Signed left interior contraction $D_{\text{idx}}(m) = \iota_{e_{\text{idx}}^*}(m)$ on 1-based blades."""
        self._validate_generator_index(idx)
        self._validate_mv_bounds(mv)
        return interior_contraction(idx, mv)


def _gca_blade_mul(
    k1: tuple[int, ...],
    k2: tuple[int, ...],
    n_order: int = 3,
    num_generators: int = 2,
    signatures: tuple[complex, ...] | None = None,
) -> list[tuple[tuple[int, ...], complex]]:
    """
    Canonical basis reduction for Generalized Clifford Algebra C_n^(m).
    Generators satisfy:
        e_j * e_k = omega * e_k * e_j  (for j < k, omega = exp(2*pi*i / n))
        e_j^n = alpha_j * 1  (default alpha_j = 1.0)
    Keys are non-negative integer exponent tuples (k_1, ..., k_m) with 0 <= k_j < n.
    """
    m = num_generators
    sigs = tuple([1.0 + 0j] * m) if signatures is None else signatures
    k1_pad = tuple(k1) + (0,) * max(0, m - len(k1))
    k2_pad = tuple(k2) + (0,) * max(0, m - len(k2))

    phase_exp = 0
    scalar_mult = 1.0 + 0j
    res_k: list[int] = []

    for j in range(m):
        for k in range(j + 1, m):
            phase_exp = (phase_exp - k1_pad[k] * k2_pad[j]) % n_order

    for j in range(m):
        tot = k1_pad[j] + k2_pad[j]
        res_k.append(tot % n_order)
        if tot >= n_order:
            scalar_mult *= sigs[j] ** (tot // n_order)

    omega = cmath.exp(2j * cmath.pi / n_order)
    phase_factor = (omega**phase_exp) * scalar_mult
    return [(tuple(res_k), phase_factor)]


class GeneralizedCliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], complex]):
    r"""The Generalized Clifford Algebra $C_n^{(m)}$ Semiring (Clock-and-Shift Algebra).

    Algebraic Signature:
        $\langle C_n^{(m)}, +, \ast_{\mathrm{GCA}}, \emptyset, \{(0, \dots, 0): 1+0j\} \rangle$

    Carrier:
        `dict[tuple[int, ...], complex]` (Sparse map from exponent $m$-tuples in $\mathbb{Z}_n^m$ to complex values).

    Operations:
        - Addition ($+$): Elementwise complex multivector addition.
        - Multiplication ($\ast_{\mathrm{GCA}}$): Braiding $e_j e_k = \omega e_k e_j$ ($\omega = e^{2\pi i/n}$),
          $e_j^n = \alpha_j \mathbf{1}$.
        - Zero Element ($\mathbb{0}$): `{}` (empty mapping).
        - One Element ($\mathbb{1}$): `{(0, ..., 0): 1+0j}`.

    Properties:
        Associative, non-commutative, $\mathbb{Z}_n$-graded quotient algebra.

    Applications:
        Higher-order Weyl-Heisenberg groups, parafermion zero modes, quantum error correction over qudits.
    """

    def __init__(
        self,
        n_order: int = 3,
        num_generators: int = 2,
        signatures: tuple[complex, ...] | None = None,
    ):
        self.n_order = n_order
        self.num_generators = num_generators
        self.signatures = signatures
        super().__init__(
            coeff_semiring=StandardSemiring[complex](),
            key_op=self._key_op,
            zero_key=tuple([0] * num_generators),
            quotient_fn=self._quotient_fn,
        )

    def _key_op(self, k1: tuple[int, ...], k2: tuple[int, ...]) -> tuple[int, ...]:
        k1_p = tuple(k1) + (0,) * max(0, self.num_generators - len(k1))
        k2_p = tuple(k2) + (0,) * max(0, self.num_generators - len(k2))
        return k1_p + k2_p

    def _quotient_fn(self, key: tuple[int, ...], coeff: complex) -> Iterable[tuple[tuple[int, ...], complex]]:
        k1 = key[: self.num_generators]
        k2 = key[self.num_generators :]
        reds = _gca_blade_mul(
            k1, k2, n_order=self.n_order, num_generators=self.num_generators, signatures=self.signatures
        )
        return [(k, c * coeff) for k, c in reds]


def _quantum_clifford_blade_mul(
    k1: tuple[int, ...],
    k2: tuple[int, ...],
    q: complex = 1.0 + 0j,
    num_generators: int = 2,
    signatures: tuple[complex, ...] | None = None,
) -> list[tuple[tuple[int, ...], complex]]:
    """
    Canonical basis reduction for q-Deformed Quantum Clifford Algebra Cl_q(m).
    Generators satisfy:
        e_j * e_k = -q * e_k * e_j  (for j < k)
        e_j^2 = alpha_j * 1  (default alpha_j = 1.0)
    Keys are binary index tuples (k_1, ..., k_m) with k_j in {0, 1}.
    """
    m = num_generators
    sigs = tuple([1.0 + 0j] * m) if signatures is None else signatures
    k1_pad = tuple(k1) + (0,) * max(0, m - len(k1))
    k2_pad = tuple(k2) + (0,) * max(0, m - len(k2))

    inversions = 0
    scalar_mult = 1.0 + 0j
    res_k: list[int] = []

    for j in range(m):
        for k in range(j + 1, m):
            inversions += k1_pad[k] * k2_pad[j]

    for j in range(m):
        tot = k1_pad[j] + k2_pad[j]
        res_k.append(tot % 2)
        if tot >= 2:
            scalar_mult *= sigs[j] ** (tot // 2)

    phase_factor = ((-q) ** inversions) * scalar_mult
    return [(tuple(res_k), phase_factor)]


class QuantumCliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], complex]):
    r"""The $q$-Deformed Quantum Clifford Algebra $\mathcal{C}\ell_q(m)$ Semiring.

    Algebraic Signature:
        $\langle \mathcal{C}\ell_q(m), +, \ast_q, \emptyset, \{(0, \dots, 0): 1+0j\} \rangle$

    Carrier:
        `dict[tuple[int, ...], complex]` (Sparse map from binary multi-indices $\{0, 1\}^m$ to complex amplitudes).

    Operations:
        - Addition ($+$): Elementwise complex multivector addition.
        - Multiplication ($\ast_q$): Braided product with $e_j e_k = -q e_k e_j$ ($j < k$)
          and $e_j^2 = \alpha_j \mathbf{1}$.
        - Zero Element ($\mathbb{0}$): `{}` (empty multivector).
        - One Element ($\mathbb{1}$): `{(0, ..., 0): 1+0j}`.

    Properties:
        Braided, associative, recovers standard Clifford algebra when $q = 1$.

    Applications:
        Quantum groups, anyonic statistics, topological quantum computing.
    """

    def __init__(
        self,
        q: complex = 1.0 + 0j,
        num_generators: int = 2,
        signatures: tuple[complex, ...] | None = None,
    ):
        self.q = q
        self.num_generators = num_generators
        self.signatures = signatures
        super().__init__(
            coeff_semiring=StandardSemiring[complex](),
            key_op=self._key_op,
            zero_key=tuple([0] * num_generators),
            quotient_fn=self._quotient_fn,
        )

    def _key_op(self, k1: tuple[int, ...], k2: tuple[int, ...]) -> tuple[int, ...]:
        k1_p = tuple(k1) + (0,) * max(0, self.num_generators - len(k1))
        k2_p = tuple(k2) + (0,) * max(0, self.num_generators - len(k2))
        return k1_p + k2_p

    def _quotient_fn(self, key: tuple[int, ...], coeff: complex) -> Iterable[tuple[tuple[int, ...], complex]]:
        k1 = key[: self.num_generators]
        k2 = key[self.num_generators :]
        reds = _quantum_clifford_blade_mul(
            k1, k2, q=self.q, num_generators=self.num_generators, signatures=self.signatures
        )
        return [(k, c * coeff) for k, c in reds]


def gca_product(
    a: SparseVector[tuple[int, ...], complex],
    b: SparseVector[tuple[int, ...], complex],
    n_order: int = 3,
    num_generators: int = 2,
    signatures: tuple[complex, ...] | None = None,
) -> SparseVector[tuple[int, ...], complex]:
    """
    Compute the Generalized Clifford Algebra (GCA) product A * B.
    e_j * e_k = omega * e_k * e_j  (for j < k, omega = exp(2*pi*i / n)).

    Args:
        a: First GCA multivector.
        b: Second GCA multivector.
        n_order: Cyclic root-of-unity order n (default 3).
        num_generators: Number of generators m (default 2).
        signatures: Nilpotence signatures alpha_j where e_j^n = alpha_j * 1.

    Returns:
        The GCA product multivector.
    """
    gca = GeneralizedCliffordAlgebra(n_order=n_order, num_generators=num_generators, signatures=signatures)
    return gca.mul(a, b)


def quantum_clifford_product(
    a: SparseVector[tuple[int, ...], complex],
    b: SparseVector[tuple[int, ...], complex],
    q: complex = 1.0 + 0j,
    num_generators: int = 2,
    signatures: tuple[complex, ...] | None = None,
) -> SparseVector[tuple[int, ...], complex]:
    """
    Compute the q-Deformed Quantum Clifford product A * B.
    e_j * e_k = -q * e_k * e_j  (for j < k).

    Args:
        a: First quantum multivector.
        b: Second quantum multivector.
        q: Deformation parameter q (default 1.0 + 0j).
        num_generators: Number of generators m (default 2).
        signatures: Signature factors where e_j^2 = alpha_j * 1.

    Returns:
        The Quantum Clifford product multivector.
    """
    qc = QuantumCliffordAlgebra(q=q, num_generators=num_generators, signatures=signatures)
    return qc.mul(a, b)


def geometric_product(
    a: SparseVector[tuple[int, ...], float],
    b: SparseVector[tuple[int, ...], float],
    p: int = 3,
    q: int = 0,
    r: int = 0,
) -> SparseVector[tuple[int, ...], float]:
    """
    Compute the Clifford Geometric Product A * B over blade keys.

    Args:
        a: First multivector vector (mapping blade index tuples to float coefficients).
        b: Second multivector vector.
        p: Number of positive-signature basis vectors (default 3).
        q: Number of negative-signature basis vectors (default 0).
        r: Number of zero-signature basis vectors (default 0).

    Returns:
        The geometric product multivector.

    Example:
        >>> e1 = {(1,): 1.0}
        >>> e2 = {(2,): 1.0}
        >>> prod = geometric_product(e1, e2, p=3)
        >>> prod == {(1, 2): 1.0}
        True
    """
    cs = CliffordAlgebra(p=p, q=q, r=r)
    return cs.mul(a, b)


def _basis_square(idx: int, p: int, q: int, r: int) -> float:
    dim = p + q + r
    if idx < 1 or idx > dim:
        raise ValueError(
            f'Generator index {idx} out of range for Clifford algebra Cl({p}, {q}, {r}) '
            f'with 1-based indices 1..{dim}.'
        )
    if idx <= p:
        return 1.0
    if idx <= p + q:
        return -1.0
    return 0.0


def rotor_rotation(
    v: SparseVector[tuple[int, ...], float],
    bivector: tuple[int, int],
    angle_rad: float,
    p: int = 3,
    q: int = 0,
    r: int = 0,
) -> SparseVector[tuple[int, ...], float]:
    r"""Apply a signature-aware $\mathrm{Spin}(p, q, r)$ rotor transformation $v' = R v \tilde{R}$.

    Computes the exact bivector exponential $R = \exp(-\frac{\phi}{2} B)$ with $B = e_a \wedge e_b$
    and $\tilde{R} = \exp(+\frac{\phi}{2} B)$ according to the plane's signature $B^2 = -e_a^2 e_b^2$:

    - **Elliptic ($B^2 = -1$, same-sign axes)**:
      $R = \cos(\frac{\phi}{2}) - \sin(\frac{\phi}{2})\,B$ (Euclidean rotation).
    - **Hyperbolic ($B^2 = +1$, opposite-sign axes)**:
      $R = \cosh(\frac{\phi}{2}) - \sinh(\frac{\phi}{2})\,B$ (Lorentz / split-signature boost
      with rapidity $\phi$).
    - **Parabolic ($B^2 = 0$, at least one degenerate axis $e_k^2 = 0$)**:
      $R = 1 - \frac{\phi}{2}\,B$ (Galilean boost / PGA translation).

    Args:
        v: Vector or multivector to transform (using 1-based blade indices ``1..p+q+r``).
        bivector: Ordered pair ``(a, b)`` of distinct 1-based generator indices spanning the plane,
            e.g. ``(1, 2)`` for the $e_1 e_2$ plane. Reversing ``(b, a)`` flips orientation.
        angle_rad: Transformation parameter $\phi$ (angle in radians for elliptic planes, rapidity
            for hyperbolic planes, shear/translation parameter for parabolic planes).
        p: Number of positive-signature basis vectors ($e_i^2 = +1$).
        q: Number of negative-signature basis vectors ($e_i^2 = -1$).
        r: Number of degenerate basis vectors ($e_i^2 = 0$).

    Returns:
        Transformed vector/multivector $R v \tilde{R}$ preserving the quadratic form of $\mathcal{C}\ell(p, q, r)$.

    Raises:
        ValueError: If ``p``, ``q``, or ``r`` is negative/non-int, ``bivector`` is not a pair of
            distinct in-range 1-based generator indices, or ``angle_rad`` is non-finite/``bool``.

    Example:
        >>> import math
        >>> v = {(1,): 1.0}  # x-axis unit vector e_1
        >>> v_rot = rotor_rotation(v, bivector=(1, 2), angle_rad=math.pi / 2)
        >>> math.isclose(v_rot.get((2,), 0.0), 1.0, abs_tol=1e-6)
        True
    """
    for name, count in (('p', p), ('q', q), ('r', r)):
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f'Signature component {name} must be a non-negative integer, got {count!r}.')
    if (
        not isinstance(bivector, tuple)
        or len(bivector) != 2
        or any(isinstance(idx, bool) or not isinstance(idx, int) for idx in bivector)
    ):
        raise ValueError(f'bivector must be a 2-tuple of distinct 1-based generator indices, got {bivector!r}.')
    a, b = bivector
    if a == b:
        raise ValueError(f'bivector indices must be distinct to span a plane, got {bivector!r}.')
    if isinstance(angle_rad, bool) or not isinstance(angle_rad, (int, float)) or not math.isfinite(angle_rad):
        raise ValueError(f'angle_rad must be a finite real number, got {angle_rad!r}.')

    eta_a = _basis_square(a, p, q, r)
    eta_b = _basis_square(b, p, q, r)
    b_sq = -(eta_a * eta_b)

    sign = 1.0 if a < b else -1.0
    blade = (a, b) if a < b else (b, a)
    half_a = float(angle_rad) / 2.0

    if b_sq < 0.0:
        c = math.cos(half_a)
        s = math.sin(half_a) * sign
    elif b_sq > 0.0:
        c = math.cosh(half_a)
        s = math.sinh(half_a) * sign
    else:
        c = 1.0
        s = half_a * sign

    rotor_r: dict[tuple[int, ...], float] = {(): c}
    rotor_r_dag: dict[tuple[int, ...], float] = {(): c}
    if s != 0.0:
        rotor_r[blade] = -s
        rotor_r_dag[blade] = s

    cs = CliffordAlgebra(p=p, q=q, r=r)
    r_v = cs.mul(rotor_r, v)
    return cs.mul(r_v, rotor_r_dag)


def _validate_sorted_blade(blade: tuple[int, ...]) -> None:
    """Ensure exterior blade indices are strictly increasing integers."""
    for pos in range(len(blade) - 1):
        if blade[pos] >= blade[pos + 1]:
            raise ValueError(f'Exterior blade indices must be strictly increasing, got {blade!r}.')


def _is_ring_zero(val: Any, ring: Ring[Any] | None, tol: float) -> bool:
    """Check whether a scalar coefficient vanishes in `ring` or under numeric tolerance `tol`."""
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


def _signed_ring_term(val: Any, sign: int, ring: Ring[Any] | None) -> Any:
    """Apply +1 or -1 Koszul sign to `val` over `ring` (or native numeric negation)."""
    if ring is not None:
        coerced = ring.add(ring.zero, val)
        return coerced if sign > 0 else ring.neg(coerced)
    return val if sign > 0 else -val


def _accumulate_ring_blade(
    out: dict[tuple[int, ...], Any],
    blade: tuple[int, ...],
    term: Any,
    ring: Ring[Any] | None,
    tol: float,
) -> None:
    """Accumulate `term` into `out[blade]` and prune cancelling zeros."""
    comb = (ring.add(out[blade], term) if ring is not None else out[blade] + term) if blade in out else term
    if _is_ring_zero(comb, ring, tol):
        out.pop(blade, None)
    else:
        out[blade] = comb


def exterior_wedge(
    idx: int,
    multivector: Mapping[tuple[int, ...], V],
    *,
    ring: Ring[V] | None = None,
    tol: float = 1e-14,
) -> dict[tuple[int, ...], V]:
    r"""Compute left exterior wedge multiplication $L_{\text{idx}}(v) = e_{\text{idx}} \wedge v$.

    Algebraic Signature:
        $L_i(e_{j_1} \wedge \dots \wedge e_{j_b}) =
        \begin{cases}
        0 & \text{if } i \in \{j_1, \dots, j_b\}, \\
        (-1)^{\#\{a : j_a < i\}}\, e_{k_1} \wedge \dots \wedge e_{k_{b+1}} & \text{otherwise.}
        \end{cases}$

    Together with `interior_contraction`, $L_i$ and $D_j$ satisfy the canonical anticommutation
    relation (CAR) $D_j L_i + L_i D_j = \delta_{ij} I$ identically over $\mathbb{Z}$ and every
    unital ring `Ring[V]` regardless of characteristic.

    Args:
        idx: Integer generator index $i$.
        multivector: Mapping from strictly increasing blade tuples `tuple[int, ...]` to coefficients.
        ring: Optional `Ring[V]` instance (`ModularField(p)`, `StandardField(Fraction)`, etc.).
            Uses native Python arithmetic (`+`, `-`) when `None`.
        tol: Zero-cleaning threshold for `float` / `complex` scalars (default `1e-14`).

    Returns:
        Sparse multivector dictionary representing $e_{\text{idx}} \wedge \text{multivector}$.
    """
    out: dict[tuple[int, ...], Any] = {}
    for blade, coeff in multivector.items():
        _validate_sorted_blade(blade)
        if _is_ring_zero(coeff, ring, tol) or idx in blade:
            continue
        pos = sum(1 for x in blade if x < idx)
        sign = -1 if (pos % 2 == 1) else 1
        new_blade = (*blade[:pos], idx, *blade[pos:])
        term = _signed_ring_term(coeff, sign, ring)
        _accumulate_ring_blade(out, new_blade, term, ring, tol)
    return out


def interior_contraction(
    idx: int,
    multivector: Mapping[tuple[int, ...], V],
    *,
    ring: Ring[V] | None = None,
    tol: float = 1e-14,
) -> dict[tuple[int, ...], V]:
    r"""Compute signed left interior contraction $D_{\text{idx}}(v) = \iota_{e_{\text{idx}}^*}(v)$.

    Algebraic Signature:
        $D_j(e_{i_1} \wedge \dots \wedge e_{i_b}) = \sum_{a=1}^{b} (-1)^{a-1} \delta_{j, i_a}\,
        e_{i_1} \wedge \dots \wedge \widehat{e_{i_a}} \wedge \dots \wedge e_{i_b}$

    Satisfies $D_i D_j + D_j D_i = 0$ and the canonical anticommutation relation
    $D_j L_i + L_i D_j = \delta_{ij} I$ with `exterior_wedge` over every `Ring[V]`.

    Args:
        idx: Integer dual-generator index $j$.
        multivector: Mapping from strictly increasing blade tuples `tuple[int, ...]` to coefficients.
        ring: Optional `Ring[V]` instance (`ModularField(p)`, `StandardField(Fraction)`, etc.).
            Uses native Python arithmetic (`+`, `-`) when `None`.
        tol: Zero-cleaning threshold for `float` / `complex` scalars (default `1e-14`).

    Returns:
        Sparse multivector dictionary representing $\iota_{e_{\text{idx}}^*}(\text{multivector})$.
    """
    out: dict[tuple[int, ...], Any] = {}
    for blade, coeff in multivector.items():
        _validate_sorted_blade(blade)
        if _is_ring_zero(coeff, ring, tol) or idx not in blade:
            continue
        pos = blade.index(idx)
        sign = -1 if (pos % 2 == 1) else 1
        new_blade = (*blade[:pos], *blade[pos + 1 :])
        term = _signed_ring_term(coeff, sign, ring)
        _accumulate_ring_blade(out, new_blade, term, ring, tol)
    return out


def lorentz_boost(
    vector: SparseVector[int, float],
    beta: float,
    axis: int = 1,
) -> SparseVector[int, float]:
    """
    Apply a Lorentz boost to a Minkowski 4-vector (or D-vector).
    Assumes index 0 is time (t), and indices 1, 2, 3... are spatial.

    Args:
        vector: The input vector {0: t, 1: x, 2: y, ...}.
        beta: Velocity as a fraction of c (v/c), with |beta| < 1.
        axis: The spatial axis to boost along (integer >= 1, default 1 for x).

    Returns:
        The transformed vector.

    Raises:
        ValueError: If `axis < 1`, `axis` is not an integer, or `|beta| >= 1` / NaN.
    """
    if isinstance(axis, bool) or not isinstance(axis, int) or axis < 1:
        raise ValueError(f'Spatial boost axis must be an integer >= 1, got {axis!r}.')
    if isinstance(beta, bool) or not isinstance(beta, (int, float)) or math.isnan(beta) or abs(beta) >= 1:
        raise ValueError('Beta must be less than 1 (speed of light).')

    gamma = 1.0 / (1.0 - beta**2) ** 0.5

    t = vector.get(0, 0.0)
    x = vector.get(axis, 0.0)

    t_prime = gamma * (t - beta * x)
    x_prime = gamma * (x - beta * t)

    result = dict(vector)

    if not math.isclose(t_prime, 0, abs_tol=1e-9):
        result[0] = t_prime
    elif 0 in result:
        del result[0]

    if not math.isclose(x_prime, 0, abs_tol=1e-9):
        result[axis] = x_prime
    elif axis in result:
        del result[axis]

    return result
