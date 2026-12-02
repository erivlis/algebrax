"""Magma, semigroup, monoid, group, lattice, group action, and Grothendieck verifiers."""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

from algebrax.algebra import (
    AddCommGroup,
    AddCommMonoid,
    AddGroup,
    AddMagma,
    AddMonoid,
    AddSemigroup,
    Band,
    BooleanAlgebra,
    BoundedLattice,
    CommGroup,
    CommGroupWithZero,
    CommMonoid,
    DistributiveLattice,
    Group,
    GroupAction,
    GroupWithZero,
    JoinSemilattice,
    Lattice,
    Magma,
    MeetSemilattice,
    Monoid,
    Semigroup,
)
from algebrax.algebra._grothendieck import GrothendieckGroup
from algebrax.verification._common import _require_samples, semiring_elements_equal

G = TypeVar('G')
M = TypeVar('M')
V = TypeVar('V')
X = TypeVar('X')


def _elements_eq(structure: Any, a: Any, b: Any, tol: float) -> bool:
    """Compare elements using Grothendieck equivalence when verifying quotient completions."""
    if isinstance(structure, GrothendieckGroup):
        if structure._eq_fn is not None:
            return structure.equiv(a, b)
        lhs = structure.monoid.add(a[0], b[1])
        rhs = structure.monoid.add(a[1], b[0])
        return semiring_elements_equal(lhs, rhs, tol)
    return semiring_elements_equal(a, b, tol)


def verify_magma_laws(
    magma: Magma[V],
    samples: Iterable[V],
    tol: float = 1e-7,  # NOSONAR - retained for uniform verify_*_laws API signature
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Magma closure law: $\forall a, b \in M, \ a \cdot b \in M$."""
    elements = _require_samples(samples, min_count=min_count)
    mul = magma.mul
    none_in_carrier = any(e is None for e in elements)
    closure = True
    try:
        for a, b in itertools.product(elements, repeat=2):
            if mul(a, b) is None and not none_in_carrier:
                closure = False
                break
    except Exception:
        closure = False
    return {'mul_closure': closure}


def verify_semigroup_laws(
    semigroup: Semigroup[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Semigroup laws: closure and associativity $(a \cdot b) \cdot c = a \cdot (b \cdot c)$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_magma_laws(semigroup, elements, tol, min_count=min_count)
    mul = semigroup.mul
    assoc = True
    for a, b, c in itertools.product(elements, repeat=3):
        lhs = mul(mul(a, b), c)
        rhs = mul(a, mul(b, c))
        if not _elements_eq(semigroup, lhs, rhs, tol):
            assoc = False
            break
    res['mul_associativity'] = assoc
    return res


def verify_band_laws(
    band: Band[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Band laws: semigroup laws plus idempotence $a \cdot a = a$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_semigroup_laws(band, elements, tol, min_count=min_count)
    mul = band.mul
    idemp = True
    for a in elements:
        if not _elements_eq(band, mul(a, a), a, tol):
            idemp = False
            break
    res['mul_idempotence'] = idemp
    return res


def verify_monoid_laws(
    monoid: Monoid[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Monoid laws: semigroup laws plus left and right identity $\mathbf{1} \cdot a = a \cdot \mathbf{1} = a$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_semigroup_laws(monoid, elements, tol, min_count=min_count)
    one = monoid.one
    mul = monoid.mul
    left_id = True
    right_id = True
    for a in elements:
        if not _elements_eq(monoid, mul(one, a), a, tol):
            left_id = False
        if not _elements_eq(monoid, mul(a, one), a, tol):
            right_id = False
    res['left_identity'] = left_id
    res['right_identity'] = right_id
    return res


def verify_comm_monoid_laws(
    monoid: CommMonoid[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Commutative Monoid laws: monoid laws plus commutativity $a \cdot b = b \cdot a$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_monoid_laws(monoid, elements, tol, min_count=min_count)
    mul = monoid.mul
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(monoid, mul(a, b), mul(b, a), tol):
            comm = False
            break
    res['mul_commutativity'] = comm
    return res


def verify_group_laws(
    group: Group[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Group laws: monoid laws plus two-sided inverses and quotient consistency."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_monoid_laws(group, elements, tol, min_count=min_count)
    one = group.one
    mul = group.mul
    inv = group.inv
    div = group.div
    left_inv = True
    right_inv = True
    quotient = True
    for a in elements:
        a_inv = inv(a)
        if not _elements_eq(group, mul(a_inv, a), one, tol):
            left_inv = False
        if not _elements_eq(group, mul(a, a_inv), one, tol):
            right_inv = False
        if quotient:
            for b in elements:
                expected_div = mul(a, inv(b))
                if not _elements_eq(group, div(a, b), expected_div, tol):
                    quotient = False
                    break
    res['left_inverse'] = left_inv
    res['right_inverse'] = right_inv
    res['quotient_consistency'] = quotient
    return res


def verify_comm_group_laws(
    group: CommGroup[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Abelian Group laws: group laws plus commutativity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_group_laws(group, elements, tol, min_count=min_count)
    mul = group.mul
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(group, mul(a, b), mul(b, a), tol):
            comm = False
            break
    res['mul_commutativity'] = comm
    return res


def _check_zero_division_guard(
    inv: Callable[[Any], Any],
    div: Callable[[Any, Any], Any],
    zero: Any,
    non_zero_sample: Any,
) -> bool:
    """Verify inv(0), div(a, 0), and div(0, 0) all raise ZeroDivisionError."""
    for call in (
        lambda: inv(zero),
        lambda: div(non_zero_sample, zero),
        lambda: div(zero, zero),
    ):
        try:
            call()
        except ZeroDivisionError:
            continue
        except Exception:
            return False
        return False
    return True


def _check_gwz_annihilation(
    gwz: GroupWithZero[V],
    elements: list[V],
    tol: float,
) -> tuple[bool, bool]:
    zero = gwz.zero
    mul = gwz.mul
    left_annihil = True
    right_annihil = True
    for a in (zero, *elements):
        try:
            if not _elements_eq(gwz, mul(zero, a), zero, tol):
                left_annihil = False
        except Exception:
            left_annihil = False
        try:
            if not _elements_eq(gwz, mul(a, zero), zero, tol):
                right_annihil = False
        except Exception:
            right_annihil = False
    return left_annihil, right_annihil


def _check_gwz_inverses_and_quotients(
    gwz: GroupWithZero[V],
    non_zero_elements: list[V],
    tol: float,
) -> tuple[bool, bool, bool]:
    zero = gwz.zero
    one = gwz.one
    mul = gwz.mul
    inv = gwz.inv
    div = gwz.div
    is_zero = gwz.is_zero

    left_inv = True
    right_inv = True
    for a in non_zero_elements:
        try:
            a_inv = inv(a)
        except Exception:
            left_inv = False
            right_inv = False
            continue
        if not _elements_eq(gwz, mul(a_inv, a), one, tol):
            left_inv = False
        if not _elements_eq(gwz, mul(a, a_inv), one, tol):
            right_inv = False

    quotient = True
    for a in (zero, *non_zero_elements):
        if not quotient:
            break
        a_is_zero = bool(is_zero(a))
        for b in non_zero_elements:
            try:
                expected_div = mul(a, inv(b))
                actual_div = div(a, b)
            except Exception:
                quotient = False
                break
            if not _elements_eq(gwz, actual_div, expected_div, tol):
                quotient = False
                break
            if a_is_zero and not _elements_eq(gwz, actual_div, zero, tol):
                quotient = False
                break
    return left_inv, right_inv, quotient


def verify_group_with_zero_laws(
    gwz: GroupWithZero[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Test GroupWithZero laws: monoid laws, zero annihilation, zero predicate consistency,
    `ZeroDivisionError` contract, and two-sided inverses / quotients for non-zero elements.
    """
    elements = _require_samples(samples, min_count=min_count)
    is_zero = gwz.is_zero
    non_zero_elements = [x for x in elements if not is_zero(x)]
    if not non_zero_elements:
        raise ValueError('GroupWithZero verification requires at least 1 non-zero sample element.')

    res = verify_monoid_laws(gwz, elements, tol, min_count=min_count)
    zero = gwz.zero

    zero_pred_ok = bool(is_zero(zero)) and not bool(is_zero(gwz.one))
    if zero_pred_ok:
        for a in elements:
            if bool(is_zero(a)) != _elements_eq(gwz, a, zero, tol):
                zero_pred_ok = False
                break

    left_annihil, right_annihil = _check_gwz_annihilation(gwz, elements, tol)
    left_inv, right_inv, quotient = _check_gwz_inverses_and_quotients(gwz, non_zero_elements, tol)

    res['left_zero_annihilation'] = left_annihil
    res['right_zero_annihilation'] = right_annihil
    res['zero_pred_consistency'] = zero_pred_ok
    res['nonzero_left_inverse'] = left_inv
    res['nonzero_right_inverse'] = right_inv
    res['nonzero_quotient_consistency'] = quotient
    res['zero_division_guard'] = _check_zero_division_guard(gwz.inv, gwz.div, zero, non_zero_elements[0])
    return res


def verify_comm_group_with_zero_laws(
    gwz: CommGroupWithZero[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Test CommGroupWithZero laws: GroupWithZero laws plus multiplicative commutativity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_group_with_zero_laws(gwz, elements, tol, min_count=min_count)
    mul = gwz.mul
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(gwz, mul(a, b), mul(b, a), tol):
            comm = False
            break
    res['mul_commutativity'] = comm
    return res


# --- Additive Dual Verifiers ---


def verify_add_magma_laws(
    magma: AddMagma[V],
    samples: Iterable[V],
    tol: float = 1e-7,  # NOSONAR - retained for uniform verify_*_laws API signature
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Magma closure law: $\forall a, b \in M, \ a + b \in M$."""
    elements = _require_samples(samples, min_count=min_count)
    add = magma.add
    closure = True
    try:
        for a, b in itertools.product(elements, repeat=2):
            if add(a, b) is None:
                closure = False
                break
    except Exception:
        closure = False
    return {'add_closure': closure}


def verify_add_semigroup_laws(
    semigroup: AddSemigroup[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Semigroup laws: closure and associativity $(a + b) + c = a + (b + c)$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_magma_laws(semigroup, elements, tol, min_count=min_count)
    add = semigroup.add
    assoc = True
    for a, b, c in itertools.product(elements, repeat=3):
        lhs = add(add(a, b), c)
        rhs = add(a, add(b, c))
        if not _elements_eq(semigroup, lhs, rhs, tol):
            assoc = False
            break
    res['add_associativity'] = assoc
    return res


def verify_add_monoid_laws(
    monoid: AddMonoid[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Monoid laws: associativity plus identity $\mathbf{0} + a = a + \mathbf{0} = a$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_semigroup_laws(monoid, elements, tol, min_count=min_count)
    zero = monoid.zero
    add = monoid.add
    left_id = True
    right_id = True
    for a in elements:
        if not _elements_eq(monoid, add(zero, a), a, tol):
            left_id = False
        if not _elements_eq(monoid, add(a, zero), a, tol):
            right_id = False
    res['left_add_identity'] = left_id
    res['right_add_identity'] = right_id
    return res


def verify_add_comm_monoid_laws(
    monoid: AddCommMonoid[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Commutative Monoid laws: monoid laws plus commutativity $a + b = b + a$."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_monoid_laws(monoid, elements, tol, min_count=min_count)
    add = monoid.add
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(monoid, add(a, b), add(b, a), tol):
            comm = False
            break
    res['add_commutativity'] = comm
    return res


def verify_add_group_laws(
    group: AddGroup[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Group laws: additive monoid laws plus negation and difference consistency."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_monoid_laws(group, elements, tol, min_count=min_count)
    zero = group.zero
    add = group.add
    neg = group.neg
    sub = group.sub
    left_inv = True
    right_inv = True
    diff = True
    for a in elements:
        neg_a = neg(a)
        if not _elements_eq(group, add(neg_a, a), zero, tol):
            left_inv = False
        if not _elements_eq(group, add(a, neg_a), zero, tol):
            right_inv = False
        if diff:
            for b in elements:
                expected_sub = add(a, neg(b))
                if not _elements_eq(group, sub(a, b), expected_sub, tol):
                    diff = False
                    break
    res['left_negation'] = left_inv
    res['right_negation'] = right_inv
    res['difference_consistency'] = diff
    return res


def verify_add_comm_group_laws(
    group: AddCommGroup[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Additive Commutative Group laws: additive group laws plus commutativity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_group_laws(group, elements, tol, min_count=min_count)
    add = group.add
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(group, add(a, b), add(b, a), tol):
            comm = False
            break
    res['add_commutativity'] = comm
    return res


# --- Order & Lattice Verifiers ---


def verify_join_semilattice_laws(
    js: JoinSemilattice[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Join-Semilattice laws: join associativity, commutativity, and idempotence ($a \vee a = a$)."""
    elements = _require_samples(samples, min_count=min_count)
    join = js.join
    assoc = True
    comm = True
    idemp = True
    for a in elements:
        if not semiring_elements_equal(join(a, a), a, tol):
            idemp = False
            break
    for a, b in itertools.combinations(elements, 2):
        if not semiring_elements_equal(join(a, b), join(b, a), tol):
            comm = False
            break
    for a, b, c in itertools.product(elements, repeat=3):
        if not semiring_elements_equal(join(join(a, b), c), join(a, join(b, c)), tol):
            assoc = False
            break
    return {
        'join_idempotence': idemp,
        'join_commutativity': comm,
        'join_associativity': assoc,
    }


def verify_meet_semilattice_laws(
    ms: MeetSemilattice[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Meet-Semilattice laws: meet associativity, commutativity, and idempotence ($a \wedge a = a$)."""
    elements = _require_samples(samples, min_count=min_count)
    meet = ms.meet
    assoc = True
    comm = True
    idemp = True
    for a in elements:
        if not semiring_elements_equal(meet(a, a), a, tol):
            idemp = False
            break
    for a, b in itertools.combinations(elements, 2):
        if not semiring_elements_equal(meet(a, b), meet(b, a), tol):
            comm = False
            break
    for a, b, c in itertools.product(elements, repeat=3):
        if not semiring_elements_equal(meet(meet(a, b), c), meet(a, meet(b, c)), tol):
            assoc = False
            break
    return {
        'meet_idempotence': idemp,
        'meet_commutativity': comm,
        'meet_associativity': assoc,
    }


def verify_lattice_laws(
    lattice: Lattice[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Lattice laws: join/meet semilattice laws plus absorption."""
    elements = _require_samples(samples, min_count=min_count)
    res = {}
    res.update(verify_join_semilattice_laws(lattice, elements, tol, min_count=min_count))
    res.update(verify_meet_semilattice_laws(lattice, elements, tol, min_count=min_count))
    join = lattice.join
    meet = lattice.meet
    absorb_1 = True
    absorb_2 = True
    for a, b in itertools.product(elements, repeat=2):
        if absorb_1 and not semiring_elements_equal(meet(a, join(a, b)), a, tol):
            absorb_1 = False
        if absorb_2 and not semiring_elements_equal(join(a, meet(a, b)), a, tol):
            absorb_2 = False
        if not absorb_1 and not absorb_2:
            break
    res['absorption_meet_join'] = absorb_1
    res['absorption_join_meet'] = absorb_2
    return res


def verify_bounded_lattice_laws(
    bl: BoundedLattice[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Bounded Lattice laws: lattice laws plus bot/top bounds."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_lattice_laws(bl, elements, tol, min_count=min_count)
    bot = bl.bot
    top = bl.top
    join = bl.join
    meet = bl.meet
    bot_id = True
    top_id = True
    for a in elements:
        if not semiring_elements_equal(join(bot, a), a, tol):
            bot_id = False
        if not semiring_elements_equal(meet(top, a), a, tol):
            top_id = False
    res['bot_identity'] = bot_id
    res['top_identity'] = top_id
    return res


def verify_distributive_lattice_laws(
    dl: DistributiveLattice[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Distributive Lattice laws: mutual distributivity of meet and join."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_lattice_laws(dl, elements, tol, min_count=min_count)
    join = dl.join
    meet = dl.meet
    dist_1 = True
    dist_2 = True
    for a, b, c in itertools.product(elements, repeat=3):
        if dist_1 and not semiring_elements_equal(meet(a, join(b, c)), join(meet(a, b), meet(a, c)), tol):
            dist_1 = False
        if dist_2 and not semiring_elements_equal(join(a, meet(b, c)), meet(join(a, b), join(a, c)), tol):
            dist_2 = False
        if not dist_1 and not dist_2:
            break
    res['distributivity_meet_join'] = dist_1
    res['distributivity_join_meet'] = dist_2
    return res


def verify_boolean_algebra_laws(
    ba: BooleanAlgebra[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Test Boolean Algebra laws: bounded distributive lattice plus complements."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_bounded_lattice_laws(ba, elements, tol, min_count=min_count)
    res.update(verify_distributive_lattice_laws(ba, elements, tol, min_count=min_count))
    comp = ba.complement
    join = ba.join
    meet = ba.meet
    top = ba.top
    bot = ba.bot
    comp_join = True
    comp_meet = True
    for a in elements:
        not_a = comp(a)
        if not semiring_elements_equal(join(a, not_a), top, tol):
            comp_join = False
        if not semiring_elements_equal(meet(a, not_a), bot, tol):
            comp_meet = False
    res['complement_join'] = comp_join
    res['complement_meet'] = comp_meet
    return res


def verify_group_action_laws(
    action: GroupAction[G, X],
    group: Group[G],
    group_samples: Iterable[G],
    set_samples: Iterable[X],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Group Action laws: identity action $\mathbf{1} \cdot x = x$
    and compatibility $g \cdot (h \cdot x) = (g h) \cdot x$.
    """
    g_elements = _require_samples(group_samples, min_count=min_count)
    x_elements = _require_samples(set_samples, min_count=min_count)
    gact = action.gact
    mul = group.mul
    one = group.one

    id_act = True
    for x in x_elements:
        if not semiring_elements_equal(gact(one, x), x, tol):
            id_act = False
            break

    compat = True
    for g, h in itertools.product(g_elements, repeat=2):
        for x in x_elements:
            lhs = gact(g, gact(h, x))
            rhs = gact(mul(g, h), x)
            if not semiring_elements_equal(lhs, rhs, tol):
                compat = False
                break
        if not compat:
            break

    return {
        'action_identity': id_act,
        'action_compatibility': compat,
    }


# =============================================================================
# Grothendieck Groups, Topological K-Theory & Characteristic Classes
# =============================================================================


def _check_monoid_map_compatibility(
    k0: GrothendieckGroup[M],
    target_group: AddCommGroup[G],
    monoid_map: Callable[[M], G],
    m_elements: list[M],
    tol: float,
) -> tuple[bool, bool, bool]:
    r"""Check monoid homomorphism, embedding factorization, and difference law."""
    lifted = k0.lift_homomorphism(target_group, monoid_map)
    monoid = k0.monoid

    monoid_hom = semiring_elements_equal(monoid_map(monoid.zero), target_group.zero, tol)
    factorization = True
    difference_law = True

    for a in m_elements:
        if not semiring_elements_equal(lifted(k0.embed(a)), monoid_map(a), tol):
            factorization = False

    for a, b in itertools.product(m_elements, repeat=2):
        lhs_m = monoid_map(monoid.add(a, b))
        rhs_m = target_group.add(monoid_map(a), monoid_map(b))
        if not semiring_elements_equal(lhs_m, rhs_m, tol):
            monoid_hom = False

        if not semiring_elements_equal(lifted((a, b)), target_group.sub(monoid_map(a), monoid_map(b)), tol):
            difference_law = False

    return monoid_hom, factorization, difference_law


def _check_lifted_group_homomorphism(
    k0: GrothendieckGroup[M],
    target_group: AddCommGroup[G],
    monoid_map: Callable[[M], G],
    m_elements: list[M],
    tol: float,
) -> tuple[bool, bool]:
    r"""Check group homomorphism and Grothendieck equivalence invariance of the lifted map."""
    lifted = k0.lift_homomorphism(target_group, monoid_map)
    pairs = list(itertools.product(m_elements, repeat=2))

    group_hom = semiring_elements_equal(lifted(k0.zero), target_group.zero, tol)
    equiv_inv = True

    for x in pairs:
        if not semiring_elements_equal(lifted(k0.neg(x)), target_group.neg(lifted(x)), tol):
            group_hom = False
            break

    for x, y in itertools.product(pairs, repeat=2):
        lhs_g = lifted(k0.add(x, y))
        rhs_g = target_group.add(lifted(x), lifted(y))
        if not semiring_elements_equal(lhs_g, rhs_g, tol):
            group_hom = False

        if k0.equiv(x, y, stabilizers=m_elements) and not semiring_elements_equal(lifted(x), lifted(y), tol):
            equiv_inv = False

    return group_hom, equiv_inv


def verify_grothendieck_universal_property(
    k0: GrothendieckGroup[M],
    target_group: AddCommGroup[G],
    monoid_map: Callable[[M], G],
    monoid_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify the universal property of the Grothendieck group $K_0(M)$:
    - Monoid Homomorphism: $f(a +_M b) = f(a) +_G f(b)$ and $f(0_M) = 0_G$
    - Factorization through Embedding: $\tilde{f}(\iota(a)) = f(a)$
    - Formal Difference Law: $\tilde{f}((a, b)) = f(a) -_G f(b)$
    - Lifted Group Homomorphism: $\tilde{f}(x +_{K_0} y) = \tilde{f}(x) +_G \tilde{f}(y)$
      and $\tilde{f}(-x) = -\tilde{f}(x)$
    - Equivalence Invariance: $(a, b) \sim (c, d) \implies \tilde{f}(a, b) = \tilde{f}(c, d)$
    """
    m_elements = _require_samples(monoid_samples, min_count=min_count)
    monoid_hom, factorization, difference_law = _check_monoid_map_compatibility(
        k0, target_group, monoid_map, m_elements, tol
    )
    group_hom, equiv_inv = _check_lifted_group_homomorphism(k0, target_group, monoid_map, m_elements, tol)
    return {
        'monoid_homomorphism': monoid_hom,
        'embedding_factorization': factorization,
        'formal_difference_law': difference_law,
        'lifted_group_homomorphism': group_hom,
        'equivalence_invariance': equiv_inv,
    }
