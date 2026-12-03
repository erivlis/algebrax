r"""
Concrete Finite Directed Multigraph Quivers.

Provides `FiniteQuiver[V, E]`, a frozen combinatorial directed multigraph
$Q = \langle V_Q, E_Q, s: E_Q \to V_Q, t: E_Q \to V_Q \rangle$ that conforms
structurally to `algebrax.category.Quiver[V, E]` and provides path enumeration,
acyclicity testing, weak connected-component decomposition, and Euler/Cartan matrices.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Generic, TypeVar

V = TypeVar('V', bound=Hashable)
E = TypeVar('E', bound=Hashable)

__all__ = ['FiniteQuiver']


@dataclass(frozen=True)
class FiniteQuiver(Generic[V, E]):
    r"""A finite directed multigraph quiver $Q = (V_Q, E_Q, s, t)$.

    Conforms structurally to `algebrax.category.Quiver[V, E]` via `source(arrow)` and
    `target(arrow)` methods, while exposing read-only `source_map` and `target_map` views.

    Algebraic Signature:
        $Q = \langle V_Q, E_Q, s: E_Q \to V_Q, t: E_Q \to V_Q \rangle$

    Attributes:
        vertices: Ordered tuple of distinct vertex identifiers $V_Q$.
        edges: Ordered tuple of distinct arrow identifiers $E_Q$.
        source_map: Read-only mapping $s : E_Q \to V_Q$ giving each arrow's source (tail) vertex.
        target_map: Read-only mapping $t : E_Q \to V_Q$ giving each arrow's target (head) vertex.
    """

    vertices: tuple[V, ...]
    edges: tuple[E, ...]
    source_map: Mapping[E, V]
    target_map: Mapping[E, V]

    def __post_init__(self) -> None:
        verts = tuple(self.vertices)
        edgs = tuple(self.edges)
        if len(set(verts)) != len(verts):
            raise ValueError('FiniteQuiver vertices must be unique.')
        if len(set(edgs)) != len(edgs):
            raise ValueError('FiniteQuiver edges must be unique.')

        vert_set = set(verts)
        edge_set = set(edgs)
        src = dict(self.source_map)
        tgt = dict(self.target_map)
        extra_src = set(src) - edge_set
        extra_tgt = set(tgt) - edge_set
        if extra_src or extra_tgt:
            extra = sorted(repr(e) for e in (extra_src | extra_tgt))
            raise ValueError(f'Unknown edge(s) in source_map/target_map not in quiver edges: {", ".join(extra)}.')
        for e in edgs:
            if e not in src or e not in tgt:
                raise ValueError(f'Edge {e!r} must be present in both source_map and target_map.')
            if src[e] not in vert_set:
                raise ValueError(f'Source vertex {src[e]!r} of edge {e!r} not in quiver vertices.')
            if tgt[e] not in vert_set:
                raise ValueError(f'Target vertex {tgt[e]!r} of edge {e!r} not in quiver vertices.')

        object.__setattr__(self, 'vertices', verts)
        object.__setattr__(self, 'edges', edgs)
        object.__setattr__(self, 'source_map', MappingProxyType(src))
        object.__setattr__(self, 'target_map', MappingProxyType(tgt))

    def __getstate__(self) -> dict[str, object]:
        return {
            'vertices': self.vertices,
            'edges': self.edges,
            'source_map': dict(self.source_map),
            'target_map': dict(self.target_map),
        }

    def __setstate__(self, state: dict[str, object]) -> None:
        object.__setattr__(self, 'vertices', state['vertices'])
        object.__setattr__(self, 'edges', state['edges'])
        object.__setattr__(self, 'source_map', state['source_map'])
        object.__setattr__(self, 'target_map', state['target_map'])
        self.__post_init__()

    @classmethod
    def from_edges(
        cls,
        vertices: Sequence[V],
        edge_specs: Sequence[tuple[E, V, V]],
    ) -> FiniteQuiver[V, E]:
        """Construct a FiniteQuiver from vertices and `(edge_id, source, target)` triples."""
        edges = tuple(e for e, _, _ in edge_specs)
        src = {e: u for e, u, _ in edge_specs}
        tgt = {e: v for e, _, v in edge_specs}
        return cls(vertices=tuple(vertices), edges=edges, source_map=src, target_map=tgt)

    def source(self, arrow: E) -> V:
        r"""Return the source (tail) vertex $s(\alpha)$ of `arrow`."""
        return self.source_map[arrow]

    def target(self, arrow: E) -> V:
        r"""Return the target (head) vertex $t(\alpha)$ of `arrow`."""
        return self.target_map[arrow]

    @property
    def num_vertices(self) -> int:
        return len(self.vertices)

    @property
    def num_edges(self) -> int:
        return len(self.edges)

    def incoming(self, vertex: V) -> tuple[E, ...]:
        """Return all arrows with target equal to `vertex`."""
        return tuple(e for e in self.edges if self.target_map[e] == vertex)

    def outgoing(self, vertex: V) -> tuple[E, ...]:
        """Return all arrows with source equal to `vertex`."""
        return tuple(e for e in self.edges if self.source_map[e] == vertex)

    def is_acyclic(self) -> bool:
        """Return True if the quiver contains no directed cycles (including self-loops)."""
        in_deg: dict[V, int] = dict.fromkeys(self.vertices, 0)
        adj: dict[V, list[V]] = {v: [] for v in self.vertices}
        for e in self.edges:
            u, v = self.source_map[e], self.target_map[e]
            adj[u].append(v)
            in_deg[v] += 1
        queue = deque(v for v, d in in_deg.items() if d == 0)
        visited = 0
        while queue:
            u = queue.popleft()
            visited += 1
            for nxt in adj[u]:
                in_deg[nxt] -= 1
                if in_deg[nxt] == 0:
                    queue.append(nxt)
        return visited == len(self.vertices)

    def euler_matrix(self) -> list[list[int]]:
        r"""Return the Euler bilinear form matrix $E_{ij} = \delta_{ij} - \#\{\alpha: i \to j\}$."""
        idx = {v: i for i, v in enumerate(self.vertices)}
        n = len(self.vertices)
        mat = [[1 if i == j else 0 for j in range(n)] for i in range(n)]
        for e in self.edges:
            mat[idx[self.source_map[e]]][idx[self.target_map[e]]] -= 1
        return mat

    def symmetric_cartan_matrix(self) -> list[list[int]]:
        r"""Return the symmetric Cartan matrix $C_Q = E_Q + E_Q^T$.

        Satisfies $q_Q(\mathbf{d}) = \frac{1}{2}\mathbf{d}^T C_Q \mathbf{d}$.
        """
        e_mat = self.euler_matrix()
        n = len(e_mat)
        return [[e_mat[i][j] + e_mat[j][i] for j in range(n)] for i in range(n)]

    def connected_components(self) -> list[FiniteQuiver[V, E]]:
        """Partition the quiver into its weakly connected component subquivers."""
        adj: dict[V, set[V]] = {v: set() for v in self.vertices}
        for e in self.edges:
            u, v = self.source_map[e], self.target_map[e]
            adj[u].add(v)
            adj[v].add(u)

        seen: set[V] = set()
        components: list[FiniteQuiver[V, E]] = []
        for start in self.vertices:
            if start in seen:
                continue
            comp_set: set[V] = set()
            queue = deque([start])
            while queue:
                cur = queue.popleft()
                if cur in comp_set:
                    continue
                comp_set.add(cur)
                seen.add(cur)
                for nbr in adj[cur]:
                    if nbr not in comp_set:
                        queue.append(nbr)
            comp_verts = tuple(v for v in self.vertices if v in comp_set)
            comp_edges = tuple(e for e in self.edges if self.source_map[e] in comp_set)
            components.append(
                FiniteQuiver(
                    vertices=comp_verts,
                    edges=comp_edges,
                    source_map={e: self.source_map[e] for e in comp_edges},
                    target_map={e: self.target_map[e] for e in comp_edges},
                )
            )
        return components

    def all_paths(self, max_length: int | None = None) -> list[tuple[V, tuple[E, ...]]]:
        r"""Enumerate directed paths `(start_vertex, (e_1, ..., e_k))` in the quiver.

        If `max_length` is None, the quiver must be acyclic so the path basis is finite.
        """
        if max_length is None and not self.is_acyclic():
            raise ValueError('Quiver contains a directed cycle; specify max_length to enumerate bounded paths.')
        if max_length is not None and max_length < 0:
            raise ValueError(f'max_length must be >= 0, got {max_length}.')

        out_adj: dict[V, list[E]] = {v: [] for v in self.vertices}
        for e in self.edges:
            out_adj[self.source_map[e]].append(e)

        paths: list[tuple[V, tuple[E, ...]]] = [(v, ()) for v in self.vertices]
        frontier: list[tuple[V, V, tuple[E, ...]]] = [(v, v, ()) for v in self.vertices]
        length = 0
        while frontier:
            if max_length is not None and length >= max_length:
                break
            next_frontier: list[tuple[V, V, tuple[E, ...]]] = []
            for start_v, cur_v, edge_seq in frontier:
                for e in out_adj[cur_v]:
                    nxt_v = self.target_map[e]
                    nxt_seq = (*edge_seq, e)
                    paths.append((start_v, nxt_seq))
                    next_frontier.append((start_v, nxt_v, nxt_seq))
            frontier = next_frontier
            length += 1
        return paths
