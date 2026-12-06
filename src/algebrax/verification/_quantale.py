r"""
Quantale, non-associative quantale, Kleene-Hopf bialgebra, and differential-Kleene verifiers.

Provides property-based axiom and invariant verifiers for:
- The quantale family: original associative quantales (`verify_quantale_laws`), unital quantales
  (`verify_unital_quantale_laws`), and their non-associative counterparts
  (`verify_non_assoc_quantale_laws`, `verify_unital_non_assoc_quantale_laws`)
- Special & exceptional Jordan quantales (`verify_jordan_quantale_laws`,
  `verify_jordan_specialness_criterion`)
- Three-tier subtraction-free Artin-Moufang hierarchy (`verify_alternative_quantale_laws`,
  `verify_flexible_alternative_quantale_laws`, `verify_moufang_quantale_laws`,
  `verify_artin_moufang_tier`)
- Idempotent semibialgebras and Kleene-Hopf bialgebras (`verify_semibialgebra_laws`,
  `verify_kleene_hopf_laws`, `classify_kleene_hopf_phase`)
- Unital-drift differential Kleene algebras (`verify_unital_drift_star_law`)
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Mapping
from typing import Any, TypeVar

from algebrax.algebra._hopf import KleeneHopfBialgebra, Semibialgebra
from algebrax.algebra._lattice import NonAssocQuantale, Quantale, UnitalNonAssocQuantale, UnitalQuantale
from algebrax.algebra._mixins import LawCocommutative, LawCommutative
from algebrax.algebra._non_assoc import (
    AlternativeQuantale,
    FlexibleAlternativeQuantale,
    JordanQuantale,
    MoufangQuantale,
)
from algebrax.verification._common import _require_samples, semiring_elements_equal
from algebrax.verification._lattice import (
    _resolve_lattice_samples,
    verify_complete_lattice_laws,
    verify_residuated_lattice_laws,
)

V = TypeVar('V')

__all__ = [
    'classify_kleene_hopf_phase',
    'verify_alternative_quantale_laws',
    'verify_artin_moufang_tier',
    'verify_flexible_alternative_quantale_laws',
    'verify_jordan_quantale_laws',
    'verify_jordan_specialness_criterion',
    'verify_kleene_hopf_laws',
    'verify_moufang_quantale_laws',
    'verify_non_assoc_quantale_laws',
    'verify_quantale_laws',
    'verify_semibialgebra_laws',
    'verify_unital_drift_star_law',
    'verify_unital_non_assoc_quantale_laws',
    'verify_unital_quantale_laws',
]


def _resolve_samples(structure: Any, samples: Iterable[V] | None, min_count: int) -> list[V]:
    """Resolve explicit samples or fall back to `.elements` on finite structures."""
    return _resolve_lattice_samples(structure, samples, min_count=min_count)


# =============================================================================
# 1. Quantale Family (associative / non-associative x non-unital / unital)
# =============================================================================


def _verify_quantale_core(
    quantale: Any,
    elements: list[V],
    tol: float,
    min_count: int,
    *,
    associative: bool,
) -> dict[str, bool]:
    r"""Verify the unit-free quantale axioms shared by all four protocols.

    Checks complete-lattice laws, empty/subset join preservation of the product in each argument
    ($a \cdot \bigvee S = \bigvee_{s \in S} (a \cdot s)$ and symmetrically), bilateral Galois residuation, and,
    when `associative` is true, associativity of the product.
    """
    res = verify_complete_lattice_laws(quantale, elements, tol=tol, min_count=min_count)

    join = quantale.join
    join_all = quantale.join_all
    mul = quantale.mul
    bot = quantale.bot
    ldiv = quantale.ldiv
    rdiv = quantale.rdiv

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    empty_join = join_all(())
    empty_join_pres = all(eq(mul(a, empty_join), bot) and eq(mul(empty_join, a), bot) for a in elements)

    subsets: list[tuple[V, ...]] = [(x,) for x in elements]
    subsets.extend(itertools.combinations(elements, 2))
    subsets.append(tuple(elements))

    subset_join_pres = True
    for a in elements:
        for sub in subsets:
            sup = join_all(sub)
            lhs_r = mul(a, sup)
            rhs_r = join_all(mul(a, s) for s in sub)
            lhs_l = mul(sup, a)
            rhs_l = join_all(mul(s, a) for s in sub)
            if not (eq(lhs_r, rhs_r) and eq(lhs_l, rhs_l)):
                subset_join_pres = False
                break
        if not subset_join_pres:
            break

    res['empty_join_preservation'] = empty_join_pres
    res['subset_join_preservation'] = subset_join_pres
    res['left_residuation'] = all(
        leq(mul(a, x), b) == leq(x, ldiv(a, b)) for a, b, x in itertools.product(elements, repeat=3)
    )
    res['right_residuation'] = all(
        leq(mul(x, b), a) == leq(x, rdiv(a, b)) for a, b, x in itertools.product(elements, repeat=3)
    )
    if associative:
        res['mul_associativity'] = all(
            eq(mul(mul(a, b), c), mul(a, mul(b, c))) for a, b, c in itertools.product(elements, repeat=3)
        )
    return res


def _verify_quantale_unit_and_star(
    quantale: Any,
    elements: list[V],
    tol: float,
    *,
    associative: bool,
) -> dict[str, bool]:
    r"""Verify the two-sided unit and, when `star` is defined, the Kleene closure laws.

    `star(a)` is always checked as the *left-nested* least fixed point of $y \mapsto \mathbf{1} \vee a \cdot y$:
    the unfold equation and leastness among all pre-fixed points. The right unfold and the induction laws
    ($a \cdot b \le b \Rightarrow a^* \cdot b \le b$ and symmetrically) rely on associativity and are only
    checked when `associative` is true.
    """
    join = quantale.join
    mul = quantale.mul
    one = quantale.one

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    res: dict[str, bool] = {'mul_identity': all(eq(mul(a, one), a) and eq(mul(one, a), a) for a in elements)}

    star_fn = getattr(quantale, 'star', None)
    if not callable(star_fn):
        return res

    res['star_left_unfold'] = all(eq(join(one, mul(a, star_fn(a))), star_fn(a)) for a in elements)
    res['star_least_prefixpoint'] = all(
        (not leq(join(one, mul(a, y)), y)) or leq(star_fn(a), y) for a, y in itertools.product(elements, repeat=2)
    )
    if associative:
        res['star_right_unfold'] = all(eq(join(one, mul(star_fn(a), a)), star_fn(a)) for a in elements)
        res['star_left_induction'] = all(
            (not leq(mul(a, b), b)) or leq(mul(star_fn(a), b), b) for a, b in itertools.product(elements, repeat=2)
        )
        res['star_right_induction'] = all(
            (not leq(mul(b, a), b)) or leq(mul(b, star_fn(a)), b) for a, b in itertools.product(elements, repeat=2)
        )
    return res


def verify_quantale_laws(
    quantale: Quantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify original (associative, non-unital) quantale axioms: complete lattice, bilateral
    empty/subset join preservation ($a \cdot \bigvee S = \bigvee_{s \in S} (a \cdot s)$), bilateral Galois
    residuation, and associativity of the product.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    return _verify_quantale_core(quantale, elements, tol, min_count, associative=True)


def verify_unital_quantale_laws(
    quantale: UnitalQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify associative unital quantale axioms: everything in `verify_quantale_laws`, the residuated-lattice
    laws, the two-sided unit, and—when `star` is defined—Kleene star unfold, leastness and induction axioms.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = _verify_quantale_core(quantale, elements, tol, min_count, associative=True)
    res.update(verify_residuated_lattice_laws(quantale, elements, tol=tol, min_count=min_count))
    res.update(_verify_quantale_unit_and_star(quantale, elements, tol, associative=True))
    return res


def verify_non_assoc_quantale_laws(
    quantale: NonAssocQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify non-associative, non-unital quantale axioms: complete lattice, bilateral empty/subset join
    preservation, and bilateral Galois residuation. Associativity is deliberately *not* checked.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    return _verify_quantale_core(quantale, elements, tol, min_count, associative=False)


def verify_unital_non_assoc_quantale_laws(
    quantale: UnitalNonAssocQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify unital non-associative quantale axioms: everything in `verify_non_assoc_quantale_laws`, the
    two-sided unit, and—when `star` is defined—the left-nested least fixed point laws of
    $y \mapsto \mathbf{1} \vee a \cdot y$ (unfold and leastness). Associativity-dependent star laws
    (right unfold, induction) are not checked.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = _verify_quantale_core(quantale, elements, tol, min_count, associative=False)
    res.update(_verify_quantale_unit_and_star(quantale, elements, tol, associative=False))
    return res


# =============================================================================
# 2. Jordan Quantales & Specialness Criterion
# =============================================================================


def _verify_idempotent_non_assoc_base(
    q: Any,
    elements: list[V],
    tol: float,
) -> dict[str, bool]:
    """Verify idempotent join-semilattice, multiplicative identity, zero annihilation,
    bilateral join distributivity, and bilateral Galois residuation without associativity.
    """
    add = q.add
    zero = q.zero
    one = q.one
    mul = q.mul
    ldiv = q.ldiv
    rdiv = q.rdiv

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(add(u, v), v)

    add_assoc = all(eq(add(add(a, b), c), add(a, add(b, c))) for a, b, c in itertools.product(elements, repeat=3))
    add_comm = all(eq(add(a, b), add(b, a)) for a, b in itertools.product(elements, repeat=2))
    add_id = all(eq(add(a, zero), a) and eq(add(zero, a), a) for a in elements)
    add_idem = all(eq(add(a, a), a) for a in elements)

    mul_id = all(eq(mul(a, one), a) and eq(mul(one, a), a) for a in elements)
    zero_annihil = all(eq(mul(zero, a), zero) and eq(mul(a, zero), zero) for a in elements)
    left_dist = all(
        eq(mul(a, add(b, c)), add(mul(a, b), mul(a, c))) for a, b, c in itertools.product(elements, repeat=3)
    )
    right_dist = all(
        eq(mul(add(a, b), c), add(mul(a, c), mul(b, c))) for a, b, c in itertools.product(elements, repeat=3)
    )
    left_res = all(leq(mul(a, x), b) == leq(x, ldiv(a, b)) for a, b, x in itertools.product(elements, repeat=3))
    right_res = all(leq(mul(x, b), a) == leq(x, rdiv(a, b)) for a, b, x in itertools.product(elements, repeat=3))

    return {
        'add_associativity': add_assoc,
        'add_commutativity': add_comm,
        'add_identity': add_id,
        'add_idempotency': add_idem,
        'mul_identity': mul_id,
        'zero_annihilation': zero_annihil,
        'left_distributivity': left_dist,
        'right_distributivity': right_dist,
        'left_residuation': left_res,
        'right_residuation': right_res,
    }


def verify_jordan_quantale_laws(
    quantale: JordanQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Jordan quantale axioms: idempotent join-semilattice, unit, zero annihilation,
    bilateral distributivity, commutativity ($a \circ b = b \circ a$), Jordan identity
    ($(a \circ b) \circ a^2 = a \circ (b \circ a^2)$), and symmetric Galois residuation.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = _verify_idempotent_non_assoc_base(quantale, elements, tol)

    mul = quantale.mul
    ldiv = quantale.ldiv
    rdiv = quantale.rdiv

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    comm = all(eq(mul(a, b), mul(b, a)) for a, b in itertools.product(elements, repeat=2))
    jordan_id = all(
        eq(mul(mul(a, b), mul(a, a)), mul(a, mul(b, mul(a, a)))) for a, b in itertools.product(elements, repeat=2)
    )
    sym_res = all(eq(ldiv(a, b), rdiv(b, a)) for a, b in itertools.product(elements, repeat=2))

    res['mul_commutativity'] = comm
    res['jordan_identity'] = jordan_id
    res['symmetric_residuation'] = sym_res
    return res


def verify_jordan_specialness_criterion(
    quantale: JordanQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Test the subtraction-free Jordan specialness criterion $(a \multimap_\circ a)^2 \le a \multimap_\circ a$.

    Passes on every special Jordan quantale (such as $J_4$ and `TropicalMatrixJordanQuantale`),
    and falsifies on exceptional Jordan quantales (such as $E_5$, where $e = 2 \multimap_\circ 2 = 4$
    satisfies $e \circ e = 3 \nleq 4$).
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    add = quantale.add
    mul = quantale.mul
    jdiv_fn = getattr(quantale, 'jdiv', None)
    residual = jdiv_fn if callable(jdiv_fn) else quantale.ldiv

    def leq(u: V, v: V) -> bool:
        return semiring_elements_equal(add(u, v), v, tol)

    closed = True
    for a in elements:
        endo = residual(a, a)
        if not leq(mul(endo, endo), endo):
            closed = False
            break

    return {'endomorphism_square_closed': closed}


# =============================================================================
# 3. Three-Tier Artin-Moufang Alternative Quantales
# =============================================================================


def verify_alternative_quantale_laws(
    quantale: AlternativeQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Tier-1 `AlternativeQuantale` axioms (without assuming flexibility or Moufang)."""
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = _verify_idempotent_non_assoc_base(quantale, elements, tol)
    mul = quantale.mul

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    left_alt = all(eq(mul(mul(a, a), b), mul(a, mul(a, b))) for a, b in itertools.product(elements, repeat=2))
    right_alt = all(eq(mul(mul(b, a), a), mul(b, mul(a, a))) for a, b in itertools.product(elements, repeat=2))
    res['left_alternative'] = left_alt
    res['right_alternative'] = right_alt
    return res


def verify_flexible_alternative_quantale_laws(
    quantale: FlexibleAlternativeQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Tier-2 `FlexibleAlternativeQuantale` axioms (left/right alternativity + flexibility)."""
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = verify_alternative_quantale_laws(quantale, elements, tol=tol, min_count=min_count)
    mul = quantale.mul

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    res['flexible'] = all(eq(mul(mul(a, b), a), mul(a, mul(b, a))) for a, b in itertools.product(elements, repeat=2))
    return res


def verify_moufang_quantale_laws(
    quantale: MoufangQuantale[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Tier-3 `MoufangQuantale` axioms (alternative + flexible + all three Moufang identities)."""
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    res = verify_flexible_alternative_quantale_laws(quantale, elements, tol=tol, min_count=min_count)
    mul = quantale.mul

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    left_m = True
    right_m = True
    middle_m = True
    for a, b, c in itertools.product(elements, repeat=3):
        if left_m and not eq(mul(a, mul(b, mul(a, c))), mul(mul(mul(a, b), a), c)):
            left_m = False
        if right_m and not eq(mul(mul(mul(c, a), b), a), mul(c, mul(a, mul(b, a)))):
            right_m = False
        if middle_m and not eq(mul(mul(a, b), mul(c, a)), mul(mul(a, mul(b, c)), a)):
            middle_m = False
        if not (left_m or right_m or middle_m):
            break

    res['left_moufang'] = left_m
    res['right_moufang'] = right_m
    res['middle_moufang'] = middle_m
    return res


def verify_artin_moufang_tier(
    quantale: Any,
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, Any]:
    r"""Classify a quantale or magma along the subtraction-free Artin-Moufang hierarchy.

    Returns boolean witnesses for `left_alternative`, `right_alternative`, `alternative`,
    `flexible`, `left_moufang`, `right_moufang`, `middle_moufang`, `moufang`, and `associative`,
    together with the highest satisfied `'tier'` label in
    `{'Associative', 'Moufang', 'Flexible', 'Alternative', 'None'}`.
    """
    elements = _resolve_samples(quantale, samples, min_count=min_count)
    mul = quantale.mul

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    left_alt = all(eq(mul(mul(a, a), b), mul(a, mul(a, b))) for a, b in itertools.product(elements, repeat=2))
    right_alt = all(eq(mul(mul(b, a), a), mul(b, mul(a, a))) for a, b in itertools.product(elements, repeat=2))
    alt = left_alt and right_alt
    flexible = all(eq(mul(mul(a, b), a), mul(a, mul(b, a))) for a, b in itertools.product(elements, repeat=2))

    left_m = True
    right_m = True
    middle_m = True
    assoc = True
    for a, b, c in itertools.product(elements, repeat=3):
        if assoc and not eq(mul(mul(a, b), c), mul(a, mul(b, c))):
            assoc = False
        if left_m and not eq(mul(a, mul(b, mul(a, c))), mul(mul(mul(a, b), a), c)):
            left_m = False
        if right_m and not eq(mul(mul(mul(c, a), b), a), mul(c, mul(a, mul(b, a)))):
            right_m = False
        if middle_m and not eq(mul(mul(a, b), mul(c, a)), mul(mul(a, mul(b, c)), a)):
            middle_m = False
        if not (assoc or left_m or right_m or middle_m):
            break

    moufang = left_m and right_m and middle_m
    if assoc:
        tier = 'Associative'
    elif alt and flexible and moufang:
        tier = 'Moufang'
    elif alt and flexible:
        tier = 'Flexible'
    elif alt:
        tier = 'Alternative'
    else:
        tier = 'None'

    return {
        'left_alternative': left_alt,
        'right_alternative': right_alt,
        'alternative': alt,
        'flexible': flexible,
        'left_moufang': left_m,
        'right_moufang': right_m,
        'middle_moufang': middle_m,
        'moufang': moufang,
        'associative': assoc,
        'tier': tier,
    }


# =============================================================================
# 4. Idempotent Semibialgebras & Kleene-Hopf Bialgebras
# =============================================================================


def _lift_basis(b: Any, atom: Any) -> Any:
    """Lift a coproduct basis atom into a carrier element of `b`."""
    if isinstance(b.one, (frozenset, set)):
        return atom if isinstance(atom, (frozenset, set)) else frozenset({atom})
    if isinstance(b.one, Mapping):
        return atom if isinstance(atom, Mapping) else {atom: True}
    return atom


def _support_atoms(carrier: Any) -> tuple[Any, ...]:
    """Extract basis atoms from a Boolean set or mapping carrier."""
    if isinstance(carrier, (frozenset, set)):
        return tuple(carrier)
    if isinstance(carrier, Mapping):
        return tuple(k for k, v in carrier.items() if v)
    return (carrier,)


def _coproduct_support(delta: Mapping[tuple[Any, Any], Any]) -> set[tuple[Any, Any]]:
    """Return active `(u, v)` basis pairs with truthy Boolean weight."""
    return {(u, v) for (u, v), coeff in delta.items() if coeff}


def verify_semibialgebra_laws(
    bialgebra: Semibialgebra[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify subtraction-free idempotent `Semibialgebra` axioms: idempotent semiring,
    coassociativity, counitality, and bialgebra homomorphism compatibility
    ($\Delta(ab) = \Delta(a)\Delta(b)$, $\Delta(\mathbf{1}) = \mathbf{1} \otimes \mathbf{1}$,
    $\epsilon(ab) = \epsilon(a) \land \epsilon(b)$, $\epsilon(\mathbf{1}) = \top$).
    """
    elements = _require_samples(samples, min_count=min_count)
    add = bialgebra.add
    mul = bialgebra.mul
    zero = bialgebra.zero
    one = bialgebra.one
    coprod = bialgebra.coproduct
    counit = bialgebra.counit

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    add_assoc = all(eq(add(add(a, b), c), add(a, add(b, c))) for a, b, c in itertools.product(elements, repeat=3))
    add_comm = all(eq(add(a, b), add(b, a)) for a, b in itertools.product(elements, repeat=2))
    add_id = all(eq(add(a, zero), a) and eq(add(zero, a), a) for a in elements)
    add_idem = all(eq(add(a, a), a) for a in elements)

    mul_assoc = all(eq(mul(mul(a, b), c), mul(a, mul(b, c))) for a, b, c in itertools.product(elements, repeat=3))
    mul_id = all(eq(mul(a, one), a) and eq(mul(one, a), a) for a in elements)
    left_dist = all(
        eq(mul(a, add(b, c)), add(mul(a, b), mul(a, c))) for a, b, c in itertools.product(elements, repeat=3)
    )
    right_dist = all(
        eq(mul(add(a, b), c), add(mul(a, c), mul(b, c))) for a, b, c in itertools.product(elements, repeat=3)
    )
    left_annihil = all(eq(mul(zero, a), zero) for a in elements)
    right_annihil = all(eq(mul(a, zero), zero) for a in elements)

    coassoc = True
    counit_ok = True
    for x in elements:
        dx = _coproduct_support(coprod(x))
        left_triples: set[tuple[Any, Any, Any]] = set()
        right_triples: set[tuple[Any, Any, Any]] = set()
        left_re = zero
        right_re = zero
        for u, v in dx:
            lu = _lift_basis(bialgebra, u)
            lv = _lift_basis(bialgebra, v)
            for p, q in _coproduct_support(coprod(lu)):
                left_triples.add((p, q, v))
            for p, q in _coproduct_support(coprod(lv)):
                right_triples.add((u, p, q))
            if counit(lu):
                left_re = add(left_re, lv)
            if counit(lv):
                right_re = add(right_re, lu)
        if left_triples != right_triples:
            coassoc = False
        if not (eq(left_re, x) and eq(right_re, x)):
            counit_ok = False

    unit_supp = _coproduct_support(coprod(one))
    coprod_unit = len(unit_supp) == 1 and all(
        eq(_lift_basis(bialgebra, u), one) and eq(_lift_basis(bialgebra, v), one) for u, v in unit_supp
    )
    counit_unit = bool(counit(one)) and (not bool(counit(zero)))

    counit_mult = all(
        bool(counit(mul(a, b))) == (bool(counit(a)) and bool(counit(b)))
        for a, b in itertools.product(elements, repeat=2)
    )

    coprod_mult = True
    for a, b in itertools.product(elements, repeat=2):
        lhs = _coproduct_support(coprod(mul(a, b)))
        da = _coproduct_support(coprod(a))
        db = _coproduct_support(coprod(b))
        rhs: set[tuple[Any, Any]] = set()
        for u1, v1 in da:
            lu1 = _lift_basis(bialgebra, u1)
            lv1 = _lift_basis(bialgebra, v1)
            for u2, v2 in db:
                u_prod = mul(lu1, _lift_basis(bialgebra, u2))
                v_prod = mul(lv1, _lift_basis(bialgebra, v2))
                for uk in _support_atoms(u_prod):
                    for vk in _support_atoms(v_prod):
                        rhs.add((uk, vk))
        if lhs != rhs:
            coprod_mult = False
            break

    return {
        'add_associativity': add_assoc,
        'add_commutativity': add_comm,
        'add_identity': add_id,
        'add_idempotency': add_idem,
        'mul_associativity': mul_assoc,
        'mul_identity': mul_id,
        'left_distributivity': left_dist,
        'right_distributivity': right_dist,
        'left_annihilation': left_annihil,
        'right_annihilation': right_annihil,
        'coassociativity': coassoc,
        'counitality': counit_ok,
        'coproduct_unit': coprod_unit,
        'counit_unit': counit_unit,
        'counit_multiplicative': counit_mult,
        'coproduct_multiplicative': coprod_mult,
    }


def _convolve_with_id_left(b: Any, f_map: Any, x: Any) -> Any:
    """Compute (id * f)(x) = sum_{(u, v) in Delta(x)} u * f(v)."""
    acc = b.zero
    for u, v in _coproduct_support(b.coproduct(x)):
        term = b.mul(_lift_basis(b, u), f_map(_lift_basis(b, v)))
        acc = b.add(acc, term)
    return acc


def _convolve_with_id_right(b: Any, f_map: Any, x: Any) -> Any:
    """Compute (f * id)(x) = sum_{(u, v) in Delta(x)} f(u) * v."""
    acc = b.zero
    for u, v in _coproduct_support(b.coproduct(x)):
        term = b.mul(f_map(_lift_basis(b, u)), _lift_basis(b, v))
        acc = b.add(acc, term)
    return acc


def verify_kleene_hopf_laws(
    bialgebra: KleeneHopfBialgebra[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify `KleeneHopfBialgebra` axioms: all `Semibialgebra` axioms plus convolution
    Kleene star bounds ($\eta\epsilon(x) \le \circledast(x)$, $x \le \circledast(x)$),
    additivity, unfold inclusions, and—when commutative or cocommutative—idempotence and
    lax/exact homomorphism phase-boundary laws.
    """
    elements = _require_samples(samples, min_count=min_count)
    res = verify_semibialgebra_laws(bialgebra, elements, tol=tol, min_count=min_count)

    add = bialgebra.add
    mul = bialgebra.mul
    zero = bialgebra.zero
    one = bialgebra.one
    counit = bialgebra.counit
    conv_star = bialgebra.conv_star

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(add(u, v), v)

    def eta_eps(x: V) -> V:
        return one if counit(x) else zero

    unit_bound = all(leq(eta_eps(x), conv_star(x)) for x in elements)
    id_bound = all(leq(x, conv_star(x)) for x in elements)
    additive = all(
        eq(conv_star(add(a, b)), add(conv_star(a), conv_star(b))) for a, b in itertools.product(elements, repeat=2)
    )
    left_unfold = all(
        leq(conv_star(x), add(eta_eps(x), _convolve_with_id_left(bialgebra, conv_star, x))) for x in elements
    )
    right_unfold = all(
        leq(conv_star(x), add(eta_eps(x), _convolve_with_id_right(bialgebra, conv_star, x))) for x in elements
    )

    res['conv_star_unit_bound'] = unit_bound
    res['conv_star_id_bound'] = id_bound
    res['conv_star_additive'] = additive
    res['conv_star_left_unfold_bound'] = left_unfold
    res['conv_star_right_unfold_bound'] = right_unfold

    if isinstance(bialgebra, (LawCommutative, LawCocommutative)):
        res['conv_star_idempotent'] = all(eq(conv_star(conv_star(x)), conv_star(x)) for x in elements)
        res['conv_star_lax_homomorphism'] = all(
            leq(mul(conv_star(a), conv_star(b)), conv_star(mul(a, b)))
            for a, b in itertools.product(elements, repeat=2)
        )
    if isinstance(bialgebra, LawCommutative):
        res['conv_star_exact_homomorphism'] = all(
            eq(mul(conv_star(a), conv_star(b)), conv_star(mul(a, b)))
            for a, b in itertools.product(elements, repeat=2)
        )

    return res


def classify_kleene_hopf_phase(
    bialgebra: KleeneHopfBialgebra[V],
    samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, Any]:
    r"""Classify a `KleeneHopfBialgebra` in the 2x2 commutativity/cocommutativity phase diagram.

    Returns diagnostic booleans for `commutative`, `cocommutative`, `conv_star_idempotent`,
    `conv_star_lax_homomorphism`, `conv_star_exact_homomorphism`, and the `'quadrant'` label.
    """
    elements = _require_samples(samples, min_count=min_count)
    add = bialgebra.add
    mul = bialgebra.mul
    coprod = bialgebra.coproduct
    conv_star = bialgebra.conv_star

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(add(u, v), v)

    comm = all(eq(mul(a, b), mul(b, a)) for a, b in itertools.product(elements, repeat=2))
    cocomm = all(
        _coproduct_support(coprod(x)) == {(v, u) for u, v in _coproduct_support(coprod(x))} for x in elements
    )
    idemp = all(eq(conv_star(conv_star(x)), conv_star(x)) for x in elements)
    lax_hom = all(
        leq(mul(conv_star(a), conv_star(b)), conv_star(mul(a, b))) for a, b in itertools.product(elements, repeat=2)
    )
    exact_hom = all(
        eq(mul(conv_star(a), conv_star(b)), conv_star(mul(a, b))) for a, b in itertools.product(elements, repeat=2)
    )

    if comm and cocomm:
        quadrant = 'commutative_cocommutative'
    elif comm:
        quadrant = 'commutative_non_cocommutative'
    elif cocomm:
        quadrant = 'non_commutative_cocommutative'
    else:
        quadrant = 'non_commutative_non_cocommutative'

    return {
        'commutative': comm,
        'cocommutative': cocomm,
        'conv_star_idempotent': idemp,
        'conv_star_lax_homomorphism': lax_hom,
        'conv_star_exact_homomorphism': exact_hom,
        'quadrant': quadrant,
    }


# =============================================================================
# 5. Unital-Drift Differential Kleene Algebras
# =============================================================================


def verify_unital_drift_star_law(
    algebra: Any,
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Verify positive Leibniz derivation axioms and the exact unital-drift star law
    $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$ on a differential
    Kleene algebra.
    """
    elements = _resolve_samples(algebra, samples, min_count=min_count)
    zero = algebra.zero
    one = algebra.one
    add = algebra.add
    mul = algebra.mul
    star = algebra.star
    diff = algebra.diff
    diff_star = algebra.diff_star

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    diff_zero = eq(diff(zero), zero)
    diff_add = all(eq(diff(add(a, b)), add(diff(a), diff(b))) for a, b in itertools.product(elements, repeat=2))
    leibniz = all(
        eq(diff(mul(a, b)), add(mul(diff(a), b), mul(a, diff(b)))) for a, b in itertools.product(elements, repeat=2)
    )
    dstar_idem = all(eq(diff_star(diff_star(a)), diff_star(a)) for a in elements)
    dstar_mult = all(
        eq(diff_star(mul(a, b)), mul(diff_star(a), diff_star(b))) for a, b in itertools.product(elements, repeat=2)
    )
    dstar_one = diff_star(one)
    drift_star = all(eq(diff_star(star(a)), mul(dstar_one, star(diff_star(a)))) for a in elements)

    return {
        'diff_preserves_zero': diff_zero,
        'diff_additive': diff_add,
        'positive_leibniz_rule': leibniz,
        'diff_star_idempotent': dstar_idem,
        'diff_star_multiplicative': dstar_mult,
        'unital_drift_star_law': drift_star,
    }
