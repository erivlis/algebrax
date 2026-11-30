"""Comparative (Differential) verification — Polynomials, Autodiff, Groebner Bases & Affine Varieties.

Verifies AlgebraX univariate polynomials, divided-power autodiff semirings, multivariate polynomial
algebras, exact Groebner bases (F4 & Buchberger over QQ and GF(p)), and affine variety solvers
(Stickelberger, rational, Jacobian, elimination, syzygy) against SymPy reference oracles.
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

import pytest

import algebrax as ax
from algebrax.semiring import (
    BinomialConvolutionSemiring,
    DualNumberAlgebra,
    MultivariateBinomialConvolutionSemiring,
    PolynomialAlgebra,
    StandardSemiring,
)

from ._helpers import mpoly_to_sympy, sympy_poly_to_mpoly_fp, sympy_poly_to_mpoly_q, sympy_rational_to_fraction

sp = pytest.importorskip('sympy')

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_polynomial_semiring_over_fraction_vs_sympy_poly() -> None:
    """Verify PolynomialAlgebra over exact Fraction matches sympy.Poly over Q[x] with zero error."""
    x = sp.Symbol('x')
    poly_sr = PolynomialAlgebra(StandardSemiring(Fraction))

    p = {0: Fraction(1, 2), 2: Fraction(-3, 4), 4: Fraction(5, 3)}
    q = {1: Fraction(2, 5), 2: Fraction(3, 4), 3: Fraction(-1, 2)}

    p_sp = sp.Poly(
        sum(sp.Rational(c.numerator, c.denominator) * (x**deg) for deg, c in p.items()),
        x,
        domain='QQ',
    )
    q_sp = sp.Poly(
        sum(sp.Rational(c.numerator, c.denominator) * (x**deg) for deg, c in q.items()),
        x,
        domain='QQ',
    )

    add_ax = poly_sr.add(p, q)
    mul_ax = poly_sr.mul(p, q)
    pow_ax = poly_sr.power(p, 3)

    for res_ax, res_sp in [(add_ax, p_sp + q_sp), (mul_ax, p_sp * q_sp), (pow_ax, p_sp**3)]:
        expected = {int(deg): sympy_rational_to_fraction(coeff) for (deg,), coeff in res_sp.terms() if coeff != 0}
        assert res_ax == expected


def test_differential_autodiff_semirings_vs_sympy_derivatives() -> None:
    """Verify DualNumberAlgebra, BinomialConvolutionSemiring, and MultivariateBinomialConvolution vs sympy.diff."""
    x, y = sp.symbols('x y')

    f_sym = (2 + x) ** 3 * (1 - 2 * x) ** 2 + 3 * (2 + x) ** 2
    x0 = 1.25

    order = 4
    binom_sr = BinomialConvolutionSemiring(order=order)
    x_var = (x0, 1.0, 0.0, 0.0, 0.0)
    c_two = (2.0, 0.0, 0.0, 0.0, 0.0)
    c_one = (1.0, 0.0, 0.0, 0.0, 0.0)
    c_neg2 = (-2.0, 0.0, 0.0, 0.0, 0.0)
    c_three = (3.0, 0.0, 0.0, 0.0, 0.0)

    two_plus_x = binom_sr.add(c_two, x_var)
    one_minus_2x = binom_sr.add(c_one, binom_sr.mul(c_neg2, x_var))
    term1 = binom_sr.mul(binom_sr.power(two_plus_x, 3), binom_sr.power(one_minus_2x, 2))
    term2 = binom_sr.mul(c_three, binom_sr.power(two_plus_x, 2))
    f_jets = binom_sr.add(term1, term2)

    for k in range(order + 1):
        deriv_sp = float(sp.diff(f_sym, x, k).subs(x, x0))
        assert math.isclose(f_jets[k], deriv_sp, rel_tol=1e-11, abs_tol=1e-11)

    dual_sr = DualNumberAlgebra()
    x_dual = (x0, 1.0)
    d_two_plus_x = dual_sr.add((2.0, 0.0), x_dual)
    d_one_minus_2x = dual_sr.add((1.0, 0.0), dual_sr.mul((-2.0, 0.0), x_dual))
    f_dual = dual_sr.add(
        dual_sr.mul(dual_sr.power(d_two_plus_x, 3), dual_sr.power(d_one_minus_2x, 2)),
        dual_sr.mul((3.0, 0.0), dual_sr.power(d_two_plus_x, 2)),
    )
    assert math.isclose(f_dual[0], f_jets[0], rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(f_dual[1], f_jets[1], rel_tol=1e-12, abs_tol=1e-12)

    g_sym = (x + 2 * y) ** 2 * (3 * x - y)
    x0_2d, y0_2d = 1.5, -0.75
    mv_sr = MultivariateBinomialConvolutionSemiring(num_vars=2, order=3)
    x_mv = {(0, 0): x0_2d, (1, 0): 1.0}
    y_mv = {(0, 0): y0_2d, (0, 1): 1.0}

    x_plus_2y = mv_sr.add(x_mv, mv_sr.mul({(0, 0): 2.0}, y_mv))
    three_x_minus_y = mv_sr.add(mv_sr.mul({(0, 0): 3.0}, x_mv), mv_sr.mul({(0, 0): -1.0}, y_mv))
    g_jets = mv_sr.mul(mv_sr.power(x_plus_2y, 2), three_x_minus_y)

    for a1 in range(4):
        for a2 in range(4 - a1):
            partial_sp = float(sp.diff(g_sym, (x, a1), (y, a2)).subs({x: x0_2d, y: y0_2d}))
            assert math.isclose(g_jets.get((a1, a2), 0.0), partial_sp, rel_tol=1e-11, abs_tol=1e-11)


@pytest.mark.parametrize('order', ['grevlex', 'grlex', 'lex'])
@pytest.mark.parametrize('method', ['f4', 'buchberger'])
def test_differential_groebner_basis_over_rationals_vs_sympy(order: Any, method: Any) -> None:
    """Verify exact 1-to-1 reduced monic Groebner basis agreement vs sympy.groebner over QQ."""
    q_field = ax.algebra.StandardField(Fraction)

    r3 = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=3, order=order)
    x, y, z = r3.gen(0), r3.gen(1), r3.gen(2)
    s3 = sp.symbols('x y z')

    systems_3 = [
        [r3.sub(r3.mul(x, x), y), r3.sub(r3.mul(x, y), z)],
        [
            r3.add(r3.add(x, y), z),
            r3.add(r3.add(r3.mul(x, y), r3.mul(y, z)), r3.mul(z, x)),
            r3.sub(r3.mul(r3.mul(x, y), z), r3.one),
        ],
    ]
    for gens in systems_3:
        gb_ax = ax.algebra.groebner_basis(r3, gens, method=method)
        gb_sp = sp.groebner([mpoly_to_sympy(g, s3) for g in gens], *s3, order=order, domain=sp.QQ)
        expected = [sympy_poly_to_mpoly_q(p) for p in gb_sp.polys]
        assert gb_ax == expected

    r4 = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=4, order=order)
    x4, y4, z4, w4 = (r4.gen(i) for i in range(4))
    s4 = sp.symbols('x y z w')

    cyclic4 = [
        r4.add(r4.add(x4, y4), r4.add(z4, w4)),
        r4.add(r4.add(r4.mul(x4, y4), r4.mul(y4, z4)), r4.add(r4.mul(z4, w4), r4.mul(w4, x4))),
        r4.add(
            r4.add(r4.mul(r4.mul(x4, y4), z4), r4.mul(r4.mul(y4, z4), w4)),
            r4.add(r4.mul(r4.mul(z4, w4), x4), r4.mul(r4.mul(w4, x4), y4)),
        ),
        r4.sub(r4.mul(r4.mul(x4, y4), r4.mul(z4, w4)), r4.one),
    ]
    robot_ik = [
        r4.sub(r4.add(r4.smul(Fraction(3), x4), r4.smul(Fraction(2), z4)), r4.const(Fraction(3))),
        r4.sub(r4.add(r4.smul(Fraction(3), y4), r4.smul(Fraction(2), w4)), r4.const(Fraction(2))),
        r4.sub(r4.add(r4.mul(x4, x4), r4.mul(y4, y4)), r4.one),
        r4.sub(r4.add(r4.mul(z4, z4), r4.mul(w4, w4)), r4.one),
    ]
    for gens in (cyclic4, robot_ik):
        gb_ax = ax.algebra.groebner_basis(r4, gens, method=method)
        gb_sp = sp.groebner([mpoly_to_sympy(g, s4) for g in gens], *s4, order=order, domain=sp.QQ)
        expected = [sympy_poly_to_mpoly_q(p) for p in gb_sp.polys]
        assert gb_ax == expected


@pytest.mark.parametrize('p', [7, 101])
@pytest.mark.parametrize('order', ['grevlex', 'lex'])
def test_differential_groebner_basis_over_finite_field_vs_sympy(p: int, order: Any) -> None:
    """Verify exact 1-to-1 reduced monic Groebner basis agreement vs sympy.groebner over GF(p)."""
    fp = ax.algebra.ModularField(p)
    r3 = ax.algebra.MultivariatePolynomialAlgebra(fp, n_vars=3, order=order)
    x, y, z = r3.gen(0), r3.gen(1), r3.gen(2)
    s3 = sp.symbols('x y z')

    cyclic3 = [
        r3.add(r3.add(x, y), z),
        r3.add(r3.add(r3.mul(x, y), r3.mul(y, z)), r3.mul(z, x)),
        r3.sub(r3.mul(r3.mul(x, y), z), r3.one),
    ]
    ideal = ax.algebra.GroebnerIdeal(r3, cyclic3)
    gb_sp = sp.groebner([mpoly_to_sympy(g, s3) for g in cyclic3], *s3, order=order, domain=sp.GF(p))
    expected = [sympy_poly_to_mpoly_fp(poly, p) for poly in gb_sp.polys]
    assert list(ideal.basis) == expected


def test_differential_multivariate_diff_gcd_sqf_and_poisson_vs_sympy() -> None:
    """Verify formal diff, univariate_gcd, square_free_part, and poisson_bracket against SymPy."""
    q_field = ax.algebra.StandardField(Fraction)
    ring = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=2)
    q_sym, p_sym = sp.symbols('q p')
    syms = (q_sym, p_sym)

    f = {
        (3, 1): Fraction(2, 3),
        (1, 2): Fraction(-5, 4),
        (0, 3): Fraction(7, 2),
        (0, 0): Fraction(-1),
    }
    g = {
        (2, 2): Fraction(3, 5),
        (1, 0): Fraction(-2),
        (0, 1): Fraction(4, 3),
    }
    f_sp = mpoly_to_sympy(f, syms)
    g_sp = mpoly_to_sympy(g, syms)

    assert mpoly_to_sympy(ring.diff(f, 0), syms) == sp.expand(sp.diff(f_sp, q_sym))
    assert mpoly_to_sympy(ring.diff(f, 1), syms) == sp.expand(sp.diff(f_sp, p_sym))

    pb_sp = sp.expand(sp.diff(f_sp, q_sym) * sp.diff(g_sp, p_sym) - sp.diff(f_sp, p_sym) * sp.diff(g_sp, q_sym))
    assert mpoly_to_sympy(ring.poisson_bracket(f, g), syms) == pb_sp

    x = ring.gen(0)
    u1 = ring.mul(ring.mul(ring.sub(x, ring.one), ring.sub(x, ring.one)), ring.add(x, ring.const(Fraction(2))))
    u2 = ring.mul(ring.sub(x, ring.one), ring.sub(x, ring.const(Fraction(3))))
    u1_sp = mpoly_to_sympy(u1, syms)
    u2_sp = mpoly_to_sympy(u2, syms)

    gcd_ax = mpoly_to_sympy(ring.univariate_gcd(u1, u2, var_index=0), syms)
    assert gcd_ax == sp.expand(sp.Poly(sp.gcd(u1_sp, u2_sp), q_sym, domain=sp.QQ).monic().as_expr())

    sqf_ax = mpoly_to_sympy(ring.square_free_part(u1, var_index=0), syms)
    assert sqf_ax == sp.expand(sp.Poly(sp.sqf_part(u1_sp), q_sym, domain=sp.QQ).monic().as_expr())


def test_differential_variety_stickelberger_and_rational_solver_vs_sympy() -> None:
    """Verify Stickelberger & exact rational variety solvers against sympy.solve."""
    q_field = ax.algebra.StandardField(Fraction)
    r2 = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=2, order='grevlex')
    x, y = r2.gen(0), r2.gen(1)
    xs, ys = sp.symbols('x y')

    g1 = r2.sub(r2.add(r2.mul(x, x), r2.mul(y, y)), r2.const(Fraction(5)))
    g2 = r2.sub(r2.mul(x, y), r2.const(Fraction(2)))
    var = ax.variety.AffineVariety(r2, [g1, g2])

    sp_sols = sorted(
        (float(sol[xs]), float(sol[ys])) for sol in sp.solve([xs**2 + ys**2 - 5, xs * ys - 2], [xs, ys], dict=True)
    )
    ax_sols = ax.variety.solve_zero_dimensional(var)
    ax_rat = ax.variety.solve_exact_rational(var)

    assert len(ax_sols) == len(sp_sols)
    for (ax_x, ax_y), (sp_x, sp_y) in zip(ax_sols, sp_sols, strict=True):
        assert math.isclose(float(ax_x.real), sp_x, abs_tol=1e-7)
        assert math.isclose(float(ax_y.real), sp_y, abs_tol=1e-7)
    assert [(float(p[0]), float(p[1])) for p in ax_rat] == sp_sols


def test_differential_variety_jacobian_elimination_and_syzygy_vs_sympy() -> None:
    """Verify Jacobian evaluation, elimination ideals, and GIT syzygy variety against SymPy."""
    q_field = ax.algebra.StandardField(Fraction)
    r3 = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=3, order='grevlex')
    x, y, z = r3.gen(0), r3.gen(1), r3.gen(2)
    xs, ys, zs = sp.symbols('x y z')

    tc_gens = [r3.sub(r3.mul(x, x), y), r3.sub(r3.mul(r3.mul(x, x), x), z)]
    tc = ax.variety.AffineVariety(r3, tc_gens)

    pt_q = (Fraction(2), Fraction(4), Fraction(8))
    jac_ax = tc.jacobian_at(pt_q)
    basis_sp = sp.Matrix([mpoly_to_sympy(g, (xs, ys, zs)) for g in tc.ideal.basis])
    jac_sp = basis_sp.jacobian([xs, ys, zs]).subs({xs: 2, ys: 4, zs: 8})
    for r_idx in range(jac_sp.rows):
        for c_idx in range(jac_sp.cols):
            got = jac_ax.get(r_idx, {}).get(c_idx, Fraction(0))
            assert sp.Rational(got.numerator, got.denominator) == jac_sp[r_idx, c_idx]

    proj = tc.eliminate(1)
    sp_lex = sp.groebner([xs**2 - ys, xs**3 - zs], xs, ys, zs, order='lex', domain=sp.QQ)
    sp_elim = [p for p in sp_lex.polys if p.degree(xs) == 0]
    assert len(proj.ideal.basis) == len(sp_elim) == 1
    assert mpoly_to_sympy(proj.ideal.basis[0], (ys, zs)) == sp.expand(sp_elim[0].as_expr())

    r2 = ax.algebra.MultivariatePolynomialAlgebra(q_field, n_vars=2, order='grevlex')
    x2, y2 = r2.gen(0), r2.gen(1)
    syz = ax.variety.syzygy_variety(r2, [r2.mul(x2, x2), r2.mul(y2, y2), r2.mul(x2, y2)])
    u1, u2, u3 = sp.symbols('u1 u2 u3')
    sp_syz_gb = sp.groebner([u1 - xs**2, u2 - ys**2, u3 - xs * ys], xs, ys, u1, u2, u3, order='lex', domain=sp.QQ)
    sp_syz = [p for p in sp_syz_gb.polys if p.degree(xs) == 0 and p.degree(ys) == 0]
    assert len(syz.ideal.basis) == len(sp_syz) == 1
    assert mpoly_to_sympy(syz.ideal.basis[0], (u1, u2, u3)) == sp.expand(sp_syz[0].as_expr())


def _scipy_hull_dual_vertices(
    poly: dict[tuple[int, ...], float],
    *,
    upper: bool = False,
) -> list[tuple[float, ...]]:
    """Compute Legendre-Fenchel dual tropical vertices directly via scipy.spatial.ConvexHull."""
    np = pytest.importorskip('numpy')
    spatial = pytest.importorskip('scipy.spatial')

    monomials = sorted(poly)
    lifted = np.array([[*mon, float(poly[mon])] for mon in monomials], dtype=float)
    hull = spatial.ConvexHull(lifted)

    vertices: list[tuple[float, ...]] = []
    for eq in hull.equations:
        # hull.equations rows are [normal_0, ..., normal_{n-1}, normal_z, offset]
        nz = float(eq[-2])
        is_target = nz > 1e-9 if upper else nz < -1e-9
        if not is_target:
            continue
        candidate = tuple(float(coord / nz) for coord in eq[:-2])
        if not any(
            all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7) for a, b in zip(candidate, existing, strict=True))
            for existing in vertices
        ):
            vertices.append(candidate)
    return sorted(vertices)


def test_differential_tropical_hypersurface_vs_scipy_convex_hull_and_dressian() -> None:
    """Verify TropicalHypersurface lower/upper hulls against scipy.spatial.ConvexHull and Gr(2,4) Plucker duality."""
    conic = {
        (0, 0): 0.0,
        (1, 0): 0.0,
        (0, 1): 0.0,
        (2, 0): 1.0,
        (1, 1): 0.0,
        (0, 2): 1.0,
    }
    elliptic_cubic = {
        (0, 0): 3.0,
        (1, 0): 1.0,
        (2, 0): 1.0,
        (3, 0): 3.0,
        (0, 1): 1.0,
        (1, 1): 0.0,
        (2, 1): 1.0,
        (0, 2): 1.0,
        (1, 2): 1.0,
        (0, 3): 3.0,
    }
    surface_3d = {
        (0, 0, 0): 1.0,
        (1, 0, 0): 1.0,
        (0, 1, 0): 1.0,
        (0, 0, 1): 1.0,
        (1, 1, 1): 1.0,
        (0, 0, 2): 2.0,
    }

    for poly, expected_genus in [(conic, 0), (elliptic_cubic, 1)]:
        surf_min = ax.variety.TropicalHypersurface(poly, n_vars=2)
        skel_min = surf_min.skeleton()
        expected_verts = _scipy_hull_dual_vertices(poly, upper=False)
        assert len(skel_min.vertices) == len(expected_verts)
        for v_ax, v_sp in zip(sorted(skel_min.vertices), expected_verts, strict=True):
            assert all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7) for a, b in zip(v_ax, v_sp, strict=True))
        assert surf_min.genus() == expected_genus
        assert surf_min.to_simplicial_complex().betti_numbers(max_k=1)[1] == expected_genus
        assert all(ax.verification.verify_tropical_hypersurface_laws(surf_min).values())

        # Cellular sheaf harmonic balancing oracle: (delta^T w)_v == 0 at all interior vertices
        sheaf = surf_min.to_cellular_sheaf(include_rays=True)
        delta_t = ax.matrix.transpose(sheaf.coboundary_matrix())
        w_cochain = surf_min.balancing_cochain(include_rays=True)
        div = ax.matrix.mat_vec(delta_t, w_cochain)
        n_verts = len(skel_min.vertices)
        for v_idx in range(n_verts):
            for axis in range(2):
                assert abs(div.get((v_idx, axis), 0.0)) < 1e-12
        # Boundary ray vertices carry exact non-zero outgoing flux (non-vacuity check)
        for offset, (_, direction, weight) in enumerate(skel_min.rays):
            ray_v = n_verts + offset
            for axis in range(2):
                assert math.isclose(div.get((ray_v, axis), 0.0), float(weight * direction[axis]), abs_tol=1e-12)

    # Upper-hull duality under ArcticSemiring (max-plus)
    arctic_poly = {mon: -val for mon, val in conic.items()}
    surf_max = ax.variety.TropicalHypersurface(arctic_poly, n_vars=2, semiring=ax.semiring.ArcticSemiring())
    skel_max = surf_max.skeleton()
    expected_max_verts = _scipy_hull_dual_vertices(arctic_poly, upper=True)
    assert len(skel_max.vertices) == len(expected_max_verts)
    for v_ax, v_sp in zip(sorted(skel_max.vertices), expected_max_verts, strict=True):
        assert all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7) for a, b in zip(v_ax, v_sp, strict=True))
    assert all(ax.verification.verify_tropical_hypersurface_laws(surf_max).values())

    # 3D tropical surface lower-hull vertex & Minkowski facet balancing cross-check
    surf_3d = ax.variety.TropicalHypersurface(surface_3d, n_vars=3)
    skel_3d = surf_3d.skeleton()
    expected_3d_verts = _scipy_hull_dual_vertices(surface_3d, upper=False)
    assert len(skel_3d.vertices) == len(expected_3d_verts)
    for v_ax, v_sp in zip(sorted(skel_3d.vertices), expected_3d_verts, strict=True):
        assert all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7) for a, b in zip(v_ax, v_sp, strict=True))
    assert all(ax.verification.verify_tropical_hypersurface_laws(surf_3d).values())

    # Dressian Trop(Gr(2, 4)) monomial support equals classical Plucker Grassmannian quadric
    q_field = ax.algebra.StandardField(Fraction)
    classical_gr24 = ax.variety.plucker_grassmannian_variety(q_field, 2, 4)
    trop_gr24 = ax.variety.tropical_plucker_relations(2, 4)
    assert len(trop_gr24) == len(classical_gr24.ideal.basis) == 1
    assert set(trop_gr24[0].keys()) == set(classical_gr24.ideal.basis[0].keys())
    dressian = ax.variety.TropicalHypersurface(trop_gr24[0], n_vars=6)
    assert dressian.contains_point((-2.0, -4.0, -4.0, -4.0, -4.0, -2.0))
    assert not dressian.contains_point((-10.0, -1.0, -2.0, -3.0, -4.0, -10.0))
