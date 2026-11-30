"""Unit, conservation-law, topology-duality, and falsification tests for tropical algebraic geometry."""

from __future__ import annotations

import math

import pytest

from algebrax.algebra import CommSemiring, LawIdempotent, Semiring
from algebrax.display import RichDisplayable
from algebrax.matrix import mat_vec, transpose
from algebrax.semiring import ArcticSemiring, StandardSemiring, TropicalSemiring
from algebrax.variety import (
    GeometricVariety,
    HasDimension,
    HasPointLocus,
    SmoothableVariety,
    TropicalCellComplex,
    TropicalHypersurface,
    TropicalPolynomialAlgebra,
    active_monomials,
    newton_subdivision,
    tropical_eval,
    tropical_plucker_relations,
)
from algebrax.verification import (
    verify_semiring_laws,
    verify_structure,
    verify_tropical_hypersurface_laws,
)

# =============================================================================
# 1. Tropical Evaluation & Active Monomials (Min-Plus & Max-Plus)
# =============================================================================


def test_tropical_eval_and_active_monomials_min_and_max() -> None:
    line = {(0, 0): 0.0, (1, 0): 0.0, (0, 1): 0.0}

    # Min-plus evaluation
    assert tropical_eval(line, (0.0, 0.0)) == pytest.approx(0.0)
    assert active_monomials(line, (0.0, 0.0)) == {(0, 0), (1, 0), (0, 1)}
    assert tropical_eval(line, (-2.0, 3.0)) == pytest.approx(-2.0)
    assert active_monomials(line, (-2.0, 3.0)) == {(1, 0)}
    assert active_monomials(line, (2.0, 0.0)) == {(0, 0), (0, 1)}

    # Max-plus (ArcticSemiring) evaluation
    arctic = ArcticSemiring()
    assert tropical_eval(line, (-2.0, 3.0), semiring=arctic) == pytest.approx(3.0)
    assert active_monomials(line, (-2.0, 3.0), semiring=arctic) == {(0, 1)}
    assert active_monomials(line, (2.0, 2.0), semiring=arctic) == {(1, 0), (0, 1)}


def test_tropical_eval_empty_and_zero_annihilation_guards() -> None:
    assert tropical_eval({}, (1.0, 2.0)) == float('inf')
    assert active_monomials({}, (1.0, 2.0)) == set()
    assert tropical_eval({}, (1.0, 2.0), semiring=ArcticSemiring()) == float('-inf')

    # Absorbing zero coefficients are pruned cleanly without producing NaNs
    poly_with_inf = {(0, 0): 1.0, (1, 0): float('inf')}
    assert tropical_eval(poly_with_inf, (float('-inf'), 0.0)) == pytest.approx(1.0)
    assert active_monomials(poly_with_inf, (float('-inf'), 0.0)) == {(0, 0)}


def test_tropical_eval_validation_errors() -> None:
    with pytest.raises(TypeError, match='TropicalSemiring or ArcticSemiring'):
        tropical_eval({(0,): 0.0}, (1.0,), semiring=StandardSemiring())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match='at least one coordinate'):
        tropical_eval({}, ())

    with pytest.raises(ValueError, match='NaN'):
        tropical_eval({(0,): 0.0}, (float('nan'),))

    with pytest.raises(ValueError, match='NaN'):
        tropical_eval({(0,): float('nan')}, (1.0,))

    with pytest.raises(ValueError, match='cannot be -inf'):
        tropical_eval({(0,): float('-inf')}, (1.0,), semiring=TropicalSemiring())

    with pytest.raises(ValueError, match='cannot be inf'):
        tropical_eval({(0,): float('inf')}, (1.0,), semiring=ArcticSemiring())

    with pytest.raises(ValueError, match='non-negative integers'):
        tropical_eval({(-1,): 0.0}, (1.0,))

    with pytest.raises(ValueError, match='length 2'):
        tropical_eval({(1,): 0.0}, (1.0, 2.0))

    with pytest.raises(ValueError, match='finite and non-negative'):
        active_monomials({(0,): 0.0}, (1.0,), tol=-1e-3)


# =============================================================================
# 2. TropicalPolynomialAlgebra (Commutative Idempotent Semiring)
# =============================================================================


def test_tropical_polynomial_algebra_semiring_laws_and_homomorphism() -> None:
    alg = TropicalPolynomialAlgebra(n_vars=2)
    assert isinstance(alg, Semiring)
    assert isinstance(alg, CommSemiring)
    assert isinstance(alg, LawIdempotent)
    assert alg.is_idempotent is True
    assert alg.is_zero(alg.zero)
    assert not alg.is_zero(alg.one)

    x, y = alg.gen(0), alg.gen(1)
    p = alg.add(alg.const(1.0), x)
    q = alg.add(x, alg.smul(2.0, y))
    samples = [alg.zero, alg.one, x, y, p, q]

    laws = verify_semiring_laws(alg, samples)
    assert all(laws.values()), f'Failed semiring laws: {laws}'

    # Idempotence: p (+) p == p and nsum(p, 5) == p
    assert alg.add(p, p) == p
    assert alg.nsum(p, 5) == p
    assert alg.nsum(p, 0) == alg.zero

    # Evaluation homomorphism: (p (+) q)(w) == min(p(w), q(w)), (p (x) q)(w) == p(w) + q(w)
    prod = alg.mul(p, q)
    summ = alg.add(p, q)
    for w in ((0.0, 0.0), (1.5, -2.0), (-3.0, 4.25)):
        assert alg.eval(summ, w) == pytest.approx(min(alg.eval(p, w), alg.eval(q, w)))
        assert alg.eval(prod, w) == pytest.approx(alg.eval(p, w) + alg.eval(q, w))

    # Arctic (max-plus) polynomial algebra also satisfies all semiring laws
    arctic_alg = TropicalPolynomialAlgebra(n_vars=2, semiring=ArcticSemiring())
    xa, ya = arctic_alg.gen(0), arctic_alg.gen(1)
    pa = arctic_alg.add(arctic_alg.const(-1.0), xa)
    qa = arctic_alg.add(ya, arctic_alg.const(2.0))
    assert all(verify_semiring_laws(arctic_alg, [arctic_alg.zero, arctic_alg.one, xa, pa, qa]).values())
    for w in ((0.0, 0.0), (2.0, -1.5)):
        assert arctic_alg.eval(arctic_alg.add(pa, qa), w) == pytest.approx(
            max(arctic_alg.eval(pa, w), arctic_alg.eval(qa, w))
        )
        assert arctic_alg.eval(arctic_alg.mul(pa, qa), w) == pytest.approx(
            arctic_alg.eval(pa, w) + arctic_alg.eval(qa, w)
        )


def test_tropical_polynomial_algebra_validation_errors() -> None:
    with pytest.raises(ValueError, match='positive integer'):
        TropicalPolynomialAlgebra(n_vars=0)
    with pytest.raises(ValueError, match='positive integer'):
        TropicalPolynomialAlgebra(n_vars=True)  # type: ignore[arg-type]

    alg = TropicalPolynomialAlgebra(n_vars=2)
    with pytest.raises(IndexError):
        alg.gen(2)
    with pytest.raises(ValueError, match='non-negative integer'):
        alg.nsum(alg.one, -1)
    with pytest.raises(ValueError, match='NaN'):
        alg.const(float('nan'))
    with pytest.raises(ValueError, match='NaN'):
        alg.smul(float('nan'), alg.one)
    assert alg.const(float('inf')) == {}
    assert alg.smul(float('inf'), alg.one) == {}


# =============================================================================
# 3. 1D Tropical Roots, Degenerate & Empty Cases
# =============================================================================


def test_tropical_hypersurface_1d_roots_and_empty() -> None:
    # Univariate tropical quadratic: min(1, x, 2x + 1) has roots at x = -1 and x = 1
    quad_1d = {(0,): 1.0, (1,): 0.0, (2,): 1.0}
    trop = TropicalHypersurface(quad_1d, n_vars=1)
    assert isinstance(trop, GeometricVariety)
    assert isinstance(trop, HasPointLocus)
    assert isinstance(trop, HasDimension)
    assert not isinstance(trop, SmoothableVariety)
    assert isinstance(trop, RichDisplayable)

    assert trop.ambient_dimension == 1
    assert trop.dimension() == 0
    skel = trop.skeleton()
    assert isinstance(skel, TropicalCellComplex)
    xs = sorted(v[0] for v in skel.vertices)
    assert xs == pytest.approx([-1.0, 1.0])
    assert trop.contains_point((-1.0,))
    assert trop.contains_point((1.0,))
    assert not trop.contains_point((0.0,))
    assert all(verify_tropical_hypersurface_laws(trop).values())

    # Empty & single-monomial degenerate hypersurfaces
    empty = TropicalHypersurface({}, n_vars=2)
    assert empty.dimension() == -1
    assert empty.skeleton().vertices == ()
    assert empty.balance_residuals() == []
    assert empty.genus() == 0
    assert all(verify_tropical_hypersurface_laws(empty).values())

    single = TropicalHypersurface({(1, 0): 2.0}, n_vars=2)
    assert single.dimension() == -1
    assert not single.contains_point((0.0, 0.0))
    assert all(verify_tropical_hypersurface_laws(single).values())


# =============================================================================
# 4. 2D Tropical Curves: Line, Arctic Line, Conic, Genus-1 Cubic, Genus-2, Weights & 4-Valence
# =============================================================================


def test_tropical_line_min_and_arctic_duality() -> None:
    poly = {(0, 0): 0.0, (1, 0): 0.0, (0, 1): 0.0}

    min_line = TropicalHypersurface(poly, n_vars=2, semiring=TropicalSemiring())
    skel = min_line.skeleton()
    assert len(skel.vertices) == 1
    assert skel.vertices[0] == pytest.approx((0.0, 0.0))
    assert skel.bounded_edges == ()
    assert {(d, w) for _, d, w in skel.rays} == {((1, 0), 1), ((0, 1), 1), ((-1, -1), 1)}
    assert min_line.balance_residuals() == [(0, 0)]
    assert min_line.genus() == 0
    assert all(verify_tropical_hypersurface_laws(min_line).values())

    # Max-plus Arctic line flips every ray direction cleanly
    max_line = TropicalHypersurface(poly, n_vars=2, semiring=ArcticSemiring())
    mskel = max_line.skeleton()
    assert len(mskel.vertices) == 1
    assert mskel.vertices[0] == pytest.approx((0.0, 0.0))
    assert {(d, w) for _, d, w in mskel.rays} == {((-1, 0), 1), ((0, -1), 1), ((1, 1), 1)}
    assert max_line.balance_residuals() == [(0, 0)]
    assert all(verify_tropical_hypersurface_laws(max_line).values())


def test_tropical_conic_4_vertices_and_newton_subdivision() -> None:
    conic = {
        (2, 0): 1.0,
        (1, 1): 0.0,
        (0, 2): 1.0,
        (1, 0): 0.0,
        (0, 1): 0.0,
        (0, 0): 1.0,
    }
    trop = TropicalHypersurface(conic, n_vars=2)
    skel = trop.skeleton()
    assert len(skel.vertices) == 4
    assert len(skel.bounded_edges) == 3
    assert len(skel.rays) == 6
    assert trop.genus() == 0
    assert trop.balance_residuals() == [(0, 0)] * 4

    subdiv = newton_subdivision(conic, n_vars=2)
    assert len(subdiv) == 4
    assert all(len(cell) == 3 for cell in subdiv)

    sc = trop.to_simplicial_complex()
    betti = sc.betti_numbers(max_k=1)
    assert betti[0] == 1
    assert betti[1] == 0
    assert all(verify_tropical_hypersurface_laws(trop).values())


def test_tropical_elliptic_cubic_genus_one_and_genus_two() -> None:
    # Smooth tropical cubic with strictly interior lattice point (1, 1) lowered to -1.0
    cubic = {
        (0, 0): 2.0,
        (1, 0): 0.0,
        (2, 0): 0.0,
        (3, 0): 2.0,
        (0, 1): 0.0,
        (1, 1): -1.0,
        (2, 1): 0.0,
        (0, 2): 0.0,
        (1, 2): 0.0,
        (0, 3): 2.0,
    }
    elliptic = TropicalHypersurface(cubic, n_vars=2)
    skel = elliptic.skeleton()
    assert len(skel.vertices) == 9
    assert len(skel.rays) == 9
    assert elliptic.genus() == 1
    assert elliptic.to_simplicial_complex().betti_numbers(max_k=1) == {0: 1, 1: 1}
    assert elliptic.balance_residuals() == [(0, 0)] * len(skel.vertices)
    assert all(verify_tropical_hypersurface_laws(elliptic).values())

    # Genus-2 curve on [0, 3] x [0, 2] with two interior points (1, 1) and (2, 1) lowered
    genus2_poly = {
        (0, 0): 3.0,
        (1, 0): 1.0,
        (2, 0): 1.0,
        (3, 0): 3.0,
        (0, 1): 1.0,
        (1, 1): -1.0,
        (2, 1): -1.2,
        (3, 1): 1.0,
        (0, 2): 3.0,
        (1, 2): 1.0,
        (2, 2): 1.0,
        (3, 2): 3.0,
    }
    curve2 = TropicalHypersurface(genus2_poly, n_vars=2)
    assert curve2.genus() == 2
    assert curve2.to_simplicial_complex().betti_numbers(max_k=1) == {0: 1, 1: 2}
    assert all(r == (0, 0) for r in curve2.balance_residuals())
    assert all(verify_tropical_hypersurface_laws(curve2).values())


def test_tropical_edge_multiplicity_and_four_valent_vertex() -> None:
    # Edge (0, 0)-(2, 0) has lattice weight gcd(2, 0) = 2
    weighted = {(0, 0): 0.0, (2, 0): 0.0, (0, 1): 0.0}
    trop_w = TropicalHypersurface(weighted, n_vars=2)
    skel_w = trop_w.skeleton()
    assert len(skel_w.vertices) == 1
    assert {(d, w) for _, d, w in skel_w.rays} == {((0, 1), 2), ((-1, -2), 1), ((1, 0), 1)}
    assert trop_w.balance_residuals() == [(0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop_w).values())

    # 4-valent vertex dual to unit square {(0,0), (1,0), (0,1), (1,1)}
    square = {(0, 0): 0.0, (1, 0): 0.0, (0, 1): 0.0, (1, 1): 0.0}
    trop_sq = TropicalHypersurface(square, n_vars=2)
    skel_sq = trop_sq.skeleton()
    assert len(skel_sq.vertices) == 1
    assert len(skel_sq.rays) == 4
    assert trop_sq.balance_residuals() == [(0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop_sq).values())


def test_cellular_sheaf_harmonic_balancing_cochain() -> None:
    """Verify Noether balancing via delta^T w == 0 at interior vertices and non-zero flux at ray boundaries."""
    conic = {
        (2, 0): 1.0,
        (1, 1): 0.0,
        (0, 2): 1.0,
        (1, 0): 0.0,
        (0, 1): 0.0,
        (0, 0): 1.0,
    }
    # Non-unit-slope (2, 3) bounded edge curve where naive float-rounding fails
    non_unit_slope = {(0, 0): 0.0, (3, 0): 0.0, (0, 2): 0.0, (3, 2): 1.0}

    for poly in (conic, non_unit_slope):
        trop = TropicalHypersurface(poly, n_vars=2)
        skel = trop.skeleton()
        sheaf = trop.to_cellular_sheaf(include_rays=True)
        delta_t = transpose(sheaf.coboundary_matrix())
        w_cochain = trop.balancing_cochain(include_rays=True)
        div_w = mat_vec(delta_t, w_cochain)

        n_verts = len(skel.vertices)
        # Interior vertices: (delta^T w)_v == -sum_{e ni v} m_e u_e == 0
        for v_idx in range(n_verts):
            for axis in range(2):
                assert abs(div_w.get((v_idx, axis), 0.0)) < 1e-12

        # Boundary ray vertices carry exact non-zero outgoing flux (proves non-vacuity of matrix alignment)
        assert len(skel.rays) > 0
        for offset, (_, direction, weight) in enumerate(skel.rays):
            ray_v = n_verts + offset
            for axis in range(2):
                assert div_w.get((ray_v, axis), 0.0) == pytest.approx(float(weight * direction[axis]))


# =============================================================================
# 5. 3D Tropical Hypersurfaces (Planes, Weighted Simplices & Bounded Edges)
# =============================================================================


def test_tropical_3d_hyperplane_weighted_simplex_and_bipyramid() -> None:
    # Standard 3D tropical hyperplane min(0, x, y, z)
    plane_3d = {(0, 0, 0): 0.0, (1, 0, 0): 0.0, (0, 1, 0): 0.0, (0, 0, 1): 0.0}
    trop3 = TropicalHypersurface(plane_3d, n_vars=3)
    assert trop3.dimension() == 2
    skel3 = trop3.skeleton()
    assert len(skel3.vertices) == 1
    assert len(skel3.rays) == 4
    assert trop3.balance_residuals() == [(0, 0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop3).values())

    # 3D simplex with facet lattice area weight 2
    weighted_3d = {(0, 0, 0): 0.0, (2, 0, 0): 0.0, (0, 1, 0): 0.0, (0, 0, 1): 0.0}
    trop_w3 = TropicalHypersurface(weighted_3d, n_vars=3)
    weights = sorted(w for _, _, w in trop_w3.skeleton().rays)
    assert weights == [1, 1, 2, 2]
    assert trop_w3.balance_residuals() == [(0, 0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop_w3).values())

    # 3D bipyramid: two 3-simplices glued across triangle {(1,0,0), (0,1,0), (0,0,1)} => 1 bounded edge
    bipyramid = {
        (0, 0, 0): 1.0,
        (1, 0, 0): 0.0,
        (0, 1, 0): 0.0,
        (0, 0, 1): 0.0,
        (1, 1, 1): 1.0,
    }
    trop_bp = TropicalHypersurface(bipyramid, n_vars=3)
    bp_skel = trop_bp.skeleton()
    assert len(bp_skel.vertices) == 2
    assert len(bp_skel.bounded_edges) == 1
    assert len(bp_skel.rays) == 6
    assert trop_bp.balance_residuals() == [(0, 0, 0), (0, 0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop_bp).values())


# =============================================================================
# 6. Dressian / Tropical Grassmannian Plucker Relations & Four-Point Tree Condition
# =============================================================================


def test_tropical_plucker_relations_gr24_and_gr25() -> None:
    rels_24 = tropical_plucker_relations(2, 4)
    assert len(rels_24) == 1
    quadric = rels_24[0]
    assert len(quadric) == 3

    # Coordinates are lex-ordered 2-subsets: (0,1), (0,2), (0,3), (1,2), (1,3), (2,3)
    # Four-point phylogenetic tree with split {0, 1} | {2, 3}, leaf edges = 1, internal edge = 2:
    # d_01 = 2, d_23 = 2, d_02 = d_03 = d_12 = d_13 = 4
    # Tropical min-plus convention uses negated tree distances p_ij = -d_ij:
    # p_01 + p_23 = -4, p_02 + p_13 = -8, p_03 + p_12 = -8 (minimum -8 attained twice!)
    dressian_24 = TropicalHypersurface(quadric, n_vars=6)
    tree_metric_vec = (-2.0, -4.0, -4.0, -4.0, -4.0, -2.0)
    assert dressian_24.contains_point(tree_metric_vec)
    assert len(dressian_24.active_monomials(tree_metric_vec)) == 2

    # Non-tree metric with unique strict minimum fails the tropical Plucker relation
    # Sums: (-10 + -10) = -20 vs (-1 + -4) = -5 vs (-2 + -3) = -5
    non_tree_vec = (-10.0, -1.0, -2.0, -3.0, -4.0, -10.0)
    assert not dressian_24.contains_point(non_tree_vec)

    # Gr(2, 5) has C(5, 4) = 5 distinct 3-term Plucker relations in C(5, 2) = 10 coordinates
    rels_25 = tropical_plucker_relations(2, 5)
    assert len(rels_25) == 5
    assert all(len(rel) == 3 for rel in rels_25)
    assert all(len(mon) == 10 for rel in rels_25 for mon in rel)

    with pytest.raises(ValueError, match='1 <= k < n'):
        tropical_plucker_relations(0, 4)
    with pytest.raises(ValueError, match='1 <= k < n'):
        tropical_plucker_relations(4, 4)
    with pytest.raises(ValueError, match='1 <= k < n'):
        tropical_plucker_relations(True, 4)  # type: ignore[arg-type]


# =============================================================================
# 7. Rich Display, Immutability, Registry Verification & Popper Falsification
# =============================================================================


def test_rich_display_immutability_and_registry_verify() -> None:
    conic = {(2, 0): 1.0, (1, 1): 0.0, (0, 2): 1.0, (1, 0): 0.0, (0, 1): 0.0, (0, 0): 1.0}
    trop = TropicalHypersurface(conic, n_vars=2)

    # Defensive copy on .poly
    copy_poly = trop.poly
    copy_poly[(5, 5)] = -100.0
    assert (5, 5) not in trop.poly

    # RichDisplayable HTML & LaTeX
    html_out = trop._repr_html_()
    latex_out = trop._repr_latex_()
    assert 'TropicalHypersurface' in html_out
    assert r'\mathcal{T}(f)' in latex_out
    assert r'\min' in latex_out

    empty_arctic = TropicalHypersurface({}, n_vars=2, semiring=ArcticSemiring())
    assert r'-\infty' in empty_arctic._repr_latex_()
    assert 'Arctic (max-plus)' in empty_arctic._repr_html_()

    # Registry verification bridge works end-to-end for both new structures
    rep_poly = verify_structure('TropicalPolynomialAlgebra')
    assert rep_poly
    assert all(all(v.values()) for v in rep_poly.values())
    rep_hyp = verify_structure('TropicalHypersurface')
    assert rep_hyp
    assert all(all(v.values()) for v in rep_hyp.values())


def test_popper_negative_control_unbalanced_tropical_hypersurface_fails() -> None:
    """Corrupting a tropical hypersurface's balance residuals must be caught by verify_tropical_hypersurface_laws."""

    class _CorruptedTropical(TropicalHypersurface):
        def balance_residuals(self) -> list[tuple[int, ...]]:
            return [(1, 0) for _ in self.skeleton().vertices]

    bad = _CorruptedTropical({(0, 0): 0.0, (1, 0): 0.0, (0, 1): 0.0}, n_vars=2)
    report = verify_tropical_hypersurface_laws(bad)
    assert report['zero_tension_balancing'] is False
    assert report['vertex_multi_attainment'] is True


# =============================================================================
# 8. Hardening Regressions (4D Non-Simplicial Facets, Popper Controls, Guards)
# =============================================================================


def test_4d_pyramid_over_3d_unit_cube_exact_normalized_volume_balancing() -> None:
    """4D pyramid over the 3D unit cube has a non-simplicial 3D cube base (normalized volume 6)."""
    cube_pyramid_4d: dict[tuple[int, int, int, int], float] = {
        (x, y, z, 0): 0.0 for x in (0, 1) for y in (0, 1) for z in (0, 1)
    }
    cube_pyramid_4d[(0, 0, 0, 1)] = 0.0

    trop4 = TropicalHypersurface(cube_pyramid_4d, n_vars=4)
    skel4 = trop4.skeleton()
    assert len(skel4.vertices) == 1
    assert skel4.vertices[0] == pytest.approx((0.0, 0.0, 0.0, 0.0))
    # 3D cube base facet has normal (0, 0, 0, 1) and normalized lattice volume 3! * 1 = 6
    base_rays = [w for _, d, w in skel4.rays if d == (0, 0, 0, 1)]
    assert base_rays == [6]
    assert trop4.balance_residuals() == [(0, 0, 0, 0)]
    assert all(verify_tropical_hypersurface_laws(trop4).values())


def test_popper_negative_controls_empty_skeleton_vacuity_and_fake_ray() -> None:
    """Empty skeleton on full-rank Newton polytope and fake bounded ray must be falsified."""
    conic = {(2, 0): 1.0, (1, 1): 0.0, (0, 2): 1.0, (1, 0): 0.0, (0, 1): 0.0, (0, 0): 1.0}

    class _EmptySkeletonTropical(TropicalHypersurface):
        def skeleton(self) -> TropicalCellComplex:
            return TropicalCellComplex((), (), (), ())

    empty_fake = _EmptySkeletonTropical(conic, n_vars=2)
    rep_empty = verify_tropical_hypersurface_laws(empty_fake)
    assert rep_empty['vertex_multi_attainment'] is False

    # Fake ray along a bounded edge direction passes near t=1 if short, but fails at far-field t >> 1
    class _FakeRayTropical(TropicalHypersurface):
        def skeleton(self) -> TropicalCellComplex:
            real = super().skeleton()
            u_idx, v_idx, weight = real.bounded_edges[0]
            # Pretend the bounded edge from u toward v is an infinite ray
            dx = round(real.vertices[v_idx][0] - real.vertices[u_idx][0])
            dy = round(real.vertices[v_idx][1] - real.vertices[u_idx][1])
            g = math.gcd(abs(dx), abs(dy))
            fake_rays = (*real.rays, (u_idx, (dx // g, dy // g), weight))
            return TropicalCellComplex(real.vertices, real.vertex_monomials, real.bounded_edges, fake_rays)

    fake_ray = _FakeRayTropical(conic, n_vars=2)
    rep_ray = verify_tropical_hypersurface_laws(fake_ray)
    assert rep_ray['edge_midpoint_containment'] is False


def test_arity_finiteness_overflow_bool_and_immutability_guards() -> None:
    """Enforce arity checks on empty polynomials, non-finite guards, Arctic overflow, bool nsum, and read-only props."""
    empty_hyp = TropicalHypersurface({}, n_vars=2)
    with pytest.raises(ValueError, match='length 2'):
        empty_hyp.eval((1.0, 2.0, 3.0))
    with pytest.raises(ValueError, match='length 2'):
        empty_hyp.active_monomials((1.0,))
    with pytest.raises(ValueError, match='length 2'):
        empty_hyp.contains_point((1.0, 2.0, 3.0))

    line = TropicalHypersurface({(0, 0): 0.0, (1, 0): 0.0, (0, 1): 0.0}, n_vars=2)
    assert line.contains_point((math.inf, math.inf)) is False
    assert line.contains_point((-math.inf, 0.0)) is False
    with pytest.raises(ValueError, match='NaN'):
        line.contains_point((math.nan, 0.0))

    tpa = TropicalPolynomialAlgebra(n_vars=2)
    with pytest.raises(ValueError, match='length 2'):
        tpa.eval({}, (1.0, 2.0, 3.0))
    with pytest.raises(ValueError, match='length 2'):
        tpa.active_monomials({}, (1.0,))
    with pytest.raises(ValueError, match='non-negative integer'):
        tpa.nsum(tpa.one, True)

    arctic_alg = TropicalPolynomialAlgebra(n_vars=1, semiring=ArcticSemiring())
    huge = {(0,): 1e308}
    with pytest.raises(OverflowError, match='overflowed'):
        arctic_alg.mul(huge, huge)
    with pytest.raises(OverflowError, match='overflowed'):
        arctic_alg.smul(1e308, huge)

    # Read-only attribute immutability
    with pytest.raises(AttributeError):
        line.tol = -5.0  # type: ignore[misc]
    with pytest.raises(AttributeError):
        line.n_vars = 5  # type: ignore[misc]
    with pytest.raises(AttributeError):
        line.semiring = ArcticSemiring()  # type: ignore[misc]
    with pytest.raises(AttributeError):
        tpa.n_vars = 5  # type: ignore[misc]
    with pytest.raises(AttributeError):
        tpa.semiring = ArcticSemiring()  # type: ignore[misc]
    with pytest.raises(AttributeError):
        tpa.zero_key = (1, 1)  # type: ignore[misc]

    # Deferred _repr_html_() guard when C(m, n+1) > 5000 (here C(20, 5) = 15,504)
    big_poly = {(i, i % 3, i % 5, i % 7): float(i) for i in range(20)}
    big_hyp = TropicalHypersurface(big_poly, n_vars=4)
    html_card = big_hyp._repr_html_()
    assert 'Deferred (call .skeleton())' in html_card
    assert big_hyp._skeleton_cache is None
