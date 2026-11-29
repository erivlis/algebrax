"""Comparative (Differential) verification — Polymorphic Path-Semiring Closures.

Verifies AlgebraX's Tropical, Boolean, Arctic, Bottleneck, Viterbi, Reliability, and Log
semiring Kleene closures against SciPy (`scipy.sparse.csgraph`, `scipy.linalg`) and NetworkX.
"""

from __future__ import annotations

import math

import pytest

import algebrax as ax
from algebrax.semiring import (
    ArcticSemiring,
    BooleanSemiring,
    BottleneckSemiring,
    LogSemiring,
    ReliabilitySemiring,
    TropicalSemiring,
    ViterbiSemiring,
)
from algebrax.typing import SparseMatrix

from ._helpers import semiring_kleene_closure

nx = pytest.importorskip('networkx')
np = pytest.importorskip('numpy')
scipy_linalg = pytest.importorskip('scipy.linalg')
csgraph = pytest.importorskip('scipy.sparse.csgraph')
hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_tropical_shortest_paths_vs_csgraph_and_networkx() -> None:
    """Verify TropicalSemiring (min, +) Kleene closure matches Floyd-Warshall in csgraph & NetworkX."""
    rng = np.random.default_rng(18201)
    n = 10
    mask = rng.random((n, n)) < 0.40
    np.fill_diagonal(mask, False)
    weights = np.round(rng.uniform(0.5, 15.0, size=(n, n)), 3)

    adj_ax: SparseMatrix[int, float] = {}
    g_nx = nx.DiGraph()
    g_nx.add_nodes_from(range(n))
    dense_cs = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(dense_cs, 0.0)

    for i in range(n):
        for j in range(n):
            if mask[i, j]:
                w = float(weights[i, j])
                adj_ax.setdefault(i, {})[j] = w
                g_nx.add_edge(i, j, weight=w)
                dense_cs[i, j] = w

    sr = TropicalSemiring()
    closure_ax = semiring_kleene_closure(adj_ax, n, sr)

    dist_cs = csgraph.floyd_warshall(dense_cs, directed=True)
    dist_nx = nx.floyd_warshall_numpy(g_nx, nodelist=list(range(n)), weight='weight')

    for i in range(n):
        for j in range(n):
            val_ax = closure_ax.get(i, {}).get(j, sr.zero)
            assert math.isclose(val_ax, dist_cs[i, j], rel_tol=1e-12, abs_tol=1e-12) or (
                math.isinf(val_ax) and math.isinf(dist_cs[i, j])
            )
            assert math.isclose(val_ax, dist_nx[i, j], rel_tol=1e-12, abs_tol=1e-12) or (
                math.isinf(val_ax) and math.isinf(dist_nx[i, j])
            )


def test_differential_boolean_transitive_closure_vs_networkx_and_csgraph() -> None:
    """Verify BooleanSemiring (or, and) Kleene closure matches NetworkX reflexive transitive closure."""
    rng = np.random.default_rng(18202)
    n = 12
    mask = rng.random((n, n)) < 0.25

    adj_ax: SparseMatrix[int, bool] = {}
    g_nx = nx.DiGraph()
    g_nx.add_nodes_from(range(n))
    adj_dense = np.zeros((n, n), dtype=np.float64)

    for i in range(n):
        for j in range(n):
            if mask[i, j]:
                adj_ax.setdefault(i, {})[j] = True
                g_nx.add_edge(i, j)
                adj_dense[i, j] = 1.0

    sr = BooleanSemiring()
    closure_ax = semiring_kleene_closure(adj_ax, n, sr)

    tc_nx = nx.transitive_closure(g_nx, reflexive=True)
    dist_cs = csgraph.floyd_warshall(adj_dense, directed=True, unweighted=True)
    reach_cs = dist_cs < np.inf

    for i in range(n):
        for j in range(n):
            val_ax = bool(closure_ax.get(i, {}).get(j, False))
            val_nx = tc_nx.has_edge(i, j)
            val_cs = bool(reach_cs[i, j])
            assert val_ax == val_nx == val_cs


def test_differential_arctic_longest_path_on_dag_vs_networkx() -> None:
    """Verify ArcticSemiring (max, +) Kleene closure on DAGs matches NetworkX longest path and negated csgraph."""
    rng = np.random.default_rng(18203)
    n = 10
    adj_ax: SparseMatrix[int, float] = {}
    g_nx = nx.DiGraph()
    g_nx.add_nodes_from(range(n))
    neg_dense = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(neg_dense, 0.0)

    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < 0.55:
                w = float(np.round(rng.uniform(1.0, 20.0), 3))
                adj_ax.setdefault(i, {})[j] = w
                g_nx.add_edge(i, j, weight=w)
                neg_dense[i, j] = -w

    sr = ArcticSemiring()
    closure_ax = semiring_kleene_closure(adj_ax, n, sr)

    neg_shortest = csgraph.floyd_warshall(neg_dense, directed=True)

    max_ax = float('-inf')
    for i in range(n):
        for j in range(n):
            val_ax = closure_ax.get(i, {}).get(j, sr.zero)
            expected = -neg_shortest[i, j] if not math.isinf(neg_shortest[i, j]) else float('-inf')
            if math.isinf(expected):
                assert val_ax == float('-inf')
            else:
                assert math.isclose(val_ax, expected, rel_tol=1e-12, abs_tol=1e-12)
                max_ax = max(max_ax, val_ax)

    nx_longest = nx.dag_longest_path_length(g_nx, weight='weight')
    assert math.isclose(max_ax, nx_longest, rel_tol=1e-12, abs_tol=1e-12)


def test_differential_bottleneck_widest_path_vs_maximum_spanning_tree() -> None:
    """Verify BottleneckSemiring (max, min) Kleene closure matches minimax widest-path and MST bottleneck."""
    rng = np.random.default_rng(18204)
    n = 9
    g_nx = nx.Graph()
    adj_ax: SparseMatrix[int, float] = {}
    for i in range(n - 1):
        cap = float(np.round(rng.uniform(2.0, 50.0), 3))
        adj_ax.setdefault(i, {})[i + 1] = cap
        adj_ax.setdefault(i + 1, {})[i] = cap
        g_nx.add_edge(i, i + 1, weight=cap)

    for i in range(n):
        for j in range(i + 2, n):
            if rng.random() < 0.4:
                cap = float(np.round(rng.uniform(1.0, 50.0), 3))
                adj_ax.setdefault(i, {})[j] = cap
                adj_ax.setdefault(j, {})[i] = cap
                g_nx.add_edge(i, j, weight=cap)

    sr = BottleneckSemiring()
    closure_ax = semiring_kleene_closure(adj_ax, n, sr)

    mst = nx.maximum_spanning_tree(g_nx, weight='weight')
    for u in range(n):
        for v in range(n):
            val_ax = closure_ax.get(u, {}).get(v, sr.zero)
            if u == v:
                assert val_ax == float('inf')
            else:
                path = nx.shortest_path(mst, source=u, target=v)
                mst_bottleneck = min(mst[path[k]][path[k + 1]]['weight'] for k in range(len(path) - 1))
                assert math.isclose(val_ax, mst_bottleneck, rel_tol=1e-12, abs_tol=1e-12)


def test_differential_viterbi_and_reliability_vs_log_csgraph() -> None:
    """Verify ViterbiSemiring and ReliabilitySemiring (max, *) via log-domain isomorphism to csgraph."""
    rng = np.random.default_rng(18205)
    n = 8
    adj_ax: SparseMatrix[int, float] = {}
    neg_log_dense = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(neg_log_dense, 0.0)

    for i in range(n):
        for j in range(n):
            if i != j and rng.random() < 0.45:
                prob = float(rng.uniform(0.05, 0.95))
                adj_ax.setdefault(i, {})[j] = prob
                neg_log_dense[i, j] = -math.log(prob)

    for sr in (ViterbiSemiring(), ReliabilitySemiring()):
        closure_ax = semiring_kleene_closure(adj_ax, n, sr)
        dist_cs = csgraph.floyd_warshall(neg_log_dense, directed=True)

        for i in range(n):
            for j in range(n):
                val_ax = closure_ax.get(i, {}).get(j, 0.0)
                expected_prob = 0.0 if math.isinf(dist_cs[i, j]) else math.exp(-dist_cs[i, j])
                assert math.isclose(val_ax, expected_prob, rel_tol=1e-11, abs_tol=1e-11)


def test_differential_log_semiring_dag_partition_function_vs_scipy_inv() -> None:
    """Verify LogSemiring path sum on a DAG matches log((I - P)^(-1)) via scipy.linalg.inv."""
    rng = np.random.default_rng(18206)
    n = 7
    p_dense = np.zeros((n, n), dtype=np.float64)
    log_adj: SparseMatrix[int, float] = {}

    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < 0.6:
                p_ij = float(rng.uniform(0.05, 0.35))
                p_dense[i, j] = p_ij
                log_adj.setdefault(i, {})[j] = math.log(p_ij)

    sr = LogSemiring()
    acc: SparseMatrix[int, float] = {i: {i: sr.one} for i in range(n)}
    curr: SparseMatrix[int, float] = {i: {i: sr.one} for i in range(n)}
    for _ in range(1, n):
        curr = ax.matrix.dot(curr, log_adj, semiring=sr)
        acc = ax.matrix.add(acc, curr, semiring=sr)

    resolvent = scipy_linalg.inv(np.eye(n) - p_dense)
    for i in range(n):
        for j in range(n):
            val_ax = acc.get(i, {}).get(j, sr.zero)
            if resolvent[i, j] <= 1e-15:
                assert val_ax == float('-inf')
            else:
                assert math.isclose(math.exp(val_ax), resolvent[i, j], rel_tol=1e-11, abs_tol=1e-11)


@settings(max_examples=25, deadline=None)
@given(
    weights=st.lists(
        st.floats(min_value=0.0, max_value=20.0, allow_nan=False, allow_infinity=False),
        min_size=25,
        max_size=25,
    ),
)
def test_hypothesis_differential_tropical_apsp_and_laplacian(weights: list[float]) -> None:
    """Property-based differential sweep: Tropical Kleene star & Laplacian match csgraph across random 5x5 graphs."""
    n = 5
    w_mat = np.array(weights, dtype=np.float64).reshape((n, n))
    np.fill_diagonal(w_mat, 0.0)

    adj_ax: SparseMatrix[int, float] = {}
    dense_cs = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(dense_cs, 0.0)

    for i in range(n):
        for j in range(n):
            if i != j and w_mat[i, j] > 2.0:
                val = float(w_mat[i, j])
                adj_ax.setdefault(i, {})[j] = val
                dense_cs[i, j] = val

    sr = TropicalSemiring()
    closure_ax = semiring_kleene_closure(adj_ax, n, sr)
    dist_cs = csgraph.floyd_warshall(dense_cs, directed=True)

    for i in range(n):
        for j in range(n):
            val_ax = closure_ax.get(i, {}).get(j, sr.zero)
            if math.isinf(dist_cs[i, j]):
                assert math.isinf(val_ax)
            else:
                assert math.isclose(val_ax, dist_cs[i, j], rel_tol=1e-11, abs_tol=1e-11)

    sym_w = 0.5 * (np.where(np.isinf(dense_cs), 0.0, dense_cs) + np.where(np.isinf(dense_cs), 0.0, dense_cs).T)
    np.fill_diagonal(sym_w, 0.0)
    lap_ax = ax.converters.to_numpy(ax.matrix.laplacian_matrix(adj_ax, normalized=None, symmetrize=True), shape=(n, n))
    lap_cs = csgraph.laplacian(sym_w, normed=False)
    np.testing.assert_allclose(lap_ax, lap_cs, rtol=1e-11, atol=1e-11)
