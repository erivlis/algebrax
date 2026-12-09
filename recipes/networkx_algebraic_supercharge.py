# %%
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "algebrax",
#     "networkx",
# ]
# [tool.uv.sources]
# algebrax = { path = ".." }
# ///

# %% [markdown]
# # Supercharging NetworkX with AlgebraX: Semirings, Hodge Flows & Discrete Curvature
#
# ## Compositional Synergy Between NetworkX and AlgebraX
# NetworkX and AlgebraX share the same foundational Pythonic DNA — sparse nested dictionaries keyed by arbitrary
# hashable objects — yet act as architectural duals:
#
# * **NetworkX** manages the *combinatorial & metadata substrate*: mutable topology, rich node/edge attributes,
#   graph generators, clique enumeration, I/O (GraphML/GEXF/JSON), and layouts.
# * **AlgebraX** applies *algebraic & topological functors* over that substrate:
#   1. **Polymorphic Semiring Lenses (`TropicalSemiring`, `ViterbiSemiring`, `BottleneckSemiring`,
#      `ProvenanceSemiring`)**: Project four distinct algebraic queries out of a single multi-attribute
#      `nx.DiGraph` — including a `0.0`-latency fiber link where `0.0` is the Tropical multiplicative
#      identity $\mathbb{1}$, never an absent zero $\mathbb{0} = +\infty$.
#   2. **Higher-Order Topology & Helmholtz-Hodge Flow Decomposition (`SimplicialComplex`,
#      `helmholtz_hodge_decomposition`)**: Lift NetworkX's 1D graph to its 2D clique (flag) complex via
#      `nx.find_cliques`, certify its exact Betti numbers over $\mathbb{Q}$, and decompose an observed edge flow
#      $\omega$ into mutually $L^2$-orthogonal exact (gradient), coexact (triangular curl), and harmonic
#      (global loop) components.
#   3. **Discrete Curvature, Spectral Bipartition & Exact Tutte Reliability (`forman_ricci_curvature`,
#      `fiedler_vector`, `graphic_matroid`)**: Pinpoint hyperbolic choke points ($K < 0$), compute spectral cuts,
#      and cross-check the exact Tutte spanning-tree invariant $T_G(1, 1)$ against `nx.number_of_spanning_trees`.
#   4. **Immutable Round-Trip Enrichment**: Write AlgebraX invariants cleanly back onto a fresh `nx.Graph` copy
#      ready for NetworkX analytics, visualization, or JSON export without mutating the input graph.

# %%
from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction
from typing import Any

import networkx as nx

from algebrax.algebra import StandardField
from algebrax.analysis import fiedler_vector, forman_ricci_curvature
from algebrax.converters import make_zero_predicate
from algebrax.lattice import graphic_matroid
from algebrax.matrix import dot, matrix_star
from algebrax.semiring import (
    BottleneckSemiring,
    ProvenanceSemiring,
    Semiring,
    TropicalSemiring,
    ViterbiSemiring,
)
from algebrax.topology import SimplicialComplex, helmholtz_hodge_decomposition

# %% [markdown]
# ## 1. Semiring-Aware Boundary Helpers (Prototype Bridge)
#
# Clean boundary conversion between NetworkX (`dict[u, dict[v, dict[attr, val]]]`) and AlgebraX
# (`dict[u, dict[v, val]]`) must handle four subtle invariants:
#
# * **Zero-weight edges (`0.0`)**: Must never be dropped as falsy under `TropicalSemiring` or default mode.
# * **Isolated vertices**: Degree-0 nodes are preserved explicitly via `return_nodes=True` / `nodes=...`.
# * **MultiGraphs**: Parallel edges aggregate deterministically via `semiring.add` ($\oplus$) or `multiedge_op`.
# * **Immutability**: Enrichment returns a fresh `nx.Graph` copy without mutating the caller's graph.


# %%
def nx_to_sparse(
    graph: nx.Graph,
    *,
    weight: str | Callable[[Any, Any, Mapping[str, Any]], Any] | None = 'weight',
    default: Any = 1,
    semiring: Any | None = None,
    prune_zeros: bool = False,
    multiedge_op: Callable[[Any, Any], Any] | None = None,
    return_nodes: bool = False,
) -> dict[Any, dict[Any, Any]] | tuple[dict[Any, dict[Any, Any]], list[Any]]:
    """Project a NetworkX graph into an AlgebraX sparse dictionary matrix."""
    if semiring is not None and prune_zeros:
        raise ValueError('Specify either semiring or prune_zeros=True, not both.')

    structure = Semiring.normalize(semiring) if semiring is not None else None
    is_zero = (
        make_zero_predicate(structure)
        if structure is not None
        else (make_zero_predicate(None) if prune_zeros else None)
    )

    def _extract(u: Any, v: Any, data: Mapping[str, Any]) -> Any:
        if weight is None:
            return default
        if callable(weight):
            return weight(u, v, data)
        return data.get(weight, default)

    is_multi = graph.is_multigraph()
    agg = multiedge_op if multiedge_op is not None else (structure.add if structure is not None else None)
    if is_multi and agg is None:
        raise ValueError('MultiGraph conversion requires either semiring=... or multiedge_op=....')

    mat: dict[Any, dict[Any, Any]] = {}
    for u, nbrs in graph.adj.items():
        row: dict[Any, Any] = {}
        for v, edge_payload in nbrs.items():
            if is_multi:
                vals = [_extract(u, v, d) for d in edge_payload.values()]
                val = vals[0]
                for nxt in vals[1:]:
                    val = agg(val, nxt)  # type: ignore[misc]
            else:
                val = _extract(u, v, edge_payload)

            if is_zero is not None and is_zero(val):
                continue
            row[v] = val
        if row:
            mat[u] = row

    if return_nodes:
        return mat, list(graph.nodes())
    return mat


def sparse_to_nx(
    matrix: Mapping[Any, Mapping[Any, Any]],
    *,
    directed: bool = True,
    weight: str | None = 'weight',
    nodes: Iterable[Any] | None = None,
) -> nx.Graph:
    """Export an AlgebraX sparse dictionary matrix back into a fresh NetworkX graph."""
    g: nx.Graph = nx.DiGraph() if directed else nx.Graph()
    if nodes is not None:
        g.add_nodes_from(nodes)
    for u, row in matrix.items():
        for v, val in row.items():
            if weight is None:
                g.add_edge(u, v)
            else:
                g.add_edge(u, v, **{weight: val})
    return g


def flag_complex_from_nx(graph: nx.Graph, max_dim: int = 2) -> SimplicialComplex:
    """Lift an undirected NetworkX graph to its clique (flag) SimplicialComplex up to `max_dim`."""
    sc = SimplicialComplex()
    for node in graph.nodes():
        sc.add_simplex((node,))
    for clique in nx.find_cliques(graph):
        if len(clique) <= max_dim + 1:
            sc.add_simplex(tuple(clique))
        else:
            from itertools import combinations

            for face in combinations(clique, max_dim + 1):
                sc.add_simplex(face)
    return sc


def enrich_nx_copy(
    graph: nx.Graph,
    *,
    node_attrs: Mapping[str, Mapping[Any, Any]] | None = None,
    edge_attrs: Mapping[str, Mapping[tuple[Any, Any], Any]] | None = None,
    edge_defaults: Mapping[str, Any] | None = None,
) -> nx.Graph:
    """Return a fresh copy of `graph` enriched with AlgebraX-computed node and edge attributes."""
    enriched = graph.copy()
    for attr_name, values in (node_attrs or {}).items():
        for node, val in values.items():
            if node in enriched:
                enriched.nodes[node][attr_name] = val

    defaults = edge_defaults or {}
    for attr_name, values in (edge_attrs or {}).items():
        if attr_name in defaults:
            for u, v in enriched.edges():
                enriched.edges[u, v][attr_name] = defaults[attr_name]
        for (u, v), val in values.items():
            if enriched.has_edge(u, v):
                enriched.edges[u, v][attr_name] = val
            elif not enriched.is_directed() and enriched.has_edge(v, u):
                enriched.edges[v, u][attr_name] = val
    return enriched


# %% [markdown]
# ## 2. Build a Multi-Attribute Regional Network in NetworkX
#
# Our topology has two dense triangular clusters — West (`A-B-C`) and East (`D-E-F`) — linked by two parallel
# inter-regional corridors (`B-D` and `C-E`), forming a central 4-cycle void (`B-C-E-D`). We also include an
# isolated standby hub `Z` to test isolated-node preservation across conversions.
#
# Every directed link carries four attributes simultaneously:
# * `latency` (ms, including a **0.0 ms** zero-latency optical patch `A -> B`!)
# * `reliability` (transmission success probability in $(0, 1]$)
# * `capacity` (Gbps link bandwidth)
# * `rule` (symbolic route tag for provenance tracking)

# %%
net = nx.DiGraph()
net.add_node('Z', role='standby_isolated')

# Each entry: (u, v, latency_ms, reliability, capacity_gbps, rule_tag)
directed_links = [
    # West cluster triangle (A, B, C)
    ('A', 'B', 0.0, 0.99, 100.0, 'fiber_AB'),  # 0.0 ms optical patch (Tropical identity!)
    ('A', 'C', 4.0, 0.95, 60.0, 'link_AC'),
    ('B', 'C', 2.0, 0.98, 80.0, 'link_BC'),
    # Two bridges forming central 4-cycle void (B-C-E-D)
    ('B', 'D', 5.0, 0.90, 40.0, 'trunk_BD'),
    ('C', 'E', 3.0, 0.92, 50.0, 'trunk_CE'),
    # East cluster triangle (D, E, F)
    ('D', 'E', 2.0, 0.97, 70.0, 'link_DE'),
    ('D', 'F', 6.0, 0.94, 45.0, 'link_DF'),
    ('E', 'F', 1.0, 0.99, 55.0, 'link_EF'),
]

for u, v, lat, rel, cap, tag in directed_links:
    net.add_edge(u, v, latency=lat, reliability=rel, capacity=cap, rule=tag)

# Also verify MultiDiGraph parallel-edge aggregation via TropicalSemiring.add (min)
multi_net = nx.MultiDiGraph()
multi_net.add_edge('A', 'B', latency=9.0, carrier='backup')
multi_net.add_edge('A', 'B', latency=0.0, carrier='primary_optical')
multi_tropical = nx_to_sparse(multi_net, weight='latency', semiring=TropicalSemiring())
assert multi_tropical == {'A': {'B': 0.0}}

print(f'NetworkX graph: {net.number_of_nodes()} nodes (including isolated Z), {net.number_of_edges()} directed edges')

# %% [markdown]
# ## 3. One NetworkX Graph, Four Polymorphic Semiring Lenses
#
# By swapping only the `weight` attribute and `semiring` parameter, AlgebraX's exact same sparse closure kernel
# (`matrix_star`) answers four completely different network questions over the same NetworkX graph:
#
# 1. **Shortest Latency**: `TropicalSemiring` $(\min, +, +\infty, 0)$ — verified against `nx.shortest_path_length`.
# 2. **Most Reliable Path**: `ViterbiSemiring` $(\max, \times, 0, 1)$.
# 3. **Maximum Bottleneck Bandwidth**: `BottleneckSemiring` $(\max, \min, -\infty, +\infty)$.
# 4. **Symbolic Route Provenance**: `ProvenanceSemiring` ($\mathbb{N}[X]$) — exact polynomial listing every route
#    connecting `A` to `F`.

# %%
tropical = TropicalSemiring()
viterbi = ViterbiSemiring()
bottleneck = BottleneckSemiring()
provenance = ProvenanceSemiring()

mat_lat, all_nodes = nx_to_sparse(net, weight='latency', semiring=tropical, return_nodes=True)
mat_rel = nx_to_sparse(net, weight='reliability', semiring=viterbi)
mat_cap = nx_to_sparse(net, weight='capacity', semiring=bottleneck)
mat_prov = nx_to_sparse(net, weight=lambda _u, _v, d: {(d['rule'],): 1}, semiring=provenance)

# Crucial edge case: the 0.0 ms optical patch A -> B MUST be preserved under TropicalSemiring
assert mat_lat['A']['B'] == 0.0
assert 'Z' in all_nodes
assert 'Z' not in mat_lat

# Round-trip check preserves isolated node Z and 0.0-weight edge
roundtrip = sparse_to_nx(mat_lat, directed=True, weight='latency', nodes=all_nodes)
assert set(roundtrip.nodes()) == set(net.nodes())
assert roundtrip.edges['A', 'B']['latency'] == 0.0

# Evaluate transitive closures across all four semirings
lat_star = matrix_star(mat_lat, semiring=tropical)
rel_star = matrix_star(mat_rel, semiring=viterbi)
cap_star = matrix_star(mat_cap, semiring=bottleneck)

# Finite DAG provenance via exact step powers (up to 4 hops from A to F)
prov_2 = dot(mat_prov, mat_prov, semiring=provenance)
prov_3 = dot(prov_2, mat_prov, semiring=provenance)
prov_4 = dot(prov_3, mat_prov, semiring=provenance)
prov_af = provenance.add(
    provenance.add(mat_prov.get('A', {}).get('F', provenance.zero), prov_2.get('A', {}).get('F', provenance.zero)),
    provenance.add(prov_3.get('A', {}).get('F', provenance.zero), prov_4.get('A', {}).get('F', provenance.zero)),
)

# Differential cross-check of Tropical shortest path against NetworkX Dijkstra
nx_shortest_af = nx.shortest_path_length(net, source='A', target='F', weight='latency')
ax_shortest_af = lat_star['A']['F']
assert math.isclose(ax_shortest_af, nx_shortest_af, abs_tol=1e-12)

print('\nFour Semiring Projections (Source A -> Sink F):')
print(f'  1. Tropical min latency:       {ax_shortest_af:.1f} ms  (NetworkX oracle: {nx_shortest_af:.1f} ms)')
print(f'  2. Viterbi max reliability:    {rel_star["A"]["F"]:.4f}')
print(f'  3. Bottleneck max throughput:  {cap_star["A"]["F"]:.1f} Gbps')
print(f'  4. Symbolic provenance routes ({len(prov_af)} distinct derivations):')
for route_tuple, multiplicity in sorted(prov_af.items()):
    print(f'       {multiplicity}x  {" * ".join(route_tuple)}')

assert len(prov_af) == 4  # Four distinct paths from A to F in this DAG!

# %% [markdown]
# ## 4. Lifting the NetworkX 1-Skeleton to a Flag Complex & Hodge Flow Decomposition
#
# NetworkX represents 1D graphs (vertices and edges), yet `nx.find_cliques` exposes every triangle in the mesh.
# Lifting the connected undirected backbone into an AlgebraX `SimplicialComplex` fills both regional triangles
# `(A, B, C)` and `(D, E, F)` while leaving the central 4-cycle `(B, C, E, D)` as a 1-dimensional topological hole
# ($\beta_0 = 1, \beta_1 = 1, \beta_2 = 0$).
#
# On top of this complex, we inject a composite observed edge flow $\omega$ containing:
# * **Gradient flow** driven by node potentials (demand from West to East),
# * **Local triangular curl** circulating around `(A, B, C)`, and
# * **Global harmonic circulation** looping around the central unfilled 4-cycle `B -> D -> E -> C -> B`.
#
# `helmholtz_hodge_decomposition` cleanly separates all three components with exact $L^2$ orthogonality.

# %%
# Connected undirected backbone (excluding isolated Z for spectral/topological diagnostics)
backbone = net.to_undirected()
backbone.remove_node('Z')

flag_sc = flag_complex_from_nx(backbone, max_dim=2)
betti = flag_sc.betti_numbers(max_k=2, field=StandardField(Fraction))
print(f'\nFlag SimplicialComplex Betti numbers over Q: {betti}')
assert betti == {0: 1, 1: 1, 2: 0}

# Observed directed edge flow on canonical oriented edges (u < v):
# Mix of West->East gradient + local triangle (A,B,C) curl + central void (B,C,E,D) circulation
observed_flow = {
    ('A', 'B'): 6.0,
    ('B', 'C'): 5.0,
    ('A', 'C'): -1.0,  # opposite to A->B->C creates local triangle curl
    ('B', 'D'): 7.0,
    ('C', 'E'): -3.0,  # opposing B->D creates global loop circulation around the 4-cycle void
    ('D', 'E'): 4.0,
    ('D', 'F'): 3.0,
    ('E', 'F'): 2.0,
}

hodge = helmholtz_hodge_decomposition(flag_sc, observed_flow, tol=1e-11)


def _l2_inner(c1: Mapping[tuple[Any, ...], float], c2: Mapping[tuple[Any, ...], float]) -> float:
    return sum(c1.get(e, 0.0) * c2.get(e, 0.0) for e in c1.keys() | c2.keys())


energy_total = _l2_inner(observed_flow, observed_flow)
energy_exact = _l2_inner(hodge.exact, hodge.exact)
energy_coexact = _l2_inner(hodge.coexact, hodge.coexact)
energy_harmonic = _l2_inner(hodge.harmonic, hodge.harmonic)

# Verify exact orthogonality & Pythagorean energy conservation
assert math.isclose(_l2_inner(hodge.exact, hodge.coexact), 0.0, abs_tol=1e-8)
assert math.isclose(_l2_inner(hodge.exact, hodge.harmonic), 0.0, abs_tol=1e-8)
assert math.isclose(_l2_inner(hodge.coexact, hodge.harmonic), 0.0, abs_tol=1e-8)
assert math.isclose(energy_total, energy_exact + energy_coexact + energy_harmonic, rel_tol=1e-8)
assert energy_exact > 0.0
assert energy_coexact > 0.0
assert energy_harmonic > 0.0

print('\nHelmholtz-Hodge Flow Energy Decomposition:')
print(f'  Total flow energy ||w||^2:        {energy_total:8.4f}')
print(f'  Exact (gradient) ||d0 a||^2:      {energy_exact:8.4f}  ({100 * energy_exact / energy_total:5.1f}%)')
print(f'  Coexact (triangle curl) ||d* b||^2:{energy_coexact:7.4f}  ({100 * energy_coexact / energy_total:5.1f}%)')
print(f'  Harmonic (global loop) ||g||^2:   {energy_harmonic:8.4f}  ({100 * energy_harmonic / energy_total:5.1f}%)')

# %% [markdown]
# ## 5. Forman-Ricci Curvature, Spectral Bipartition & Exact Tutte Spanning-Tree Parity
#
# Next we compute three structural invariants on the undirected backbone:
# * **Forman-Ricci curvature** (`forman_ricci_curvature`, unweighted augmented): triangles get positive/higher
#   curvature while the two inter-regional bridge corridors `(B, D)` and `(C, E)` exhibit negative curvature ($K < 0$).
# * **Fiedler vector** (`fiedler_vector`): recovers the West `{A, B, C}` vs. East `{D, E, F}` spectral bipartition.
# * **Graphic Matroid & Tutte Polynomial** (`graphic_matroid`): evaluates exact spanning-tree count $T_G(1, 1)$
#   and cross-checks against NetworkX's `nx.number_of_spanning_trees`.

# %%
unweighted_adj = nx_to_sparse(backbone, weight=None, default=1.0)
curvatures = forman_ricci_curvature(unweighted_adj, weighted=False, augmented=True)
lambda_2, fiedler = fiedler_vector(unweighted_adj)

print('\nForman-Ricci Edge Curvature Audit (Augmented Unweighted):')
for (u, v), k_val in sorted(curvatures.items()):
    role = 'BRIDGE CHOKE POINT' if k_val < 0 else 'CLUSTER EDGE'
    print(f'  ({u} <-> {v}): K = {k_val:+.2f}  [{role}]')

# Bridges (B, D) and (C, E) sit on zero triangles and have negative curvature
assert curvatures[('B', 'D')] < 0
assert curvatures[('C', 'E')] < 0

west_signs = {fiedler[n] > 0 for n in ('A', 'B', 'C')}
east_signs = {fiedler[n] > 0 for n in ('D', 'E', 'F')}
assert len(west_signs) == 1
assert len(east_signs) == 1
assert west_signs != east_signs
print(f'\nSpectral Bipartition (algebraic connectivity lambda_2 = {lambda_2:.4f}):')
print('  West cluster Fiedler signs:', {n: round(fiedler[n], 4) for n in ('A', 'B', 'C')})
print('  East cluster Fiedler signs:', {n: round(fiedler[n], 4) for n in ('D', 'E', 'F')})

# Exact graphic matroid Tutte evaluation vs. NetworkX spanning-tree oracle
matroid = graphic_matroid(list(backbone.edges()))
ax_spanning_trees = int(matroid.evaluate_tutte(1, 1))
nx_spanning_trees = round(nx.number_of_spanning_trees(backbone))
assert ax_spanning_trees == nx_spanning_trees
print(f'\nExact Graphic Matroid Spanning Trees T_G(1, 1): {ax_spanning_trees} (NetworkX oracle: {nx_spanning_trees})')

# %% [markdown]
# ## 6. Immutable Round-Trip Enrichment Back into NetworkX
#
# Finally, we project AlgebraX's computed node and edge invariants back onto a fresh `nx.Graph` copy — leaving the
# original `backbone` untouched — so downstream NetworkX workflows (layouts, filtering, GraphML/JSON export) can
# consume algebraic and topological diagnostics natively.

# %%
node_potentials = {node[0]: val for node, val in hodge.potential.items()}

enriched_backbone = enrich_nx_copy(
    backbone,
    node_attrs={
        'fiedler': fiedler,
        'hodge_potential': node_potentials,
    },
    edge_attrs={
        'forman_ricci': curvatures,
        'hodge_exact': dict(hodge.exact),
        'hodge_coexact': dict(hodge.coexact),
        'hodge_harmonic': dict(hodge.harmonic),
    },
    edge_defaults={
        'hodge_exact': 0.0,
        'hodge_coexact': 0.0,
        'hodge_harmonic': 0.0,
    },
)

# Original NetworkX graph was never mutated
assert 'forman_ricci' not in backbone.edges['B', 'D']
assert 'fiedler' not in backbone.nodes['A']

# Enriched graph carries all algebraic invariants and serializes cleanly via NetworkX
assert enriched_backbone.edges['B', 'D']['forman_ricci'] < 0
assert math.isclose(
    enriched_backbone.edges['B', 'D']['hodge_exact']
    + enriched_backbone.edges['B', 'D']['hodge_coexact']
    + enriched_backbone.edges['B', 'D']['hodge_harmonic'],
    observed_flow[('B', 'D')],
    abs_tol=1e-8,
)

json_payload = nx.node_link_data(enriched_backbone, edges='links')
assert len(json_payload['nodes']) == 6
assert len(json_payload['links']) == 8

print('\nEnriched NetworkX Bridge Edge (B <-> D) Attributes:')
for attr in ('latency', 'capacity', 'forman_ricci', 'hodge_exact', 'hodge_coexact', 'hodge_harmonic'):
    print(f'  {attr:16s}: {enriched_backbone.edges["B", "D"][attr]:+.4f}')

print('\nRound-trip complete: NetworkX topology supercharged by AlgebraX and serialized cleanly!')
