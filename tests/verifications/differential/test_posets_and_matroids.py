"""Differential verification of FinitePoset, graphic_matroid, and FiniteQuiver against NetworkX."""

from __future__ import annotations

import itertools
import random
from typing import Any

import pytest

nx = pytest.importorskip('networkx')
hypothesis = pytest.importorskip('hypothesis')
from hypothesis import given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from algebrax.category.quiver import FiniteQuiver  # noqa: E402
from algebrax.lattice import FinitePoset, graphic_matroid  # noqa: E402
from algebrax.rep.quiver import dynkin_quiver, kronecker_quiver, path_algebra  # noqa: E402

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def _make_sample_dags() -> list[tuple[str, Any]]:
    """Build curated and deterministic random DAGs for poset differential testing."""
    dags: list[tuple[str, Any]] = []

    # 1. Chain with redundant transitive shortcut edges
    chain = nx.DiGraph([(0, 1), (1, 2), (2, 3), (0, 2), (0, 3), (1, 3)])
    dags.append(('chain_with_shortcuts', chain))

    # 2. Diamond / Boolean lattice B_3 on bitmasks 0..7
    b3 = nx.DiGraph()
    b3.add_nodes_from(range(8))
    for u in range(8):
        for v in range(8):
            if u != v and (u & v) == u:
                b3.add_edge(u, v)
    dags.append(('boolean_b3', b3))

    # 3. Crown poset (non-lattice) + isolated vertex
    crown = nx.DiGraph([('a0', 'b0'), ('a0', 'b1'), ('a1', 'b1'), ('a1', 'b2'), ('a2', 'b2'), ('a2', 'b0')])
    crown.add_node('iso')
    dags.append(('crown_plus_isolated', crown))

    # 4. Disconnected multi-component DAG
    multi = nx.DiGraph([(0, 1), (0, 2), (1, 3), (2, 3), (4, 5), (5, 6), (4, 6)])
    dags.append(('multi_component', multi))

    # 5. Deterministic random DAGs on 8..10 vertices
    rng = random.Random(20260268)
    for idx, n_nodes in enumerate((8, 10)):
        g = nx.DiGraph()
        g.add_nodes_from(range(n_nodes))
        for i in range(n_nodes):
            for j in range(i + 1, n_nodes):
                if rng.random() < 0.35:
                    g.add_edge(i, j)
        dags.append((f'random_dag_{idx}', g))

    return dags


def _assert_poset_matches_dag(poset: FinitePoset[Any], dag: Any) -> None:
    """Assert covers, Hasse diagram, leq, filters/ideals, extrema, and topological order match NetworkX."""
    nodes = list(dag.nodes())
    tr = nx.transitive_reduction(dag)
    tc = nx.transitive_closure(dag)

    expected_covers = set(tr.edges())
    assert set(poset.covers()) == expected_covers

    hasse = poset.hasse_diagram()
    hasse_edges = {(u, v) for u, succs in hasse.items() for v in succs}
    assert hasse_edges == expected_covers

    for u in nodes:
        for v in nodes:
            expected_leq = u == v or tc.has_edge(u, v)
            assert poset.leq(u, v) is expected_leq

        assert set(poset.upper_set(u)) == ({u} | nx.descendants(dag, u))
        assert set(poset.lower_set(u)) == ({u} | nx.ancestors(dag, u))

    assert set(poset.minimal_elements()) == {v for v in nodes if dag.in_degree(v) == 0}
    assert set(poset.maximal_elements()) == {v for v in nodes if dag.out_degree(v) == 0}

    topo = poset.topological_order()
    assert len(topo) == len(nodes)
    assert set(topo) == set(nodes)
    rank_of = {node: idx for idx, node in enumerate(topo)}
    for u, v in dag.edges():
        assert rank_of[u] < rank_of[v]


@st.composite
def _dag_strategy(draw: st.DrawFn) -> Any:
    """Generate random NetworkX DAGs on 2..12 vertices."""
    n = draw(st.integers(min_value=2, max_value=12))
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    chosen = draw(st.lists(st.sampled_from(pairs), unique=True, max_size=min(len(pairs), 24)))
    g = nx.DiGraph()
    g.add_nodes_from(range(n))
    g.add_edges_from(chosen)
    return g


def test_differential_finite_poset_vs_networkx_dag_reduction_and_closure() -> None:
    """Cross-check FinitePoset against NetworkX transitive_reduction, transitive_closure, and DAG orderings."""
    for _name, dag in _make_sample_dags():
        poset = FinitePoset.from_relations(list(dag.nodes()), list(dag.edges()))
        _assert_poset_matches_dag(poset, dag)
        _assert_poset_matches_dag(poset.dual(), dag.reverse(copy=True))

    # Hypothesis sweep over random DAGs
    @given(_dag_strategy())
    @settings(max_examples=25, deadline=None)
    def _check_random_dag(dag: Any) -> None:
        assert nx.is_directed_acyclic_graph(dag)
        poset = FinitePoset.from_relations(list(dag.nodes()), list(dag.edges()))
        _assert_poset_matches_dag(poset, dag)
        _assert_poset_matches_dag(poset.dual(), dag.reverse(copy=True))

    _check_random_dag()

    # Cyclic directed graphs from NetworkX must raise ValueError
    for cyclic in (nx.cycle_graph(3, create_using=nx.DiGraph), nx.DiGraph([(0, 1), (1, 2), (2, 1)])):
        assert not nx.is_directed_acyclic_graph(cyclic)
        with pytest.raises(ValueError, match=r'[Cc]ycl|[Aa]ntisymm'):
            FinitePoset.from_relations(list(cyclic.nodes()), list(cyclic.edges()))


def _nx_spanning_forests(vertices: list[Any], edges: list[tuple[Any, Any]], rank_g: int) -> set[frozenset[int]]:
    """Enumerate all spanning forests (bases of the cycle matroid) using NetworkX connectivity."""
    bases: set[frozenset[int]] = set()
    for subset in itertools.combinations(range(len(edges)), rank_g):
        sub_g = nx.MultiGraph()
        sub_g.add_nodes_from(vertices)
        has_loop_or_parallel = False
        for e_idx in subset:
            u, v = edges[e_idx]
            if u == v or sub_g.has_edge(u, v):
                has_loop_or_parallel = True
                break
            sub_g.add_edge(u, v)
        if has_loop_or_parallel:
            continue
        if len(vertices) - nx.number_connected_components(sub_g) == rank_g:
            bases.add(frozenset(subset))
    return bases


def _nx_multigraph_circuits(vertices: list[Any], edges: list[tuple[Any, Any]]) -> set[frozenset[int]]:
    """Compute exact circuits of a multigraph (loops, parallel pairs, and simple cycles)."""
    circuits: set[frozenset[int]] = set()
    for idx, (u, v) in enumerate(edges):
        if u == v:
            circuits.add(frozenset([idx]))

    edge_groups: dict[frozenset[Any], list[int]] = {}
    for idx, (u, v) in enumerate(edges):
        if u != v:
            edge_groups.setdefault(frozenset([u, v]), []).append(idx)
    for idxs in edge_groups.values():
        for i, j in itertools.combinations(idxs, 2):
            circuits.add(frozenset([i, j]))

    simple_g = nx.Graph()
    simple_g.add_nodes_from(vertices)
    for pair in edge_groups:
        u, v = tuple(pair)
        simple_g.add_edge(u, v)
    for cycle in nx.simple_cycles(simple_g):
        if len(cycle) < 3:
            continue
        cycle_pairs = [frozenset([cycle[k], cycle[(k + 1) % len(cycle)]]) for k in range(len(cycle))]
        for chosen in itertools.product(*(edge_groups[p] for p in cycle_pairs)):
            circuits.add(frozenset(chosen))

    return circuits


def _assert_graphic_matroid_matches_nx(vertices: list[Any], edges: list[tuple[Any, Any]]) -> None:
    """Assert rank, loops, coloops/bridges, bases, circuits, and Tutte T(1,1) match NetworkX."""
    matroid = graphic_matroid(edges)
    full_g = nx.MultiGraph()
    full_g.add_nodes_from(vertices)
    for idx, (u, v) in enumerate(edges):
        full_g.add_edge(u, v, key=idx)

    full_cc = nx.number_connected_components(full_g)
    full_rank = len(vertices) - full_cc
    assert matroid.rank(range(len(edges))) == full_rank

    for r_size in range(len(edges) + 1):
        for subset in itertools.combinations(range(len(edges)), r_size):
            sub_g = nx.MultiGraph()
            sub_g.add_nodes_from(vertices)
            for idx in subset:
                u, v = edges[idx]
                sub_g.add_edge(u, v, key=idx)
            expected_rank = len(vertices) - nx.number_connected_components(sub_g)
            assert matroid.rank(subset) == expected_rank

    for idx, (u, v) in enumerate(edges):
        assert matroid.is_loop(idx) is (u == v)
        without_e = full_g.copy()
        without_e.remove_edge(u, v, key=idx)
        is_bridge = nx.number_connected_components(without_e) > full_cc
        assert matroid.is_coloop(idx) is is_bridge

    expected_bases = _nx_spanning_forests(vertices, edges, full_rank)
    assert set(matroid.bases()) == expected_bases
    assert matroid.evaluate_tutte(1, 1) == len(expected_bases)

    expected_circuits = _nx_multigraph_circuits(vertices, edges)
    assert set(matroid.circuits()) == expected_circuits


def test_differential_graphic_matroid_vs_networkx_graphs() -> None:
    """Cross-check graphic_matroid against NetworkX connectivity, bridges, simple cycles, and spanning trees."""
    # 1. Complete graph K_4 (Kirchhoff: 16 spanning trees)
    k4 = nx.complete_graph(4)
    _assert_graphic_matroid_matches_nx(list(k4.nodes()), list(k4.edges()))
    k4_m = graphic_matroid(list(k4.edges()))
    assert k4_m.evaluate_tutte(1, 1) == round(nx.number_of_spanning_trees(k4)) == 16

    # 2. Complete bipartite K_{2,3} (12 spanning trees)
    k23 = nx.complete_bipartite_graph(2, 3)
    _assert_graphic_matroid_matches_nx(list(k23.nodes()), list(k23.edges()))
    assert graphic_matroid(list(k23.edges())).evaluate_tutte(1, 1) == round(nx.number_of_spanning_trees(k23))

    # 3. Deterministic Erdos-Renyi random simple graph (|V|=6, |E|<=9)
    er = nx.gnp_random_graph(6, 0.45, seed=20260268)
    _assert_graphic_matroid_matches_nx(list(er.nodes()), list(er.edges()))
    if nx.is_connected(er):
        assert graphic_matroid(list(er.edges())).evaluate_tutte(1, 1) == round(nx.number_of_spanning_trees(er))

    # 4. Multigraph with bridges, parallel edges, and a self-loop
    multi_vertices = [0, 1, 2, 3, 4]
    multi_edges = [
        (0, 1),  # 0: triangle edge
        (1, 2),  # 1: triangle edge
        (0, 2),  # 2: parallel pair with 3
        (0, 2),  # 3: parallel pair with 2
        (2, 3),  # 4: bridge (coloop)
        (3, 3),  # 5: self-loop
        (3, 4),  # 6: bridge (coloop)
    ]
    _assert_graphic_matroid_matches_nx(multi_vertices, multi_edges)

    # 5. Simple graph bridge parity directly against nx.bridges
    bridge_graph = nx.Graph([(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)])
    b_edges = list(bridge_graph.edges())
    b_matroid = graphic_matroid(b_edges)
    nx_bridge_set = {frozenset(e) for e in nx.bridges(bridge_graph)}
    for idx, edge in enumerate(b_edges):
        assert b_matroid.is_coloop(idx) is (frozenset(edge) in nx_bridge_set)

    # 6. Pure tree (0 circuits, all edges coloops, unique spanning tree)
    tree = nx.path_graph(5)
    _assert_graphic_matroid_matches_nx(list(tree.nodes()), list(tree.edges()))
    tree_m = graphic_matroid(list(tree.edges()))
    assert tree_m.circuits() == ()
    assert len(tree_m.bases()) == 1

    # 7. Disconnected union C_3 + C_3 (2 components, 9 spanning forests, 2 disjoint circuits)
    disconn = nx.disjoint_union(nx.cycle_graph(3), nx.cycle_graph(3))
    _assert_graphic_matroid_matches_nx(list(disconn.nodes()), list(disconn.edges()))
    disconn_m = graphic_matroid(list(disconn.edges()))
    assert len(disconn_m.bases()) == 9
    assert len(disconn_m.circuits()) == 2


def _nx_bounded_walks(mdg: Any, max_length: int) -> set[tuple[Any, tuple[Any, ...]]]:
    """Enumerate all directed walks of length 0..max_length in a MultiDiGraph as (start, (edge_keys...))."""
    walks: set[tuple[Any, tuple[Any, ...]]] = {(v, ()) for v in mdg.nodes()}
    frontier: list[tuple[Any, Any, tuple[Any, ...]]] = [(v, v, ()) for v in mdg.nodes()]
    for _ in range(max_length):
        next_frontier: list[tuple[Any, Any, tuple[Any, ...]]] = []
        for start, curr, path in frontier:
            for _u, nxt, key in mdg.out_edges(curr, keys=True):
                new_path = (*path, key)
                walks.add((start, new_path))
                next_frontier.append((start, nxt, new_path))
        frontier = next_frontier
    return walks


def _assert_acyclic_quiver_matches_nx(quiver: FiniteQuiver[Any, Any]) -> None:
    """Assert source/target incidence, acyclicity, all_paths, and PathAlgebra basis match nx.MultiDiGraph."""
    mdg = nx.MultiDiGraph()
    mdg.add_nodes_from(quiver.vertices)
    for arrow in quiver.edges:
        mdg.add_edge(quiver.source(arrow), quiver.target(arrow), key=arrow)

    assert quiver.is_acyclic() is nx.is_directed_acyclic_graph(mdg)
    assert quiver.is_acyclic() is True

    expected_paths: set[tuple[Any, tuple[Any, ...]]] = {(v, ()) for v in quiver.vertices}
    for u in quiver.vertices:
        for v in quiver.vertices:
            if u == v:
                continue
            for edge_path in nx.all_simple_edge_paths(mdg, u, v):
                expected_paths.add((u, tuple(key for _s, _t, key in edge_path)))

    assert set(quiver.all_paths()) == expected_paths
    assert set(path_algebra(quiver).basis()) == expected_paths


def test_differential_finite_quiver_paths_vs_networkx() -> None:
    """Cross-check FiniteQuiver acyclicity, all_paths, and PathAlgebra basis against NetworkX MultiDiGraph."""
    # 1. ADE Dynkin quivers (A_4, D_4, E_6) + multi-arrow Kronecker K_3 + diamond with parallel arrows
    diamond = FiniteQuiver.from_edges(
        ['v0', 'v1', 'v2', 'v3'],
        [
            ('a', 'v0', 'v1'),
            ('b', 'v0', 'v1'),
            ('c', 'v1', 'v2'),
            ('d', 'v0', 'v2'),
            ('e', 'v2', 'v3'),
            ('f', 'v1', 'v3'),
        ],
    )
    for q in (
        dynkin_quiver('A', 4),
        dynkin_quiver('D', 4),
        dynkin_quiver('E6'),
        kronecker_quiver(3),
        diamond,
    ):
        _assert_acyclic_quiver_matches_nx(q)

    # 2. Cyclic quiver (2-cycle + tail + self-loop): bounded walk enumeration
    cyclic_vertices = ['x', 'y', 'z']
    cyclic_edges = [
        ('e1', 'x', 'y'),
        ('e2', 'y', 'x'),
        ('e3', 'y', 'z'),
        ('loop', 'z', 'z'),
    ]
    cyclic_q = FiniteQuiver.from_edges(cyclic_vertices, cyclic_edges)
    cyclic_g = nx.MultiDiGraph()
    cyclic_g.add_nodes_from(cyclic_vertices)
    for key, src, dst in cyclic_edges:
        cyclic_g.add_edge(src, dst, key=key)

    assert cyclic_q.is_acyclic() is nx.is_directed_acyclic_graph(cyclic_g)
    assert cyclic_q.is_acyclic() is False

    for max_len in (0, 1, 2, 3, 4):
        assert set(cyclic_q.all_paths(max_length=max_len)) == _nx_bounded_walks(cyclic_g, max_len)
