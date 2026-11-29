"""Ring, field, module, homomorphism, ideal, quotient, and non-associative algebra verifiers."""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

from algebrax.algebra import (
    Algebra,
    CommRing,
    DivisionRing,
    Field,
    Module,
    NonAssocAlgebra,
    NonAssocRing,
    Ring,
    Semimodule,
    Semiring,
)
from algebrax.algebra._homomorphisms import RingHom
from algebrax.algebra._ideals import Ideal
from algebrax.algebra._quotient import QuotientRing
from algebrax.verification._common import _require_samples, semiring_elements_equal
from algebrax.verification._magma_group import (
    _elements_eq,
    verify_add_comm_group_laws,
    verify_add_comm_monoid_laws,
    verify_monoid_laws,
)

Cod = TypeVar('Cod')
Dom = TypeVar('Dom')
M = TypeVar('M')
R = TypeVar('R')
V = TypeVar('V')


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

    skew = True
    for a in m_elements:
        if not semiring_elements_equal(bracket(a, a), zero, tol):
            skew = False
            break
    for a, b in itertools.combinations(m_elements, 2):
        if not semiring_elements_equal(bracket(a, b), neg(bracket(b, a)), tol):
            skew = False
            break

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
