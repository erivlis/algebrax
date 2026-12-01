---
title: Lattices, Partial Orders & Boolean Algebras
description: Join-semilattices, meet-semilattices, distributive and bounded lattices, and Boolean algebras over sparse sets and coordinate maps.
---

# Lattices, Partial Orders & Boolean Algebras (`algebrax.algebra` & `algebrax.lattice`)

## 1. The Practical Problem: Conflict-Free State Reconciliation

In distributed databases (CRDTs), static type checkers, and security access-control systems, nodes must merge concurrent state updates **without central coordination or locks**. If the merge operation is:
- **Associative**: $(a \vee b) \vee c = a \vee (b \vee c)$
- **Commutative**: $a \vee b = b \vee a$
- **Idempotent**: $a \vee a = a$ (duplicate messages have zero effect)

then the structure is a **Semilattice**, and replica convergence is mathematically guaranteed regardless of network packet reordering or duplication. When paired with a dual operation $\wedge$ satisfying the **Absorption Law** $a \wedge (a \vee b) = a$, it forms a **Lattice**.

---

## 2. The 30-Second Executable Snippet

```python
from algebrax import lattice
from algebrax.algebra import BooleanAlgebra

# 1. Sparse coordinate map lattice operations (vector clocks / fuzzy sets)
clock_a = {'node_1': 3, 'node_2': 1}
clock_b = {'node_1': 2, 'node_2': 5, 'node_3': 1}

# Least Upper Bound (join = elementwise max) & Greatest Lower Bound (meet = elementwise min)
merged_clock = lattice.join(clock_a, clock_b)
assert merged_clock == {'node_1': 3, 'node_2': 5, 'node_3': 1}
assert lattice.meet(clock_a, clock_b) == {'node_1': 2, 'node_2': 1}
```

---

## 3. Atomic Mixins & Protocol Contracts

Order-theoretic structures are composed from orthogonal operation mixins (`HasJoin`, `HasMeet`, `HasBounds`,
`HasComplement`, plus `HasImplication` and `HasOrthocomplement` for Heyting and orthomodular logics) and equational
**law witnesses** (`LawModular`, `LawDistributive`, `LawOrthomodular`, `LawComplete`):

| Named Protocol | Mixin Composition | Algebraic Signature | Defining Axioms |
|:---------------|:------------------|:--------------------|:----------------|
| `JoinSemilattice[V]` | `(HasJoin[V], Protocol)` | $\langle V, \vee \rangle$ | Associative, commutative, idempotent $\vee$ |
| `MeetSemilattice[V]` | `(HasMeet[V], Protocol)` | $\langle V, \wedge \rangle$ | Associative, commutative, idempotent $\wedge$ |
| `Lattice[V]` | `(HasJoin[V], HasMeet[V], Protocol)` | $\langle V, \vee, \wedge \rangle$ | Absorption: $a \wedge (a \vee b) = a, \ a \vee (a \wedge b) = a$ |
| `ModularLattice[V]` | `(HasJoin[V], HasMeet[V], LawModular, Protocol)` | $\langle V, \vee, \wedge \rangle$ | $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$ |
| `DistributiveLattice[V]` | `(HasJoin[V], HasMeet[V], LawModular, LawDistributive, Protocol)` | $\langle V, \vee, \wedge \rangle$ | $a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$ |
| `BoundedLattice[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], Protocol)` | $\langle V, \vee, \wedge, \bot, \top \rangle$ | Identity bounds: $a \vee \bot = a, \ a \wedge \top = a$ |
| `CompleteLattice[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], LawComplete, Protocol)` | $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$ | Every subset has a supremum and infimum (`join_all`, `meet_all`) |
| `BooleanAlgebra[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], HasComplement[V], LawModular, LawDistributive, Protocol)` | $\langle V, \vee, \wedge, \bot, \top, \neg \rangle$ | Complements: $a \vee \neg a = \top, \ a \wedge \neg a = \bot$ |

### Power-Set Boolean Algebra Over Native `frozenset`

Operations (`join`, `meet`, ...) alone cannot prove an equational law, so `ModularLattice`, `DistributiveLattice`, and
`BooleanAlgebra` also require **law witnesses** (`LawModular`, `LawDistributive`). Declaring a witness is a promise
that the structure obeys the law; it is what stops the non-modular pentagon $N_5$ from passing as a distributive
lattice at runtime.

```python
from algebrax.algebra import BooleanAlgebra, LawDistributive, LawModular


class PowerSetAlgebra(LawModular, LawDistributive):
    """Boolean algebra over subsets of a finite universe U."""

    def __init__(self, universe: frozenset[int]) -> None:
        self.universe = universe

    @property
    def bot(self) -> frozenset[int]:
        return frozenset()

    @property
    def top(self) -> frozenset[int]:
        return self.universe

    def join(self, a: frozenset[int], b: frozenset[int]) -> frozenset[int]:
        return a | b

    def meet(self, a: frozenset[int], b: frozenset[int]) -> frozenset[int]:
        return a & b

    def complement(self, a: frozenset[int]) -> frozenset[int]:
        return self.universe - a


ba = PowerSetAlgebra(frozenset({1, 2, 3}))
assert isinstance(ba, BooleanAlgebra)
```

### Sparse Mapping Lattice Functions (`algebrax.lattice`)

- **`lattice.join(a, b)`**: Pointwise supremum $\max(a_k, b_k)$ across the union of keys. Missing keys default to
  $-\infty$ so negative entries are preserved rather than clamped to `0` (`join({'a': -5.0}, {}) == {'a': -5.0}`).
- **`lattice.meet(a, b)`**: Pointwise infimum $\min(a_k, b_k)$ across the intersection of keys.
- **`lattice.difference(a, b)`**: Relative complement keeping keys in `a` diminished by `b`.
- **`lattice.symmetric_difference(a, b)`**: Absolute difference $|a_k - b_k|$ across keys.
- **`lattice.product(a, b)`**, **`lattice.geometric_mean(a, b)`**, **`lattice.harmonic_mean(a, b)`**:
  - When `default == 0`, these operations scan only the **key intersection** (`a.keys() & b.keys()`), omitting disjoint
    zero-annihilated keys in $O(\min(|a|, |b|))$ time.
  - `geometric_mean` raises `ValueError` on opposite-sign pairs ($a_k b_k < 0$).
  - `harmonic_mean` raises `ValueError` on cancelling non-zero pairs ($a_k + b_k = 0$, e.g., `1` and `-1`).
- **`lattice.combine(a, b, op)`**: Generalized pointwise binary operation over sparse dictionaries.

---

## 4. Finite Posets & Lattices (`FinitePoset`, `FiniteLattice`)

Beyond protocols, `algebrax.lattice` ships immutable, bitmask-backed finite order structures with zero extra
dependencies. A `FinitePoset` answers `leq(a, b)` in $O(1)$; a `FiniteLattice` adds `join`, `meet`, bounds, and
constructive diagnostics.

```python
from algebrax.lattice import (
    FinitePoset,
    dedekind_macneille,
    diamond_m3,
    divisor_lattice,
    pentagon_n5,
    power_set_lattice,
)

# Forbidden-sublattice witnesses: failure returns the exact 5-element counterexample (o, a, b, c, i)
n5 = pentagon_n5()
assert n5.find_n5_witness() == ('0', 'a', 'b', 'c', '1')
assert not n5.is_modular()

m3 = diamond_m3()
assert m3.is_modular()  # M_3 is modular ...
assert not m3.is_distributive()  # ... but not distributive
assert m3.find_m3_witness() is not None

# Divisors of 12 form a distributive lattice; Birkhoff duality recovers its poset of join-irreducibles
d12 = divisor_lattice(12)
assert d12.is_distributive()
assert d12.join_irreducibles() == (2, 3, 4)
birkhoff_poset = d12.birkhoff_dual()  # FinitePoset on J(L) with L = O(J(L))

# Canonical families
assert len(power_set_lattice([1, 2, 3])) == 8

# Dedekind-MacNeille completion embeds any poset into its smallest complete lattice
crown = FinitePoset.from_covers(
    ('a1', 'a2', 'b1', 'b2'),
    (('a1', 'b1'), ('a1', 'b2'), ('a2', 'b1'), ('a2', 'b2')),
)
assert len(dedekind_macneille(crown)) == 7
```

### Subgroup & Subspace Lattices

```python
from algebrax.group import symmetric_group
from algebrax.lattice import subgroup_lattice, subspace_lattice_fq

sub_s3 = subgroup_lattice(symmetric_group(3))  # 6 subgroups: 1, three C_2, C_3, S_3
assert sub_s3.is_modular()
assert not sub_s3.is_distributive()

lines_and_planes = subspace_lattice_fq(2, 2)  # subspaces of F_2^2: {0}, 3 lines, whole plane
assert len(lines_and_planes) == 5
```

Guardrails (`max_elements`) prevent accidental combinatorial explosions in `subgroup_lattice`, `partition_lattice`,
and `subspace_lattice_fq`.

### Rota Zeta & Möbius Transforms

Every `FinitePoset` carries its incidence-algebra substrate: the zeta matrix $\zeta$, its inverse the Möbius matrix
$\mu$, and the transforms they induce on signals indexed by poset elements.

```python
poset = FinitePoset.from_covers(('a', 'b', 'c', 'd'), (('a', 'b'), ('a', 'c'), ('b', 'd'), ('c', 'd')))
assert poset.mobius('a', 'd') == 1

signal = {'a': 1, 'b': 2, 'c': 3, 'd': 4}
cumulative = poset.zeta_transform(signal)  # sums over lower sets
assert cumulative == {'a': 1, 'b': 3, 'c': 4, 'd': 10}
assert poset.mobius_transform(cumulative) == signal  # inclusion-exclusion recovers the signal
```

---

## 5. Galois Connections, Tarski Fixed Points & Formal Concept Analysis

### Monotone & Antitone Galois Connections (`GaloisConnection`)

A **monotone Galois connection** (order-theoretic adjunction $f \dashv g$) between finite posets $P$ and $Q$ is a pair
of maps $f: P \to Q$ (`lower`) and $g: Q \to P$ (`upper`) satisfying

$$
f(a) \le_Q b \iff a \le_P g(b) \quad \text{for all } a \in P,\; b \in Q.
$$

An **antitone polarity** ($a \le_P r(b) \iff b \le_Q l(a)$) is constructed directly via `GaloisConnection.antitone(...)`
as a monotone adjunction $P \rightleftarrows Q^{\mathrm{op}}$. Every valid connection induces a **Moore closure
operator** $c = g \circ f$ (`ClosureOperator`) on $P$ and a dual **interior/kernel operator** $k = f \circ g$
(`InteriorOperator`) on $Q$, whose fixed-point sets form isomorphic complete lattices.

```python
from algebrax.lattice import ClosureOperator, GaloisConnection, InteriorOperator, chain_lattice

# Ceiling-half / double adjunction on finite chains: ceil(n / 2) <= m  <=>  n <= 2m
c7 = chain_lattice(7)  # 0..6
c4 = chain_lattice(4)  # 0..3
conn = GaloisConnection(c7, c4, lower=lambda n: (n + 1) // 2, upper=lambda m: 2 * m)

assert conn.is_valid()
assert conn.is_galois_insertion()  # f(g(m)) == m for all m in C_4
assert conn.dual().dual() == conn

# Induced closure c = g o f rounds odd elements up to the next even element
c_op = conn.closure_operator()
assert isinstance(c_op, ClosureOperator)
assert c_op.closed_elements() == (0, 2, 4, 6)
assert len(c_op.closed_lattice()) == 4

# Dual interior operator k = f o g on target C_4 (identity for a Galois insertion)
k_op = conn.interior_operator()
assert isinstance(k_op, InteriorOperator)
assert k_op.open_elements() == (0, 1, 2, 3)

# Antitone polarity via complementation on a Boolean power set
b2 = power_set_lattice(('a', 'b'))
polarity = GaloisConnection.antitone(b2, b2, left=lambda s: b2.top - s, right=lambda s: b2.top - s)
assert polarity.is_valid()
```

### Knaster–Tarski Fixed-Point Lattices (`tarski_fixpoints`)

By the **Knaster–Tarski theorem**, the fixed points $\{x \in L \mid f(x) = x\}$ of any monotone endomorphism
$f: L \to L$ on a complete lattice form a complete lattice of their own (not necessarily a sublattice of $L$, though
ordered by $L$'s partial order).

```python
from algebrax.lattice import greatest_fixpoint, least_fixpoint, tarski_fixpoints

# Double negation ~~ on the 3-element chain C_3 = {0 < 1 < 2} extracts its Boolean skeleton {0, 2}
c3 = chain_lattice(3)
double_neg = lambda x: 0 if x == 0 else 2

skeleton = tarski_fixpoints(c3, double_neg)
assert skeleton.elements == (0, 2)
assert least_fixpoint(c3, double_neg) == 0
assert greatest_fixpoint(c3, double_neg) == 2

# Monotone projection d -> lcm(d, 2) on the divisor lattice D_12
even_divisors = tarski_fixpoints(d12, lambda d: d12.join(d, 2))
assert set(even_divisors.elements) == {2, 4, 6, 12}
```

### Formal Concept Analysis (`FormalContext`)

A **formal context** $\mathbb{K} = (G, M, I)$ relates objects $G$ to binary attributes $M$ via packed integer bitmasks.
`FormalContext` implements Ganter's **NextClosure** algorithm to enumerate all **formal concepts** $(A, B)$ with
$A' = B$ and $B' = A$, assemble the concept lattice, and extract the minimal canonical **Duquenne–Guigues** implication
basis $P \Rightarrow Q$.

```python
import algebrax.registry as reg
from algebrax.lattice import FormalContext

ctx = FormalContext(
    objects=('Monoid', 'Group', 'AbelianGroup', 'Ring', 'CommRing', 'Field'),
    attributes=('assoc', 'comm', 'one', 'inv', 'zero', 'neg'),
    incidence={
        'Monoid': {'assoc', 'one'},
        'Group': {'assoc', 'one', 'inv'},
        'AbelianGroup': {'assoc', 'comm', 'one', 'inv'},
        'Ring': {'assoc', 'one', 'zero', 'neg'},
        'CommRing': {'assoc', 'comm', 'one', 'zero', 'neg'},
        'Field': {'assoc', 'comm', 'one', 'inv', 'zero', 'neg'},
    },
)

assert ctx.extent(['inv', 'zero']) == frozenset({'Field'})
assert ctx.closure(['neg']) == frozenset({'assoc', 'one', 'zero', 'neg'})

concept_lat = ctx.concept_lattice()
assert len(concept_lat) == len(ctx.concepts())

dg_basis = ctx.duquenne_guigues_basis()
assert any(imp.premise == frozenset() and imp.conclusion == frozenset({'assoc', 'one'}) for imp in dg_basis)

# Self-introspect AlgebraX's live algebraic structure registry directly
combined = {**reg.catalog(domain='arithmetic'), **reg.catalog(domain='algebraic')}
reg_ctx = FormalContext.from_registry(combined, include_protocols=True, include_laws=True)
assert {'CommRing', 'DivisionRing', 'LawCommutative'} <= reg_ctx.closure(['Field'])
```

Guardrails (`max_concepts`, `max_implications`, `max_elements`) bound exponential worst-case blowups on pathological
incidence tables.

---

## 6. Falsifiability: Law Verification & Counterexamples

```python
from algebrax.verification import (
    verify_boolean_algebra_laws,
    verify_distributive_laws,
    verify_duquenne_guigues_basis,
    verify_galois_connection,
    verify_rota_mobius_inversion,
    verify_tarski_fixpoints,
)

samples = [
    frozenset(),
    frozenset({1}),
    frozenset({1, 2}),
    frozenset({1, 2, 3}),
]
audit = verify_boolean_algebra_laws(ba, samples)
assert all(audit.values())

# Finite lattices, posets, adjunctions, fixed points, and FCA bases are audited exhaustively
assert all(verify_distributive_laws(d12).values())
assert all(verify_rota_mobius_inversion(poset).values())
assert all(verify_galois_connection(conn).values())
assert all(verify_tarski_fixpoints(c3, double_neg).values())
assert all(verify_duquenne_guigues_basis(ctx, dg_basis).values())

# Counterexample: Standard (+, *) fails the Lattice Absorption Law a ∧ (a ∨ b) = a
# 2 * (2 + 3) = 10 != 2!
assert 2 * (2 + 3) != 2
```

From the command line, `python -m algebrax catalog --domain lattice` lists the registered lattice structures, and
`python -m algebrax verify FiniteLattice` runs every applicable axiom check.

---

## 7. Frontier Horizons & Cross-Domain Bridges

- **Distributive Lattices $\to$ Semirings**: Every bounded distributive lattice $\langle V, \vee, \wedge, \bot, \top \rangle$ is simultaneously an idempotent commutative semiring where $\oplus = \vee, \ \otimes = \wedge, \ \mathbf{0} = \bot, \ \mathbf{1} = \top$ (e.g., `BooleanSemiring` and `BottleneckSemiring`).
- **Poset Sheaves**: A [Cellular Sheaf](../topology/sheaf.md) assigns vector spaces to the face poset (a graded lattice) of a simplicial complex.
- **Groups $\to$ Lattices**: `subgroup_lattice` projects any `FiniteGroup` onto its lattice of subgroups $\operatorname{Sub}(G)$; `subspace_lattice_fq` does the same for vector spaces over $\mathbb{F}_p$.
- **Order Ideals $\leftrightarrow$ Distributive Lattices**: `FinitePoset.order_ideal_lattice()` and `FiniteLattice.birkhoff_dual()` are mutually inverse (Birkhoff's representation theorem).
- **Galois Adjunctions & Self-Introspection**: `FormalContext.from_registry()` feeds AlgebraX's live algebraic catalog into bitmask NextClosure to mine canonical protocol and law implications automatically, while `GaloisConnection` and `tarski_fixpoints` provide the adjunction and fixed-point substrate for non-classical logics and abstract interpretation.
