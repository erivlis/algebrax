r"""
Order-theoretic and lattice law verifiers: poset axioms, modularity, distributivity,
completeness, Birkhoff representation duality, and Rota Zeta/Möbius inversion.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from typing import Any, TypeVar

from algebrax.algebra._lattice import CompleteLattice, Lattice
from algebrax.algebra._ring import Ring
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._poset import FinitePoset, _is_ring_zero, _ring_int_scale
from algebrax.matrix.core import dot as matrix_dot
from algebrax.typing import SparseVector
from algebrax.verification._common import _require_samples, semiring_elements_equal
from algebrax.verification._magma_group import (
    verify_bounded_lattice_laws,
    verify_distributive_lattice_laws,
    verify_lattice_laws,
)

T = TypeVar('T')
V = TypeVar('V')


def _resolve_lattice_samples(
    lattice: Any,
    samples: Iterable[V] | None,
    min_count: int,
) -> list[V]:
    """Resolve explicit samples or default to a finite lattice's elements."""
    raw = lattice.elements if samples is None and hasattr(lattice, 'elements') else samples
    if raw is None:
        raise ValueError('samples must be provided for structures without an .elements attribute.')
    return _require_samples(raw, min_count=min_count)


def verify_poset_laws(
    poset: FinitePoset[T] | FiniteLattice[T],
    samples: Iterable[T] | None = None,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Verify partial-order axioms on a poset: reflexivity, antisymmetry, and transitivity."""
    raw = poset.elements if samples is None else samples
    elements = _require_samples(raw, min_count=min_count)
    leq = poset.leq

    reflexive = all(leq(a, a) for a in elements)
    antisymmetric = all((not (leq(a, b) and leq(b, a))) or (a == b) for a, b in itertools.product(elements, repeat=2))
    transitive = all((not (leq(a, b) and leq(b, c))) or leq(a, c) for a, b, c in itertools.product(elements, repeat=3))
    return {
        'reflexivity': reflexive,
        'antisymmetry': antisymmetric,
        'transitivity': transitive,
    }


def verify_modular_laws(
    lattice: Lattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify lattice laws plus Dedekind modularity: $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    res = verify_lattice_laws(lattice, elements, tol=tol, min_count=min_count)
    join = lattice.join
    meet = lattice.meet

    modular = True
    for a, b, c in itertools.product(elements, repeat=3):
        if semiring_elements_equal(join(a, c), c, tol):
            lhs = join(a, meet(b, c))
            rhs = meet(join(a, b), c)
            if not semiring_elements_equal(lhs, rhs, tol):
                modular = False
                break

    res['modularity'] = modular
    return res


def verify_distributive_laws(
    lattice: Lattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify lattice laws plus mutual distributivity of meet and join."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    return verify_distributive_lattice_laws(lattice, elements, tol=tol, min_count=min_count)  # type: ignore[arg-type]


def verify_complete_lattice_laws(
    lattice: CompleteLattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Verify bounded lattice laws plus empty and finite subset supremum/infimum consistency."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(lattice, elements, tol=tol, min_count=min_count)
    join = lattice.join
    meet = lattice.meet
    join_all = lattice.join_all
    meet_all = lattice.meet_all

    empty_join_ok = semiring_elements_equal(join_all(()), lattice.bot, tol)
    empty_meet_ok = semiring_elements_equal(meet_all(()), lattice.top, tol)

    subsets: list[tuple[V, ...]] = [(x,) for x in elements]
    subsets.extend(itertools.combinations(elements, 2))
    subsets.append(tuple(elements))

    sup_ok = True
    inf_ok = True
    for sub in subsets:
        sup_val = join_all(sub)
        inf_val = meet_all(sub)

        iter_sup = lattice.bot
        iter_inf = lattice.top
        for item in sub:
            iter_sup = join(iter_sup, item)
            iter_inf = meet(iter_inf, item)

        if not semiring_elements_equal(sup_val, iter_sup, tol):
            sup_ok = False
        if not semiring_elements_equal(inf_val, iter_inf, tol):
            inf_ok = False
        for item in sub:
            if not semiring_elements_equal(join(item, sup_val), sup_val, tol):
                sup_ok = False
            if not semiring_elements_equal(meet(item, inf_val), inf_val, tol):
                inf_ok = False

    res['empty_join_is_bot'] = empty_join_ok
    res['empty_meet_is_top'] = empty_meet_ok
    res['subset_supremum'] = sup_ok
    res['subset_infimum'] = inf_ok
    return res


def verify_birkhoff_duality(lattice: FiniteLattice[T]) -> dict[str, bool]:
    r"""Verify Birkhoff's Representation Theorem $L \cong \mathcal{O}(J(L))$ for a finite lattice."""
    if not isinstance(lattice, FiniteLattice):
        raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')

    if not lattice.is_distributive():
        return {
            'is_distributive': False,
            'cardinality_match': False,
            'bijection_round_trip': False,
            'join_homomorphism': False,
            'meet_homomorphism': False,
        }

    if len(lattice) == 1:
        return {
            'is_distributive': True,
            'cardinality_match': True,
            'bijection_round_trip': True,
            'join_homomorphism': True,
            'meet_homomorphism': True,
        }

    j_poset = lattice.birkhoff_dual()
    ideal_lat = j_poset.order_ideal_lattice()
    j_elems = j_poset.elements
    ideal_set = set(ideal_lat.elements)

    eta: dict[T, frozenset[T]] = {x: frozenset(j for j in j_elems if lattice.leq(j, x)) for x in lattice.elements}

    card_ok = len(ideal_lat) == len(lattice)
    round_trip_ok = all(eta[x] in ideal_set and lattice.join_all(eta[x]) == x for x in lattice.elements) and all(
        eta[lattice.join_all(ideal)] == ideal for ideal in ideal_lat.elements
    )

    join_hom_ok = all(
        eta[lattice.join(x, y)] == (eta[x] | eta[y]) for x, y in itertools.product(lattice.elements, repeat=2)
    )
    meet_hom_ok = all(
        eta[lattice.meet(x, y)] == (eta[x] & eta[y]) for x, y in itertools.product(lattice.elements, repeat=2)
    )

    return {
        'is_distributive': True,
        'cardinality_match': card_ok,
        'bijection_round_trip': round_trip_ok,
        'join_homomorphism': join_hom_ok,
        'meet_homomorphism': meet_hom_ok,
    }


def verify_rota_mobius_inversion(
    poset: FinitePoset[T] | FiniteLattice[T],
    signal: SparseVector[T, Any] | None = None,
    ring: Ring[Any] | None = None,
    tol: float = 1e-7,
) -> dict[str, bool]:
    r"""Verify Rota incidence algebra inversion $\zeta \mu = \mu \zeta = I$ and transform round-trips."""
    zeta = poset.zeta_matrix()
    mu = poset.mobius_matrix()
    identity = {e: {e: 1} for e in poset.elements}

    right_inv = semiring_elements_equal(matrix_dot(zeta, mu), identity, tol)
    left_inv = semiring_elements_equal(matrix_dot(mu, zeta), identity, tol)

    if signal is None:
        if ring is None:
            sig: dict[T, Any] = {e: idx + 1 for idx, e in enumerate(poset.elements)}
        else:
            sig = {}
            for idx, e in enumerate(poset.elements):
                val = _ring_int_scale(ring, ring.one, idx + 1)
                if not _is_ring_zero(ring, val):
                    sig[e] = val
            if not sig:
                sig = {poset.elements[0]: ring.one}
    else:
        if ring is None:
            sig = {k: v for k, v in signal.items() if v != 0}
        else:
            sig = {k: v for k, v in signal.items() if not _is_ring_zero(ring, v)}
        if not sig:
            raise ValueError('signal must contain at least one non-zero entry for non-vacuous Rota verification.')

    recovered_z = poset.mobius_transform(poset.zeta_transform(sig, ring=ring), ring=ring)
    recovered_m = poset.zeta_transform(poset.mobius_transform(sig, ring=ring), ring=ring)

    return {
        'zeta_mobius_right_inverse': right_inv,
        'zeta_mobius_left_inverse': left_inv,
        'mobius_inverts_zeta_transform': semiring_elements_equal(recovered_z, sig, tol),
        'zeta_inverts_mobius_transform': semiring_elements_equal(recovered_m, sig, tol),
    }
