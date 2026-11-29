"""Algebraic hierarchy, ring/field/module, ideal/quotient, non-associative,
normed, Hopf, and Grothendieck verifiers.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from decimal import Decimal
from fractions import Fraction
from typing import Any, TypeVar

from algebrax.algebra import (
    AddCommGroup,
    AddCommMonoid,
    AddGroup,
    AddMagma,
    AddMonoid,
    AddSemigroup,
    Algebra,
    Band,
    BooleanAlgebra,
    BoundedLattice,
    CommGroup,
    CommMonoid,
    CommRing,
    DistributiveLattice,
    DivisionRing,
    Field,
    Group,
    GroupAction,
    JoinSemilattice,
    Lattice,
    Magma,
    MeetSemilattice,
    Module,
    Monoid,
    NonAssocAlgebra,
    NonAssocRing,
    Ring,
    Semigroup,
    Semimodule,
    Semiring,
    VectorSpace,
)
from algebrax.algebra._grothendieck import GrothendieckGroup
from algebrax.algebra._homomorphisms import RingHom
from algebrax.algebra._hopf import Bialgebra, Coalgebra, HopfAlgebra
from algebrax.algebra._ideals import GroebnerIdeal, Ideal
from algebrax.algebra._normed import InnerProductSpace, NormedSpace
from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra, SparseMPoly, monomial_divides
from algebrax.algebra._quotient import CommQuotientRing, QuotientRing
from algebrax.converters import make_zero_predicate
from algebrax.verification._common import _contains_nan, _float_equal, _require_samples, semiring_elements_equal

C = TypeVar('C')
Cod = TypeVar('Cod')
Dom = TypeVar('Dom')
G = TypeVar('G')
M = TypeVar('M')
R = TypeVar('R')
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
    closure = True
    try:
        for a, b in itertools.product(elements, repeat=2):
            if mul(a, b) is None:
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
# Ring, Field, Module, and Algebra Law Verifiers
# =============================================================================


def verify_non_assoc_ring_laws(
    ring: NonAssocRing[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Non-Associative Ring laws: additive abelian group plus two-sided distributivity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_add_comm_group_laws(ring, elements, tol, min_count=min_count)
    add = ring.add
    mul = ring.mul

    left_dist = True
    right_dist = True
    for a, b, c in itertools.product(elements, repeat=3):
        if left_dist and not _elements_eq(ring, mul(a, add(b, c)), add(mul(a, b), mul(a, c)), tol):
            left_dist = False
        if right_dist and not _elements_eq(ring, mul(add(a, b), c), add(mul(a, c), mul(b, c)), tol):
            right_dist = False
        if not left_dist and not right_dist:
            break

    res['left_distributivity'] = left_dist
    res['right_distributivity'] = right_dist
    return res


def verify_ring_laws(
    ring: Ring[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Ring laws: non-associative ring laws plus associative unital monoid."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_non_assoc_ring_laws(ring, elements, tol, min_count=min_count)
    res.update(verify_monoid_laws(ring, elements, tol, min_count=min_count))
    return res


def verify_comm_ring_laws(
    ring: CommRing[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Commutative Ring laws: ring laws plus multiplication commutativity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_ring_laws(ring, elements, tol, min_count=min_count)
    mul = ring.mul
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not _elements_eq(ring, mul(a, b), mul(b, a), tol):
            comm = False
            break
    res['mul_commutativity'] = comm
    return res


def verify_division_ring_laws(
    dring: DivisionRing[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Test Division Ring laws: ring laws plus two-sided inverses for non-zero elements
    and ZeroDivisionError contract.
    """
    elements = _require_samples(samples, min_count=min_count)
    is_zero = dring.is_zero
    non_zero_elements = [x for x in elements if not is_zero(x)]
    if not non_zero_elements:
        raise ValueError('Division ring verification requires at least 1 non-zero sample element.')

    res = verify_ring_laws(dring, elements, tol, min_count=min_count)
    one = dring.one
    mul = dring.mul
    inv = dring.inv
    div = dring.div
    zero = dring.zero

    left_inv = True
    right_inv = True
    quotient = True

    for a in non_zero_elements:
        try:
            inv_a = inv(a)
        except ZeroDivisionError:
            left_inv = False
            right_inv = False
            continue
        if not semiring_elements_equal(mul(inv_a, a), one, tol):
            left_inv = False
        if not semiring_elements_equal(mul(a, inv_a), one, tol):
            right_inv = False
        if quotient:
            for b in non_zero_elements:
                try:
                    expected_div = mul(a, inv(b))
                    actual_div = div(a, b)
                except ZeroDivisionError:
                    quotient = False
                    break
                if not semiring_elements_equal(actual_div, expected_div, tol):
                    quotient = False
                    break

    # Contract invariant: division by zero raises ZeroDivisionError
    zero_div_raised = False
    try:
        inv(zero)
    except ZeroDivisionError:
        zero_div_raised = True
    except Exception:
        zero_div_raised = False

    res['left_inverse'] = left_inv
    res['right_inverse'] = right_inv
    res['quotient_consistency'] = quotient
    res['zero_division_guard'] = zero_div_raised
    return res


def verify_field_laws(
    field: Field[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Test Field laws: division ring laws plus multiplicative commutativity."""
    elements = _require_samples(samples, min_count=min_count)
    res = verify_division_ring_laws(field, elements, tol, min_count=min_count)
    mul = field.mul
    comm = True
    for a, b in itertools.combinations(elements, 2):
        if not semiring_elements_equal(mul(a, b), mul(b, a), tol):
            comm = False
            break
    res['mul_commutativity'] = comm
    return res


def _verify_scalar_action_laws(
    smodule: Semimodule[R, M],
    semiring: Semiring[R],
    r_elements: list[R],
    m_elements: list[M],
    tol: float,
) -> dict[str, bool]:
    """Verify external scalar action axioms over a semiring or ring."""
    smul = smodule.smul
    add_m = smodule.add
    m_zero = smodule.zero
    r_one = semiring.one
    r_zero = semiring.zero
    add_r = semiring.add
    mul_r = semiring.mul

    left_dist = all(
        semiring_elements_equal(smul(r, add_m(m1, m2)), add_m(smul(r, m1), smul(r, m2)), tol)
        for r in r_elements
        for m1, m2 in itertools.combinations(m_elements, 2)
    )
    right_dist = all(
        semiring_elements_equal(smul(add_r(r1, r2), m), add_m(smul(r1, m), smul(r2, m)), tol)
        for r1, r2 in itertools.combinations(r_elements, 2)
        for m in m_elements
    )
    assoc = all(
        semiring_elements_equal(smul(mul_r(r1, r2), m), smul(r1, smul(r2, m)), tol)
        for r1, r2 in itertools.product(r_elements, repeat=2)
        for m in m_elements
    )
    id_scalar = all(semiring_elements_equal(smul(r_one, m), m, tol) for m in m_elements)
    annihil = all(semiring_elements_equal(smul(r_zero, m), m_zero, tol) for m in m_elements) and all(
        semiring_elements_equal(smul(r, m_zero), m_zero, tol) for r in r_elements
    )

    return {
        'scalar_left_distributivity': left_dist,
        'scalar_right_distributivity': right_dist,
        'scalar_associativity': assoc,
        'scalar_identity': id_scalar,
        'scalar_annihilation': annihil,
    }


def verify_semimodule_laws(
    smodule: Semimodule[R, M],
    semiring: Semiring[R],
    r_samples: Iterable[R],
    m_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Semimodule laws: additive commutative monoid on M plus semiring scalar action laws."""
    r_elements = _require_samples(r_samples, min_count=min_count)
    m_elements = _require_samples(m_samples, min_count=min_count)

    res = verify_add_comm_monoid_laws(smodule, m_elements, tol, min_count=min_count)
    res.update(_verify_scalar_action_laws(smodule, semiring, r_elements, m_elements, tol))
    return res


def verify_module_laws(
    module: Module[R, M],
    ring: Ring[R],
    r_samples: Iterable[R],
    m_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Module laws: abelian group on M plus ring scalar action laws."""
    r_elements = _require_samples(r_samples, min_count=min_count)
    m_elements = _require_samples(m_samples, min_count=min_count)

    res = verify_add_comm_group_laws(module, m_elements, tol, min_count=min_count)
    res.update(_verify_scalar_action_laws(module, ring, r_elements, m_elements, tol))
    return res


def verify_algebra_laws(
    algebra: Algebra[R, M],
    ring: Ring[R],
    r_samples: Iterable[R],
    m_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Algebra laws: module laws + ring laws on M + scalar bilinearity."""
    r_elements = _require_samples(r_samples, min_count=min_count)
    m_elements = _require_samples(m_samples, min_count=min_count)

    res = verify_module_laws(algebra, ring, r_elements, m_elements, tol, min_count=min_count)
    res.update(verify_ring_laws(algebra, m_elements, tol, min_count=min_count))

    smul = algebra.smul
    mul_m = algebra.mul

    bilinear = True
    for r in r_elements:
        for a, b in itertools.product(m_elements, repeat=2):
            lhs = smul(r, mul_m(a, b))
            rhs1 = mul_m(smul(r, a), b)
            rhs2 = mul_m(a, smul(r, b))
            if not semiring_elements_equal(lhs, rhs1, tol) or not semiring_elements_equal(lhs, rhs2, tol):
                bilinear = False
                break
        if not bilinear:
            break

    res['scalar_bilinearity'] = bilinear
    return res


def verify_non_assoc_algebra_laws(
    algebra: NonAssocAlgebra[R, M],
    ring: Ring[R],
    r_samples: Iterable[R],
    m_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Non-Associative Algebra laws:
    - Module laws over ring R
    - NonAssocRing laws on M (additive abelian group + two-sided distributivity)
    - Scalar bilinearity: r * (a * b) == (r * a) * b == a * (r * b)
    """
    r_elements = _require_samples(r_samples, min_count=min_count)
    m_elements = _require_samples(m_samples, min_count=min_count)

    res = verify_module_laws(algebra, ring, r_elements, m_elements, tol, min_count=min_count)
    res.update(verify_non_assoc_ring_laws(algebra, m_elements, tol, min_count=min_count))

    smul = algebra.smul
    mul_m = algebra.mul

    bilinear = True
    for r in r_elements:
        for a, b in itertools.product(m_elements, repeat=2):
            lhs = smul(r, mul_m(a, b))
            rhs1 = mul_m(smul(r, a), b)
            rhs2 = mul_m(a, smul(r, b))
            if not semiring_elements_equal(lhs, rhs1, tol) or not semiring_elements_equal(lhs, rhs2, tol):
                bilinear = False
                break
        if not bilinear:
            break

    res['scalar_bilinearity'] = bilinear
    return res


def verify_lie_algebra_laws(
    lie: NonAssocAlgebra[R, M],
    ring: Ring[R],
    r_samples: Iterable[R],
    m_samples: Iterable[M],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Lie Algebra axioms:
    - NonAssocAlgebra laws (Module + distributivity + bilinearity)
    - Skew-symmetry: [x, x] == 0 and [x, y] == -[y, x]
    - Jacobi Identity: [x, [y, z]] + [y, [z, x]] + [z, [x, y]] == 0
    """
    r_elements = _require_samples(r_samples, min_count=min_count)
    m_elements = _require_samples(m_samples, min_count=min_count)
    res = verify_non_assoc_algebra_laws(lie, ring, r_elements, m_elements, tol, min_count=min_count)

    bracket = lie.mul
    add = lie.add
    neg = lie.neg
    zero = lie.zero

    # Alternating / Skew-symmetry
    skew = True
    for a in m_elements:
        if not semiring_elements_equal(bracket(a, a), zero, tol):
            skew = False
            break
    for a, b in itertools.combinations(m_elements, 2):
        if not semiring_elements_equal(bracket(a, b), neg(bracket(b, a)), tol):
            skew = False
            break

    # Jacobi identity: [x, [y, z]] + [y, [z, x]] + [z, [x, y]] == 0
    jacobi = True
    for a, b, c in itertools.product(m_elements, repeat=3):
        t1 = bracket(a, bracket(b, c))
        t2 = bracket(b, bracket(c, a))
        t3 = bracket(c, bracket(a, b))
        j_sum = add(add(t1, t2), t3)
        if not semiring_elements_equal(j_sum, zero, tol):
            jacobi = False
            break

    res['bracket_alternating'] = skew
    res['jacobi_identity'] = jacobi
    return res


def verify_ring_homomorphism_laws(
    hom: RingHom[Dom, Cod],
    ring_dom: Ring[Dom] | CommRing[Dom],
    ring_cod: Ring[Cod] | CommRing[Cod],
    samples: Iterable[Dom],
    eq_fn: Callable[[Cod, Cod], bool] | None = None,
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test unital Ring Homomorphism axioms for $\phi: R_1 \to R_2$:
    - Zero Preservation: $\phi(\mathbf{0}_{R_1}) = \mathbf{0}_{R_2}$
    - One Preservation: $\phi(\mathbf{1}_{R_1}) = \mathbf{1}_{R_2}$
    - Addition Preservation: $\phi(a + b) = \phi(a) + \phi(b)$
    - Multiplication Preservation: $\phi(a \cdot b) = \phi(a) \cdot \phi(b)$
    """
    elements = _require_samples(samples, min_count=min_count)
    cmp = eq_fn if eq_fn is not None else (lambda a, b: semiring_elements_equal(a, b, tol))

    zero_pres = cmp(hom(ring_dom.zero), ring_cod.zero)
    one_pres = cmp(hom(ring_dom.one), ring_cod.one)

    add_pres = True
    mul_pres = True
    for a, b in itertools.product(elements, repeat=2):
        if not cmp(hom(ring_dom.add(a, b)), ring_cod.add(hom(a), hom(b))):
            add_pres = False
        if not cmp(hom(ring_dom.mul(a, b)), ring_cod.mul(hom(a), hom(b))):
            mul_pres = False

    return {
        'zero_preservation': zero_pres,
        'one_preservation': one_pres,
        'add_preservation': add_pres,
        'mul_preservation': mul_pres,
    }


def verify_ideal_absorption_laws(
    ring: Ring[V] | CommRing[V],
    ideal: Ideal[V],
    ring_samples: Iterable[V],
    ideal_samples: Iterable[V],
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test two-sided Ideal axioms for $I \triangleleft R$:
    - Zero Containment: $\mathbf{0}_R \in I$
    - Additive Closure: $\forall x, y \in I,\; x + y \in I \land -x \in I$
    - Left Absorption: $\forall r \in R,\, x \in I,\; r \cdot x \in I$
    - Right Absorption: $\forall r \in R,\, x \in I,\; x \cdot r \in I$
    """
    r_list = _require_samples(ring_samples, min_count=min_count)
    i_list = _require_samples(ideal_samples, min_count=1)

    zero_in = ideal.contains(ring.zero)

    add_closed = True
    for x in i_list:
        if not ideal.contains(x) or not ideal.contains(ring.neg(x)):
            add_closed = False
            break
    if add_closed:
        for x, y in itertools.product(i_list, repeat=2):
            if not ideal.contains(ring.add(x, y)):
                add_closed = False
                break

    left_abs = True
    right_abs = True
    for r in r_list:
        for x in i_list:
            if not ideal.contains(ring.mul(r, x)):
                left_abs = False
            if not ideal.contains(ring.mul(x, r)):
                right_abs = False

    return {
        'zero_containment': zero_in,
        'additive_closure': add_closed,
        'left_absorption': left_abs,
        'right_absorption': right_abs,
    }


def verify_quotient_ring_laws(
    quotient: QuotientRing[V],
    ring_samples: Iterable[V],
    ideal_samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Quotient Ring $R / I$ well-definedness (congruence invariance) and Ring axioms:
    - Coset Invariance: $\forall a, b \in R,\, i_1, i_2 \in I$:
      $[a + i_1] +_{R/I} [b + i_2] = [a + b]$ and $[a + i_1] \cdot_{R/I} [b + i_2] = [a \cdot b]$
    - Canonical Projection Homomorphism: $\pi(x) = \mathrm{ideal.reduce}(x)$ satisfies `RingHom` laws
    - Ring Laws: $R / I$ satisfies all associative unital ring axioms
    """
    r_list = _require_samples(ring_samples, min_count=min_count)
    i_list = _require_samples(ideal_samples, min_count=1)
    base = quotient.base_ring

    coset_invariance = True
    for a, b in itertools.product(r_list, repeat=2):
        for i1, i2 in itertools.product(i_list, repeat=2):
            a_pert = base.add(a, i1)
            b_pert = base.add(b, i2)
            if not semiring_elements_equal(quotient.add(a_pert, b_pert), quotient.add(a, b), tol):
                coset_invariance = False
                break
            if not semiring_elements_equal(quotient.mul(a_pert, b_pert), quotient.mul(a, b), tol):
                coset_invariance = False
                break
        if not coset_invariance:
            break

    reduced_samples = [quotient.project(r) for r in r_list]
    ring_res = verify_ring_laws(quotient, reduced_samples, tol, min_count=min_count)
    hom_res = verify_ring_homomorphism_laws(
        quotient.project,
        base,
        quotient,
        r_list,
        tol=tol,
        min_count=min_count,
    )

    return {
        **ring_res,
        'coset_invariance': coset_invariance,
        'projection_homomorphism': all(hom_res.values()),
    }


def _check_groebner_basis_structure(
    ring: MultivariatePolynomialAlgebra[V],
    basis: Sequence[SparseMPoly[V]],
    tol: float,
) -> tuple[bool, bool, bool]:
    """Verify monicity, reducedness, and Buchberger's S-polynomial criterion for a basis."""
    basis_monic = True
    lms: list[tuple[int, ...]] = []
    for g in basis:
        if not g:
            return False, False, False
        if not semiring_elements_equal(ring.lc(g), ring.field.one, tol):
            basis_monic = False
        lms.append(ring.lm(g))

    basis_reduced = True
    for i, g_i in enumerate(basis):
        for j, lm_j in enumerate(lms):
            if i == j:
                continue
            if any(monomial_divides(lm_j, mon) for mon in g_i):
                basis_reduced = False
                break
        if not basis_reduced:
            break

    buchberger = True
    for i in range(len(basis)):
        for j in range(i + 1, len(basis)):
            if len(ring.reduce_poly(ring.s_poly(basis[i], basis[j]), basis)) != 0:
                buchberger = False
                break
        if not buchberger:
            break

    return basis_monic, basis_reduced, buchberger


def verify_groebner_basis_laws(
    ring: MultivariatePolynomialAlgebra[V],
    ideal: GroebnerIdeal[V],
    samples: Iterable[SparseMPoly[V]] | None = None,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Test exact reduced Gröbner basis laws and `CommQuotientRing(ring, ideal)` coordinate ring axioms:
    - Generator Reduction: every original generator reduces to `{}` modulo `ideal.basis`.
    - Buchberger's Criterion: $\forall g_i, g_j \in G,\; \mathrm{reduce}(S(g_i, g_j)) == \{\}$.
    - Monicity: every $g \in G$ has leading coefficient $\operatorname{LC}(g) = \mathbf{1}_k$.
    - Reducedness: no term of any $g_i \in G$ is divisible by $\operatorname{LM}(g_j)$ for $j \ne i$.
    - Quotient CommRing Laws: $k[x_1, \dots, x_n] / I$ satisfies all `CommRing` and quotient projection laws.
    """
    basis = ideal.basis
    generators_reduced = all(len(ideal.reduce(g)) == 0 for g in ideal.generators)
    basis_monic, basis_reduced, buchberger = _check_groebner_basis_structure(ring, basis, tol)

    if samples is None:
        r_samples: list[SparseMPoly[V]] = [ring.zero, ring.one]
        r_samples.extend(ring.gen(i) for i in range(min(ring.n_vars, 3)))
        if ring.n_vars >= 2:
            r_samples.append(ring.add(ring.gen(0), ring.gen(1)))
    else:
        r_samples = _require_samples(samples)

    i_samples: list[SparseMPoly[V]] = list(basis[:3]) if basis else [ring.zero]
    quotient: CommQuotientRing[SparseMPoly[V]] = CommQuotientRing(ring, ideal)
    q_res = verify_quotient_ring_laws(quotient, r_samples, i_samples, tol=tol)
    comm_res = verify_comm_ring_laws(quotient, [quotient.project(r) for r in r_samples], tol=tol)

    return {
        'generators_reduced': generators_reduced,
        'buchberger_criterion': buchberger,
        'basis_monic': basis_monic,
        'basis_reduced': basis_reduced,
        'quotient_ring_laws': all(q_res.values()) and all(comm_res.values()),
    }


def verify_jordan_laws(
    algebra: Any,
    samples: Iterable[Any],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Jordan Algebra axioms:
    - Commutativity: $x \circ y = y \circ x$
    - Jordan Identity: $(x \circ y) \circ (x \circ x) = x \circ (y \circ (x \circ x))$
    """
    elements = _require_samples(samples, min_count=min_count)
    mul = algebra.mul

    comm = True
    jordan_id = True
    for x, y in itertools.product(elements, repeat=2):
        xy = mul(x, y)
        yx = mul(y, x)
        if not semiring_elements_equal(xy, yx, tol):
            comm = False
        x2 = mul(x, x)
        lhs = mul(xy, x2)
        rhs = mul(x, mul(y, x2))
        if not semiring_elements_equal(lhs, rhs, tol):
            jordan_id = False

    return {
        'commutativity': comm,
        'jordan_identity': jordan_id,
    }


def verify_alternative_laws(
    algebra: Any,
    samples: Iterable[Any],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Alternative Algebra axioms:
    - Left Alternative Law: $x(xy) = (xx)y$
    - Right Alternative Law: $(yx)x = y(xx)$
    - Flexible Law: $x(yx) = (xy)x$
    """
    elements = _require_samples(samples, min_count=min_count)
    mul = algebra.mul

    left_alt = True
    right_alt = True
    flexible = True
    for x, y in itertools.product(elements, repeat=2):
        xx = mul(x, x)
        xy = mul(x, y)
        yx = mul(y, x)
        if not semiring_elements_equal(mul(x, xy), mul(xx, y), tol):
            left_alt = False
        if not semiring_elements_equal(mul(yx, x), mul(y, xx), tol):
            right_alt = False
        if not semiring_elements_equal(mul(x, yx), mul(xy, x), tol):
            flexible = False

    return {
        'left_alternative': left_alt,
        'right_alternative': right_alt,
        'flexible': flexible,
    }


def verify_malcev_laws(
    algebra: Any,
    samples: Iterable[Any],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Malcev Algebra axioms:
    - Anticommutativity: $x \cdot y = -(y \cdot x)$
    - Malcev Identity: $J(x, y, x \cdot z) = J(x, y, z) \cdot x$, where
      $J(a, b, c) = (a \cdot b) \cdot c + (b \cdot c) \cdot a + (c \cdot a) \cdot b$
    """
    elements = _require_samples(samples, min_count=min_count)
    mul = algebra.mul
    add = algebra.add
    neg = algebra.neg

    def jacobian(a: Any, b: Any, c: Any) -> Any:
        return add(add(mul(mul(a, b), c), mul(mul(b, c), a)), mul(mul(c, a), b))

    anticomm = True
    for x, y in itertools.product(elements, repeat=2):
        if not semiring_elements_equal(mul(x, y), neg(mul(y, x)), tol):
            anticomm = False
            break

    malcev_id = True
    for x, y, z in itertools.product(elements, repeat=3):
        lhs = jacobian(x, y, mul(x, z))
        rhs = mul(jacobian(x, y, z), x)
        if not semiring_elements_equal(lhs, rhs, tol):
            malcev_id = False
            break

    return {
        'anticommutativity': anticomm,
        'malcev_identity': malcev_id,
    }


def verify_poisson_laws(
    poisson: Any,
    samples: Iterable[Any],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Test Poisson Algebra axioms:
    - Bracket Anticommutativity: $\{f, g\} = -\{g, f\}$
    - Jacobi Identity: $\{f, \{g, h\}\} + \{g, \{h, f\}\} + \{h, \{f, g\}\} = \mathbf{0}$
    - Leibniz Derivation Rule: $\{f, g \cdot h\} = \{f, g\} \cdot h + g \cdot \{f, h\}$
    """
    elements = _require_samples(samples, min_count=min_count)
    mul = poisson.mul
    bracket = poisson.bracket
    add = poisson.add
    neg = poisson.neg
    zero = poisson.zero

    anticomm = True
    for f, g in itertools.product(elements, repeat=2):
        if not semiring_elements_equal(bracket(f, g), neg(bracket(g, f)), tol):
            anticomm = False
            break

    jacobi = True
    leibniz = True
    for f, g, h in itertools.product(elements, repeat=3):
        t1 = bracket(f, bracket(g, h))
        t2 = bracket(g, bracket(h, f))
        t3 = bracket(h, bracket(f, g))
        if not semiring_elements_equal(add(add(t1, t2), t3), zero, tol):
            jacobi = False

        lhs = bracket(f, mul(g, h))
        rhs = add(mul(bracket(f, g), h), mul(g, bracket(f, h)))
        if not semiring_elements_equal(lhs, rhs, tol):
            leibniz = False

    return {
        'anticommutativity': anticomm,
        'jacobi_identity': jacobi,
        'leibniz_rule': leibniz,
    }


# =============================================================================
# Normed Spaces, Inner Products & Banach Contractions
# =============================================================================


_NUMERIC_SCALARS = (int, float, complex, Fraction, Decimal)


def _scalar_magnitude(r: Any) -> float:
    """Return the numeric magnitude |r| as a float for scalar homogeneity checks."""
    if isinstance(r, _NUMERIC_SCALARS) and not isinstance(r, bool):
        return float(abs(r))
    try:
        return float(abs(r))
    except TypeError:
        return 1.0


def _combine_inner_linear(space: Any, r: Any, uw: Any, vw: Any) -> Any:
    """Compute r * <u, w> + <v, w> safely across float, complex, Fraction, and Decimal scalars."""
    if (
        isinstance(r, _NUMERIC_SCALARS)
        and isinstance(uw, _NUMERIC_SCALARS)
        and isinstance(vw, _NUMERIC_SCALARS)
        and not isinstance(r, bool)
        and not isinstance(uw, bool)
        and not isinstance(vw, bool)
    ):
        has_decimal = isinstance(r, Decimal) or isinstance(uw, Decimal) or isinstance(vw, Decimal)
        has_non_dec = any(isinstance(x, (float, complex, Fraction)) for x in (r, uw, vw))
        if has_decimal and has_non_dec:
            has_complex = isinstance(r, complex) or isinstance(uw, complex) or isinstance(vw, complex)
            cast: Any = complex if has_complex else float
            return cast(r) * cast(uw) + cast(vw)
        return r * uw + vw
    return space.add(space.smul(r, uw), vw)


def verify_triangle_inequality(
    space: NormedSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-9,
) -> bool:
    r"""Verify the triangle inequality $\|u + v\| \le \|u\| + \|v\| + \text{tol}$."""
    sum_uv = space.add(u, v)
    norm_sum = float(space.norm(sum_uv))
    bound = float(space.norm(u)) + float(space.norm(v))
    return math.isfinite(norm_sum) and math.isfinite(bound) and norm_sum <= bound + tol


def verify_cauchy_schwarz(
    space: InnerProductSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-9,
) -> bool:
    r"""Verify the Cauchy-Schwarz inequality.

    $|\langle u, v \rangle|^2 \le \langle u, u \rangle \langle v, v \rangle + \text{tol}$.
    """
    inner_uv = space.inner(u, v)
    lhs = abs(inner_uv) ** 2 if isinstance(inner_uv, complex) else float(inner_uv) ** 2

    inner_uu = space.inner(u, u)
    inner_vv = space.inner(v, v)
    rhs = float(inner_uu.real if isinstance(inner_uu, complex) else inner_uu) * float(
        inner_vv.real if isinstance(inner_vv, complex) else inner_vv
    )
    return math.isfinite(lhs) and math.isfinite(rhs) and lhs <= rhs + tol


def verify_parallelogram_law(
    space: InnerProductSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-7,
) -> bool:
    r"""Verify the parallelogram law: $\|u + v\|^2 + \|u - v\|^2 \approx 2(\|u\|^2 + \|v\|^2)$."""
    sum_uv = space.add(u, v)
    diff_uv = space.sub(u, v)
    norm_sum_sq = float(space.norm(sum_uv)) ** 2
    norm_diff_sq = float(space.norm(diff_uv)) ** 2
    lhs = norm_sum_sq + norm_diff_sq

    norm_u_sq = float(space.norm(u)) ** 2
    norm_v_sq = float(space.norm(v)) ** 2
    rhs = 2.0 * (norm_u_sq + norm_v_sq)

    return math.isfinite(lhs) and math.isfinite(rhs) and math.isclose(lhs, rhs, rel_tol=tol, abs_tol=tol)


def verify_contraction_constant(
    space: NormedSpace[Any, V],
    operator: Callable[[V], V],
    samples: Iterable[V],
    gamma: float,
    tol: float = 1e-9,
    min_count: int = 2,
) -> bool:
    r"""Verify that operator $T$ satisfies $\|T(u) - T(v)\| \le \gamma \|u - v\| + \text{tol}$ for all sample pairs."""
    if not (math.isfinite(gamma) and 0.0 <= gamma < 1.0):
        raise ValueError(f"Contraction constant gamma must be finite and in [0, 1), got {gamma}")

    elements = _require_samples(samples, min_count=min_count)
    n = len(elements)
    for i in range(n):
        for j in range(i + 1, n):
            u, v = elements[i], elements[j]
            d_in = float(space.distance(u, v))
            d_out = float(space.distance(operator(u), operator(v)))
            if not (math.isfinite(d_in) and math.isfinite(d_out) and d_out <= gamma * d_in + tol):
                return False
    return True


def verify_normed_space_laws(
    space: NormedSpace[R, V],
    r_samples: Iterable[R],
    v_samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a NormedSpace:
    - Non-negativity: $\|v\| \ge 0$
    - Zero norm: $\|\mathbf{0}\| \approx 0$
    - Positive definiteness: $v \not\approx \mathbf{0} \implies \|v\| > 0$
    - Absolute scalability: $\|\alpha \cdot_s v\| \approx |\alpha| \cdot \|v\|$
    - Triangle inequality: $\|u + v\| \le \|u\| + \|v\|$
    """
    v_elements = _require_samples(v_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    non_zero_vectors = [v for v in v_elements if not semiring_elements_equal(v, space.zero, tol)]
    if not non_zero_vectors:
        raise ValueError('Normed space verification requires at least 1 non-zero sample vector.')

    non_neg = True
    pos_def = True
    zero_norm = _float_equal(float(space.norm(space.zero)), 0.0, tol)
    for v in v_elements:
        nv = float(space.norm(v))
        if not (math.isfinite(nv) and nv >= -tol):
            non_neg = False
            break
    for v in non_zero_vectors:
        nv = float(space.norm(v))
        if not (math.isfinite(nv) and nv > 0.0):
            pos_def = False
            break

    scalability = True
    for r in r_elements:
        r_mag = _scalar_magnitude(r)
        for v in v_elements:
            scaled = space.smul(r, v)
            norm_scaled = float(space.norm(scaled))
            expected = r_mag * float(space.norm(v))
            if not _float_equal(norm_scaled, expected, tol):
                scalability = False
                break
        if not scalability:
            break

    tri = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_triangle_inequality(space, u, v, tol):
            tri = False
            break

    return {
        'non_negativity': non_neg,
        'zero_norm': zero_norm,
        'positive_definiteness': pos_def,
        'absolute_scalability': scalability,
        'triangle_inequality': tri,
    }


def verify_inner_product_space_laws(
    space: InnerProductSpace[R, V],
    r_samples: Iterable[R],
    v_samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of an InnerProductSpace:
    - All NormedSpace axioms
    - Cauchy-Schwarz inequality: $|\langle u, v \rangle|^2 \le \langle u, u \rangle \langle v, v \rangle$
    - Parallelogram law: $\|u+v\|^2 + \|u-v\|^2 \approx 2(\|u\|^2 + \|v\|^2)$
    - Symmetry / Conjugate symmetry: $\langle u, v \rangle \approx \overline{\langle v, u \rangle}$
    - Linearity in first argument:
      $\langle \alpha u + v, w \rangle \approx \alpha \langle u, w \rangle + \langle v, w \rangle$
    """
    v_elements = _require_samples(v_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_normed_space_laws(space, r_elements, v_elements, tol, min_count=min_count)

    cs = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_cauchy_schwarz(space, u, v, tol):
            cs = False
            break

    pl = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_parallelogram_law(space, u, v, tol):
            pl = False
            break

    sym = True
    for u, v in itertools.combinations(v_elements, 2):
        uv = space.inner(u, v)
        vu = space.inner(v, u)
        if isinstance(vu, complex):
            vu = vu.conjugate()
        if not semiring_elements_equal(uv, vu, tol):
            sym = False
            break

    lin = True
    for w in v_elements:
        for r in r_elements:
            for u, v in itertools.combinations(v_elements, 2):
                lhs = space.inner(space.add(space.smul(r, u), v), w)
                uw = space.inner(u, w)
                vw = space.inner(v, w)
                rhs = _combine_inner_linear(space, r, uw, vw)
                if not semiring_elements_equal(lhs, rhs, tol):
                    lin = False
                    break
            if not lin:
                break
        if not lin:
            break

    res['cauchy_schwarz'] = cs
    res['parallelogram_law'] = pl
    res['conjugate_symmetry'] = sym
    res['first_argument_linearity'] = lin
    return res


# =============================================================================
# Coalgebra, Bialgebra & Hopf Algebra Axiom Verifiers
# =============================================================================


def _coeff_semiring(coalgebra: Any) -> Semiring[Any] | None:
    for attr in ('coeff_semiring', 'field'):
        sr = getattr(coalgebra, attr, None)
        if isinstance(sr, Semiring):
            return sr
    return None


def _carrier_basis(val: Any, sr: Semiring[Any] | None = None) -> Any:
    if isinstance(val, dict):
        return val
    return {val: sr.one if sr is not None else 1.0}


def _to_scalar(val: Any) -> float | complex:
    if isinstance(val, complex):
        return val
    return float(val)


def _scalar_close(a: Any, b: Any, tol: float, sr: Semiring[Any] | None = None) -> bool:
    if sr is not None:
        return semiring_elements_equal(a, b, tol)
    return semiring_elements_equal(a, b, tol)


def _accumulate_tensor_term(
    acc: dict[tuple[Any, Any, Any], Any],
    key: tuple[Any, Any, Any],
    alpha: Any,
    beta: Any,
    sr: Semiring[Any] | None,
) -> None:
    if sr is not None:
        prod = sr.mul(alpha, beta)
        acc[key] = sr.add(acc[key], prod) if key in acc else prod
    else:
        acc[key] = acc.get(key, 0.0) + _to_scalar(alpha) * _to_scalar(beta)


def _clean_sparse(val: Any, tol: float, sr: Semiring[Any] | None = None) -> Any:
    if isinstance(val, dict):
        if sr is not None:
            is_zero = make_zero_predicate(sr, tol=tol)
            return {k: v for k, v in val.items() if _contains_nan(v) or not is_zero(v)}
        cleaned: dict[Any, Any] = {}
        for k, v in val.items():
            if _contains_nan(v):
                cleaned[k] = v
            elif isinstance(v, (int, float, complex)) and not isinstance(v, bool):
                mag = abs(v)
                if not (math.isfinite(mag) and mag <= tol):
                    cleaned[k] = v
            else:
                cleaned[k] = v
        return cleaned
    return val


def verify_coassociativity(
    coalgebra: Coalgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify that $(\Delta \otimes \mathrm{id}) \circ \Delta(c) == (\mathrm{id} \otimes \Delta) \circ \Delta(c)$."""
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(coalgebra)
    for c in elements:
        delta_c = coalgebra.coproduct(c)

        # 1. Left parenthesization: (Delta (x) id) Delta(c)
        tensor_left: dict[tuple[Any, Any, Any], Any] = {}
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            delta_u = coalgebra.coproduct(u_basis)
            for (x, y), beta in delta_u.items():
                _accumulate_tensor_term(tensor_left, (x, y, v), alpha, beta, sr)

        # 2. Right parenthesization: (id (x) Delta) Delta(c)
        tensor_right: dict[tuple[Any, Any, Any], Any] = {}
        for (u, v), alpha in delta_c.items():
            v_basis = _carrier_basis(v, sr)
            delta_v = coalgebra.coproduct(v_basis)
            for (y, z), gamma in delta_v.items():
                _accumulate_tensor_term(tensor_right, (u, y, z), alpha, gamma, sr)

        tl_clean = _clean_sparse(tensor_left, tol, sr)
        tr_clean = _clean_sparse(tensor_right, tol, sr)

        if not semiring_elements_equal(tl_clean, tr_clean, tol):
            return False

    return True


def verify_counitality(
    coalgebra: Coalgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify counitality:
    $(\epsilon \otimes \mathrm{id})\Delta(c) == c == (\mathrm{id} \otimes \epsilon)\Delta(c)$.
    """
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(coalgebra)
    for c in elements:
        delta_c = coalgebra.coproduct(c)

        # Left counitality: sum_{(u, v)} alpha * epsilon(u) * v
        left_eval = coalgebra.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            eps_u = coalgebra.counit(u_basis)
            coeff = sr.mul(alpha, eps_u) if sr is not None else _to_scalar(alpha) * _to_scalar(eps_u)
            scaled_v = coalgebra.smul(coeff, v_basis)
            left_eval = coalgebra.add(left_eval, scaled_v)

        c_clean = _clean_sparse(c, tol, sr)
        if not semiring_elements_equal(_clean_sparse(left_eval, tol, sr), c_clean, tol):
            return False

        # Right counitality: sum_{(u, v)} alpha * epsilon(v) * u
        right_eval = coalgebra.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            eps_v = coalgebra.counit(v_basis)
            coeff = sr.mul(alpha, eps_v) if sr is not None else _to_scalar(alpha) * _to_scalar(eps_v)
            scaled_u = coalgebra.smul(coeff, u_basis)
            right_eval = coalgebra.add(right_eval, scaled_u)

        if not semiring_elements_equal(_clean_sparse(right_eval, tol, sr), c_clean, tol):
            return False

    return True


def verify_antipode_axiom(
    hopf: HopfAlgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify the antipode axiom:
    $$\sum S(c_{(1)}) \cdot c_{(2)} = \epsilon(c) \mathbf{1} = \sum c_{(1)} \cdot S(c_{(2)})$$
    """
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(hopf)
    one = hopf.one
    for c in elements:
        delta_c = hopf.coproduct(c)
        eps_c = hopf.counit(c)
        expected = hopf.smul(eps_c, one)

        # Left condition: sum S(u) * v
        left_val = hopf.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            s_u = hopf.antipode(u_basis)
            prod = hopf.mul(s_u, v_basis)
            scaled = hopf.smul(alpha if sr is not None else _to_scalar(alpha), prod)
            left_val = hopf.add(left_val, scaled)

        exp_clean = _clean_sparse(expected, tol, sr)
        if not semiring_elements_equal(_clean_sparse(left_val, tol, sr), exp_clean, tol):
            return False

        # Right condition: sum u * S(v)
        right_val = hopf.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            s_v = hopf.antipode(v_basis)
            prod = hopf.mul(u_basis, s_v)
            scaled = hopf.smul(alpha if sr is not None else _to_scalar(alpha), prod)
            right_val = hopf.add(right_val, scaled)

        if not semiring_elements_equal(_clean_sparse(right_val, tol, sr), exp_clean, tol):
            return False

    return True


def verify_coalgebra_laws(
    coalgebra: Coalgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Coalgebra:
    - Vector space axioms on (C, +, 0, -, smul)
    - Coassociativity: $(\Delta \otimes \mathrm{id}) \circ \Delta = (\mathrm{id} \otimes \Delta) \circ \Delta$
    - Counitality: $(\epsilon \otimes \mathrm{id})\Delta(c) = c = (\mathrm{id} \otimes \epsilon)\Delta(c)$
    """
    c_elements = _require_samples(c_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_add_comm_group_laws(coalgebra, c_elements, tol, min_count=min_count)

    smul = coalgebra.smul
    add_c = coalgebra.add
    c_zero = coalgebra.zero

    dist = True
    for r in r_elements:
        for c1, c2 in itertools.combinations(c_elements, 2):
            lhs = smul(r, add_c(c1, c2))
            rhs = add_c(smul(r, c1), smul(r, c2))
            if not semiring_elements_equal(lhs, rhs, tol):
                dist = False
                break
        if not dist:
            break

    annihil = True
    for r in r_elements:
        if not semiring_elements_equal(smul(r, c_zero), c_zero, tol):
            annihil = False
            break

    res['scalar_distributivity'] = dist
    res['scalar_zero_annihilation'] = annihil
    res['coassociativity'] = verify_coassociativity(coalgebra, c_elements, tol)
    res['counitality'] = verify_counitality(coalgebra, c_elements, tol)
    return res


def _tensor_mul_generic(
    bialgebra: Bialgebra[Any, Any],
    delta_a: dict[tuple[Any, Any], Any],
    delta_b: dict[tuple[Any, Any], Any],
    sr: Semiring[Any] | None,
    tol: float,
    mul_cache: dict[tuple[Any, Any], dict[Any, Any]],
) -> dict[tuple[Any, Any], Any]:
    """Compute componentwise tensor product multiplication in B (x) B using only public bialgebra ops."""
    out: dict[tuple[Any, Any], Any] = {}
    for (u1, v1), c1 in delta_a.items():
        for (u2, v2), c2 in delta_b.items():
            c12 = sr.mul(c1, c2) if sr is not None else _to_scalar(c1) * _to_scalar(c2)
            u_key = (u1, u2)
            u_prod = mul_cache.get(u_key)
            if u_prod is None:
                u_prod = _carrier_basis(bialgebra.mul(_carrier_basis(u1, sr), _carrier_basis(u2, sr)), sr)
                mul_cache[u_key] = u_prod
            v_key = (v1, v2)
            v_prod = mul_cache.get(v_key)
            if v_prod is None:
                v_prod = _carrier_basis(bialgebra.mul(_carrier_basis(v1, sr), _carrier_basis(v2, sr)), sr)
                mul_cache[v_key] = v_prod
            for uk, uc in u_prod.items():
                for vk, vc in v_prod.items():
                    key = (uk, vk)
                    if sr is not None:
                        term = sr.mul(sr.mul(c12, uc), vc)
                        out[key] = sr.add(out[key], term) if key in out else term
                    else:
                        out[key] = out.get(key, 0.0) + c12 * _to_scalar(uc) * _to_scalar(vc)
    return _clean_sparse(out, tol, sr)


def _check_bialgebra_distributivity_and_bilinearity(
    bialgebra: Bialgebra[R, C],
    r_elements: list[R],
    c_elements: list[C],
    tol: float,
) -> tuple[bool, bool, bool]:
    """Verify ring distributivity and scalar bilinearity of a bialgebra."""
    add = bialgebra.add
    mul = bialgebra.mul
    smul = bialgebra.smul

    left_dist = True
    right_dist = True
    for a, b, c in itertools.product(c_elements, repeat=3):
        if left_dist and not semiring_elements_equal(mul(a, add(b, c)), add(mul(a, b), mul(a, c)), tol):
            left_dist = False
        if right_dist and not semiring_elements_equal(mul(add(a, b), c), add(mul(a, c), mul(b, c)), tol):
            right_dist = False
        if not left_dist and not right_dist:
            break

    bilinear = True
    for r in r_elements:
        for a, b in itertools.product(c_elements, repeat=2):
            lhs = smul(r, mul(a, b))
            rhs1 = mul(smul(r, a), b)
            rhs2 = mul(a, smul(r, b))
            if not semiring_elements_equal(lhs, rhs1, tol) or not semiring_elements_equal(lhs, rhs2, tol):
                bilinear = False
                break
        if not bilinear:
            break

    return left_dist, right_dist, bilinear


def _check_bialgebra_homomorphisms(
    bialgebra: Bialgebra[R, C],
    c_elements: list[C],
    sr: Semiring[Any] | None,
    tol: float,
) -> tuple[bool, bool, bool]:
    """Verify counit homomorphism, exact Delta(1) = 1 (x) 1, and Delta(a * b) = Delta(a) * Delta(b)."""
    one_scalar: Any = sr.one if sr is not None else 1.0
    one = bialgebra.one

    counit_hom = _scalar_close(bialgebra.counit(one), one_scalar, tol, sr)

    one_dict = _carrier_basis(one, sr)
    expected_delta_one: dict[tuple[Any, Any], Any] = {}
    for k1, c1 in one_dict.items():
        for k2, c2 in one_dict.items():
            expected_delta_one[(k1, k2)] = sr.mul(c1, c2) if sr is not None else _to_scalar(c1) * _to_scalar(c2)
    delta_one_clean = _clean_sparse(bialgebra.coproduct(one), tol, sr)
    coprod_unit = semiring_elements_equal(delta_one_clean, _clean_sparse(expected_delta_one, tol, sr), tol)

    cached_counits = [bialgebra.counit(c) for c in c_elements]
    cached_deltas = [bialgebra.coproduct(c) for c in c_elements]
    mul_cache: dict[tuple[Any, Any], dict[Any, Any]] = {}
    coprod_hom = True

    n = len(c_elements)
    for i in range(n):
        a = c_elements[i]
        eps_a = cached_counits[i]
        delta_a = cached_deltas[i]
        for j in range(n):
            b = c_elements[j]
            ab = bialgebra.mul(a, b)
            if counit_hom:
                eps_ab = bialgebra.counit(ab)
                eps_b = cached_counits[j]
                eps_prod = sr.mul(eps_a, eps_b) if sr is not None else _to_scalar(eps_a) * _to_scalar(eps_b)
                if not _scalar_close(eps_ab, eps_prod, tol, sr):
                    counit_hom = False
            if coprod_hom:
                lhs_delta = _clean_sparse(bialgebra.coproduct(ab), tol, sr)
                rhs_delta = _tensor_mul_generic(bialgebra, delta_a, cached_deltas[j], sr, tol, mul_cache)
                if not semiring_elements_equal(lhs_delta, rhs_delta, tol):
                    coprod_hom = False
            if not counit_hom and not coprod_hom:
                break
        if not counit_hom and not coprod_hom:
            break

    return counit_hom, coprod_unit, coprod_hom


def verify_bialgebra_laws(
    bialgebra: Bialgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Bialgebra:
    - Coalgebra axioms
    - Monoid / Algebra axioms for multiplication, distributivity, and scalar bilinearity
    - Homomorphism compatibility of $\Delta$ and $\epsilon$ with multiplication and unit
    """
    c_elements = _require_samples(c_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_coalgebra_laws(bialgebra, r_elements, c_elements, tol, min_count=min_count)
    res.update(verify_monoid_laws(bialgebra, c_elements, tol, min_count=min_count))

    left_dist, right_dist, bilinear = _check_bialgebra_distributivity_and_bilinearity(
        bialgebra, r_elements, c_elements, tol
    )
    sr = _coeff_semiring(bialgebra)
    counit_hom, coprod_unit, coprod_hom = _check_bialgebra_homomorphisms(bialgebra, c_elements, sr, tol)

    res['left_distributivity'] = left_dist
    res['right_distributivity'] = right_dist
    res['scalar_bilinearity'] = bilinear
    res['counit_homomorphism'] = counit_hom
    res['coproduct_unit_preservation'] = coprod_unit
    res['coproduct_homomorphism'] = coprod_hom
    return res


def verify_hopf_algebra_laws(
    hopf: HopfAlgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Hopf Algebra:
    - Bialgebra axioms
    - Antipode axiom: $\mu \circ (S \otimes \mathrm{id}) \circ \Delta = \eta \circ \epsilon$
    """
    r_elements = _require_samples(r_samples, min_count=min_count)
    c_elements = _require_samples(c_samples, min_count=min_count)
    res = verify_bialgebra_laws(hopf, r_elements, c_elements, tol, min_count=min_count)
    res['antipode_axiom'] = verify_antipode_axiom(hopf, c_elements, tol)
    return res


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
    group_hom, equiv_inv = _check_lifted_group_homomorphism(
        k0, target_group, monoid_map, m_elements, tol
    )
    return {
        'monoid_homomorphism': monoid_hom,
        'embedding_factorization': factorization,
        'formal_difference_law': difference_law,
        'lifted_group_homomorphism': group_hom,
        'equivalence_invariance': equiv_inv,
    }
