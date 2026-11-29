"""Comparative (Differential) verification — Spectral Graph Theory, Centrality & Discrete Calculus.

Verifies AlgebraX's graph Laplacians, spectral solvers, Fiedler vector, spectral bipartition,
PageRank, eigenvector centrality, discrete vector calculus, Laplacian smoothing, Gaussian kernel,
and Forman-Ricci curvature against NetworkX, SciPy, and NumPy.
"""

from __future__ import annotations

import math

import pytest

import algebrax as ax
from algebrax.typing import SparseMatrix

nx = pytest.importorskip('networkx')
np = pytest.importorskip('numpy')
scipy_linalg = pytest.importorskip('scipy.linalg')
csgraph = pytest.importorskip('scipy.sparse.csgraph')

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_laplacian_matrices_vs_networkx_and_csgraph() -> None:
    """Verify combinatorial, symmetric normalized, and random-walk Laplacians against NetworkX & csgraph."""
    rng = np.random.default_rng(18207)
    n = 10
    g_nx = nx.erdos_renyi_graph(n, p=0.45, seed=18207)
    while not nx.is_connected(g_nx):
        g_nx = nx.erdos_renyi_graph(n, p=0.45, seed=int(rng.integers(1, 10000)))

    adj_ax: SparseMatrix[int, float] = {}
    w_dense = np.zeros((n, n), dtype=np.float64)
    for u, v in g_nx.edges():
        w = float(np.round(rng.uniform(0.5, 5.0), 3))
        g_nx[u][v]['weight'] = w
        adj_ax.setdefault(u, {})[v] = w
        adj_ax.setdefault(v, {})[u] = w
        w_dense[u, v] = w
        w_dense[v, u] = w

    nodelist = list(range(n))

    lap_unnorm_ax = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized=None), shape=(n, n))
    lap_unnorm_nx = nx.laplacian_matrix(g_nx, nodelist=nodelist, weight='weight').toarray()
    lap_unnorm_cs = csgraph.laplacian(w_dense, normed=False)
    np.testing.assert_allclose(lap_unnorm_ax, lap_unnorm_nx, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(lap_unnorm_ax, lap_unnorm_cs, rtol=1e-12, atol=1e-12)

    lap_sym_ax = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized='sym'), shape=(n, n))
    lap_sym_nx = nx.normalized_laplacian_matrix(g_nx, nodelist=nodelist, weight='weight').toarray()
    lap_sym_cs = csgraph.laplacian(w_dense, normed=True)
    np.testing.assert_allclose(lap_sym_ax, lap_sym_nx, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(lap_sym_ax, lap_sym_cs, rtol=1e-12, atol=1e-12)

    lap_rw_ax = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized='rw'), shape=(n, n))
    deg = w_dense.sum(axis=1)
    lap_rw_expected = np.eye(n) - np.diag(1.0 / deg) @ w_dense
    np.testing.assert_allclose(lap_rw_ax, lap_rw_expected, rtol=1e-12, atol=1e-12)


def test_differential_laplacian_spectrum_vs_scipy_eigh() -> None:
    """Verify analysis.laplacian_spectrum against scipy.linalg.eigh for unnormalized and normalized Laplacians."""
    rng = np.random.default_rng(18208)
    n = 9
    g_nx = nx.barabasi_albert_graph(n, m=2, seed=18208)
    adj_ax: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        w = float(np.round(rng.uniform(0.8, 4.0), 3))
        adj_ax.setdefault(u, {})[v] = w
        adj_ax.setdefault(v, {})[u] = w

    for norm_flag, norm_mode in [(False, None), (True, 'sym')]:
        evals_ax, evecs_ax = ax.analysis.laplacian_spectrum(adj_ax, normalized=norm_flag)
        lap_dense = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized=norm_mode), shape=(n, n))
        evals_sp, _ = scipy_linalg.eigh(lap_dense)

        np.testing.assert_allclose(evals_ax, evals_sp, rtol=1e-6, atol=1e-7)

        v_mat = np.column_stack([[vec.get(i, 0.0) for i in range(n)] for vec in evecs_ax])
        np.testing.assert_allclose(v_mat.T @ v_mat, np.eye(n), rtol=1e-6, atol=1e-6)
        for idx, lam in enumerate(evals_ax):
            residual = np.linalg.norm(lap_dense @ v_mat[:, idx] - lam * v_mat[:, idx])
            assert residual < 1e-6


def test_differential_fiedler_vector_and_algebraic_connectivity_vs_networkx() -> None:
    """Verify analysis.fiedler_vector and algebraic_connectivity against NetworkX and SciPy."""
    g_nx = nx.barbell_graph(4, 1)
    rng = np.random.default_rng(18209)
    adj_ax: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        w = float(np.round(rng.uniform(1.0, 2.5), 3))
        g_nx[u][v]['weight'] = w
        adj_ax.setdefault(u, {})[v] = w
        adj_ax.setdefault(v, {})[u] = w

    n = g_nx.number_of_nodes()
    for norm_flag, norm_mode in [(False, None), (True, 'sym')]:
        lam2_ax, fvec_ax = ax.analysis.fiedler_vector(adj_ax, normalized=norm_flag, tol=1e-10, max_iter=800)
        conn_ax = ax.analysis.algebraic_connectivity(adj_ax, normalized=norm_flag, tol=1e-10)
        assert math.isclose(lam2_ax, conn_ax, rel_tol=1e-9, abs_tol=1e-9)

        lam2_nx = nx.algebraic_connectivity(g_nx, normalized=norm_flag, weight='weight', tol=1e-10)
        assert math.isclose(lam2_ax, lam2_nx, rel_tol=1e-5, abs_tol=1e-5)

        lap_dense = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized=norm_mode), shape=(n, n))
        evals_sp, evecs_sp = scipy_linalg.eigh(lap_dense)
        assert math.isclose(lam2_ax, float(evals_sp[1]), rel_tol=1e-5, abs_tol=1e-5)

        vec_ax_np = np.array([fvec_ax.get(i, 0.0) for i in range(n)], dtype=np.float64)
        vec_sp_np = evecs_sp[:, 1]
        alignment_sp = abs(float(np.dot(vec_ax_np, vec_sp_np)))
        assert math.isclose(alignment_sp, 1.0, rel_tol=1e-4, abs_tol=1e-4)

        if not norm_flag:
            fvec_nx = nx.fiedler_vector(g_nx, normalized=False, weight='weight', tol=1e-10)
            vec_ax_nx_order = np.array([fvec_ax[u] for u in g_nx.nodes()], dtype=np.float64)
            vec_nx_np = np.asarray(fvec_nx, dtype=np.float64)
            vec_nx_np /= np.linalg.norm(vec_nx_np)
            alignment_nx = abs(float(np.dot(vec_ax_nx_order, vec_nx_np)))
            assert math.isclose(alignment_nx, 1.0, rel_tol=1e-4, abs_tol=1e-4)


def test_differential_spectral_bipartition_metrics_vs_networkx_cuts() -> None:
    """Verify analysis.spectral_bipartition cut metrics match NetworkX cut_size, conductance, and normalized_cut."""
    g_nx = nx.barbell_graph(5, 0)
    adj_ax: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        g_nx[u][v]['weight'] = 1.5
        adj_ax.setdefault(u, {})[v] = 1.5
        adj_ax.setdefault(v, {})[u] = 1.5

    for method in ('sign', 'median'):
        v1, v2, metrics = ax.analysis.spectral_bipartition(adj_ax, method=method)
        assert v1 | v2 == set(g_nx.nodes())
        assert not (v1 & v2)

        nx_cut = nx.cut_size(g_nx, v1, v2, weight='weight')
        nx_cond = nx.conductance(g_nx, v1, v2, weight='weight')
        nx_ncut = nx.normalized_cut_size(g_nx, v1, v2, weight='weight')
        nx_rcut = nx_cut * (1.0 / len(v1) + 1.0 / len(v2))

        assert math.isclose(metrics['cut_size'], nx_cut, rel_tol=1e-12, abs_tol=1e-12)
        assert math.isclose(metrics['conductance'], nx_cond, rel_tol=1e-12, abs_tol=1e-12)
        assert math.isclose(metrics['normalized_cut'], nx_ncut, rel_tol=1e-12, abs_tol=1e-12)
        assert math.isclose(metrics['ratio_cut'], nx_rcut, rel_tol=1e-12, abs_tol=1e-12)


def test_differential_pagerank_vs_networkx() -> None:
    """Verify analysis.pagerank against networkx.pagerank across weighted, dangling, and personalized graphs."""
    rng = np.random.default_rng(18210)
    n = 12
    g_nx = nx.DiGraph()
    g_nx.add_nodes_from(range(n))
    adj_ax: SparseMatrix[int, float] = {}

    for u in range(n - 1):
        targets = rng.choice([v for v in range(n) if v != u], size=3, replace=False)
        for v in targets:
            w = float(np.round(rng.uniform(0.5, 5.0), 3))
            g_nx.add_edge(u, int(v), weight=w)
            adj_ax.setdefault(u, {})[int(v)] = w

    pr_ax = ax.analysis.pagerank(adj_ax, damping=0.85, max_iter=500, tol=1e-10)
    pr_nx = nx.pagerank(g_nx, alpha=0.85, max_iter=500, tol=1e-10, weight='weight')
    assert math.isclose(sum(pr_ax.values()), 1.0, rel_tol=1e-9, abs_tol=1e-9)
    for u in range(n):
        assert math.isclose(pr_ax[u], pr_nx[u], rel_tol=1e-6, abs_tol=1e-6)

    personalization = {i: float(i + 1) for i in range(n)}
    dangling = {i: float(n - i) for i in range(n)}
    pr_pers_ax = ax.analysis.pagerank(
        adj_ax,
        damping=0.75,
        personalization=personalization,
        dangling=dangling,
        max_iter=500,
        tol=1e-10,
    )
    pr_pers_nx = nx.pagerank(
        g_nx,
        alpha=0.75,
        personalization=personalization,
        dangling=dangling,
        max_iter=500,
        tol=1e-10,
        weight='weight',
    )
    for u in range(n):
        assert math.isclose(pr_pers_ax[u], pr_pers_nx[u], rel_tol=1e-6, abs_tol=1e-6)


def test_differential_eigen_centrality_vs_networkx() -> None:
    """Verify analysis.eigen_centrality matches NetworkX eigenvector_centrality_numpy."""
    rng = np.random.default_rng(18211)
    n = 10
    g_nx = nx.watts_strogatz_graph(n, k=4, p=0.3, seed=18211)
    adj_ax: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        w = float(np.round(rng.uniform(0.5, 3.0), 3))
        g_nx[u][v]['weight'] = w
        adj_ax.setdefault(u, {})[v] = w
        adj_ax.setdefault(v, {})[u] = w

    ec_ax = ax.analysis.eigen_centrality(adj_ax, iterations=500, tolerance=1e-10)
    ec_nx = nx.eigenvector_centrality_numpy(g_nx, weight='weight')

    vec_ax = np.array([ec_ax[i] for i in range(n)], dtype=np.float64)
    vec_nx = np.array([ec_nx[i] for i in range(n)], dtype=np.float64)
    vec_nx /= np.linalg.norm(vec_nx)

    np.testing.assert_allclose(vec_ax, vec_nx, rtol=1e-5, atol=1e-5)


def test_differential_gradient_divergence_laplacian_and_greens_identity() -> None:
    """Verify discrete gradient, divergence, and Laplacian operators against NetworkX incidence & Laplacian."""
    rng = np.random.default_rng(18212)
    n = 8
    g_nx = nx.erdos_renyi_graph(n, p=0.5, seed=18212)
    while not nx.is_connected(g_nx):
        g_nx = nx.erdos_renyi_graph(n, p=0.5, seed=int(rng.integers(1, 10000)))

    adj_unweighted: SparseMatrix[int, float] = {}
    adj_weighted: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        w = float(np.round(rng.uniform(0.5, 4.0), 3))
        g_nx[u][v]['weight'] = w
        adj_unweighted.setdefault(u, {})[v] = 1.0
        adj_unweighted.setdefault(v, {})[u] = 1.0
        adj_weighted.setdefault(u, {})[v] = w
        adj_weighted.setdefault(v, {})[u] = w

    field = {i: float(np.round(rng.uniform(-5.0, 5.0), 3)) for i in range(n)}
    f_np = np.array([field[i] for i in range(n)], dtype=np.float64)

    lap_f_ax = ax.analysis.laplacian(field, adj_weighted)
    lap_nx = nx.laplacian_matrix(g_nx, nodelist=list(range(n)), weight='weight').toarray()
    lap_f_nx = lap_nx @ f_np
    for i in range(n):
        assert math.isclose(lap_f_ax.get(i, 0.0), lap_f_nx[i], rel_tol=1e-11, abs_tol=1e-11)

    grad_f = ax.analysis.gradient(field, adj_unweighted)
    div_grad_f = ax.analysis.divergence(grad_f)
    lap_unw_f = ax.analysis.laplacian(field, adj_unweighted)
    for i in range(n):
        assert math.isclose(div_grad_f.get(i, 0.0), -2.0 * lap_unw_f.get(i, 0.0), rel_tol=1e-11, abs_tol=1e-11)

    flow: SparseMatrix[int, float] = {}
    for u, neighbors in adj_unweighted.items():
        for v in neighbors:
            flow.setdefault(u, {})[v] = float(rng.uniform(-3.0, 3.0))

    div_flow = ax.analysis.divergence(flow)
    edge_inner = sum(grad_f.get(u, {}).get(v, 0.0) * flow_val for u, row in flow.items() for v, flow_val in row.items())
    vertex_inner = -sum(field[u] * div_flow.get(u, 0.0) for u in range(n))
    assert math.isclose(edge_inner, vertex_inner, rel_tol=1e-11, abs_tol=1e-11)


def test_differential_laplacian_smoothing_and_gaussian_kernel_vs_numpy() -> None:
    """Verify analysis.laplacian_smoothing and gaussian_kernel against NumPy matrix powers and RBF formula."""
    rng = np.random.default_rng(18213)
    n = 7
    g_nx = nx.cycle_graph(n)
    adj_ax: SparseMatrix[int, float] = {}
    for u, v in g_nx.edges():
        adj_ax.setdefault(u, {})[v] = 1.0
        adj_ax.setdefault(v, {})[u] = 1.0

    field = {i: float(rng.normal(0.0, 2.0)) for i in range(n)}
    f_np = np.array([field[i] for i in range(n)], dtype=np.float64)

    steps = 8
    tau = 0.08
    smoothed_ax = ax.analysis.laplacian_smoothing(field, adj_ax, steps=steps, tau=tau, normalized='sym')
    lap_sym = nx.normalized_laplacian_matrix(g_nx, nodelist=list(range(n))).toarray()
    smoothed_np = np.linalg.matrix_power(np.eye(n) - tau * lap_sym, steps) @ f_np

    for i in range(n):
        assert math.isclose(smoothed_ax.get(i, 0.0), smoothed_np[i], rel_tol=1e-11, abs_tol=1e-11)

    dist_dense = rng.uniform(0.1, 3.0, size=(n, n))
    dist_ax = ax.converters.from_numpy(dist_dense)
    sigma = 1.25
    threshold = 1e-4
    kernel_ax = ax.converters.to_numpy(
        ax.analysis.gaussian_kernel(dist_ax, sigma=sigma, threshold=threshold),
        shape=(n, n),
    )
    kernel_np = np.exp(-(dist_dense**2) / (2.0 * sigma**2))
    kernel_np[kernel_np <= threshold] = 0.0
    np.testing.assert_allclose(kernel_ax, kernel_np, rtol=1e-12, atol=1e-12)


def test_differential_forman_ricci_curvature_vs_combinatorial_invariants() -> None:
    """Verify Forman-Ricci curvature on canonical graphs (cycle C_n, complete K_n) and weighted networks."""
    n_cycle = 6
    c_nx = nx.cycle_graph(n_cycle)
    c_ax: SparseMatrix[int, float] = {}
    for u, v in c_nx.edges():
        c_ax.setdefault(u, {})[v] = 1.0
        c_ax.setdefault(v, {})[u] = 1.0

    curv_cycle = ax.analysis.forman_ricci_curvature(c_ax, augmented=True)
    assert len(curv_cycle) == n_cycle
    for val in curv_cycle.values():
        assert math.isclose(val, 0.0, abs_tol=1e-12)

    n_complete = 5
    k_nx = nx.complete_graph(n_complete)
    k_ax: SparseMatrix[int, float] = {}
    for u, v in k_nx.edges():
        k_ax.setdefault(u, {})[v] = 1.0
        k_ax.setdefault(v, {})[u] = 1.0

    curv_k_unaug = ax.analysis.forman_ricci_curvature(k_ax, augmented=False)
    curv_k_aug = ax.analysis.forman_ricci_curvature(k_ax, augmented=True)
    for val in curv_k_unaug.values():
        assert math.isclose(val, 6.0 - 2.0 * n_complete, abs_tol=1e-12)
    for val in curv_k_aug.values():
        assert math.isclose(val, float(n_complete), abs_tol=1e-12)
