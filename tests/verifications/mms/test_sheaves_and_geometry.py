r"""Method of Manufactured Solutions (MMS) for Cellular Sheaves, Bundles, K-Theory & Langlands Geometry.

Verifies:
- `CellularSheaf` $SO(2)$ connection harmonic extension and Schur complement / diffusion monotonicity.
- `DiscreteOrthogonalConnection` holonomy and curvature around faces.
- Alexander-Whitney duality between simplicial chain coalgebra coproduct and cup product.
- Topological K-Theory Dirac monopole Chern quantization and Whitney additivity.
- Langlands duality ($B_3 \leftrightarrow C_3$), Ramanujan expander spectral gaps, and $p$-adic tropical valuation.
"""

from __future__ import annotations

import math

import pytest

from algebrax.matrix.core import mat_vec
from algebrax.topology import CellularSheaf, sheaf_diffusion, sheaf_harmonic_extension, sheaf_laplacian

np = pytest.importorskip('numpy')
sla = pytest.importorskip('scipy.linalg')

pytestmark = [pytest.mark.verification, pytest.mark.axiomatic, pytest.mark.mms]


def test_mms_cellular_sheaf_so2_connection_harmonic_extension() -> None:
    """Verify via MMS that sheaf_harmonic_extension recovers an exact manufactured SO(2) twisted section."""
    angles = {0: 0.0, 1: 0.45, 2: -0.75, 3: 1.15, 4: -1.30}

    def rot(theta: float) -> list[list[float]]:
        c, s = math.cos(theta), math.sin(theta)
        return [[c, -s], [s, c]]

    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 2), (1, 3), (2, 4)]
    sheaf: CellularSheaf[int] = CellularSheaf()
    for u, v in edges:
        sheaf.add_edge(u, v, dim=2, rho_u=rot(-angles[u]), rho_v=rot(-angles[v]))

    g0, g1 = 1.5, -0.8
    x_star: dict[tuple[int, int], float] = {}
    for v, theta in angles.items():
        r_mat = rot(theta)
        x_star[(v, 0)] = r_mat[0][0] * g0 + r_mat[0][1] * g1
        x_star[(v, 1)] = r_mat[1][0] * g0 + r_mat[1][1] * g1

    assert sheaf.dirichlet_energy(x_star) < 1e-14

    boundary_vertices = {0, 4}
    boundary_data = {k: val for k, val in x_star.items() if k[0] in boundary_vertices}

    recovered = sheaf_harmonic_extension(
        sheaf,
        boundary_values=boundary_data,
        boundary_vertices=boundary_vertices,
        tol=1e-11,
        max_iter=2000,
    )

    for coord, expected_val in x_star.items():
        assert math.isclose(recovered.get(coord, 0.0), expected_val, rel_tol=1e-8, abs_tol=1e-8)


def test_mms_sheaf_harmonic_extension_vs_scipy_schur_complement_and_diffusion() -> None:
    """Verify non-zero-energy harmonic extension against SciPy Schur complement solver & diffusion monotonicity."""
    sheaf: CellularSheaf[int] = CellularSheaf()
    sheaf.add_edge(0, 1, dim=2, rho_u=[[1.0, 0.5], [0.0, 1.0]], rho_v=[[1.0, 0.0], [0.2, 1.0]])
    sheaf.add_edge(0, 2, dim=2, rho_u=[[0.8, -0.3], [0.3, 0.8]], rho_v=[[1.0, 0.0], [0.0, 1.0]])
    sheaf.add_edge(1, 2, dim=2, rho_u=[[1.0, 0.2], [-0.2, 1.0]], rho_v=[[0.9, 0.1], [0.0, 1.1]])
    sheaf.add_edge(1, 3, dim=2, rho_u=[[1.0, 0.0], [0.0, 1.0]], rho_v=[[1.2, -0.4], [0.1, 0.9]])
    sheaf.add_edge(2, 3, dim=2, rho_u=[[0.7, 0.3], [-0.1, 1.0]], rho_v=[[1.0, 0.0], [0.0, 1.0]])

    boundary_vertices = {0, 3}
    boundary_values = {(0, 0): 2.0, (0, 1): -1.0, (3, 0): -3.0, (3, 1): 4.0}

    sol_ax = sheaf_harmonic_extension(
        sheaf,
        boundary_values=boundary_values,
        boundary_vertices=boundary_vertices,
        tol=1e-11,
        max_iter=2000,
    )

    lap_sparse = sheaf_laplacian(sheaf)
    all_coords = [(v, i) for v in sorted(sheaf.vertex_stalks) for i in range(sheaf.vertex_stalks[v])]
    int_coords = [c for c in all_coords if c[0] not in boundary_vertices]
    bnd_coords = [c for c in all_coords if c[0] in boundary_vertices]

    l_ii = np.array([[lap_sparse.get(r, {}).get(c, 0.0) for c in int_coords] for r in int_coords], dtype=np.float64)
    l_ib = np.array([[lap_sparse.get(r, {}).get(c, 0.0) for c in bnd_coords] for r in int_coords], dtype=np.float64)
    x_b = np.array([boundary_values[c] for c in bnd_coords], dtype=np.float64)

    x_i_scipy = sla.solve(l_ii, -l_ib @ x_b, assume_a='pos')
    for idx, coord in enumerate(int_coords):
        assert math.isclose(sol_ax[coord], float(x_i_scipy[idx]), rel_tol=1e-8, abs_tol=1e-8)

    lx = mat_vec(lap_sparse, sol_ax)
    for coord in int_coords:
        assert abs(lx.get(coord, 0.0)) < 1e-8

    x0 = {coord: float(idx + 1) * ((-1) ** idx) for idx, coord in enumerate(all_coords)}
    tau = 0.05
    prev_energy = sheaf.dirichlet_energy(x0)
    curr = x0
    for _ in range(10):
        curr = sheaf_diffusion(sheaf, curr, steps=1, tau=tau)
        new_energy = sheaf.dirichlet_energy(curr)
        assert new_energy <= prev_energy + 1e-12
        prev_energy = new_energy

    l_full = np.array([[lap_sparse.get(r, {}).get(c, 0.0) for c in all_coords] for r in all_coords], dtype=np.float64)
    x0_vec = np.array([x0[c] for c in all_coords], dtype=np.float64)
    expected_diff = np.linalg.matrix_power(np.eye(len(all_coords)) - tau * l_full, 10) @ x0_vec
    np.testing.assert_allclose([curr[c] for c in all_coords], expected_diff, atol=1e-11)


def test_mms_discrete_connection_holonomy_and_curvature() -> None:
    """Verify DiscreteOrthogonalConnection parallel transport around a 3-cycle yields exact holonomy."""
    from algebrax.topology import DiscreteOrthogonalConnection, compute_face_holonomy

    theta_01 = math.pi / 6.0
    theta_12 = math.pi / 3.0

    def rot_matrix(th: float) -> dict[int, dict[int, float]]:
        c, s = math.cos(th), math.sin(th)
        return {0: {0: c, 1: -s}, 1: {0: s, 1: c}}

    conn = DiscreteOrthogonalConnection(fiber_dim=2)
    conn.set_transport(0, 1, rot_matrix(theta_01))
    conn.set_transport(1, 2, rot_matrix(theta_12))
    conn.set_transport(0, 2, rot_matrix(0.0))

    face_hol = compute_face_holonomy(conn, [0, 1, 2])
    expected_theta = theta_01 + theta_12
    expected_hol = rot_matrix(expected_theta)

    for i in range(2):
        for j in range(2):
            assert math.isclose(face_hol[i][j], expected_hol[i][j], rel_tol=1e-12, abs_tol=1e-12)


def test_mms_alexander_whitney_duality_with_cup_product() -> None:
    r"""Verify Alexander-Whitney duality: <alpha \smile \beta, \sigma> == <alpha \otimes \beta, \Delta(\sigma)>."""
    from algebrax.topology import SimplicialChainCoalgebra, cup_product

    scc = SimplicialChainCoalgebra()

    alpha_1 = {(0, 1): 2.5, (0, 2): 1.0, (1, 2): 3.0}
    beta_1 = {(1, 2): 4.0, (0, 1): -2.0}

    sigma_2 = (0, 1, 2)
    cup_12 = cup_product(alpha_1, beta_1)
    eval_cup_2 = cup_12.get(sigma_2, 0.0)

    delta_sigma_2 = scc.coproduct({sigma_2: 1.0})
    eval_dual_2 = sum(
        coeff * alpha_1.get(front, 0.0) * beta_1.get(back, 0.0)
        for (front, back), coeff in delta_sigma_2.items()
    )
    assert math.isclose(eval_cup_2, eval_dual_2, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(eval_cup_2, 2.5 * 4.0, rel_tol=1e-12, abs_tol=1e-12)

    alpha_edge = {(0, 1): 1.5, (1, 2): -2.0}
    beta_face = {(1, 2, 3): 3.5, (0, 1, 2): 4.0}

    sigma_3 = (0, 1, 2, 3)
    cup_edge_face = cup_product(alpha_edge, beta_face)
    eval_cup_3 = cup_edge_face.get(sigma_3, 0.0)

    delta_sigma_3 = scc.coproduct({sigma_3: 1.0})
    eval_dual_3 = sum(
        coeff * alpha_edge.get(front, 0.0) * beta_face.get(back, 0.0)
        for (front, back), coeff in delta_sigma_3.items()
    )
    assert math.isclose(eval_cup_3, eval_dual_3, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(eval_cup_3, 1.5 * 3.5, rel_tol=1e-12, abs_tol=1e-12)


def test_mms_k_theory_monopole_chern_quantization_and_whitney_additivity() -> None:
    """Verify via MMS that a manufactured Dirac monopole bundle on S^2 has quantized integer Chern number."""
    from algebrax.topology import (
        DiscreteOrthogonalConnection,
        TopologicalKTheoryRing,
        bundle_direct_sum,
        bundle_tensor_product,
        first_chern_number,
        trivial_bundle,
    )
    from algebrax.verification import (
        verify_chern_character_additivity,
        verify_chern_number_integrality,
    )

    def rot2d(theta: float) -> dict[int, dict[int, float]]:
        c, s = math.cos(theta), math.sin(theta)
        return {0: {0: c, 1: -s}, 1: {0: s, 1: c}}

    oriented_faces = [(1, 2, 3), (0, 3, 2), (0, 1, 3), (0, 2, 1)]
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]

    monopole_neg = DiscreteOrthogonalConnection(2)
    monopole_pos = DiscreteOrthogonalConnection(2)
    for u, v in [(0, 1), (0, 2), (0, 3)]:
        monopole_neg.set_transport(u, v, rot2d(0.0))
        monopole_pos.set_transport(u, v, rot2d(0.0))
    monopole_neg.set_transport(1, 2, rot2d(2.2))
    monopole_neg.set_transport(2, 3, rot2d(2.2))
    monopole_neg.set_transport(1, 3, rot2d(-2.2))

    monopole_pos.set_transport(1, 2, rot2d(-2.2))
    monopole_pos.set_transport(2, 3, rot2d(-2.2))
    monopole_pos.set_transport(1, 3, rot2d(2.2))

    assert math.isclose(first_chern_number(monopole_neg, oriented_faces), -1.0, abs_tol=1e-11)
    assert math.isclose(first_chern_number(monopole_pos, oriented_faces), 1.0, abs_tol=1e-11)
    assert verify_chern_number_integrality(monopole_neg, oriented_faces)
    assert verify_chern_number_integrality(monopole_pos, oriented_faces)

    whitney_sum = bundle_direct_sum(monopole_neg, monopole_pos, edges)
    assert math.isclose(first_chern_number(whitney_sum, oriented_faces), 0.0, abs_tol=1e-11)
    additivity = verify_chern_character_additivity(monopole_neg, monopole_pos, oriented_faces)
    assert all(additivity.values())

    flat2 = trivial_bundle(2, edges)
    tensor_prod = bundle_tensor_product(flat2, monopole_neg, edges)
    assert math.isclose(first_chern_number(tensor_prod, oriented_faces), -2.0, abs_tol=1e-11)

    k_ring = TopologicalKTheoryRing(edges)
    virtual_diff = (monopole_pos, monopole_neg)
    assert k_ring.virtual_rank(virtual_diff) == 0
    v_ch1 = k_ring.virtual_chern_1(virtual_diff, oriented_faces)
    assert math.isclose(sum(v_ch1.values()), 2.0, abs_tol=1e-11)


def test_mms_langlands_duality_ramanujan_and_padic_tropical_valuation() -> None:
    """Verify Langlands B_3 <-> C_3 coroot duality, Petersen Ramanujan bound, and p-adic tropical bridge."""
    from algebrax.algebra import PAdicField
    from algebrax.analysis import hecke_graph_operator, is_ramanujan_graph
    from algebrax.lie import IwahoriHeckeAlgebra, RootSystem, langlands_dual_root_system
    from algebrax.semiring import TropicalSemiring
    from algebrax.verification import (
        verify_cartan_duality,
        verify_padic_ultrametric_inequality,
        verify_ramanujan_spectral_gap,
    )

    b3 = RootSystem.from_dynkin('B', 3)
    c3 = RootSystem.from_dynkin('C', 3)
    assert langlands_dual_root_system(b3).cartan_matrix == c3.cartan_matrix
    assert all(verify_cartan_duality(b3).values())
    assert all(verify_cartan_duality(c3).values())

    hecke = IwahoriHeckeAlgebra(RootSystem.from_dynkin('B', 2), q=2.0)
    t0, t1 = hecke.generator(0), hecke.generator(1)
    assert hecke.is_zero(
        hecke.sub(
            hecke.mul(hecke.mul(hecke.mul(t0, t1), t0), t1),
            hecke.mul(hecke.mul(hecke.mul(t1, t0), t1), t0),
        )
    )

    cube_adj: dict[int, dict[int, float]] = {
        v: {v ^ (1 << b): 1.0 for b in range(3)}
        for v in range(8)
    }
    is_ram, max_nt, thresh = is_ramanujan_graph(cube_adj, degree=3)
    assert is_ram is True
    assert math.isclose(max_nt, 1.0, abs_tol=1e-6)
    assert max_nt <= thresh
    assert all(verify_ramanujan_spectral_gap(cube_adj, degree=3).values())
    assert hecke_graph_operator(cube_adj, 1) == cube_adj

    q7 = PAdicField(p=7, precision=8)
    trop = TropicalSemiring()
    x = q7.from_rational(49, 3)
    y = q7.from_rational(5, 7)
    assert q7.mul(x, q7.inv(x)) == q7.one
    assert q7.valuation(q7.mul(x, y)) == trop.mul(q7.valuation(x), q7.valuation(y)) == 1.0
    assert q7.valuation(q7.add(x, y)) == trop.add(q7.valuation(x), q7.valuation(y)) == -1.0
    assert all(verify_padic_ultrametric_inequality(q7, [q7.zero, q7.one, x, y]).values())
