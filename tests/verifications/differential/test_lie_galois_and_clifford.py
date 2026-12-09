"""Comparative (Differential) verification — Exact Q Matrices, Lie, Galois, Clifford, Non-Assoc & Groups.

Verifies AlgebraX exact Fraction matrices, Lie algebras/RootSystems/BCH/Killing form,
Galois finite fields GF(p^m), Clifford/Octonion/Jordan algebras, and finite/permutation groups
against SymPy and SciPy reference oracles.
"""

from __future__ import annotations

import math
import warnings
from fractions import Fraction

import pytest

import algebrax as ax
from algebrax.algebra import GaloisField
from algebrax.matrix.academic import PerformanceWarning
from algebrax.semiring import (
    CliffordAlgebra,
    GeneralizedCliffordAlgebra,
    QuantumCliffordAlgebra,
    StandardSemiring,
)
from algebrax.typing import SparseMatrix

from ._helpers import cmath_isclose, dict_to_sympy_poly, sympy_poly_to_dict, sympy_rational_to_fraction

np = pytest.importorskip('numpy')
scipy_linalg = pytest.importorskip('scipy.linalg')
scipy_transform = pytest.importorskip('scipy.spatial.transform')
sp = pytest.importorskip('sympy')
sympy_perms = pytest.importorskip('sympy.combinatorics.permutations')
sympy_roots = pytest.importorskip('sympy.liealgebras.root_system')
hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

Rotation = scipy_transform.Rotation
SymPyPermutation = sympy_perms.Permutation
SymPyRootSystem = sympy_roots.RootSystem

pytestmark = [pytest.mark.verification, pytest.mark.differential]


# =============================================================================
# 1. Exact Rational Linear Algebra (Fraction) vs. SymPy Matrix over Q
# =============================================================================


def test_differential_exact_fraction_matrix_determinant_adjoint_and_inverse_vs_sympy() -> None:
    """Verify exact zero-rounding determinant, cofactor, adjoint, and inverse over Fraction vs SymPy Matrix."""
    entries = [
        [Fraction(2, 3), Fraction(-1, 4), Fraction(3, 5)],
        [Fraction(1, 2), Fraction(5, 6), Fraction(-2, 3)],
        [Fraction(-3, 4), Fraction(1, 3), Fraction(7, 8)],
    ]
    n = 3
    mat_ax: SparseMatrix[int, Fraction] = {
        r: {c: entries[r][c] for c in range(n) if entries[r][c] != 0} for r in range(n)
    }
    mat_sp = sp.Matrix(
        [[sp.Rational(entries[r][c].numerator, entries[r][c].denominator) for c in range(n)] for r in range(n)]
    )

    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PerformanceWarning)
        det_ax = ax.matrix.academic.determinant(mat_ax)
        cof_ax = ax.matrix.academic.cofactor(mat_ax)
        adj_ax = ax.matrix.academic.adjoint(mat_ax)
        inv_ax = ax.matrix.academic.inverse(mat_ax)

    det_sp = sympy_rational_to_fraction(mat_sp.det())
    assert det_ax == det_sp

    cof_sp = mat_sp.cofactor_matrix()
    adj_sp = mat_sp.adjugate()
    inv_sp = mat_sp.inv()

    for r in range(n):
        for c in range(n):
            assert cof_ax.get(r, {}).get(c, Fraction(0)) == sympy_rational_to_fraction(cof_sp[r, c])
            assert adj_ax.get(r, {}).get(c, Fraction(0)) == sympy_rational_to_fraction(adj_sp[r, c])
            assert inv_ax.get(r, {}).get(c, Fraction(0)) == sympy_rational_to_fraction(inv_sp[r, c])

    sr_frac = StandardSemiring(Fraction)
    prod_ax = ax.matrix.dot(mat_ax, inv_ax, semiring=sr_frac)
    identity_ax = {i: {i: Fraction(1)} for i in range(n)}
    assert prod_ax == identity_ax


@settings(max_examples=20, deadline=None)
@given(
    numerators=st.lists(st.integers(min_value=-5, max_value=5), min_size=9, max_size=9),
    denominators=st.lists(st.integers(min_value=1, max_value=4), min_size=9, max_size=9),
)
def test_hypothesis_exact_fraction_determinant_and_inverse_vs_sympy(
    numerators: list[int],
    denominators: list[int],
) -> None:
    """Property-based exact Q verification: determinant & inverse over Fraction match SymPy with zero error."""
    n = 3
    mat_ax: SparseMatrix[int, Fraction] = {}
    rows_sp: list[list[sp.Rational]] = []

    for r in range(n):
        row_sp: list[sp.Rational] = []
        for c in range(n):
            idx = r * n + c
            val = Fraction(numerators[idx], denominators[idx])
            if r == c and val == 0:
                val = Fraction(1)
            if val != 0:
                mat_ax.setdefault(r, {})[c] = val
            row_sp.append(sp.Rational(val.numerator, val.denominator))
        rows_sp.append(row_sp)

    mat_sp = sp.Matrix(rows_sp)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PerformanceWarning)
        det_ax = ax.matrix.academic.determinant(mat_ax, n=n)

    det_sp = sympy_rational_to_fraction(mat_sp.det())
    assert det_ax == det_sp

    if det_sp != 0:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', PerformanceWarning)
            inv_ax = ax.matrix.academic.inverse(mat_ax)
        inv_sp = mat_sp.inv()
        for r in range(n):
            for c in range(n):
                assert inv_ax.get(r, {}).get(c, Fraction(0)) == sympy_rational_to_fraction(inv_sp[r, c])


# =============================================================================
# 2. Lie Algebras, Root Systems & BCH Dynamics vs. SymPy & SciPy.linalg.expm
# =============================================================================


def test_differential_root_systems_and_cartan_matrices_vs_sympy() -> None:
    """Verify RootSystem Cartan matrices, determinants, and root counts against sympy.liealgebras.RootSystem."""
    cases: list[tuple[str, int, int]] = [
        ('A', 1, 2),
        ('A', 2, 6),
        ('A', 3, 12),
        ('B', 2, 8),
        ('B', 3, 18),
        ('C', 2, 8),
        ('C', 3, 18),
        ('D', 4, 24),
        ('G2', 2, 12),
        ('F4', 4, 48),
        ('E6', 6, 72),
        ('E7', 7, 126),
        ('E8', 8, 240),
    ]

    for fam, rank, expected_num_roots in cases:
        rs_ax = ax.lie.RootSystem.from_dynkin(fam, rank)
        cartan_ax = sp.Matrix(rs_ax.cartan_matrix)

        if (fam, rank) == ('A', 1):
            cartan_sp = sp.Matrix([[2]])
        elif (fam, rank) == ('C', 2):
            cartan_sp = SymPyRootSystem(['B', 2]).cartan_matrix().T
        else:
            rs_sp = SymPyRootSystem([fam[0], rank])
            cartan_sp = rs_sp.cartan_matrix()

        assert rs_ax.rank == rank
        assert cartan_ax.shape == cartan_sp.shape
        assert cartan_ax.det() == cartan_sp.det()

        if fam in ('A', 'D', 'G2'):
            assert rs_ax.cartan_matrix == cartan_sp.tolist()
        elif fam in ('B', 'C', 'F4'):
            assert rs_ax.cartan_matrix in (cartan_sp.tolist(), cartan_sp.T.tolist())

        assert len(rs_ax.roots) == expected_num_roots
        assert len(rs_ax.positive_roots) == expected_num_roots // 2
        assert len(rs_ax.negative_roots) == expected_num_roots // 2
        assert len(rs_ax.simple_roots) == rank

        d = rs_ax.symmetrizing_factors
        for i in range(rank):
            for j in range(rank):
                assert d[i] * rs_ax.cartan_matrix[i][j] == d[j] * rs_ax.cartan_matrix[j][i]


def test_differential_lie_bch_series_vs_scipy_expm() -> None:
    """Verify Baker-Campbell-Hausdorff series exp(X)exp(Y) = exp(BCH(X, Y)) against scipy.linalg.expm."""
    rng = np.random.default_rng(18301)

    for g, mat_dim in [
        (ax.lie.so_n(3), 3),
        (ax.lie.sl_n(2), 2),
        (ax.lie.su_n(2), 2),
        (ax.lie.se_n(3), 4),
    ]:
        x_coords = [float(v) for v in rng.uniform(-0.08, 0.08, size=g.dim)]
        y_coords = [float(v) for v in rng.uniform(-0.08, 0.08, size=g.dim)]

        x_mat = np.asarray(
            ax.converters.to_numpy(g.element_to_matrix(x_coords), shape=(mat_dim, mat_dim)), dtype=np.complex128
        )
        y_mat = np.asarray(
            ax.converters.to_numpy(g.element_to_matrix(y_coords), shape=(mat_dim, mat_dim)), dtype=np.complex128
        )

        target_group_prod = scipy_linalg.expm(x_mat) @ scipy_linalg.expm(y_mat)

        errors: list[float] = []
        for order in (1, 2, 3, 4):
            z_bch = g.bch(x_coords, y_coords, order=order)
            z_mat = np.asarray(
                ax.converters.to_numpy(g.element_to_matrix(z_bch), shape=(mat_dim, mat_dim)),
                dtype=np.complex128,
            )
            approx_prod = scipy_linalg.expm(z_mat)
            errors.append(float(np.linalg.norm(target_group_prod - approx_prod, ord='fro')))

        assert errors[3] < errors[1] < errors[0]
        assert errors[3] < 1e-6


def test_differential_lie_adjoint_homomorphism_and_killing_form() -> None:
    """Verify [ad_X, ad_Y] = ad_{[X, Y]}, Killing form trace identity, and Cartan semisimplicity."""
    rng = np.random.default_rng(18302)

    semisimple_algebras = [ax.lie.so_n(3), ax.lie.sl_n(3), ax.lie.su_n(2), ax.lie.sp_n(1), ax.lie.g2()]
    for g in semisimple_algebras:
        assert g.is_semisimple()
        assert g.structure_constants.verify_antisymmetry()
        assert g.structure_constants.verify_jacobi()

        x = [float(v) for v in rng.normal(0.0, 1.0, size=g.dim)]
        y = [float(v) for v in rng.normal(0.0, 1.0, size=g.dim)]
        z = [float(v) for v in rng.normal(0.0, 1.0, size=g.dim)]

        ad_x = ax.converters.to_numpy(g.adjoint_matrix(x), shape=(g.dim, g.dim))
        ad_y = ax.converters.to_numpy(g.adjoint_matrix(y), shape=(g.dim, g.dim))
        xy = g.bracket(x, y)
        ad_xy = ax.converters.to_numpy(g.adjoint_matrix(xy), shape=(g.dim, g.dim))

        np.testing.assert_allclose(ad_x @ ad_y - ad_y @ ad_x, ad_xy, rtol=1e-11, atol=1e-11)

        b_xy_ax = float(np.real(g.killing_form(x, y)))
        b_xy_np = float(np.trace(ad_x @ ad_y))
        assert math.isclose(b_xy_ax, b_xy_np, rel_tol=1e-11, abs_tol=1e-11)

        xz = g.bracket(x, z)
        invariance_sum = float(np.real(g.killing_form(xy, z) + g.killing_form(y, xz)))
        assert math.isclose(invariance_sum, 0.0, abs_tol=1e-10)

    for non_ss in [ax.lie.u_n(2), ax.lie.se_n(2), ax.lie.se_n(3)]:
        assert not non_ss.is_semisimple()


# =============================================================================
# 3. Galois Finite Fields GF(p^m) vs. SymPy Polynomial Quotient Arithmetic
# =============================================================================


def test_differential_galois_field_arithmetic_and_fermat_little_theorem_vs_sympy() -> None:
    """Verify GaloisField GF(2^8) and GF(3^3) against SymPy Poly mod irreducible polynomial."""
    x = sp.Symbol('x')

    aes_poly_tuple = (1, 1, 0, 1, 1, 0, 0, 0, 1)
    gf_aes = GaloisField(p=2, irreduc_poly=aes_poly_tuple)
    mod_poly_aes = dict_to_sympy_poly({i: c for i, c in enumerate(aes_poly_tuple) if c}, x, p=2)

    a = {0: 1, 1: 1, 4: 1, 6: 1}
    b = {1: 1, 2: 1, 5: 1, 7: 1}

    add_ax = gf_aes.add(a, b)
    mul_ax = gf_aes.mul(a, b)

    a_sp = dict_to_sympy_poly(a, x, p=2)
    b_sp = dict_to_sympy_poly(b, x, p=2)
    add_sp = sympy_poly_to_dict(a_sp + b_sp, p=2)
    mul_sp = sympy_poly_to_dict((a_sp * b_sp) % mod_poly_aes, p=2)

    assert add_ax == add_sp
    assert mul_ax == mul_sp

    assert gf_aes.power(a, 255) == gf_aes.one
    a_inv = gf_aes.power(a, 254)
    assert gf_aes.mul(a, a_inv) == gf_aes.one
    assert gf_aes.power(gf_aes.add(a, b), 2) == gf_aes.add(gf_aes.power(a, 2), gf_aes.power(b, 2))

    gf_27_tuple = (1, 2, 0, 1)
    gf_27 = GaloisField(p=3, irreduc_poly=gf_27_tuple)
    mod_poly_27 = dict_to_sympy_poly({i: c for i, c in enumerate(gf_27_tuple) if c}, x, p=3)

    u = {0: 2, 1: 1, 2: 2}
    v = {0: 1, 2: 1}
    assert gf_27.mul(u, v) == sympy_poly_to_dict(
        (dict_to_sympy_poly(u, x, p=3) * dict_to_sympy_poly(v, x, p=3)) % mod_poly_27,
        p=3,
    )
    assert gf_27.power(u, 26) == gf_27.one
    assert gf_27.power(gf_27.add(u, v), 3) == gf_27.add(gf_27.power(u, 3), gf_27.power(v, 3))

    non_monic_tuple = (2, 0, 2)
    gf_nm = GaloisField(p=3, irreduc_poly=non_monic_tuple)
    mod_nm_sp = dict_to_sympy_poly({0: 2, 2: 2}, x, p=3)
    assert mod_nm_sp.is_irreducible
    p_a = {0: 1, 1: 2}
    p_b = {0: 2, 1: 1}
    assert gf_nm.mul(p_a, p_b) == sympy_poly_to_dict(
        (dict_to_sympy_poly(p_a, x, p=3) * dict_to_sympy_poly(p_b, x, p=3)) % mod_nm_sp,
        p=3,
    )
    assert gf_nm.mul(p_a, gf_nm.inv(p_a)) == gf_nm.one

    red_sp = dict_to_sympy_poly({0: 2, 2: 1}, x, p=3)
    assert not red_sp.is_irreducible
    with pytest.raises(ValueError, match='reducible'):
        GaloisField(p=3, irreduc_poly=(2, 0, 1))


def test_differential_gf_matrix_mul_vs_sympy() -> None:
    """Verify galois.gf_matrix_mul over GF(2^8) against SymPy matrix multiplication over GF(2)[x]/P(x)."""
    x = sp.Symbol('x')
    aes_poly_tuple = (1, 1, 0, 1, 1, 0, 0, 0, 1)
    mod_poly = dict_to_sympy_poly({i: c for i, c in enumerate(aes_poly_tuple) if c}, x, p=2)

    m1 = {
        0: {0: {0: 1, 1: 1}, 1: {1: 1, 3: 1}},
        1: {0: {2: 1}, 1: {0: 1, 4: 1, 7: 1}},
    }
    m2 = {
        0: {0: {1: 1, 5: 1}, 1: {0: 1}},
        1: {0: {3: 1, 6: 1}, 1: {2: 1, 7: 1}},
    }

    prod_ax = ax.galois.gf_matrix_mul(m1, m2, p=2, irreduc_poly=aes_poly_tuple)

    for r in range(2):
        for c in range(2):
            acc_sp = sp.Poly(0, x, domain=sp.GF(2, symmetric=False))
            for k in range(2):
                p1 = dict_to_sympy_poly(m1[r][k], x, p=2)
                p2 = dict_to_sympy_poly(m2[k][c], x, p=2)
                acc_sp = (acc_sp + (p1 * p2) % mod_poly) % mod_poly
            assert prod_ax.get(r, {}).get(c, {}) == sympy_poly_to_dict(acc_sp, p=2)


def test_differential_galois_field_non_monic_vs_sympy() -> None:
    """Verify non-monic GaloisField(3, [2, 0, 2]) (2x^2 + 2 over F_3) matches SymPy Poly mod arithmetic."""
    gf = ax.algebra.GaloisField(3, [2, 0, 2])
    x = sp.Symbol('x')
    mod_poly = sp.Poly(2 * x**2 + 2, x, domain=sp.GF(3))

    def _to_poly(elem: dict[int, int]) -> sp.Poly:
        expr = sum(c * x**deg for deg, c in elem.items())
        return sp.Poly(expr, x, domain=sp.GF(3))

    def _from_poly(poly: sp.Poly) -> dict[int, int]:
        res: dict[int, int] = {}
        for deg in range(2):
            c = int(poly.nth(deg)) % 3
            if c != 0:
                res[deg] = c
        return res

    elems: list[dict[int, int]] = []
    for c0 in range(3):
        for c1 in range(3):
            elem: dict[int, int] = {}
            if c0:
                elem[0] = c0
            if c1:
                elem[1] = c1
            elems.append(elem)

    for a in elems:
        pa = _to_poly(a)
        for b in elems:
            pb = _to_poly(b)
            sp_add = _from_poly(sp.rem(pa + pb, mod_poly, domain=sp.GF(3)))
            assert gf.add(a, b) == sp_add
            sp_mul = _from_poly(sp.rem(pa * pb, mod_poly, domain=sp.GF(3)))
            assert gf.mul(a, b) == sp_mul
        if a != gf.zero:
            inv_a = gf.inv(a)
            assert gf.mul(a, inv_a) == gf.one
            sp_prod = _from_poly(sp.rem(pa * _to_poly(inv_a), mod_poly, domain=sp.GF(3)))
            assert sp_prod == gf.one


# =============================================================================
# 4. Clifford, Octonion & Jordan Algebras vs. SciPy / SymPy
# =============================================================================


def test_differential_clifford_rotor_rotation_vs_scipy_rotation() -> None:
    """Verify clifford.rotor_rotation in 3D coordinate planes against scipy.spatial.transform.Rotation."""
    rng = np.random.default_rng(18304)

    for _ in range(10):
        vec_np = rng.normal(0.0, 5.0, size=3)
        vec_ax = {(1,): float(vec_np[0]), (2,): float(vec_np[1]), (3,): float(vec_np[2])}
        angle = float(rng.uniform(-math.pi, math.pi))

        rot_xy_ax = ax.clifford.rotor_rotation(vec_ax, bivector=(1, 2), angle_rad=angle, p=3)
        rot_xy_sp = Rotation.from_rotvec([0.0, 0.0, angle]).apply(vec_np)
        np.testing.assert_allclose(
            [rot_xy_ax.get((1,), 0.0), rot_xy_ax.get((2,), 0.0), rot_xy_ax.get((3,), 0.0)],
            rot_xy_sp,
            rtol=1e-11,
            atol=1e-11,
        )

        rot_yz_ax = ax.clifford.rotor_rotation(vec_ax, bivector=(2, 3), angle_rad=angle, p=3)
        rot_yz_sp = Rotation.from_rotvec([angle, 0.0, 0.0]).apply(vec_np)
        np.testing.assert_allclose(
            [rot_yz_ax.get((1,), 0.0), rot_yz_ax.get((2,), 0.0), rot_yz_ax.get((3,), 0.0)],
            rot_yz_sp,
            rtol=1e-11,
            atol=1e-11,
        )

        rot_xz_ax = ax.clifford.rotor_rotation(vec_ax, bivector=(1, 3), angle_rad=angle, p=3)
        rot_xz_sp = Rotation.from_rotvec([0.0, -angle, 0.0]).apply(vec_np)
        np.testing.assert_allclose(
            [rot_xz_ax.get((1,), 0.0), rot_xz_ax.get((2,), 0.0), rot_xz_ax.get((3,), 0.0)],
            rot_xz_sp,
            rtol=1e-11,
            atol=1e-11,
        )


def test_differential_clifford_signature_rotors_vs_scipy_expm() -> None:
    """Verify clifford.rotor_rotation across Cl(p, q, r) signatures against scipy.linalg.expm(phi * K)."""
    rng = np.random.default_rng(202612)

    # (p, q, r, bivector) covering elliptic (+,+)/(-,-), hyperbolic (+,-)/(-,+), and parabolic (+,0)/(-,0)
    cases = [
        (3, 0, 0, (1, 2)),
        (0, 3, 0, (1, 2)),
        (1, 3, 0, (1, 2)),  # Minkowski boost
        (1, 3, 0, (2, 3)),  # Minkowski spatial rotation (-, -)
        (2, 2, 0, (1, 3)),  # Split-signature hyperbolic boost
        (2, 2, 0, (3, 1)),  # Reversed hyperbolic orientation
        (3, 0, 1, (1, 4)),  # PGA / Galilean parabolic shear (+, 0)
        (3, 0, 1, (4, 1)),  # Reversed parabolic orientation (0, +)
        (1, 1, 1, (1, 3)),  # Mixed (+, 0)
        (1, 1, 1, (2, 3)),  # Mixed (-, 0)
    ]

    for p, q, r, bivector in cases:
        dim = p + q + r
        eta_diag = np.array([1.0] * p + [-1.0] * q + [0.0] * r, dtype=np.float64)
        eta = np.diag(eta_diag)

        # Build the metric-preserving Lie generator K in so(p, q, r): K^T eta + eta K = 0
        # For ordered plane B = e_a ^ e_b: d/dphi (R v R~)|_0 sends e_a -> +eta_a e_b and e_b -> -eta_b e_a
        a_idx, b_idx = bivector[0] - 1, bivector[1] - 1
        k_gen = np.zeros((dim, dim), dtype=np.float64)
        k_gen[b_idx, a_idx] = eta_diag[a_idx]
        k_gen[a_idx, b_idx] = -eta_diag[b_idx]
        np.testing.assert_allclose(k_gen.T @ eta + eta @ k_gen, np.zeros((dim, dim)), atol=1e-14)

        for _ in range(5):
            vec_np = rng.normal(0.0, 3.0, size=dim)
            phi = float(rng.uniform(-1.5, 1.5))
            vec_ax = {(i + 1,): float(vec_np[i]) for i in range(dim)}

            rot_ax = ax.clifford.rotor_rotation(vec_ax, bivector=bivector, angle_rad=phi, p=p, q=q, r=r)
            rot_ax_np = np.array([rot_ax.get((i + 1,), 0.0) for i in range(dim)], dtype=np.float64)
            rot_sp_np = scipy_linalg.expm(phi * k_gen) @ vec_np

            np.testing.assert_allclose(rot_ax_np, rot_sp_np, rtol=1e-11, atol=1e-11)
            # Verify quadratic form v^T eta v invariance
            q_before = float(vec_np @ eta @ vec_np)
            q_after = float(rot_ax_np @ eta @ rot_ax_np)
            assert math.isclose(q_after, q_before, rel_tol=1e-10, abs_tol=1e-10)



def test_differential_clifford_algebras_and_bivector_lie_isomorphism() -> None:
    """Verify Clifford Cl(p,q,r), GeneralizedClifford, QuantumClifford, and Spin(3) ~= so(3) isomorphism."""
    cl_spacetime = CliffordAlgebra(p=1, q=3, r=0)
    expected_sq = {1: 1.0, 2: -1.0, 3: -1.0, 4: -1.0}
    for i in range(1, 5):
        ei = {(i,): 1.0}
        assert cl_spacetime.mul(ei, ei) == {(): expected_sq[i]}
        for j in range(i + 1, 5):
            ej = {(j,): 1.0}
            anticomm = cl_spacetime.add(cl_spacetime.mul(ei, ej), cl_spacetime.mul(ej, ei))
            assert anticomm == {}

    spin3 = ax.lie.clifford_lie_algebra(3)
    assert spin3.dim == 3
    assert spin3.is_semisimple()
    assert spin3.structure_constants.verify_jacobi()

    gca = GeneralizedCliffordAlgebra(n_order=3, num_generators=2)
    g0 = {(1, 0): 1.0 + 0j}
    g1 = {(0, 1): 1.0 + 0j}
    assert gca.power(g0, 3) == gca.one
    assert gca.power(g1, 3) == gca.one
    omega = complex(math.cos(2 * math.pi / 3), math.sin(2 * math.pi / 3))
    prod_01 = ax.clifford.gca_product(g0, g1, n_order=3, num_generators=2)
    prod_10 = ax.clifford.gca_product(g1, g0, n_order=3, num_generators=2)
    assert cmath_isclose(prod_01[(1, 1)], omega * prod_10[(1, 1)])

    q_param = 0.6 + 0.8j
    q_sr = QuantumCliffordAlgebra(q=q_param, num_generators=2)
    q_01 = ax.clifford.quantum_clifford_product(g0, g1, q=q_param, num_generators=2)
    q_10 = ax.clifford.quantum_clifford_product(g1, g0, q=q_param, num_generators=2)
    assert cmath_isclose(q_10[(1, 1)], -q_param * q_01[(1, 1)])
    assert q_sr.mul(g0, g0) == q_sr.one


def test_differential_octonion_quaternion_subalgebra_vs_sympy_quaternion() -> None:
    """Verify OctonionAlgebra restricted to quaternion subalgebra (e0, e1, e2, e3) matches sympy.algebras.quaternion."""
    from sympy.algebras.quaternion import Quaternion as SymPyQuaternion

    from algebrax.algebra._non_assoc import OctonionAlgebra

    oct_alg = OctonionAlgebra()

    q1_vals = [2.0, -1.5, 3.0, 0.5]
    q2_vals = [1.0, 2.0, -0.5, 4.0]

    o1 = {i: q1_vals[i] for i in range(4)}
    o2 = {i: q2_vals[i] for i in range(4)}

    o_prod = oct_alg.mul(o1, o2)

    sq1 = SymPyQuaternion(*q1_vals)
    sq2 = SymPyQuaternion(*q2_vals)
    sq_prod = sq1 * sq2

    assert math.isclose(o_prod.get(0, 0.0), float(sq_prod.a), rel_tol=1e-12)
    assert math.isclose(o_prod.get(1, 0.0), float(sq_prod.b), rel_tol=1e-12)
    assert math.isclose(o_prod.get(2, 0.0), float(sq_prod.c), rel_tol=1e-12)
    assert math.isclose(o_prod.get(3, 0.0), float(sq_prod.d), rel_tol=1e-12)
    for i in range(4, 8):
        assert math.isclose(o_prod.get(i, 0.0), 0.0, abs_tol=1e-12)


def test_differential_symmetric_matrix_jordan_product_vs_sympy_matrix() -> None:
    """Verify SymmetricMatrixJordanAlgebra Jordan product (A B + B A) / 2 against SymPy Matrix."""
    from algebrax.algebra._non_assoc import SymmetricMatrixJordanAlgebra

    jordan_alg = SymmetricMatrixJordanAlgebra()

    a_dense = [
        [2.0, 1.0, -1.0],
        [1.0, 3.0, 0.5],
        [-1.0, 0.5, 4.0],
    ]
    b_dense = [
        [1.5, -0.5, 2.0],
        [-0.5, 2.0, 1.0],
        [2.0, 1.0, -1.0],
    ]

    a_sp = {i: {j: a_dense[i][j] for j in range(3)} for i in range(3)}
    b_sp = {i: {j: b_dense[i][j] for j in range(3)} for i in range(3)}

    prod_ax = jordan_alg.mul(a_sp, b_sp)

    sp_a = sp.Matrix(a_dense)
    sp_b = sp.Matrix(b_dense)
    sp_jordan = (sp_a * sp_b + sp_b * sp_a) / 2

    for i in range(3):
        for j in range(3):
            val_ax = prod_ax.get(i, {}).get(j, 0.0)
            val_sp = float(sp_jordan[i, j])
            assert math.isclose(val_ax, val_sp, rel_tol=1e-12, abs_tol=1e-12)


# =============================================================================
# 5. Permutation & Finite Groups vs. SymPy Combinatorics
# =============================================================================


@settings(max_examples=30, deadline=None)
@given(
    perm1=st.permutations(range(7)),
    perm2=st.permutations(range(7)),
)
def test_hypothesis_differential_permutation_group_vs_sympy(
    perm1: list[int],
    perm2: list[int],
) -> None:
    """Property-based differential check: group.compose, invert, and signature match SymPy Permutation."""
    n = len(perm1)
    p1_ax = {i: perm1[i] for i in range(n)}
    p2_ax = {i: perm2[i] for i in range(n)}

    p1_sp = SymPyPermutation(perm1)
    p2_sp = SymPyPermutation(perm2)

    sgn1_ax = ax.group.signature(p1_ax)
    sgn2_ax = ax.group.signature(p2_ax)
    assert sgn1_ax == (1 if p1_sp.is_even else -1)
    assert sgn2_ax == (1 if p2_sp.is_even else -1)

    comp_ax = ax.group.compose(p1_ax, p2_ax)
    comp_sp = p1_sp * p2_sp
    assert [comp_ax[i] for i in range(n)] == list(comp_sp.array_form)
    assert ax.group.signature(comp_ax) == sgn1_ax * sgn2_ax

    inv1_ax = ax.group.invert(p1_ax)
    inv1_sp = ~p1_sp
    assert [inv1_ax[i] for i in range(n)] == list(inv1_sp.array_form)
    assert ax.group.compose(p1_ax, inv1_ax) == {i: i for i in range(n)}


def test_differential_finite_groups_and_conjugacy_classes_vs_sympy() -> None:
    """Verify FiniteGroup, FiniteCommGroup, conjugacy classes, and centers vs sympy.combinatorics.named_groups."""
    from sympy.combinatorics.named_groups import AlternatingGroup as SymPyAlternatingGroup
    from sympy.combinatorics.named_groups import CyclicGroup as SymPyCyclicGroup
    from sympy.combinatorics.named_groups import DihedralGroup as SymPyDihedralGroup
    from sympy.combinatorics.named_groups import SymmetricGroup as SymPySymmetricGroup

    from algebrax.algebra import CommGroup, Group
    from algebrax.group import (
        FiniteCommGroup,
        alternating_group,
        cyclic_group,
        dihedral_group,
        symmetric_group,
    )
    from algebrax.verification import verify_comm_group_laws, verify_group_laws

    cases = [
        (cyclic_group(5), SymPyCyclicGroup(5)),
        (cyclic_group(6), SymPyCyclicGroup(6)),
        (dihedral_group(2), SymPyDihedralGroup(2)),
        (dihedral_group(3), SymPyDihedralGroup(3)),
        (dihedral_group(4), SymPyDihedralGroup(4)),
        (symmetric_group(2), SymPySymmetricGroup(2)),
        (symmetric_group(3), SymPySymmetricGroup(3)),
        (symmetric_group(4), SymPySymmetricGroup(4)),
        (alternating_group(3), SymPyAlternatingGroup(3)),
        (alternating_group(4), SymPyAlternatingGroup(4)),
    ]

    for grp_ax, grp_sp in cases:
        assert grp_ax.order == int(grp_sp.order())
        assert grp_ax.is_abelian() == bool(grp_sp.is_abelian)
        assert isinstance(grp_ax, Group)
        assert isinstance(grp_ax, FiniteCommGroup) is bool(grp_sp.is_abelian)
        assert isinstance(grp_ax, CommGroup) is bool(grp_sp.is_abelian)

        sizes_ax = sorted(len(c) for c in grp_ax.conjugacy_classes())
        sizes_sp = sorted(len(c) for c in grp_sp.conjugacy_classes())
        assert sizes_ax == sizes_sp

        center_ax = grp_ax.center()
        assert isinstance(center_ax, FiniteCommGroup)
        assert center_ax.order == int(grp_sp.center().order())

        samples = grp_ax.elements if grp_ax.order >= 3 else (*grp_ax.elements, grp_ax.identity)
        if isinstance(grp_ax, CommGroup):
            assert all(verify_comm_group_laws(grp_ax, samples).values())
        else:
            assert all(verify_group_laws(grp_ax, samples).values())
