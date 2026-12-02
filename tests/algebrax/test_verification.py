"""
Tests for the Algebraic Law Verification Engine (`algebrax.verification`).
"""

from __future__ import annotations

import pytest

from algebrax.semiring import Semiring
from algebrax.verification import (
    get_semiring_samples,
    semiring_elements_equal,
    verify_semiring_laws,
)


def test_semiring_elements_equal_basic() -> None:
    """Test element equality comparison across diverse types and edge cases."""
    assert semiring_elements_equal(1.0, 1.0)
    assert semiring_elements_equal(float('inf'), float('inf'))
    assert semiring_elements_equal(float('-inf'), float('-inf'))
    assert not semiring_elements_equal(float('inf'), float('-inf'))
    assert not semiring_elements_equal(float('nan'), float('nan'))
    assert semiring_elements_equal(1.0 + 2.0j, 1.0 + 2.0j + 1e-12j)
    assert not semiring_elements_equal(1.0 + 2.0j, 1.0 - 2.0j)
    assert semiring_elements_equal((1.0, 2.0), (1.0, 2.0))
    assert not semiring_elements_equal((1.0, 2.0), (1.0, 2.0, 3.0))
    assert semiring_elements_equal({'a': 1.0}, {'a': 1.0})
    assert not semiring_elements_equal({'a': 1.0}, {'a': 2.0})
    assert not semiring_elements_equal({'a': 1.0}, {'b': 1.0})
    assert not semiring_elements_equal(1.0, 'not_a_float')


@pytest.mark.parametrize('semiring_name', sorted(Semiring.catalog().keys()))
def test_all_catalog_semirings_satisfy_laws(semiring_name: str) -> None:
    """Parametrized test verifying all 33 built-in semirings satisfy the 9 algebraic axioms."""
    semiring, samples = get_semiring_samples(semiring_name)
    results = verify_semiring_laws(semiring, samples)

    for axiom_name, passed in results.items():
        assert passed, f"Semiring '{semiring_name}' failed axiom '{axiom_name}'"


def test_get_semiring_samples_unknown_raises() -> None:
    """Verify get_semiring_samples raises ValueError for unknown semiring names."""
    with pytest.raises(ValueError, match='Unknown semiring'):
        get_semiring_samples('NonExistentSemiring')


def test_verify_semiring_laws_detects_broken_semiring() -> None:
    """Verify that verify_semiring_laws falsifies a broken semiring across all 9 axioms."""

    class BrokenSemiring(Semiring[float]):
        @property
        def zero(self) -> float:
            return 99.0  # Wrong additive identity & non-annihilating

        @property
        def one(self) -> float:
            return -77.0  # Wrong multiplicative identity

        def add(self, a: float, b: float) -> float:
            return a - 2.0 * b + 1.0  # Non-commutative & non-associative

        def mul(self, a: float, b: float) -> float:
            return (a + 1.0) / (abs(b) + 2.0)  # Non-associative & non-distributive

    broken = BrokenSemiring()
    res = verify_semiring_laws(broken, [0.0, 1.0, 2.0, 3.0])
    assert all(not passed for passed in res.values()), f'Expected all 9 axioms to fail, got: {res}'


def test_granular_verifiers_falsify_broken_structures() -> None:
    """Verify that every granular hierarchy verifier detects broken algebraic axioms."""
    from algebrax.verification import (
        verify_add_comm_group_laws,
        verify_algebra_laws,
        verify_band_laws,
        verify_boolean_algebra_laws,
        verify_comm_group_laws,
        verify_comm_monoid_laws,
        verify_comm_ring_laws,
        verify_field_laws,
        verify_group_action_laws,
        verify_lie_algebra_laws,
        verify_magma_laws,
        verify_semimodule_laws,
    )

    class BrokenStructure:
        zero = 99.0
        one = -77.0
        bot = 55.0
        top = -44.0

        def is_zero(self, a: float) -> bool:
            return a == 99.0

        def add(self, a: float, b: float) -> float:
            return a - 2.0 * b + 1.0

        def neg(self, a: float) -> float:
            return a + 5.0

        def sub(self, a: float, b: float) -> float:
            return a + b + 99.0

        def mul(self, a: float, b: float) -> float:
            return 2.0 * a - b + 3.0

        def inv(self, a: float) -> float:
            return a + 7.0  # Also fails zero_division_guard since it does not raise ZeroDivisionError

        def div(self, a: float, b: float) -> float:
            return a - b - 11.0

        def smul(self, r: float, m: float) -> float:
            return r - 2.0 * m + 4.0

        def join(self, a: float, b: float) -> float:
            return a - 2.0 * b + 1.0

        def meet(self, a: float, b: float) -> float:
            return 2.0 * a - b + 3.0

        def complement(self, a: float) -> float:
            return a + 1.0

        def gact(self, g: float, x: float) -> float:
            return g - 2.0 * x + 1.0

    b = BrokenStructure()
    samples = [0.0, 1.0, 2.0]

    assert not all(verify_band_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_comm_monoid_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_comm_group_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_add_comm_group_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_boolean_algebra_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_group_action_laws(b, b, samples, samples).values())  # type: ignore[arg-type]
    assert not all(verify_comm_ring_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_field_laws(b, samples).values())  # type: ignore[arg-type]
    assert not all(verify_semimodule_laws(b, b, samples, samples).values())  # type: ignore[arg-type]
    assert not all(verify_algebra_laws(b, b, samples, samples).values())  # type: ignore[arg-type]
    assert not all(verify_lie_algebra_laws(b, b, samples, samples).values())  # type: ignore[arg-type]

    # Closure failure when operation returns None or raises
    class NoneMagma:
        def mul(self, a: float, b: float) -> None:
            return None

        def add(self, a: float, b: float) -> None:
            raise RuntimeError('boom')

    from algebrax.verification import verify_add_magma_laws

    assert verify_magma_laws(NoneMagma(), samples) == {'mul_closure': False}  # type: ignore[arg-type]
    assert verify_add_magma_laws(NoneMagma(), samples) == {'add_closure': False}  # type: ignore[arg-type]


def test_semiring_elements_equal_nan_strict_and_mapping_proxy() -> None:
    """NaN must never equal NaN, including inside identical-object containers and MappingProxyType."""
    from decimal import Decimal
    from types import MappingProxyType

    nan = float('nan')
    assert not semiring_elements_equal(nan, nan)
    assert not semiring_elements_equal(complex(nan, 0.0), complex(nan, 0.0))
    assert not semiring_elements_equal(complex(1.0, nan), complex(1.0, nan))
    assert not semiring_elements_equal(Decimal('NaN'), Decimal('NaN'))

    # Identical object containers containing NaN must still evaluate to False
    nan_tuple = (1.0, nan)
    nan_list = [1.0, nan]
    nan_dict = {'a': nan}
    nan_proxy = MappingProxyType({'a': nan})
    nan_set = {nan}
    nan_fset = frozenset({nan})

    assert not semiring_elements_equal(nan_tuple, nan_tuple)
    assert not semiring_elements_equal((nan,), (nan,))
    assert not semiring_elements_equal(nan_list, nan_list)
    assert not semiring_elements_equal(nan_dict, nan_dict)
    assert not semiring_elements_equal({'a': nan}, {'a': nan})
    assert not semiring_elements_equal(nan_proxy, nan_proxy)
    assert not semiring_elements_equal(nan_proxy, {'a': nan})
    assert not semiring_elements_equal(nan_set, nan_set)
    assert not semiring_elements_equal(nan_fset, nan_fset)

    # Valid MappingProxyType equality still works
    valid_proxy = MappingProxyType({'a': 1.0, 'b': 2.0})
    assert semiring_elements_equal(valid_proxy, {'a': 1.0, 'b': 2.0 + 1e-12})
    assert not semiring_elements_equal(valid_proxy, {'a': 1.0, 'b': 3.0})


def test_finite_small_domains_pass_verifiers() -> None:
    """Tiny valid finite domains (F_2, BooleanSemiring, KCollapsed(0), 2-elem BooleanAlgebra, trivial group) pass."""
    from algebrax.algebra import ModularField
    from algebrax.semiring import BooleanSemiring, BottleneckSemiring, KCollapsedSemiring
    from algebrax.verification import (
        verify_boolean_algebra_laws,
        verify_division_ring_laws,
        verify_field_laws,
        verify_group_laws,
        verify_kleene_algebra_laws,
        verify_star_semiring_laws,
    )

    f2 = ModularField(2)
    assert all(verify_field_laws(f2, [0, 1]).values())
    assert all(verify_division_ring_laws(f2, [0, 1]).values())

    bs = BooleanSemiring()
    assert all(verify_semiring_laws(bs, [False, True]).values())
    assert all(verify_star_semiring_laws(bs, [False, True]).values())
    assert all(verify_kleene_algebra_laws(bs, [False, True]).values())

    # BottleneckSemiring has star(x) == inf == one; must still pass star & Kleene laws
    bn = BottleneckSemiring()
    assert all(verify_star_semiring_laws(bn, [float('-inf'), -1.0, 0.0, 2.0, float('inf')]).values())
    assert all(verify_kleene_algebra_laws(bn, [float('-inf'), -1.0, 0.0, 2.0, float('inf')]).values())

    kc = KCollapsedSemiring(0)
    assert all(verify_semiring_laws(kc, [0]).values())

    class TwoElemBoolAlg:
        bot = False
        top = True

        def join(self, a: bool, b: bool) -> bool:
            return a or b

        def meet(self, a: bool, b: bool) -> bool:
            return a and b

        def complement(self, a: bool) -> bool:
            return not a

    assert all(verify_boolean_algebra_laws(TwoElemBoolAlg(), [False, True]).values())  # type: ignore[arg-type]

    class TrivialGroup:
        one = 0

        def mul(self, a: int, b: int) -> int:
            return 0

        def inv(self, a: int) -> int:
            return 0

        def div(self, a: int, b: int) -> int:
            return 0

    assert all(verify_group_laws(TrivialGroup(), [0], min_count=1).values())  # type: ignore[arg-type]


def test_generator_exhaustion_across_all_verifier_families() -> None:
    """Single-use generators must yield identical results to lists across all 5 verifier families."""
    from fractions import Fraction

    from algebrax.algebra import (
        GroupHopfAlgebra,
        ModularField,
        MultivariatePolynomialAlgebra,
        PAdicField,
        RelationActionAlgebra,
        StandardField,
    )
    from algebrax.category.matrix import MatrixCategory
    from algebrax.category.poset import Cell
    from algebrax.group import cyclic_group, symmetric_group
    from algebrax.rep import regular_rep
    from algebrax.semiring import BooleanSemiring
    from algebrax.topology.sheaf import ConstantSheaf
    from algebrax.variety import AffineVariety, CoordinateHopfAlgebra, PolynomialMap
    from algebrax.verification import (
        verify_action_algebra_laws,
        verify_affine_variety_laws,
        verify_bialgebra_laws,
        verify_category_laws,
        verify_comm_group_with_zero_laws,
        verify_coordinate_hopf_laws,
        verify_field_laws,
        verify_group_with_zero_laws,
        verify_hopf_algebra_laws,
        verify_kleene_algebra_laws,
        verify_padic_ultrametric_inequality,
        verify_polynomial_map_laws,
        verify_representation_homomorphism,
        verify_residuation_laws,
        verify_sheaf_laplacian_properties,
        verify_star_plus_consistency,
        verify_star_semiring_laws,
        verify_stickelberger_laws,
    )

    # 1. _semiring: valid AND broken star/Kleene/action/residuation with single-use generators
    bs = BooleanSemiring()
    assert all(verify_star_semiring_laws(bs, (x for x in (False, True))).values())
    assert all(verify_kleene_algebra_laws(bs, (x for x in (False, True))).values())
    assert all(verify_star_plus_consistency(bs, (x for x in (False, True))).values())

    rel = RelationActionAlgebra([0, 1])
    rel_samples = [rel.zero, rel.one, frozenset({(0, 1)})]
    assert all(verify_residuation_laws(rel, (x for x in rel_samples)).values())
    assert all(verify_action_algebra_laws(rel, (x for x in rel_samples)).values())

    class BrokenStarBoolean(BooleanSemiring):
        def star(self, a: bool) -> bool:
            return False  # Violates 1 + a*a* = True

    broken_bs = BrokenStarBoolean()
    gen_res = verify_star_semiring_laws(broken_bs, (x for x in (False, True)))
    list_res = verify_star_semiring_laws(broken_bs, [False, True])
    assert gen_res == list_res
    assert gen_res['left_conway'] is False
    assert gen_res['right_conway'] is False

    # 2. _algebra: GroupHopfAlgebra & broken Hopf with generators for both r_samples and c_samples
    f_q = StandardField(Fraction)
    grp = cyclic_group(3)
    hopf = GroupHopfAlgebra(grp, f_q)
    r_vals = [Fraction(0), Fraction(1), Fraction(2)]
    c_vals = [hopf.one, {1: Fraction(1)}, hopf.add(hopf.one, {2: Fraction(1)})]
    assert all(verify_bialgebra_laws(hopf, (r for r in r_vals), (c for c in c_vals)).values())
    assert all(verify_hopf_algebra_laws(hopf, (r for r in r_vals), (c for c in c_vals)).values())
    assert all(verify_field_laws(ModularField(5), (x for x in (0, 1, 2))).values())
    assert all(verify_group_with_zero_laws(ModularField(5), (x for x in (0, 1, 2))).values())
    assert all(verify_comm_group_with_zero_laws(ModularField(5), (x for x in (0, 1, 2))).values())

    # 3. _rep: generator passed to verify_representation_homomorphism
    s3 = symmetric_group(3)
    reg = regular_rep(s3)
    assert all(verify_representation_homomorphism(reg, (g for g in s3.elements), s3.mul).values())

    # 4. _topology: generators for category, sheaf laplacian, and p-adic verifiers
    mat_cat: MatrixCategory[int, float] = MatrixCategory()
    m1 = {0: {0: 1.0}}
    m2 = {0: {0: 2.0}}
    m3 = {0: {0: 3.0}}
    assert all(
        verify_category_laws(
            mat_cat,
            (o for o in (frozenset({0}),)),
            (m for m in (m1, m2, m3)),
        ).values()
    )
    v0, v1, e01 = Cell(0, (0,)), Cell(0, (1,)), Cell(1, (0, 1))
    edge_sheaf = ConstantSheaf([v0, v1, e01], {(v0, e01): -1, (v1, e01): 1})
    assert all(
        verify_sheaf_laplacian_properties(
            edge_sheaf,
            0,
            (v for v in ({(v0, 0): 1.0}, {(v1, 0): 1.0})),
        ).values()
    )
    qp = PAdicField(p=5, precision=6)
    qp_samples = [qp.zero, qp.one, qp.from_int(2), qp.from_int(5)]
    assert all(verify_padic_ultrametric_inequality(qp, (x for x in qp_samples)).values())

    # 5. _variety: generators for variety, Stickelberger, polynomial map, and coordinate Hopf
    ring = MultivariatePolynomialAlgebra(f_q, n_vars=1)
    x = ring.gen(0)
    var = AffineVariety(ring, [ring.sub(ring.mul(x, x), ring.one)])
    assert all(verify_affine_variety_laws(var, (pt for pt in ([Fraction(1)], [Fraction(-1)]))).values())
    assert all(verify_stickelberger_laws(var, (rt for rt in ([1.0], [-1.0]))).values())
    # Empty generator of roots must fail root_residuals (never vacuously truthy!)
    assert verify_stickelberger_laws(var, (rt for rt in ()))['root_residuals'] is False
    assert verify_stickelberger_laws(var, [[float('nan')]])['root_residuals'] is False

    phi = PolynomialMap(var, var, [x])
    assert all(verify_polynomial_map_laws(phi, (p for p in (ring.one, x)), (pt for pt in ([Fraction(1)],))).values())
    o1_hopf = CoordinateHopfAlgebra(1, var)
    assert all(verify_coordinate_hopf_laws(o1_hopf, (p for p in (ring.one, x))).values())


def test_bialgebra_and_normed_inner_product_adversarial_falsification() -> None:
    """Falsify broken Delta(ab), broken Delta(1), zero seminorm, non-linear w != v0; accept Fraction/Decimal."""
    from decimal import Decimal
    from fractions import Fraction
    from typing import Any

    from algebrax.algebra import GroupHopfAlgebra, StandardField
    from algebrax.group import cyclic_group
    from algebrax.verification import (
        verify_bialgebra_laws,
        verify_inner_product_space_laws,
        verify_normed_space_laws,
    )

    f_q = StandardField(Fraction)
    grp = cyclic_group(3)
    base_hopf = GroupHopfAlgebra(grp, f_q)
    r_samples = [Fraction(0), Fraction(1), Fraction(2)]
    c_samples = [base_hopf.one, {1: Fraction(1)}, {2: Fraction(1)}]

    # 1. Broken coproduct multiplicativity: Delta(a*b) != Delta(a)*Delta(b)
    class BrokenCoproductMul(GroupHopfAlgebra):
        def coproduct(self, a: dict[int, Fraction]) -> dict[tuple[int, int], Fraction]:
            out = super().coproduct(a)
            # Corrupt coproduct on basis(2) while keeping Delta(1) = 1 (x) 1
            if 2 in a:
                return {(0, 0): a[2]}
            return out

    bad_mul = BrokenCoproductMul(grp, f_q)
    res_mul = verify_bialgebra_laws(bad_mul, r_samples, c_samples)
    assert res_mul['coproduct_homomorphism'] is False

    # 2. Broken unit comultiplication: Delta(1) = g (x) g (coefficients still sum to 1!)
    class BrokenDeltaOne(GroupHopfAlgebra):
        def coproduct(self, a: dict[int, Fraction]) -> dict[tuple[int, int], Fraction]:
            if a == self.one:
                return {(1, 1): Fraction(1)}
            return super().coproduct(a)

    bad_one = BrokenDeltaOne(grp, f_q)
    res_one = verify_bialgebra_laws(bad_one, r_samples, c_samples)
    assert res_one['coproduct_unit_preservation'] is False

    # 3. Zero seminorm fails positive_definiteness; tiny valid non-zero vector passes; Fraction/Decimal scalars work
    class RealVecSpace:
        zero = 0.0

        def add(self, a: Any, b: Any) -> Any:
            return a + b

        def neg(self, a: Any) -> Any:
            return -a

        def sub(self, a: Any, b: Any) -> Any:
            return a - b

        def smul(self, r: Any, v: Any) -> Any:
            return r * v

        def norm(self, v: Any) -> float:
            return float(abs(v))

        def inner(self, u: Any, v: Any) -> Any:
            return u * v

    class ZeroSeminormSpace(RealVecSpace):
        def norm(self, v: Any) -> float:
            return 0.0

    vs = RealVecSpace()
    zero_semi = ZeroSeminormSpace()

    # Zero seminorm fails positive definiteness
    res_semi = verify_normed_space_laws(zero_semi, [0.0, 1.0, 2.0], [0.0, 1.0, 2.0])  # type: ignore[arg-type]
    assert res_semi['positive_definiteness'] is False

    # All-zero vector samples raise ValueError (vacuous witness guard)
    with pytest.raises(ValueError, match='non-zero'):
        verify_normed_space_laws(vs, [0.0, 1.0, 2.0], [0.0, 0.0, 0.0])  # type: ignore[arg-type]

    # Tiny non-zero vector (1e-12 < tol=1e-6) still passes positive definiteness
    assert all(verify_normed_space_laws(vs, [0.0, 1.0, 2.0], [0.0, 1e-12, 1.0]).values())  # type: ignore[arg-type]

    # Exact Fraction and Decimal scalar rings work cleanly in normed & inner product verifiers
    assert all(
        verify_normed_space_laws(
            vs, [Fraction(0), Fraction(1, 2), Fraction(-2)], [Fraction(0), Fraction(1), Fraction(3, 2)]  # type: ignore[arg-type]
        ).values()
    )
    assert all(
        verify_inner_product_space_laws(
            vs, [Fraction(0), Fraction(1, 2), Fraction(-2)], [Fraction(0), Fraction(1), Fraction(3, 2)]  # type: ignore[arg-type]
        ).values()
    )
    assert all(
        verify_normed_space_laws(
            vs, [Decimal('0'), Decimal('0.5'), Decimal('-2')], [Decimal('0'), Decimal('1'), Decimal('1.5')]  # type: ignore[arg-type]
        ).values()
    )
    assert all(
        verify_inner_product_space_laws(
            vs, [Decimal('0'), Decimal('0.5'), Decimal('-2')], [Decimal('0'), Decimal('1'), Decimal('1.5')]  # type: ignore[arg-type]
        ).values()
    )

    # Inner product broken ONLY for w != v_elements[0] (when v_elements[0] == 0.0) must be caught
    class SecondArgBrokenInner(RealVecSpace):
        def inner(self, u: float, v: float) -> float:
            if v == 0.0:
                return 0.0
            return u * v + 1.0  # Breaks linearity for non-zero w

    bad_ip = SecondArgBrokenInner()
    res_ip = verify_inner_product_space_laws(bad_ip, [0.0, 1.0, 2.0], [0.0, 1.0, 2.0])  # type: ignore[arg-type]
    assert res_ip['first_argument_linearity'] is False


def test_semiring_stubs_and_early_break_sibling_independence() -> None:
    """NaN/NotImplementedError stubs must fail; early-break fixes must keep sibling laws independent."""
    from algebrax.semiring import TropicalSemiring
    from algebrax.verification import (
        verify_action_algebra_laws,
        verify_distributive_lattice_laws,
        verify_lattice_laws,
        verify_non_assoc_ring_laws,
        verify_residuation_laws,
        verify_star_plus_consistency,
        verify_star_semiring_laws,
    )

    # 1. NaN-returning and NotImplementedError-raising star/residuation stubs must return False
    class NanStarStub(TropicalSemiring):
        def star(self, a: float) -> float:
            return float('nan')

    class RaisesNotImplStarStub(TropicalSemiring):
        def star(self, a: float) -> float:
            raise NotImplementedError('not implemented')

    class RaisesNotImplResidStub(TropicalSemiring):
        def ldiv(self, a: float, b: float) -> float:
            raise NotImplementedError('no left residual')

        def rdiv(self, a: float, b: float) -> float:
            raise NotImplementedError('no right residual')

    for stub in (NanStarStub(), RaisesNotImplStarStub()):
        s_res = verify_star_semiring_laws(stub, [0.0, 1.0, 2.0])
        assert s_res['left_conway'] is False
        assert s_res['right_conway'] is False
        p_res = verify_star_plus_consistency(stub, [0.0, 1.0, 2.0])
        assert p_res['left_star_plus'] is False
        assert p_res['right_star_plus'] is False

    r_res = verify_residuation_laws(RaisesNotImplResidStub(), [0.0, 1.0, 2.0])
    assert r_res['left_residuation_soundness'] is False
    assert r_res['right_residuation_soundness'] is False
    a_res = verify_action_algebra_laws(RaisesNotImplResidStub(), [0.0, 1.0, 2.0])
    assert a_res['left_residuation_soundness'] is False
    assert a_res['right_residuation_soundness'] is False

    # 2. Early-break sibling independence: failing left_conway still accurately evaluates right_conway
    class AsymmetricConway:
        zero = 0.0
        one = 1.0

        def add(self, a: float, b: float) -> float:
            return a + b

        def mul(self, a: float, b: float) -> float:
            # Non-commutative: a * 2 == 1, but 2 * a == 0 for a == 1
            if a == 1.0 and b == 2.0:
                return 1.0
            if a == 2.0 and b == 1.0:
                return 0.0
            return 0.0

        def star(self, a: float) -> float:
            return 2.0

    # For a = 1.0: one + a * a* = 1 + 1 = 2 == a* (left_conway True),
    #              one + a* * a = 1 + 0 = 1 != 2 (right_conway False)!
    asym_res = verify_star_semiring_laws(AsymmetricConway(), [1.0])  # type: ignore[arg-type]
    assert asym_res['left_conway'] is True
    assert asym_res['right_conway'] is False

    # Flip mul so left_conway fails FIRST while right_conway must STILL be evaluated True
    class FlipAsymmetricConway(AsymmetricConway):
        def mul(self, a: float, b: float) -> float:
            return super().mul(b, a)

    flip_res = verify_star_semiring_laws(FlipAsymmetricConway(), [1.0])  # type: ignore[arg-type]
    assert flip_res['left_conway'] is False
    assert flip_res['right_conway'] is True

    # 3. Early-break sibling independence in verify_lattice_laws & verify_distributive_lattice_laws
    class HalfBrokenLattice:
        def join(self, a: int, b: int) -> int:
            return a - b  # Not associative, not commutative, not idempotent

        def meet(self, a: int, b: int) -> int:
            return min(a, b)  # Valid meet

    lat_res = verify_lattice_laws(HalfBrokenLattice(), [0, 1, 2])  # type: ignore[arg-type]
    assert lat_res['join_associativity'] is False
    assert lat_res['meet_associativity'] is True
    assert lat_res['meet_commutativity'] is True

    dist_res = verify_distributive_lattice_laws(HalfBrokenLattice(), [0, 1, 2])  # type: ignore[arg-type]
    assert dist_res['distributivity_meet_join'] is False

    # 4. Early-break sibling independence in verify_non_assoc_ring_laws
    class LeftOnlyDistRing:
        zero = 0

        def add(self, a: int, b: int) -> int:
            return a + b

        def neg(self, a: int) -> int:
            return -a

        def sub(self, a: int, b: int) -> int:
            return a - b

        def mul(self, a: int, b: int) -> int:
            # Left distributive: a*(b+c) = (a^2)*(b+c), NOT right distributive: (a+b)^2*c != a^2*c + b^2*c
            return (a * a) * b

    nar_res = verify_non_assoc_ring_laws(LeftOnlyDistRing(), [0, 1, 2])  # type: ignore[arg-type]
    assert nar_res['left_distributivity'] is True
    assert nar_res['right_distributivity'] is False


def test_vacuous_witness_and_nonfinite_guards_across_modules() -> None:
    """Verify ValueError on invalid empty/vacuous preconditions and False on NaN/inf failures."""
    from algebrax.algebra import GroupHopfAlgebra, ModularField, PAdicField, StandardField
    from algebrax.category.matrix import MatrixCategory
    from algebrax.category.poset import Cell
    from algebrax.group import cyclic_group
    from algebrax.topology.sheaf import ConstantSheaf
    from algebrax.verification import (
        verify_antipode_axiom,
        verify_artin_braid_relations,
        verify_category_laws,
        verify_chern_character_additivity,
        verify_coassociativity,
        verify_coboundary_nilpotency,
        verify_connection_inversion,
        verify_contraction_constant,
        verify_counitality,
        verify_division_ring_laws,
        verify_field_laws,
        verify_lie_representation_homomorphism,
        verify_matrix_conway_laws,
        verify_padic_ultrametric_inequality,
        verify_quantum_sl2_relations,
        verify_sheaf_functoriality,
        verify_sheaf_laplacian_properties,
    )

    # _semiring empty guards
    with pytest.raises(ValueError, match='at least 1'):
        verify_semiring_laws(StandardField(float), [])
    with pytest.raises(ValueError, match='non-empty'):
        verify_matrix_conway_laws({})

    # _algebra empty / all-zero guards
    f5 = ModularField(5)
    with pytest.raises(ValueError, match='non-zero'):
        verify_field_laws(f5, [0, 0])
    with pytest.raises(ValueError, match='non-zero'):
        verify_division_ring_laws(f5, [0, 0])
    with pytest.raises(ValueError, match='at least 2'):
        verify_contraction_constant(lambda x: 0.5 * x, lambda a, b: abs(a - b), [1.0], 0.5)

    hopf = GroupHopfAlgebra(cyclic_group(2), StandardField(float))
    with pytest.raises(ValueError, match='at least 1'):
        verify_coassociativity(hopf, [])
    with pytest.raises(ValueError, match='at least 1'):
        verify_counitality(hopf, [])
    with pytest.raises(ValueError, match='at least 1'):
        verify_antipode_axiom(hopf, [])

    # _rep empty / zero-dim guards
    with pytest.raises(ValueError, match=r'non-empty|dimension'):
        verify_quantum_sl2_relations(2.0, {'E': {}, 'F': {}, 'K': {}, 'K_inv': {}})
    with pytest.raises(ValueError, match='non-empty'):
        verify_artin_braid_relations([], {0: {0: 1.0}}, {0: {0: 1.0}})

    class _ZeroDimLie:
        dim = 0

    with pytest.raises(ValueError, match='positive algebra dimension'):
        verify_lie_representation_homomorphism(None, _ZeroDimLie())

    # _topology empty / zero-composable-triple / auto-probe / NaN guards
    mat_cat: MatrixCategory[int, float] = MatrixCategory()
    with pytest.raises(ValueError, match='composable morphism triple'):
        verify_category_laws(
            mat_cat,
            [frozenset({0}), frozenset({1}), frozenset({2})],
            [{0: {1: 1.0}}, {2: {3: 1.0}}, {4: {5: 1.0}}],
        )

    v0, v1, e01 = Cell(0, (0,)), Cell(0, (1,)), Cell(1, (0, 1))
    empty_sheaf = ConstantSheaf([], {})
    with pytest.raises(ValueError, match='at least 1 cell'):
        verify_sheaf_functoriality(empty_sheaf, [])
    with pytest.raises(ValueError, match='at least 1 cell'):
        verify_coboundary_nilpotency(empty_sheaf)

    class _ZeroFiberConn:
        fiber_dim = 0

    class _UnitFiberConn:
        fiber_dim = 1

    with pytest.raises(ValueError, match='positive fiber_dim'):
        verify_connection_inversion(_ZeroFiberConn(), [(0, 1)])
    with pytest.raises(ValueError, match='at least 1'):
        verify_connection_inversion(_UnitFiberConn(), [])
    with pytest.raises(ValueError, match='positive fiber dimensions'):
        verify_chern_character_additivity(_ZeroFiberConn(), _UnitFiberConn(), [(0, 1, 2)])
    with pytest.raises(ValueError, match='at least 1'):
        verify_chern_character_additivity(_UnitFiberConn(), _UnitFiberConn(), [])

    # Sheaf Laplacian: auto-generated probes work when sample_cochains is omitted
    edge_sheaf = ConstantSheaf([v0, v1, e01], {(v0, e01): -1, (v1, e01): 1})
    assert verify_coboundary_nilpotency(edge_sheaf) is True
    assert all(verify_sheaf_laplacian_properties(edge_sheaf).values())
    # Explicit empty sample_cochains on non-empty Laplacian raises ValueError
    with pytest.raises(ValueError, match='non-empty'):
        verify_sheaf_laplacian_properties(edge_sheaf, sample_cochains=[])
    # NaN orientation produces NaN Laplacian entries and fails symmetry & positive_semidefinite
    nan_sheaf = ConstantSheaf([v0, v1, e01], {(v0, e01): float('nan'), (v1, e01): 1.0})
    nan_lap_res = verify_sheaf_laplacian_properties(nan_sheaf)
    assert nan_lap_res['symmetry'] is False
    assert nan_lap_res['positive_semidefinite'] is False

    # p-adic: NaN norm and broken mul returning zero (valuation == +inf) fail
    class BrokenInfMulPAdic(PAdicField):
        def mul(self, a: dict[int, int], b: dict[int, int]) -> dict[int, int]:
            return {}

    bad_mul_qp = BrokenInfMulPAdic(p=5, precision=6)
    qp_res = verify_padic_ultrametric_inequality(bad_mul_qp, [bad_mul_qp.zero, bad_mul_qp.one, bad_mul_qp.from_int(2)])
    assert qp_res['tropical_valuation_multiplicativity'] is False

    class NanNormPAdic(PAdicField):
        def norm(self, x: dict[int, int]) -> float:
            return float('nan')

    nan_qp = NanNormPAdic(p=5, precision=6)
    nan_qp_res = verify_padic_ultrametric_inequality(nan_qp, [nan_qp.zero, nan_qp.one, nan_qp.from_int(2)])
    assert nan_qp_res['ultrametric_inequality'] is False
    assert nan_qp_res['isosceles_equality'] is False


