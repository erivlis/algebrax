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
# # NetworkX over Exotic Algebraic Carriers: $\mathrm{GF}(2^8)$, $\mathbb{C}$ & Dual Numbers
#
# ## Polymorphic Carriers Living Inside NetworkX Graphs
# Standard graph libraries assume edge weights are plain real floats (`float`). Because NetworkX stores arbitrary
# Python objects in node and edge attribute dicts — and AlgebraX parameterizes sparse matrices and exact solvers
# over any `Semiring[V]` or `Field[V]` — a single NetworkX graph can carry **polynomials in Galois fields, complex
# quantum/AC phasors, dual-number tangent jets, and lexicographic tropical derivatives**:
#
# 1. **Galois Field $\mathrm{GF}(2^8)$ Polynomials (`GaloisField`, `matrix.rank`, `matrix.solve`)**:
#    Execute Random Linear Network Coding (RLNC) on the classic Butterfly multicast `nx.DiGraph`, where nodes store
#    polynomial packets in $\mathbb{F}_2[x]/(x^8+x^4+x^3+x+1)$ and sinks recover both original messages exactly.
# 2. **Complex Numbers $\mathbb{C}$ (`StandardSemiring(complex)`, `StandardField(complex)`)**:
#    Simulate destructive quantum path interference on a Mach-Zehnder diamond `nx.DiGraph`, then solve steady-state
#    complex nodal voltages and phase angles on an AC Wheatstone impedance circuit `nx.Graph`.
# 3. **Dual Numbers $\mathbb{R}[\varepsilon]/(\varepsilon^2)$ (`ExpectationSemiring`)**:
#    Compute exact expected end-to-end latency across all paths of a stochastic microservice `nx.DiGraph` in one
#    algebraic pass, then perform forward-mode autodiff through multi-hop graph weights without PyTorch or JAX.
# 4. **Custom Tropical-Dual Semiring (`TropicalDualSemiring`, `verify_semiring_laws`)**:
#    Build a 25-line lexicographic min-plus tangent semiring, certify all 9 semiring axioms empirically, and track
#    parametric shortest-path sensitivity $\partial d^*(u, v) / \partial \theta$ across a routing phase transition.

# %%
from __future__ import annotations

import cmath
import math
from collections.abc import Callable, Mapping
from itertools import pairwise
from typing import Any

import networkx as nx

from algebrax.algebra import CommSemiring, GaloisField, KleeneAlgebra, Semiring, StandardField
from algebrax.converters import make_zero_predicate
from algebrax.matrix import dot, mat_vec, matrix_star, power, rank, solve
from algebrax.semiring import ExpectationSemiring, StandardSemiring
from algebrax.verification import verify_semiring_laws


def nx_to_sparse(
    graph: nx.Graph,
    *,
    weight: str | Callable[[Any, Any, Mapping[str, Any]], Any] = 'weight',
    semiring: Any | None = None,
) -> dict[Any, dict[Any, Any]]:
    """Project an attributed NetworkX graph into an AlgebraX sparse matrix."""
    structure = Semiring.normalize(semiring) if semiring is not None else None
    is_zero = make_zero_predicate(structure) if structure is not None else None

    mat: dict[Any, dict[Any, Any]] = {}
    for u, nbrs in graph.adj.items():
        row: dict[Any, Any] = {}
        for v, data in nbrs.items():
            val = weight(u, v, data) if callable(weight) else data[weight]
            if is_zero is not None and is_zero(val):
                continue
            row[v] = val
        if row:
            mat[u] = row
    return mat


def format_gf2_poly(poly: Mapping[int, int]) -> str:
    """Format an unboxed GF(2^m) polynomial dict {deg: coeff} as human-readable math."""
    if not poly:
        return '0'
    terms = []
    for deg in sorted(poly.keys(), reverse=True):
        if poly[deg] % 2 == 0:
            continue
        if deg == 0:
            terms.append('1')
        elif deg == 1:
            terms.append('x')
        else:
            terms.append(f'x^{deg}')
    return ' + '.join(terms) if terms else '0'


# %% [markdown]
# ## 1. Polynomials in NetworkX Nodes & Edges: Butterfly Network Coding over $\mathrm{GF}(2^8)$
#
# In the classic Ahlswede-Cai-Li-Yeung Butterfly network, source `S` holds two polynomial packets
# $m_1, m_2 \in \mathrm{GF}(2^8)$ (using the AES irreducible polynomial $P(x) = x^8 + x^4 + x^3 + x + 1$) and must
# multicast **both** packets simultaneously to sinks `T1` and `T2` across a shared bottleneck relay `C -> D`.
#
# * Plain packet forwarding cannot send both $m_1$ and $m_2$ over `C -> D` at once.
# * By storing $\mathrm{GF}(2^8)$ polynomials on NetworkX nodes and coding coefficients on edges, relay `C` transmits
#   a linear combination $c_{AC} m_1 + c_{BC} m_2 \pmod{P(x)}$ across `C -> D`, and **both** sinks invert their
#   exact $2 \times 2$ transfer matrices over `GaloisField` via `ax.matrix.solve(..., field=gf)`.

# %%
# AES Galois Field GF(2^8) = F_2[x] / (x^8 + x^4 + x^3 + x + 1)
gf256 = GaloisField(p=2, irreduc_poly=(1, 1, 0, 1, 1, 0, 0, 0, 1))

# Two source message polynomials living directly on NetworkX source nodes
m1 = {0: 1, 3: 1, 6: 1}  # x^6 + x^3 + 1
m2 = {1: 1, 2: 1, 5: 1}  # x^5 + x^2 + x

butterfly = nx.DiGraph()
butterfly.add_node('S1', packet=m1)
butterfly.add_node('S2', packet=m2)

# Each directed edge carries a GF(2^8) polynomial coding coefficient
gf_edges = [
    # Source feeds to left/right relays
    ('S1', 'A', {0: 1}),  # 1
    ('S2', 'B', {0: 1}),  # 1
    # Direct outer bypass links to sinks
    ('A', 'T1_in1', {1: 1, 0: 1}),  # x + 1
    ('B', 'T2_in1', {2: 1, 0: 1}),  # x^2 + 1
    # Shared bottleneck coding at C -> D
    ('A', 'C', {1: 1}),  # x
    ('B', 'C', {2: 1, 1: 1}),  # x^2 + x
    ('C', 'D', {3: 1, 0: 1}),  # x^3 + 1
    # Relay D fans out the coded packet to both sinks
    ('D', 'T1_in2', {0: 1}),  # 1
    ('D', 'T2_in2', {1: 1}),  # x
]
for u, v, poly_coeff in gf_edges:
    butterfly.add_edge(u, v, coeff=poly_coeff)

# Compute exact transfer matrix across the DAG over GF(2^8): M + M^2 + M^3 + M^4
# Store transposed edge matrix T[dst][src] so mat_vec(T, state) pushes packets forward!
step_mat = nx_to_sparse(butterfly.reverse(copy=False), weight='coeff', semiring=gf256)
step_2 = dot(step_mat, step_mat, semiring=gf256)
step_3 = dot(step_2, step_mat, semiring=gf256)
step_4 = dot(step_3, step_mat, semiring=gf256)

# Accumulate total transfer from sources (S1, S2) to all downstream receivers
transfer: dict[str, dict[str, dict[int, int]]] = {}
for layer in (step_mat, step_2, step_3, step_4):
    for dst, row in layer.items():
        for src, coeff in row.items():
            prev = transfer.setdefault(dst, {}).get(src, gf256.zero)
            transfer[dst][src] = gf256.add(prev, coeff)

# Source state vector extracted directly from NetworkX node attributes
source_vec = {n: butterfly.nodes[n]['packet'] for n in ('S1', 'S2')}

# Evaluate received coded polynomials at both sinks and decode exactly over GF(2^8)
print('=== 1. Butterfly Network Coding over GF(2^8) ===')
print(f'  Source S1 packet: {format_gf2_poly(m1)}')
print(f'  Source S2 packet: {format_gf2_poly(m2)}')

for sink_name, ports in (('T1', ('T1_in1', 'T1_in2')), ('T2', ('T2_in1', 'T2_in2'))):
    sink_matrix = {port: {src: transfer[port][src] for src in ('S1', 'S2') if src in transfer[port]} for port in ports}
    received = mat_vec(sink_matrix, source_vec, semiring=gf256)

    # Certify full rank over GF(2^8) and solve for exact original packets
    sink_rank = rank(sink_matrix, field=gf256)
    assert sink_rank == 2

    decoded = solve(sink_matrix, received, field=gf256)
    assert decoded['S1'] == m1
    assert decoded['S2'] == m2

    print(f'  Sink {sink_name}: rank={sink_rank}/2')
    print(f'    Received port 1: {format_gf2_poly(received[ports[0]])}')
    print(f'    Received port 2: {format_gf2_poly(received[ports[1]])}')
    print(f'    Decoded S1, S2 : ({format_gf2_poly(decoded["S1"])}) , ({format_gf2_poly(decoded["S2"])}) [EXACT]')

# %% [markdown]
# ## 2. Complex Numbers $\mathbb{C}$ on NetworkX: Quantum Interference & AC Impedance Circuits
#
# ### 2A. Mach-Zehnder Quantum Path Interference (`StandardSemiring(complex)`)
# On a diamond `nx.DiGraph` (`in -> upper -> out` and `in -> lower -> out`), each beam-splitter edge carries a
# complex transition amplitude. Sweeping the relative phase $\phi$ on the lower arm from $0$ to $\pi$ shifts
# `power(M, 2, semiring=StandardSemiring(complex))` continuously from constructive reinforcement ($P = 1.0$) to
# **perfect destructive cancellation** ($P = 0.0$).

# %%
c_ring = StandardSemiring(complex)
c_field = StandardField(complex)


def quantum_diamond_probability(phase_rad: float) -> tuple[complex, float]:
    """Build a Mach-Zehnder diamond nx.DiGraph with phase shift `phase_rad` and compute 2-step amplitude."""
    g = nx.DiGraph()
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    g.add_edge('in', 'upper', amp=complex(inv_sqrt2, 0.0))
    g.add_edge('upper', 'out', amp=complex(inv_sqrt2, 0.0))
    g.add_edge('in', 'lower', amp=complex(inv_sqrt2, 0.0))
    g.add_edge('lower', 'out', amp=inv_sqrt2 * cmath.exp(1j * phase_rad))

    mat = nx_to_sparse(g, weight='amp', semiring=c_ring)
    mat_2 = power(mat, 2, semiring=c_ring)
    amp_out = mat_2.get('in', {}).get('out', 0.0j)
    return amp_out, abs(amp_out) ** 2


print('\n=== 2A. Quantum Mach-Zehnder Interference on nx.DiGraph (C) ===')
for label, phi, expected_prob in (
    ('Constructive (phi = 0)', 0.0, 1.0),
    ('Quadrature   (phi = pi/2)', math.pi / 2.0, 0.5),
    ('Destructive  (phi = pi)', math.pi, 0.0),
):
    amp, prob = quantum_diamond_probability(phi)
    assert math.isclose(prob, expected_prob, abs_tol=1e-12)
    print(f'  {label}: amplitude = {amp.real:+.4f}{amp.imag:+.4f}j,  |A|^2 = {prob:.4f}')

# %% [markdown]
# ### 2B. AC Electrical Impedance Network (`StandardField(complex)`)
# Now we model a 4-node AC circuit as an undirected `nx.Graph` whose edges carry complex impedances
# $Z = R + j(\omega L - 1/(\omega C))$ in Ohms. From the NetworkX graph we assemble the complex nodal admittance
# matrix $Y$ (with `'GND'` grounded at $V_{\text{GND}} = 0$) and solve $Y V = I$ over `StandardField(complex)`.

# %%
ac_circuit = nx.Graph()
# Complex edge impedances Z (Ohms) for an RLC bridge network
ac_branches = [
    ('V1', 'V2', complex(10.0, 5.0)),  # R + jwL (inductive branch)
    ('V1', 'V3', complex(8.0, -4.0)),  # R - j/(wC) (capacitive branch)
    ('V2', 'V3', complex(6.0, 3.0)),  # Inductive bridge cross-link
    ('V2', 'GND', complex(12.0, 0.0)),  # Pure resistive load
    ('V3', 'GND', complex(5.0, -5.0)),  # RC load to ground
]
for u, v, z_val in ac_branches:
    ac_circuit.add_edge(u, v, impedance=z_val)

# Assemble nodal admittance matrix Y over non-ground nodes using Kirchhoff's Current Law
active_nodes = ['V1', 'V2', 'V3']
y_mat: dict[str, dict[str, complex]] = {n: {} for n in active_nodes}
for u, v, data in ac_circuit.edges(data=True):
    admittance = 1.0 / data['impedance']
    if u != 'GND':
        y_mat[u][u] = y_mat[u].get(u, 0.0j) + admittance
    if v != 'GND':
        y_mat[v][v] = y_mat[v].get(v, 0.0j) + admittance
    if u != 'GND' and v != 'GND':
        y_mat[u][v] = y_mat[u].get(v, 0.0j) - admittance
        y_mat[v][u] = y_mat[v].get(u, 0.0j) - admittance

# Inject 1.0 A AC source phasor (angle 0 deg) at node V1
current_inj = {'V1': complex(1.0, 0.0), 'V2': 0.0j, 'V3': 0.0j}
voltages = solve(y_mat, current_inj, field=c_field)

# Verify exact KCL residual Y * V == I
kcl_check = mat_vec(y_mat, voltages, semiring=c_ring)
for node in active_nodes:
    assert abs(kcl_check.get(node, 0.0j) - current_inj[node]) < 1e-12

# Project complex voltages immutably back onto a fresh NetworkX circuit copy
solved_circuit = ac_circuit.copy()
for node, v_phasor in voltages.items():
    solved_circuit.nodes[node]['voltage'] = v_phasor
    solved_circuit.nodes[node]['magnitude_V'] = abs(v_phasor)
    solved_circuit.nodes[node]['phase_deg'] = math.degrees(cmath.phase(v_phasor))

print('\n=== 2B. AC RLC Circuit Nodal Analysis on nx.Graph (C) ===')
for node in active_nodes:
    attrs = solved_circuit.nodes[node]
    print(f'  Node {node}: |V| = {attrs["magnitude_V"]:6.3f} V,  phase = {attrs["phase_deg"]:+7.2f} deg')

# %% [markdown]
# ## 3. Dual Numbers $\mathbb{R}[\varepsilon]/(\varepsilon^2)$ on NetworkX: Expectation & Graph Autodiff
#
# AlgebraX's built-in `ExpectationSemiring` (`DualNumberAlgebra`) uses hashable 2-tuples `(val, der)` with
# $(p_1, v_1) \otimes (p_2, v_2) = (p_1 p_2,\; p_1 v_2 + p_2 v_1)$ — algebraically isomorphic to
# $\mathbb{R}[\varepsilon]/(\varepsilon^2)$. On a NetworkX graph this single semiring gives us two distinct superpowers:
#
# 1. **Exact Expected Latency Across All Probabilistic Paths** (`(prob, prob * latency)` per edge), cross-checked
#    against explicit `nx.all_simple_paths` enumeration.
# 2. **Forward-Mode Autodiff Through Graph Powers** (`(w(theta), dw/dtheta)` per edge), computing the exact
#    analytical derivative $\partial (M^3)_{uv} / \partial \theta$ without PyTorch or JAX.

# %%
exp_semiring = ExpectationSemiring()

service_dag = nx.DiGraph()
# (u, v, branch_probability, stage_latency_ms)
service_edges = [
    ('Gateway', 'Cache', 0.70, 2.0),
    ('Gateway', 'Auth', 0.30, 8.0),
    ('Cache', 'Response', 0.80, 1.0),
    ('Cache', 'DB', 0.20, 15.0),
    ('Auth', 'DB', 0.60, 12.0),
    ('Auth', 'Replica', 0.40, 6.0),
    ('DB', 'Response', 1.00, 10.0),
    ('Replica', 'Response', 1.00, 4.0),
]
for u, v, p_branch, lat_ms in service_edges:
    service_dag.add_edge(u, v, prob=p_branch, latency=lat_ms)

# Project to ExpectationSemiring dual pairs (p, p * latency) and evaluate full closure
exp_mat = nx_to_sparse(
    service_dag,
    weight=lambda _u, _v, d: (d['prob'], d['prob'] * d['latency']),
    semiring=exp_semiring,
)
exp_closure = matrix_star(exp_mat, semiring=exp_semiring)
total_prob, expected_latency = exp_closure['Gateway']['Response']

# Oracle check via NetworkX explicit path enumeration
oracle_prob = 0.0
oracle_exp_lat = 0.0
for path in nx.all_simple_paths(service_dag, source='Gateway', target='Response'):
    p_path = 1.0
    l_path = 0.0
    for u, v in pairwise(path):
        p_path *= service_dag.edges[u, v]['prob']
        l_path += service_dag.edges[u, v]['latency']
    oracle_prob += p_path
    oracle_exp_lat += p_path * l_path

assert math.isclose(total_prob, 1.0, abs_tol=1e-12)
assert math.isclose(total_prob, oracle_prob, abs_tol=1e-12)
assert math.isclose(expected_latency / total_prob, oracle_exp_lat, abs_tol=1e-12)

print('\n=== 3A. Expected Path Latency via ExpectationSemiring (Dual Numbers) ===')
print(f'  Total completion probability: {total_prob:.4f}  (NetworkX oracle: {oracle_prob:.4f})')
print(f'  Exact expected latency E[L]:  {expected_latency:.4f} ms  (NetworkX oracle: {oracle_exp_lat:.4f} ms)')

# 3B: Forward-Mode Graph Autodiff on a Parameterized nx.DiGraph
# Edge weights depend smoothly on a congestion knob theta: w_AC(theta) = exp(-0.5 * theta), w_BC(theta) = theta^2
theta_0 = 1.5


def build_param_graph(theta: float) -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_edge('S', 'A', dual=(2.0 * theta, 2.0))
    g.add_edge('S', 'B', dual=(1.5, 0.0))
    g.add_edge('A', 'C', dual=(math.exp(-0.5 * theta), -0.5 * math.exp(-0.5 * theta)))
    g.add_edge('B', 'C', dual=(theta**2, 2.0 * theta))
    g.add_edge('C', 'T', dual=(3.0 + theta, 1.0))
    return g


dual_mat = nx_to_sparse(build_param_graph(theta_0), weight='dual', semiring=exp_semiring)
dual_3hop = power(dual_mat, 3, semiring=exp_semiring)
val_3hop, exact_d_dtheta = dual_3hop['S']['T']

# Central finite-difference verification against plain StandardSemiring(float)
eps = 1e-6
m_plus = nx_to_sparse(build_param_graph(theta_0 + eps), weight=lambda _u, _v, d: d['dual'][0])
m_minus = nx_to_sparse(build_param_graph(theta_0 - eps), weight=lambda _u, _v, d: d['dual'][0])
fd_d_dtheta = (power(m_plus, 3)['S']['T'] - power(m_minus, 3)['S']['T']) / (2.0 * eps)

assert math.isclose(exact_d_dtheta, fd_d_dtheta, rel_tol=1e-7)
print('\n=== 3B. Forward-Mode Autodiff Through 3-Hop nx.DiGraph ===')
print(f'  At theta = {theta_0}: (M^3)[S, T] = {val_3hop:.6f}')
print(f'  Exact dual derivative d/dtheta: {exact_d_dtheta:.6f}  (Finite-diff oracle: {fd_d_dtheta:.6f})')

# %% [markdown]
# ## 4. Custom Exotic Semiring: Lexicographic `TropicalDualSemiring` for Parametric Shortest Paths
#
# Can you differentiate a **shortest path** ($\min, +$) with respect to a traffic parameter $\theta$?
# Standard dual numbers have no total order, so `min` is undefined — **unless** we order dual pairs
# **lexicographically**:
# $$(a, b) \le_{\mathrm{lex}} (c, d) \iff a < c \;\text{ or }\; (a = c \text{ and } b \le d)$$
# with $(a, b) \otimes (c, d) = (a + c, b + d)$ and $\mathbb{0} = (+\infty, 0.0)$, $\mathbb{1} = (0.0, 0.0)$.
#
# This forms a genuine commutative Kleene semiring that computes **shortest-path distance AND its exact right-sided
# parametric derivative** $\lim_{\varepsilon \to 0^+} \frac{d^*(\theta + \varepsilon) - d^*(\theta)}{\varepsilon}$
# — automatically certified by AlgebraX's `verify_semiring_laws`!

# %%
_INF = float('inf')


class TropicalDualSemiring(
    Semiring[tuple[float, float]],
    CommSemiring[tuple[float, float]],
    KleeneAlgebra[tuple[float, float]],
):
    r"""Lexicographic Min-Plus Tangent Semiring for parametric shortest-path sensitivity.

    Algebraic Signature:
        $\langle (\mathbb{R} \times \mathbb{R}) \cup \{(+\infty, 0)\}, \min_{\mathrm{lex}}, +,
        (+\infty, 0), (0, 0) \rangle$

    Carrier:
        `tuple[float, float]` representing $(d, \partial d / \partial \theta)$.

    Operations:
        - Addition ($\oplus$): Lexicographic minimum $\min_{\mathrm{lex}}((a, b), (c, d))$.
        - Multiplication ($\otimes$): Componentwise addition $(a + c, b + d)$ with $(+\infty, 0)$ absorbing.
        - Zero Element ($\mathbb{0}$): `(float('inf'), 0.0)`.
        - One Element ($\mathbb{1}$): `(0.0, 0.0)`.

    Properties:
        Idempotent, Commutative, Path Semiring, Kleene Algebra on non-negative weights.

    Applications:
        Parametric shortest-path sensitivity analysis and routing phase-transition detection.
    """

    @property
    def zero(self) -> tuple[float, float]:
        return (_INF, 0.0)

    @property
    def one(self) -> tuple[float, float]:
        return (0.0, 0.0)

    def is_zero(self, a: tuple[float, float]) -> bool:
        return a[0] == _INF

    def add(self, a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        if a[0] == _INF:
            return b
        if b[0] == _INF:
            return a
        return a if a <= b else b

    def mul(self, a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        if a[0] == _INF or b[0] == _INF:
            return (_INF, 0.0)
        return (a[0] + b[0], a[1] + b[1])

    def star(self, a: tuple[float, float]) -> tuple[float, float]:
        if a[0] < 0.0 or (a[0] == 0.0 and a[1] < 0.0):
            return (float('-inf'), 0.0)
        return (0.0, 0.0)


# Empirically certify all 9 semiring axioms on our brand-new exotic semiring!
trop_dual = TropicalDualSemiring()
axiom_verdicts = verify_semiring_laws(
    trop_dual,
    samples=[(0.0, 0.0), (2.5, 1.0), (2.5, -0.5), (7.0, 3.0), (_INF, 0.0)],
)
assert all(axiom_verdicts.values())
print(f'\n=== 4. Custom TropicalDualSemiring Certified ({sum(axiom_verdicts.values())}/9 Axioms Passed) ===')


# Parametric NetworkX highway graph:
# Route 1 (Highway): S -> H -> T has latency (4 + 2*theta) + 2 = 6 + 2*theta  (slope +2.0)
# Route 2 (Bypass) : S -> B -> T has fixed latency 5 + 5 = 10.0               (slope  0.0)
# Phase transition occurs at theta = 2.0 where both paths cost 10.0!
def eval_parametric_route(theta: float) -> tuple[float, float]:
    road = nx.DiGraph()
    road.add_edge('S', 'H', cost_dual=(4.0 + 2.0 * theta, 2.0))
    road.add_edge('H', 'T', cost_dual=(2.0, 0.0))
    road.add_edge('S', 'B', cost_dual=(5.0, 0.0))
    road.add_edge('B', 'T', cost_dual=(5.0, 0.0))

    mat = nx_to_sparse(road, weight='cost_dual', semiring=trop_dual)
    closure = matrix_star(mat, semiring=trop_dual)
    return closure['S']['T']


for regime, theta_val, expected_cost, expected_slope in (
    ('Highway optimal  (theta = 1.0)', 1.0, 8.0, 2.0),
    ('Phase-tie kink   (theta = 2.0)', 2.0, 10.0, 0.0),
    ('Bypass optimal   (theta = 3.5)', 3.5, 10.0, 0.0),
):
    dist, d_dist = eval_parametric_route(theta_val)
    assert math.isclose(dist, expected_cost, abs_tol=1e-12)
    assert math.isclose(d_dist, expected_slope, abs_tol=1e-12)
    print(f'  {regime}: d*(S->T) = {dist:5.1f},  right-derivative dd*/dtheta = {d_dist:+.1f}')

print('\nAll four exotic-carrier NetworkX workflows verified!')
