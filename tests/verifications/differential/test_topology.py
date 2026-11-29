r"""Comparative (Differential) verification — Algebraic Topology, DEC, Hodge Theory & Persistent Homology.

Verifies simplicial homology, Discrete Hodge Theorem, Discrete Stokes' Theorem & Hodge star
adjointness, Helmholtz-Hodge decomposition, persistent homology/bottleneck stability, and
cohomology cup/cap rings against NumPy rank and SciPy linear algebra / statistics oracles.
"""

from __future__ import annotations

import math
from fractions import Fraction

import pytest

from algebrax.matrix.core import mat_vec
from algebrax.semiring import StandardSemiring
from algebrax.topology import (
    CellularSheaf,
    Cochain,
    FilteredSimplicialComplex,
    PersistenceInterval,
    SimplicialComplex,
    betti_curve,
    bottleneck_distance,
    cap_product,
    coboundary,
    cochain_to_flow,
    codifferential,
    cohomology_rank,
    cup_product,
    exterior_derivative,
    flow_to_cochain,
    helmholtz_hodge_decomposition,
    hodge_laplacian,
    hodge_star,
    persistence_entropy,
    persistent_cohomology,
    persistent_homology,
)

np = pytest.importorskip('numpy')
sla = pytest.importorskip('scipy.linalg')
stats = pytest.importorskip('scipy.stats')

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def _sparse_boundary_to_dense(sc: SimplicialComplex, k: int) -> np.ndarray:
    """Convert the k-th boundary matrix D_k : C_k -> C_{k-1} of a SimplicialComplex to a dense NumPy array."""
    rows = sorted(sc._simplices.get(k - 1, set()))
    cols = sorted(sc._simplices.get(k, set()))
    if not rows or not cols:
        return np.zeros((len(rows), len(cols)), dtype=np.float64)

    row_idx = {r: i for i, r in enumerate(rows)}
    col_idx = {c: j for j, c in enumerate(cols)}
    d_k = sc.boundary_matrices.get(k, {})

    dense = np.zeros((len(rows), len(cols)), dtype=np.float64)
    for r_simp, row_map in d_k.items():
        if r_simp in row_idx:
            i = row_idx[r_simp]
            for c_simp, val in row_map.items():
                if c_simp in col_idx:
                    dense[i, col_idx[c_simp]] = float(val)
    return dense


def _sparse_square_to_dense(mat: dict, basis: list) -> np.ndarray:
    """Convert a square sparse operator over `basis` to a dense NumPy matrix."""
    n = len(basis)
    idx = {b: i for i, b in enumerate(basis)}
    dense = np.zeros((n, n), dtype=np.float64)
    for r, row in mat.items():
        if r in idx:
            i = idx[r]
            for c, val in row.items():
                if c in idx:
                    dense[i, idx[c]] = float(val)
    return dense


def _gf2_rank_numpy(mat: np.ndarray) -> int:
    """Reference dense F_2 Gaussian elimination rank oracle using NumPy XOR row reduction."""
    if mat.size == 0:
        return 0
    a = (np.abs(np.rint(mat)).astype(np.int64) % 2).copy()
    m, n = a.shape
    rank = 0
    for col in range(n):
        pivot_rows = np.nonzero(a[rank:, col])[0]
        if pivot_rows.size == 0:
            continue
        piv = rank + int(pivot_rows[0])
        if piv != rank:
            a[[rank, piv]] = a[[piv, rank]]
        below = np.nonzero(a[rank + 1 :, col])[0] + (rank + 1)
        if below.size > 0:
            a[below] ^= a[rank]
        rank += 1
        if rank == m:
            break
    return rank


def test_simplicial_homology_canonical_manifolds_and_euler_poincare() -> None:
    """Verify Betti numbers, nilpotency, and Euler-Poincare characteristic on canonical manifolds vs NumPy rank."""
    s1 = SimplicialComplex([(0, 1), (1, 2), (0, 2)])
    assert s1.betti_numbers(max_k=2) == {0: 1, 1: 1, 2: 0}

    d2 = SimplicialComplex([(0, 1, 2)])
    assert d2.betti_numbers(max_k=2) == {0: 1, 1: 0, 2: 0}

    s2 = SimplicialComplex([(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    assert s2.betti_numbers(max_k=2) == {0: 1, 1: 0, 2: 1}

    d3 = SimplicialComplex([(0, 1, 2, 3)])
    assert d3.betti_numbers(max_k=3) == {0: 1, 1: 0, 2: 0, 3: 0}

    torus_triangles = [
        (0, 1, 3),
        (1, 2, 4),
        (2, 3, 5),
        (3, 4, 6),
        (0, 4, 5),
        (1, 5, 6),
        (0, 2, 6),
        (0, 2, 3),
        (1, 3, 4),
        (2, 4, 5),
        (3, 5, 6),
        (0, 4, 6),
        (0, 1, 5),
        (1, 2, 6),
    ]
    t2 = SimplicialComplex(torus_triangles)
    assert len(t2._simplices[0]) == 7
    assert len(t2._simplices[1]) == 21
    assert len(t2._simplices[2]) == 14
    assert t2.betti_numbers(max_k=2) == {0: 1, 1: 2, 2: 1}

    cluster = SimplicialComplex([(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (6, 7)])
    assert cluster.betti_numbers(max_k=2) == {0: 3, 1: 2, 2: 0}

    for sc in (s1, d2, s2, d3, t2, cluster):
        max_dim = max(sc._simplices.keys())
        betti = sc.betti_numbers(max_k=max_dim)
        for k in range(max_dim + 1):
            assert sc.verify_nilpotency(k)
            assert cohomology_rank(sc, k) == betti[k]

            num_k = len(sc._simplices.get(k, set()))
            d_k_dense = _sparse_boundary_to_dense(sc, k) if k >= 1 else np.zeros((0, num_k))
            d_k1_dense = _sparse_boundary_to_dense(sc, k + 1) if (k + 1) <= max_dim else np.zeros((num_k, 0))

            rank_dk = int(np.linalg.matrix_rank(d_k_dense)) if d_k_dense.size > 0 else 0
            rank_dk1 = int(np.linalg.matrix_rank(d_k1_dense)) if d_k1_dense.size > 0 else 0
            expected_beta_k = num_k - rank_dk - rank_dk1
            assert betti[k] == expected_beta_k

        chi_simplices = sum(((-1) ** k) * len(sc._simplices.get(k, set())) for k in range(max_dim + 1))
        chi_betti = sum(((-1) ** k) * betti[k] for k in range(max_dim + 1))
        assert chi_simplices == chi_betti


def test_discrete_hodge_theorem_vs_scipy_eigvalsh() -> None:
    """Verify Discrete Hodge Theorem (nullity of Delta_k equals beta_k) and PSD spectrum vs scipy.linalg.eigvalsh."""
    torus_triangles = [
        (0, 1, 3),
        (1, 2, 4),
        (2, 3, 5),
        (3, 4, 6),
        (0, 4, 5),
        (1, 5, 6),
        (0, 2, 6),
        (0, 2, 3),
        (1, 3, 4),
        (2, 4, 5),
        (3, 5, 6),
        (0, 4, 6),
        (0, 1, 5),
        (1, 2, 6),
    ]
    complexes = [
        SimplicialComplex([(0, 1), (1, 2), (0, 2)]),
        SimplicialComplex([(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]),
        SimplicialComplex(torus_triangles),
    ]

    for sc in complexes:
        betti = sc.betti_numbers(max_k=2)
        for k in range(3):
            simplices_k = sorted(sc._simplices.get(k, set()))
            if not simplices_k:
                continue

            delta_k_sparse = hodge_laplacian(sc, k)
            delta_k_dense = _sparse_square_to_dense(delta_k_sparse, simplices_k)

            d_k = _sparse_boundary_to_dense(sc, k) if k >= 1 else np.zeros((0, len(simplices_k)))
            d_k1 = _sparse_boundary_to_dense(sc, k + 1) if (k + 1) in sc._simplices else np.zeros((len(simplices_k), 0))
            expected_delta = (d_k.T @ d_k if d_k.size else 0.0) + (d_k1 @ d_k1.T if d_k1.size else 0.0)
            np.testing.assert_allclose(delta_k_dense, expected_delta, atol=1e-12)

            eigvals = sla.eigvalsh(delta_k_dense)
            assert np.all(eigvals >= -1e-12)
            nullity = int(np.sum(np.abs(eigvals) < 1e-9))
            assert nullity == betti[k]


def test_discrete_stokes_theorem_and_hodge_star_adjointness() -> None:
    """Verify <d_k omega, c_{k+1}> == <omega, partial_{k+1} c_{k+1}> and weighted codifferential adjointness."""
    sc = SimplicialComplex([(0, 1, 2), (1, 2, 3), (0, 2, 3), (0, 1, 3)])

    f0 = Cochain({(0,): 2.5, (1,): -1.2, (2,): 0.8, (3,): 3.1}, degree=0)
    c1 = {(0, 1): 1.5, (1, 2): -2.0, (0, 2): 0.5, (2, 3): 4.0, (0, 3): -1.0}

    d0 = exterior_derivative(sc, 0)
    b1 = sc.boundary_matrices[1]
    d0_f = Cochain(mat_vec(d0, f0), degree=1)
    partial1_c1 = mat_vec(b1, c1)

    lhs_01 = d0_f.eval(c1)
    rhs_01 = f0.eval(partial1_c1)
    assert math.isclose(lhs_01, rhs_01, rel_tol=1e-12, abs_tol=1e-12)

    omega1 = Cochain(
        {(0, 1): 0.7, (1, 2): -1.3, (0, 2): 2.1, (1, 3): 0.4, (2, 3): -0.9, (0, 3): 1.8},
        degree=1,
    )
    c2 = {(0, 1, 2): 2.0, (1, 2, 3): -1.5, (0, 2, 3): 0.8, (0, 1, 3): -0.5}

    d1 = exterior_derivative(sc, 1)
    b2 = sc.boundary_matrices[2]
    d1_omega = Cochain(mat_vec(d1, omega1), degree=2)
    partial2_c2 = mat_vec(b2, c2)

    lhs_12 = d1_omega.eval(c2)
    rhs_12 = omega1.eval(partial2_c2)
    assert math.isclose(lhs_12, rhs_12, rel_tol=1e-12, abs_tol=1e-12)

    assert math.isclose(omega1[(1, 0)], -omega1[(0, 1)], rel_tol=1e-12)
    assert omega1.get((1, 1), 0.0) == 0.0
    flow_mat = cochain_to_flow(omega1, skew_symmetric=True)
    omega1_roundtrip = flow_to_cochain(flow_mat)
    assert omega1_roundtrip == omega1

    w0 = {(0,): 1.2, (1,): 2.5, (2,): 0.8, (3,): 1.7}
    w1 = {(0, 1): 0.9, (0, 2): 1.4, (0, 3): 2.1, (1, 2): 1.1, (1, 3): 0.6, (2, 3): 1.8}
    delta1_weighted = codifferential(sc, 1, dual_weights_k=w1, dual_weights_km1=w0)

    star1_omega1 = hodge_star(omega1, w1)
    delta1_omega1 = Cochain(mat_vec(delta1_weighted, omega1), degree=0)
    star0_delta1 = hodge_star(delta1_omega1, w0)

    adj_lhs = d0_f.eval(star1_omega1)
    adj_rhs = f0.eval(star0_delta1)
    assert math.isclose(adj_lhs, adj_rhs, rel_tol=1e-12, abs_tol=1e-12)

    assert hodge_star(star1_omega1, w1, inverse=True) == omega1


def test_helmholtz_hodge_decomposition_orthogonality_and_invariants() -> None:
    """Verify Helmholtz-Hodge decomposition omega = exact + coexact + harmonic on a complex with a hole & triangle."""
    sc = SimplicialComplex([(0, 1, 2), (1, 3), (3, 4), (2, 4)])
    assert sc.betti_numbers(max_k=2) == {0: 1, 1: 1, 2: 0}

    flow = Cochain(
        {
            (0, 1): 3.0,
            (1, 2): 2.5,
            (0, 2): -1.5,
            (1, 3): 4.0,
            (3, 4): 4.0,
            (2, 4): -4.0,
        },
        degree=1,
    )
    decomp = helmholtz_hodge_decomposition(sc, flow, tol=1e-11, max_iter=2000)

    reconstructed = decomp.exact + decomp.coexact + decomp.harmonic
    for edge in sc._simplices[1]:
        assert math.isclose(reconstructed.get(edge, 0.0), flow.get(edge, 0.0), abs_tol=1e-7)

    assert abs(decomp.exact.eval(decomp.coexact)) < 1e-7
    assert abs(decomp.exact.eval(decomp.harmonic)) < 1e-7
    assert abs(decomp.coexact.eval(decomp.harmonic)) < 1e-7

    d1 = coboundary(sc, 1)
    curl_exact = mat_vec(d1, decomp.exact)
    assert all(abs(v) < 1e-7 for v in curl_exact.values())

    b1 = sc.boundary_matrices[1]
    div_coexact = mat_vec(b1, decomp.coexact)
    assert all(abs(v) < 1e-7 for v in div_coexact.values())

    delta1 = hodge_laplacian(sc, 1)
    lap_harmonic = mat_vec(delta1, decomp.harmonic)
    assert all(abs(v) < 1e-7 for v in lap_harmonic.values())


def test_persistent_homology_vietoris_rips_and_bottleneck_stability() -> None:
    """Verify persistent_homology against dense F_2 boundary rank, scipy.stats.entropy, and Cohen-Steiner stability."""
    angles = [k * math.pi / 3.0 for k in range(6)]
    pts = [(math.cos(theta), math.sin(theta)) for theta in angles]
    dist_mat: dict[int, dict[int, float]] = {}
    for i in range(6):
        dist_mat[i] = {}
        for j in range(6):
            if i != j:
                dist_mat[i][j] = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])

    fsc = FilteredSimplicialComplex.from_vietoris_rips(dist_mat, max_dim=2)
    intervals = persistent_homology(fsc, max_k=1)

    h1_bars = [iv for iv in intervals if iv.dimension == 1]
    assert len(h1_bars) == 1
    assert math.isclose(h1_bars[0].birth, 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(h1_bars[0].death, math.sqrt(3.0), rel_tol=1e-12, abs_tol=1e-12)

    thresholds = [0.0, 0.5, 1.0, 1.2, 1.5, 1.8, 2.1]
    b0_curve = betti_curve(intervals, thresholds, dimension=0)
    b1_curve = betti_curve(intervals, thresholds, dimension=1)

    for idx, t in enumerate(thresholds):
        sub_sc = fsc.to_simplicial_complex(t)
        n0 = len(sub_sc._simplices.get(0, set()))
        n1 = len(sub_sc._simplices.get(1, set()))
        r1 = _gf2_rank_numpy(_sparse_boundary_to_dense(sub_sc, 1))
        r2 = _gf2_rank_numpy(_sparse_boundary_to_dense(sub_sc, 2))
        assert b0_curve[idx] == n0 - r1
        assert b1_curve[idx] == n1 - r1 - r2

    synthetic_bars = [
        PersistenceInterval(0, 0.0, 1.5, (0,), (0, 1)),
        PersistenceInterval(0, 0.0, 3.0, (1,), (1, 2)),
        PersistenceInterval(1, 1.0, 5.5, (0, 2), (0, 1, 2)),
    ]
    ent_ax = persistence_entropy(synthetic_bars)
    ent_scipy = float(stats.entropy([1.5, 3.0, 4.5]))
    assert math.isclose(ent_ax, ent_scipy, rel_tol=1e-12, abs_tol=1e-12)

    dgm_a = [
        PersistenceInterval(1, 1.0, 4.0, (0, 1), (0, 1, 2)),
        PersistenceInterval(1, 2.0, 2.6, (1, 2), (1, 2, 3)),
    ]
    dgm_b = [
        PersistenceInterval(1, 1.2, 3.7, (0, 1), (0, 1, 2)),
        PersistenceInterval(1, 2.1, 2.5, (1, 2), (1, 2, 3)),
    ]
    dgm_c = [
        PersistenceInterval(1, 0.9, 4.2, (0, 1), (0, 1, 2)),
    ]
    d_ab = bottleneck_distance(dgm_a, dgm_b, dimension=1)
    d_bc = bottleneck_distance(dgm_b, dgm_c, dimension=1)
    d_ac = bottleneck_distance(dgm_a, dgm_c, dimension=1)
    assert math.isclose(d_ab, 0.3, rel_tol=1e-12, abs_tol=1e-12)
    assert d_ac <= d_ab + d_bc + 1e-12


def test_cohomology_cup_cap_ring_and_dual_persistent_cohomology() -> None:
    """Verify exact Q cup/cap products, graded Leibniz law, dual persistent cohomology, and sheaf Euler-Poincare."""
    q_sr = StandardSemiring(Fraction)

    tet = SimplicialComplex([(0, 1, 2, 3)])
    d1 = {r: {c: Fraction(int(v)) for c, v in row.items()} for r, row in coboundary(tet, 1).items()}
    d2 = {r: {c: Fraction(int(v)) for c, v in row.items()} for r, row in coboundary(tet, 2).items()}

    alpha = Cochain(
        {(0, 1): Fraction(2, 3), (1, 2): Fraction(-3, 5), (0, 2): Fraction(1, 2), (2, 3): Fraction(4, 7)},
        tol=0.0,
    )
    beta = Cochain(
        {(0, 1): Fraction(1, 4), (1, 2): Fraction(5, 6), (2, 3): Fraction(-2, 3), (1, 3): Fraction(3, 8)},
        tol=0.0,
    )
    gamma = Cochain({(2, 3): Fraction(7, 5), (1, 3): Fraction(-1, 3)}, tol=0.0)

    ab = cup_product(alpha, beta, semiring=q_sr, tol=0.0)
    bc = cup_product(beta, gamma, semiring=q_sr, tol=0.0)
    assert cup_product(ab, gamma, semiring=q_sr, tol=0.0) == cup_product(alpha, bc, semiring=q_sr, tol=0.0)

    d_alpha = Cochain(mat_vec(d1, alpha, semiring=q_sr), degree=2, tol=0.0)
    d_beta = Cochain(mat_vec(d1, beta, semiring=q_sr), degree=2, tol=0.0)
    lhs_leibniz = Cochain(mat_vec(d2, ab, semiring=q_sr), degree=3, tol=0.0)
    rhs_leibniz = cup_product(d_alpha, beta, semiring=q_sr, tol=0.0) - cup_product(
        alpha, d_beta, semiring=q_sr, tol=0.0
    )
    assert lhs_leibniz == rhs_leibniz

    chain_2 = {(0, 1, 2): Fraction(3, 2), (1, 2, 3): Fraction(-5, 4), (0, 2, 3): Fraction(2, 5)}
    capped = cap_product(chain_2, alpha, semiring=q_sr, tol=0.0)
    lhs_pair = sum((beta.get(s, Fraction(0)) * val for s, val in capped.items()), start=Fraction(0))
    rhs_pair = sum((ab.get(s, Fraction(0)) * val for s, val in chain_2.items()), start=Fraction(0))
    assert lhs_pair == rhs_pair

    wedge = SimplicialComplex(
        [
            (0, 1, 2),
            (0, 1, 3),
            (0, 2, 3),
            (1, 2, 3),
            (0, 4),
            (4, 5),
            (0, 5),
            (0, 6),
            (6, 7),
            (0, 7),
        ]
    )
    assert wedge.betti_numbers(max_k=2) == {0: 1, 1: 2, 2: 1}
    w_loop1 = Cochain({(4, 5): 1.0})
    w_loop2 = Cochain({(6, 7): 1.0})
    assert len(cup_product(w_loop1, w_loop2, complex=wedge)) == 0

    fsc = FilteredSimplicialComplex(
        [
            ((0, 1, 2), 1.0),
            ((0, 1, 3), 1.5),
            ((0, 2, 3), 2.0),
            ((1, 2, 3), 2.5),
            ((0, 1, 2, 3), 4.0),
        ]
    )
    bars_h = persistent_homology(fsc, max_k=2)
    bars_c, cocycles = persistent_cohomology(fsc, max_k=2)
    assert bars_c == bars_h
    assert len(cocycles) == len(bars_h)

    sheaf = CellularSheaf()
    sheaf.add_edge(0, 1, dim=2, rho_u=[[1.0, 0.0], [0.0, 1.0]], rho_v=[[1.0, 0.0], [0.0, 1.0]])
    sheaf.add_edge(1, 2, dim=2, rho_u=[[1.0, 0.0], [0.0, 1.0]], rho_v=[[1.0, 0.0], [0.0, 1.0]])
    sheaf.add_edge(0, 2, dim=2, rho_u=[[-1.0, 0.0], [0.0, -1.0]], rho_v=[[1.0, 0.0], [0.0, 1.0]])
    assert sheaf.euler_characteristic() == sheaf.global_sections_dimension() - sheaf.first_cohomology_dimension()
