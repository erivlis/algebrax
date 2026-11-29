"""Method of Manufactured Solutions (MMS) & Axiomatic Verification for Categories, Lattices, Tries & Rings.

Verifies:
- Category theory: Kleisli monad laws, Left Kan extensions, MatrixCategory Lawvere metrics,
  SimplicialPathGroupoid homotopy obstruction, and Cartesian Closed Category exponential adjunction.
- Distributive lattices & Pythagorean mean inequalities via Hypothesis.
- AlgebraicTrie prefix-tree semiring homomorphisms.
- QuotientRing First Isomorphism Theorem.
"""

from __future__ import annotations

import math
from fractions import Fraction

import pytest

from algebrax.category import kan_extension_left, kleisli_compose
from algebrax.lattice import (
    average,
    difference,
    exclude,
    exclusive,
    geometric_mean,
    harmonic_mean,
    join,
    mask,
    meet,
    product,
    ratio,
    symmetric_difference,
)
from algebrax.semiring import BooleanSemiring, StandardSemiring, TropicalSemiring
from algebrax.trie import AlgebraicTrie

hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

pytestmark = [pytest.mark.verification, pytest.mark.axiomatic]


def test_category_kleisli_monad_laws_and_kan_extension() -> None:
    """Verify Kleisli monad laws (left/right identity & associativity) over Fraction, Tropical & Boolean."""
    sr_q = StandardSemiring(Fraction)
    eta = {i: {i: Fraction(1)} for i in range(3)}
    f = {0: {0: Fraction(1, 2), 1: Fraction(1, 3)}, 1: {2: Fraction(3, 4)}, 2: {0: Fraction(-2, 5)}}
    g = {0: {1: Fraction(2), 2: Fraction(-1, 2)}, 1: {0: Fraction(3, 5)}, 2: {1: Fraction(4, 3), 2: Fraction(1)}}
    h = {0: {0: Fraction(1), 2: Fraction(2)}, 1: {1: Fraction(-3, 2)}, 2: {0: Fraction(1, 4), 1: Fraction(5, 6)}}

    assert kleisli_compose(f, eta, semiring=sr_q) == f
    assert kleisli_compose(eta, f, semiring=sr_q) == f

    lhs_q = kleisli_compose(kleisli_compose(f, g, semiring=sr_q), h, semiring=sr_q)
    rhs_q = kleisli_compose(f, kleisli_compose(g, h, semiring=sr_q), semiring=sr_q)
    assert lhs_q == rhs_q

    lan_step = kan_extension_left(h, kan_extension_left(g, f, semiring=sr_q), semiring=sr_q)
    lan_comp = kan_extension_left(kleisli_compose(g, h, semiring=sr_q), f, semiring=sr_q)
    assert lan_step == lan_comp

    sr_trop = TropicalSemiring()
    eta_trop = {i: {i: 0.0} for i in range(3)}
    f_t = {0: {1: 2.5, 2: 5.0}, 1: {2: 1.5}, 2: {0: 3.0}}
    g_t = {0: {0: 1.0}, 1: {2: 2.0, 0: 4.0}, 2: {1: 0.5}}
    h_t = {0: {2: 1.0}, 1: {0: 2.5}, 2: {2: 3.5}}

    assert kleisli_compose(f_t, eta_trop, semiring=sr_trop) == f_t
    assert kleisli_compose(eta_trop, f_t, semiring=sr_trop) == f_t
    assert kleisli_compose(kleisli_compose(f_t, g_t, semiring=sr_trop), h_t, semiring=sr_trop) == kleisli_compose(
        f_t, kleisli_compose(g_t, h_t, semiring=sr_trop), semiring=sr_trop
    )

    sr_bool = BooleanSemiring()
    f_b = {0: {1: True}, 1: {2: True}, 2: {0: True}}
    g_b = {0: {2: True}, 1: {0: True, 1: True}, 2: {1: True}}
    h_b = {0: {0: True}, 1: {2: True}, 2: {0: True, 2: True}}
    assert kleisli_compose(kleisli_compose(f_b, g_b, semiring=sr_bool), h_b, semiring=sr_bool) == kleisli_compose(
        f_b, kleisli_compose(g_b, h_b, semiring=sr_bool), semiring=sr_bool
    )


pos_dict_strategy = st.dictionaries(
    keys=st.sampled_from(['a', 'b', 'c', 'd']),
    values=st.floats(min_value=0.5, max_value=50.0, allow_nan=False, allow_infinity=False),
    min_size=1,
    max_size=4,
)


@settings(max_examples=40, deadline=None)
@given(a=pos_dict_strategy, b=pos_dict_strategy, c=pos_dict_strategy)
def test_hypothesis_distributive_lattice_laws_and_means(
    a: dict[str, float],
    b: dict[str, float],
    c: dict[str, float],
) -> None:
    """Verify distributive lattice axioms for join/meet and HM <= GM <= AM inequality on positive mappings."""
    assert join(a, a) == a
    assert meet(a, a) == a

    assert join(a, b) == join(b, a)
    assert meet(a, b) == meet(b, a)

    assert join(join(a, b), c) == join(a, join(b, c))
    assert meet(meet(a, b), c) == meet(a, meet(b, c))

    assert join(a, meet(a, b)) == a
    assert meet(a, join(a, b)) == a

    assert meet(a, join(b, c)) == join(meet(a, b), meet(a, c))
    assert join(a, meet(b, c)) == meet(join(a, b), join(a, c))

    hm = harmonic_mean(a, b)
    gm = geometric_mean(a, b)
    am = average(a, b)
    for k in set(a.keys()) & set(b.keys()):
        assert hm[k] <= gm[k] + 1e-11
        assert gm[k] <= am[k] + 1e-11

    masked = mask(a, b)
    excluded = exclude(a, b)
    assert set(masked.keys()).isdisjoint(set(excluded.keys()))
    assert {**masked, **excluded} == a

    excl = exclusive(a, b)
    assert set(excl.keys()) == (set(a.keys()) ^ set(b.keys()))

    diff_ab = difference(a, b)
    sym_diff_ab = symmetric_difference(a, b)
    for k, val in sym_diff_ab.items():
        assert math.isclose(val, abs(diff_ab[k]), rel_tol=1e-12, abs_tol=1e-12)

    prod_ab = product(a, b)
    rat_ab = ratio(prod_ab, b)
    for k in set(a.keys()) & set(b.keys()):
        assert math.isclose(rat_ab[k], a[k], rel_tol=1e-11, abs_tol=1e-11)


def test_algebraic_trie_semiring_homomorphism() -> None:
    """Verify AlgebraicTrie.add and contract commute with flat dictionary semiring operations."""
    trie_std: AlgebraicTrie[str, float] = AlgebraicTrie(StandardSemiring)
    entries = [
        (('u', 'v', 'w'), 2.5),
        (('u', 'v', 'x'), 1.5),
        (('u', 'y'), 3.0),
        (('u', 'v', 'w'), 4.0),
        (('z', 'a'), 10.0),
    ]
    flat_std: dict[tuple[str, ...], float] = {}
    for path, val in entries:
        trie_std.add(path, val)
        flat_std[path] = flat_std.get(path, 0.0) + val

    assert dict(trie_std.items()) == flat_std
    assert math.isclose(trie_std.contract(('u', 'v')), 2.5 + 1.5 + 4.0, rel_tol=1e-12)
    assert math.isclose(trie_std.contract(('u',)), 2.5 + 1.5 + 4.0 + 3.0, rel_tol=1e-12)
    assert math.isclose(trie_std.contract(()), sum(flat_std.values()), rel_tol=1e-12)
    assert trie_std.contract(('nonexistent',)) == 0.0

    del trie_std[('z', 'a')]
    assert ('z', 'a') not in trie_std
    assert len(trie_std) == 3

    trie_trop: AlgebraicTrie[str, float] = AlgebraicTrie(TropicalSemiring)
    for path, val in entries:
        trie_trop.add(path, val)

    assert trie_trop.contract(('u',)) == 1.5
    assert trie_trop.contract(('missing',)) == float('inf')


@pytest.mark.mms
def test_mms_matrix_category_composition_and_tropical_lawvere() -> None:
    """Verify MatrixCategory Mat(S) satisfies Category axioms and models Lawvere metric spaces."""
    from algebrax.category import MatrixCategory
    from algebrax.verification import verify_category_laws

    cat_trop = MatrixCategory(TropicalSemiring())

    obj = frozenset({0, 1})
    f = {0: {0: 1.0, 1: 3.0}, 1: {0: 4.0, 1: 0.5}}
    g = {0: {0: 2.0, 1: 1.0}, 1: {0: 1.5, 1: 3.0}}
    h = {0: {0: 0.5, 1: 2.5}, 1: {0: 3.0, 1: 1.2}}

    laws = verify_category_laws(cat_trop, [obj], [f, g, h])
    assert laws['left_identity']
    assert laws['right_identity']
    assert laws['associativity']

    gf = cat_trop.compose(g, f)
    assert math.isclose(gf[0][0], min(2.0 + 1.0, 1.0 + 4.0), rel_tol=1e-12)


@pytest.mark.mms
def test_mms_quotient_ring_first_isomorphism_theorem() -> None:
    """Verify RingHomomorphism and QuotientRing satisfy the First Isomorphism Theorem via MMS."""
    from algebrax.algebra import CallableHomomorphism, KernelIdeal, ModularField, QuotientRing, StandardField
    from algebrax.verification import verify_quotient_ring_laws, verify_ring_homomorphism_laws

    z_ring = StandardField(int)
    f5 = ModularField(5)
    phi = CallableHomomorphism(lambda x: x % 5)

    hom_laws = verify_ring_homomorphism_laws(phi, z_ring, f5, [-6, -2, -1, 0, 1, 3, 7])
    assert hom_laws['add_preservation']
    assert hom_laws['mul_preservation']

    ker_phi = KernelIdeal(phi, f5, reducer=lambda x: x % 5)
    quot = QuotientRing(z_ring, ker_phi)
    quot_laws = verify_quotient_ring_laws(quot, [-5, -1, 0, 2, 4, 7, 10], [-10, -5, 0, 5, 10])
    assert quot_laws['coset_invariance']
    assert quot_laws['projection_homomorphism']
    assert all(quot_laws.values())


@pytest.mark.mms
def test_mms_path_groupoid_homotopy_obstruction_and_ccc_adjunction() -> None:
    """Verify via MMS that puncturing a 2-simplex creates a non-contractible loop in Pi_1(K) and CCC laws hold."""
    from algebrax.category import CoeffectContext, FiniteSetCCC
    from algebrax.topology import SimplicialComplex, SimplicialPathGroupoid
    from algebrax.verification import (
        verify_coeffect_grading,
        verify_exponential_adjunction,
        verify_path_groupoid_laws,
    )

    disk_sc = SimplicialComplex([(0, 1, 2), (0, 2, 3)])
    pi1_disk = SimplicialPathGroupoid.from_simplicial_complex(disk_sc)

    assert pi1_disk.are_homotopic((0, 1, 2, 3), (0, 3))
    assert pi1_disk.are_homotopic((0, 1, 2, 3, 0), pi1_disk.id(0))
    assert all(verify_path_groupoid_laws(pi1_disk, [(0, 1, 2), (0, 2, 3), (0, 1, 2, 3)]).values())

    punctured_sc = SimplicialComplex([(0, 1), (1, 2), (2, 3), (0, 3), (0, 2)])
    pi1_punctured = SimplicialPathGroupoid.from_simplicial_complex(punctured_sc)
    assert not pi1_punctured.are_homotopic((0, 1, 2, 3), (0, 3))
    assert not pi1_punctured.are_homotopic((0, 1, 2, 0), pi1_punctured.id(0))

    ccc = FiniteSetCCC()
    a = frozenset({0, 1})
    b = frozenset({'p', 'q'})
    c = frozenset({True, False})
    ab = ccc.product(a, b)
    xor_like = (
        ab,
        c,
        {(0, 'p'): False, (0, 'q'): True, (1, 'p'): True, (1, 'q'): False},
    )
    assert all(verify_exponential_adjunction(ccc, a, b, c, [xor_like]).values())

    trop_ctx = CoeffectContext[str, float](TropicalSemiring())
    assert all(
        verify_coeffect_grading(
            trop_ctx,
            grade_samples=[0.0, 1.5, 3.0],
            context_samples=[{}, {'x': 1.0}, {'x': 2.0, 'y': 0.5}],
        ).values()
    )
