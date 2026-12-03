"""
Tests for multipartite tensor semiring calculus, exterior wedge/contraction CAR,
CAT(0) metric curvature, nonlinear Poincaré ratios, and planar mean width.
"""

from __future__ import annotations

import math
from fractions import Fraction
from itertools import combinations

import pytest

from algebrax.algebra import ModularField, StandardField
from algebrax.analysis import (
    is_cat0_four_point,
    nonlinear_poincare_ratio,
    planar_mean_width,
    support_function,
)
from algebrax.clifford import CliffordAlgebra, exterior_wedge, interior_contraction
from algebrax.semiring import StandardSemiring
from algebrax.tensor import (
    diagonal_tensor,
    flattening_matrix,
    flattening_rank,
    party_direct_sum,
    party_kronecker,
)
from algebrax.verification import (
    verify_exterior_car_laws,
    verify_flattening_spectral_point_laws,
)


class TestMultipartiteTensorSemiring:
    """Verify Strassen multipartite tensor semiring operations and cut-flattening ranks."""

    def test_diagonal_tensor_full_subset_and_empty_axes(self) -> None:
        ghz3 = diagonal_tensor(3, 2)
        assert dict(ghz3.items()) == {(0, 0, 0): 1, (1, 1, 1): 1}

        edge01 = diagonal_tensor(3, 3, active_axes=(0, 1))
        assert dict(edge01.items()) == {(0, 0, 0): 1, (1, 1, 0): 1, (2, 2, 0): 1}

        scalar_sum = diagonal_tensor(2, 4, active_axes=())
        assert dict(scalar_sum.items()) == {(0, 0): 4}

        zero_diag = diagonal_tensor(3, 0)
        assert dict(zero_diag.items()) == {}

    def test_spectral_point_laws_across_characteristics(self) -> None:
        u_wire = diagonal_tensor(4, 2, (0, 1))
        v_wire = diagonal_tensor(4, 2, (0, 3))

        for fld in (None, StandardField(float), StandardField(Fraction), ModularField(2), ModularField(5)):
            laws_vert = verify_flattening_spectral_point_laws(u_wire, v_wire, (0, 3), arity=4, field=fld)
            laws_horiz = verify_flattening_spectral_point_laws(u_wire, v_wire, (0, 1), arity=4, field=fld)
            assert all(laws_vert.values())
            assert all(laws_horiz.values())

    def test_negative_control_square_geometric_mean_fails_direct_sum_additivity(self) -> None:
        q_field = StandardField(Fraction)
        u_wire = diagonal_tensor(4, 2, (0, 1))
        v_wire = diagonal_tensor(4, 2, (0, 3))

        def geom_mean_functional(t: object) -> float:
            r_vert = flattening_rank(t, (0, 3), arity=4, field=q_field)
            r_horiz = flattening_rank(t, (0, 1), arity=4, field=q_field)
            return math.sqrt(r_vert * r_horiz)

        laws = verify_flattening_spectral_point_laws(
            u_wire,
            v_wire,
            arity=4,
            field=q_field,
            functional=geom_mean_functional,
        )
        assert laws['zero_normalization']
        assert laws['unit_normalization']
        assert laws['diagonal_calibration']
        assert laws['kronecker_multiplicativity']
        assert not laws['direct_sum_additivity']

    def test_characteristic_sensitive_flattening_rank(self) -> None:
        # Matrix diag(1, 2) on 2 parties has rank 2 over Q and F_5, but rank 1 over F_2.
        tensor = {(0, 0): 1, (1, 1): 2}
        assert flattening_rank(tensor, (0,), arity=2, field=StandardField(Fraction)) == 2
        assert flattening_rank(tensor, (0,), arity=2, field=ModularField(5)) == 2
        assert flattening_rank(tensor, (0,), arity=2, field=ModularField(2)) == 1

    def test_triangle_ghz_vs_matrix_multiplication_cut_ranks(self) -> None:
        q_field = StandardField(Fraction)
        ghz = diagonal_tensor(3, 2, (0, 1, 2))
        mm2 = party_kronecker(
            party_kronecker(diagonal_tensor(3, 2, (0, 1)), diagonal_tensor(3, 2, (1, 2))),
            diagonal_tensor(3, 2, (2, 0)),
        )
        assert [flattening_rank(ghz, (p,), arity=3, field=q_field) for p in range(3)] == [2, 2, 2]
        assert [flattening_rank(mm2, (p,), arity=3, field=q_field) for p in range(3)] == [4, 4, 4]

    def test_party_direct_sum_subset_active_axes_and_flattening_matrix(self) -> None:
        a = {(0, 0): 2, (1, 0): 3}
        b = {(0, 0): 5}
        # Only axis 0 gets disjoint blocks; axis 1 stays shared on slot 0.
        dsum = party_direct_sum(a, b, active_axes=(0,), semiring=StandardSemiring(int))
        mat = flattening_matrix(dsum, (0,), arity=2, semiring=StandardSemiring(int))
        assert mat == {((0, 0),): {(0,): 2}, ((0, 1),): {(0,): 3}, ((1, 0),): {(0,): 5}}
        assert flattening_matrix({}, (0,), arity=None) == {}
        assert flattening_rank({}, (0,), arity=2) == 0

    def test_modular_field_canonicalization_in_direct_sum_and_flattening(self) -> None:
        f2 = ModularField(2)
        mat = flattening_matrix({(0, 0): 3, (1, 1): 2}, (0,), arity=2, semiring=f2)
        assert mat == {(0,): {(0,): 1}}

        dsum = party_direct_sum({(0, 0): 3}, {(0, 0): 2}, semiring=f2)
        assert dict(dsum.items()) == {((0, 0), (0, 0)): 1}

    def test_multipartite_validation_errors(self) -> None:
        with pytest.raises(ValueError, match='arity must be >= 1'):
            diagonal_tensor(0, 2)
        with pytest.raises(ValueError, match='dimension must be >= 0'):
            diagonal_tensor(2, -1)
        with pytest.raises(ValueError, match='out of range'):
            diagonal_tensor(2, 2, active_axes=(2,))
        with pytest.raises(ValueError, match='Duplicate party axis'):
            diagonal_tensor(3, 2, active_axes=(1, 1))
        with pytest.raises(ValueError, match='Cannot infer party arity'):
            party_direct_sum({}, {})
        with pytest.raises(ValueError, match='Expected 3-party tuple key'):
            party_kronecker({(0, 1): 1}, {(0, 1, 2): 1}, arity=3)
        with pytest.raises(ValueError, match='out of range'):
            flattening_matrix({}, (-1,))
        with pytest.raises(ValueError, match='Duplicate party axis'):
            flattening_matrix({}, (0, 0))
        with pytest.raises(TypeError, match='keys must be tuples'):
            flattening_matrix({0: 1}, (0,), arity=1)
        with pytest.raises(TypeError, match='Expected AlgebraicTrie or Mapping'):
            flattening_matrix([1, 2], (0,), arity=1)
        with pytest.raises(ValueError, match='arity >= 2'):
            verify_flattening_spectral_point_laws({(0,): 1}, {(0,): 1}, (), arity=1)
        with pytest.raises(ValueError, match='non-empty'):
            verify_flattening_spectral_point_laws({}, {(0, 0): 1}, (0,), arity=2)
        with pytest.raises(ValueError, match='non-empty'):
            verify_flattening_spectral_point_laws({(0, 0): 1}, {}, (0,), arity=2)
        with pytest.raises(ValueError, match='row_axes is required'):
            verify_flattening_spectral_point_laws({(0, 0): 1}, {(0, 0): 1}, arity=2)
        with pytest.raises(ValueError, match='proper non-empty subset'):
            verify_flattening_spectral_point_laws({(0, 0): 1}, {(0, 0): 1}, (0, 1), arity=2)


class TestExteriorWedgeAndContractionCAR:
    """Verify Grassmann exterior wedge, interior contraction, and CAR across rings."""

    def test_car_laws_over_integers_rationals_and_prime_fields(self) -> None:
        assert exterior_wedge(0, {(1,): 3}) == {(0, 1): 3}
        assert interior_contraction(1, {(0, 1): 3}) == {(0,): -3}

        blades = [{comb: 1} for r in range(5) for comb in combinations(range(4), r)]
        assert all(verify_exterior_car_laws([0, 1, 2, 3], blades).values())

        q_blades = [{comb: Fraction(2, 3)} for r in range(4) for comb in combinations(range(3), r)]
        assert all(verify_exterior_car_laws([0, 1, 2], q_blades, ring=StandardField(Fraction)).values())

        f2_blades = [{comb: 1} for r in range(5) for comb in combinations(range(4), r)]
        assert all(verify_exterior_car_laws([0, 1, 2, 3], f2_blades, ring=ModularField(2)).values())
        assert all(verify_exterior_car_laws([0, 1, 2, 3], f2_blades, ring=ModularField(3)).values())

    def test_clifford_algebra_methods_and_range_guards(self) -> None:
        grassmann = CliffordAlgebra(0, 0, 4)
        e12 = grassmann.exterior_wedge(1, {(2,): 1.0})
        assert e12 == {(1, 2): 1.0}
        assert grassmann.exterior_wedge(2, {(1,): 1.0}) == {(1, 2): -1.0}
        assert grassmann.exterior_wedge(1, {(1, 2): 1.0}) == {}
        assert grassmann.interior_contraction(1, e12) == {(2,): 1.0}
        assert grassmann.interior_contraction(2, e12) == {(1,): -1.0}

        with pytest.raises(ValueError, match='out of range'):
            grassmann.exterior_wedge(0, {(): 1.0})
        with pytest.raises(ValueError, match='out of range'):
            grassmann.interior_contraction(5, {(): 1.0})
        with pytest.raises(ValueError, match='out of range'):
            grassmann.exterior_wedge(1, {(5,): 1.0})
        with pytest.raises(ValueError, match='out of range'):
            grassmann.interior_contraction(1, {(5,): 1.0})
        with pytest.raises(ValueError, match='out of range'):
            grassmann.exterior_wedge(1, {(0,): 1.0})
        with pytest.raises(ValueError, match='strictly increasing'):
            exterior_wedge(1, {(2, 1): 1})

    def test_negative_controls_unsigned_contraction_char2_nilpotency_and_vacuity(self) -> None:
        samples = [{(): 1}, {(0,): 1}, {(1,): 1}, {(0, 1): 1}]

        def unsigned_contraction(idx: int, mv: dict[tuple[int, ...], int]) -> dict[tuple[int, ...], int]:
            out: dict[tuple[int, ...], int] = {}
            for blade, coeff in mv.items():
                if idx in blade:
                    pos = blade.index(idx)
                    nb = (*blade[:pos], *blade[pos + 1 :])
                    out[nb] = out.get(nb, 0) + coeff
            return {k: v for k, v in out.items() if v != 0}

        res = verify_exterior_car_laws([0, 1], samples, contraction_fn=unsigned_contraction)  # type: ignore[arg-type]
        assert res['wedge_anticommutation_and_nilpotency']
        assert not res['contraction_anticommutation_and_nilpotency']
        assert not res['canonical_anticommutation_relation']

        # In characteristic 2, T_i^2 = I satisfies T_i T_j + T_j T_i = 0 (mod 2) for ALL i, j,
        # yet fails nilpotency T_i^2 = 0. Verifier must catch this directly.
        def toggle_involution(idx: int, mv: dict[tuple[int, ...], int]) -> dict[tuple[int, ...], int]:
            out: dict[tuple[int, ...], int] = {}
            for blade, coeff in mv.items():
                nb = tuple(g for g in blade if g != idx) if idx in blade else tuple(sorted((*blade, idx)))
                out[nb] = (out.get(nb, 0) + coeff) % 2
            return {k: v for k, v in out.items() if v != 0}

        f2 = ModularField(2)
        res_f2_wedge = verify_exterior_car_laws(
            [0, 1],
            samples,
            ring=f2,
            wedge_fn=toggle_involution,  # type: ignore[arg-type]
        )
        assert not res_f2_wedge['wedge_anticommutation_and_nilpotency']
        assert res_f2_wedge['contraction_anticommutation_and_nilpotency']

        res_f2_contr = verify_exterior_car_laws(
            [0, 1],
            samples,
            ring=f2,
            contraction_fn=toggle_involution,  # type: ignore[arg-type]
        )
        assert res_f2_contr['wedge_anticommutation_and_nilpotency']
        assert not res_f2_contr['contraction_anticommutation_and_nilpotency']

        with pytest.raises(ValueError, match='at least one generator'):
            verify_exterior_car_laws([], samples)
        with pytest.raises(ValueError, match='at least one sample'):
            verify_exterior_car_laws([0], [])
        with pytest.raises(ValueError, match='non-zero sample'):
            verify_exterior_car_laws([0], [{}])


class TestMetricGeometryAndMeanWidth:
    """Verify CAT(0) four-point curvature, nonlinear Poincaré ratios, and planar mean width."""

    def test_cat0_euclidean_and_tree_pass_while_cut_cycle_and_3pt_nonmetric_fail(self) -> None:
        pts = [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)]
        euclid = {i: {j: math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for j in range(4)} for i in range(4)}
        ok_e, viol_e = is_cat0_four_point(euclid)
        assert ok_e
        assert viol_e <= 1e-9

        # Star tree with 1 center (0) and 3 leaves (1, 2, 3) at distance 1
        star_tree = {
            0: {1: 1.0, 2: 1.0, 3: 1.0},
            1: {0: 1.0, 2: 2.0, 3: 2.0},
            2: {0: 1.0, 1: 2.0, 3: 2.0},
            3: {0: 1.0, 1: 2.0, 2: 2.0},
        }
        ok_t, viol_t = is_cat0_four_point(star_tree)
        assert ok_t
        assert viol_t == 0.0

        # Unweighted 4-cycle shortest-path metric violates CAT(0): 2^2 + 2^2 = 8 > 1+1+1+1 = 4
        c4_metric = {
            0: {1: 1.0, 2: 2.0, 3: 1.0},
            1: {0: 1.0, 2: 1.0, 3: 2.0},
            2: {0: 2.0, 1: 1.0, 3: 1.0},
            3: {0: 1.0, 1: 2.0, 2: 1.0},
        }
        ok_c4, viol_c4 = is_cat0_four_point(c4_metric)
        assert not ok_c4
        assert math.isclose(viol_c4, 4.0)

        # 3-point non-metric must report the same degenerate-quadruple violation (10^2 - 2*1^2 - 2*1^2 = 96)
        non_metric_3 = {0: {1: 1.0, 2: 10.0}, 1: {0: 1.0, 2: 1.0}, 2: {0: 10.0, 1: 1.0}}
        ok_3, viol_3 = is_cat0_four_point(non_metric_3)
        assert not ok_3
        assert math.isclose(viol_3, 96.0)

        valid_tri = {0: {1: 3.0, 2: 4.0}, 1: {0: 3.0, 2: 5.0}, 2: {0: 4.0, 1: 5.0}}
        ok_tri, viol_tri = is_cat0_four_point(valid_tri)
        assert ok_tri
        assert viol_tri == 0.0

    def test_grassmannian_f2_4_nonlinear_poincare_separation(self) -> None:
        subspaces = sorted(
            {frozenset((0, u, v, u ^ v)) for u, v in combinations(range(1, 16), 2) if (u ^ v) != 0},
            key=lambda s: tuple(sorted(s)),
        )
        assert len(subspaces) == 35
        ind = [tuple(1.0 if vec in s else 0.0 for vec in range(1, 16)) for s in subspaces]

        adj: dict[int, dict[int, float]] = {i: {} for i in range(35)}
        comp: dict[int, dict[int, float]] = {i: {} for i in range(35)}
        d_euc: dict[int, dict[int, float]] = {i: {} for i in range(35)}
        d_inf: dict[int, dict[int, float]] = {i: {} for i in range(35)}

        for i, u in enumerate(subspaces):
            for j, v in enumerate(subspaces):
                if i == j:
                    continue
                inter = len(u & v)
                d_euc[i][j] = math.sqrt(sum((a - b) ** 2 for a, b in zip(ind[i], ind[j], strict=True)))
                d_inf[i][j] = 1.0 if inter == 2 else 2.0
                if inter == 2:
                    adj[i][j] = 1.0
                elif inter == 1:
                    comp[i][j] = 1.0

        r_euc, var_euc, b1_euc = nonlinear_poincare_ratio(adj, d_euc)
        _, _, b2_euc = nonlinear_poincare_ratio(comp, d_euc)
        r_inf, _, b1_inf = nonlinear_poincare_ratio(adj, d_inf)
        _, _, b2_inf = nonlinear_poincare_ratio(comp, d_inf)

        assert math.isclose(b1_euc, 4.0)
        assert math.isclose(b2_euc, 6.0)
        assert math.isclose(var_euc, 4.8)
        assert math.isclose(r_euc, 1.2)
        assert math.isclose(b2_inf / b1_inf, 4.0)
        assert r_inf > 2.0

    def test_nonlinear_poincare_stationary_modes_on_irregular_star(self) -> None:
        # Irregular star graph K_{1,3}: center 0 (deg 3), leaves 1, 2, 3 (deg 1)
        star_adj = {0: {1: 1.0, 2: 1.0, 3: 1.0}, 1: {0: 1.0}, 2: {0: 1.0}, 3: {0: 1.0}}
        star_dist = {
            0: {1: 1.0, 2: 1.0, 3: 1.0},
            1: {0: 1.0, 2: 2.0, 3: 2.0},
            2: {0: 1.0, 1: 2.0, 3: 2.0},
            3: {0: 1.0, 1: 2.0, 2: 2.0},
        }
        r_unif, v_unif, e_unif = nonlinear_poincare_ratio(star_adj, star_dist, stationary='uniform')
        assert math.isclose(v_unif, 1.875)
        assert math.isclose(e_unif, 1.0)
        assert math.isclose(r_unif, 1.875)

        r_deg, v_deg, e_deg = nonlinear_poincare_ratio(star_adj, star_dist, stationary='degree')
        assert math.isclose(v_deg, 7.0 / 6.0)
        assert math.isclose(e_deg, 1.0)
        assert math.isclose(r_deg, 7.0 / 6.0)

        r_map, v_map, e_map = nonlinear_poincare_ratio(
            star_adj,
            star_dist,
            stationary={0: 3.0, 1: 1.0, 2: 1.0, 3: 1.0},
        )
        assert math.isclose(r_map, r_deg)
        assert math.isclose(v_map, v_deg)
        assert math.isclose(e_map, e_deg)

    def test_support_function_and_planar_mean_width_cauchy_crofton(self) -> None:
        assert planar_mean_width([(2.0, -3.0)]) == 0.0
        assert math.isclose(planar_mean_width([(0.0, 0.0), (3.0, 4.0)]), 5.0)
        assert math.isclose(planar_mean_width([(0.0, 0.0), (1.5, 2.0), (3.0, 4.0)]), 5.0)

        unit_sq = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.4, 0.6)]
        w_exact = planar_mean_width(unit_sq)
        assert math.isclose(w_exact, 2.0)

        # Verify Cauchy-Crofton integral 1/4 * int_0^{2*pi} (s(theta) + s(theta+pi)) dtheta = W(S)
        n_quad = 720
        quad_sum = 0.0
        for k in range(n_quad):
            theta = 2.0 * math.pi * k / n_quad
            u_pos = (math.cos(theta), math.sin(theta))
            u_neg = (-math.cos(theta), -math.sin(theta))
            quad_sum += support_function(unit_sq, u_pos) + support_function(unit_sq, u_neg)
        w_quad = 0.25 * (2.0 * math.pi / n_quad) * quad_sum
        assert math.isclose(w_exact, w_quad, rel_tol=1e-4, abs_tol=1e-4)

    def test_metric_geometry_validation_and_non_finite_guards(self) -> None:
        with pytest.raises(ValueError, match='Diagonal distance'):
            is_cat0_four_point({0: {0: 1.0}})
        with pytest.raises(ValueError, match='Asymmetric distance'):
            is_cat0_four_point({0: {1: 1.0}, 1: {0: 2.0}})
        with pytest.raises(ValueError, match='non-negative'):
            is_cat0_four_point({0: {1: -1.0}})
        with pytest.raises(ValueError, match='finite'):
            is_cat0_four_point({0: {0: float('nan')}})
        with pytest.raises(ValueError, match='finite'):
            is_cat0_four_point({0: {1: float('nan')}, 1: {0: float('nan')}})
        with pytest.raises(ValueError, match='finite'):
            is_cat0_four_point({0: {1: float('inf')}, 1: {0: float('inf')}})
        with pytest.raises(ValueError, match='empty vertex set'):
            nonlinear_poincare_ratio({}, {})
        with pytest.raises(ValueError, match='zero outgoing weight'):
            nonlinear_poincare_ratio({0: {}, 1: {0: 1.0}}, {0: {1: 1.0}})
        with pytest.raises(ValueError, match='must be non-negative'):
            nonlinear_poincare_ratio({0: {1: -1.0}, 1: {0: 1.0}}, {0: {1: 1.0}})
        with pytest.raises(ValueError, match='finite'):
            nonlinear_poincare_ratio({0: {1: float('nan')}, 1: {0: 1.0}}, {0: {1: 1.0}})
        with pytest.raises(ValueError, match='finite'):
            nonlinear_poincare_ratio({0: {1: float('inf')}, 1: {0: 1.0}}, {0: {1: 1.0}})
        with pytest.raises(ValueError, match='finite'):
            nonlinear_poincare_ratio({0: {1: 1.0}, 1: {0: 1.0}}, {0: {1: 1.0}}, stationary={0: float('nan'), 1: 1.0})
        with pytest.raises(ValueError, match='non-negative'):
            nonlinear_poincare_ratio({0: {1: 1.0}, 1: {0: 1.0}}, {0: {1: 1.0}}, stationary={0: -1.0, 1: 1.0})
        with pytest.raises(ValueError, match='strictly positive total mass'):
            nonlinear_poincare_ratio({0: {1: 1.0}, 1: {0: 1.0}}, {0: {1: 1.0}}, stationary={0: 0.0, 1: 0.0})
        with pytest.raises(ValueError, match='stationary must be'):
            nonlinear_poincare_ratio(
                {0: {1: 1.0}, 1: {0: 1.0}},
                {0: {1: 1.0}},
                stationary='bogus',  # type: ignore[arg-type]
            )
        with pytest.raises(ValueError, match='non-empty'):
            support_function([], [1.0, 0.0])
        with pytest.raises(ValueError, match='Direction vector'):
            support_function([[1.0, 2.0]], [])
        with pytest.raises(ValueError, match='Point dimension'):
            support_function([[1.0]], [1.0, 0.0])
        with pytest.raises(ValueError, match='finite'):
            support_function([[float('nan'), 0.0]], [1.0, 0.0])
        with pytest.raises(ValueError, match='finite'):
            support_function([[1.0, 0.0]], [float('inf'), 0.0])
        with pytest.raises(ValueError, match='non-empty'):
            planar_mean_width([])
        with pytest.raises(ValueError, match='finite'):
            planar_mean_width([(0.0, float('nan'))])
        with pytest.raises(ValueError, match='finite'):
            planar_mean_width([(float('inf'), 0.0)])
