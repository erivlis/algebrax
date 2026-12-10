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
**law witnesses** (`LawModular`, `LawDistributive`, `LawComplemented`, `LawOrthomodular`, `LawComplete`):

| Named Protocol | Mixin Composition | Algebraic Signature | Defining Axioms |
|:---------------|:------------------|:--------------------|:----------------|
| `JoinSemilattice[V]` | `(HasJoin[V], Protocol)` | $\langle V, \vee \rangle$ | Associative, commutative, idempotent $\vee$ |
| `MeetSemilattice[V]` | `(HasMeet[V], Protocol)` | $\langle V, \wedge \rangle$ | Associative, commutative, idempotent $\wedge$ |
| `Lattice[V]` | `(HasJoin[V], HasMeet[V], Protocol)` | $\langle V, \vee, \wedge \rangle$ | Absorption: $a \wedge (a \vee b) = a, \ a \vee (a \wedge b) = a$ |
| `ModularLattice[V]` | `(HasJoin[V], HasMeet[V], LawModular, Protocol)` | $\langle V, \vee, \wedge \rangle$ | $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$ |
| `DistributiveLattice[V]` | `(HasJoin[V], HasMeet[V], LawModular, LawDistributive, Protocol)` | $\langle V, \vee, \wedge \rangle$ | $a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$ |
| `BoundedLattice[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], Protocol)` | $\langle V, \vee, \wedge, \bot, \top \rangle$ | Identity bounds: $a \vee \bot = a, \ a \wedge \top = a$ |
| `CompleteLattice[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], LawComplete, Protocol)` | $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$ | Every subset has a supremum and infimum (`join_all`, `meet_all`) |
| `BooleanAlgebra[V]` | `(HasJoin[V], HasMeet[V], HasBounds[V], HasComplement[V], LawModular, LawDistributive, LawComplemented, Protocol)` | $\langle V, \vee, \wedge, \bot, \top, \neg \rangle$ | Complements: $a \vee \neg a = \top, \ a \wedge \neg a = \bot$ |

### Power-Set Boolean Algebra Over Native `frozenset`

Operations (`join`, `meet`, ...) alone cannot prove an equational law, so `ModularLattice`, `DistributiveLattice`, and
`BooleanAlgebra` also require **law witnesses** (`LawModular`, `LawDistributive`, `LawComplemented`). Declaring a
witness is a promise that the structure obeys the law; it is what stops the non-modular pentagon $N_5$ from passing as
a distributive lattice, or an MV-chain from passing as a Boolean algebra, at runtime.

```python
from algebrax.algebra import BooleanAlgebra, LawComplemented, LawDistributive, LawModular


class PowerSetAlgebra(LawModular, LawDistributive, LawComplemented):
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

### Rota Zeta, Möbius Transforms & Lattice Convolutions

Every `FinitePoset` carries its incidence-algebra substrate: the zeta matrix $\zeta$, its inverse the Möbius matrix
$\mu$, and the transforms they induce on signals indexed by poset elements. On any `FiniteLattice`, `join_convolve`
and `meet_convolve` turn lattice convolution into pointwise multiplication in the zeta domain (e.g., exact LCM and GCD
convolution on `divisor_lattice(n)`):

```python
poset = FinitePoset.from_covers(('a', 'b', 'c', 'd'), (('a', 'b'), ('a', 'c'), ('b', 'd'), ('c', 'd')))
assert poset.mobius('a', 'd') == 1

signal = {'a': 1, 'b': 2, 'c': 3, 'd': 4}
cumulative = poset.zeta_transform(signal)  # sums over lower sets
assert cumulative == {'a': 1, 'b': 3, 'c': 4, 'd': 10}
assert poset.mobius_transform(cumulative) == signal  # inclusion-exclusion recovers the signal

# Exact LCM (join) and GCD (meet) convolutions on divisor_lattice(12)
f = {2: 3, 3: 5}
g = {2: 2, 4: 7}
assert d12.join_convolve(f, g) == {2: 6, 4: 21, 6: 10, 12: 35}
assert d12.meet_convolve(f, g) == {1: 45, 2: 27}
```

!!! tip "Fast $O(n 2^n)$ Boolean-Lattice Transforms (`algebrax.harmonic`)"
    For large Boolean power-set lattices $2^{[n]}$ indexed by integer bitmasks `0 .. 2**n - 1`, use the specialized
    Sum-over-Subsets (SOS) bitmask engine in [`algebrax.harmonic`](../harmonic/spectral.md)
    (`fast_zeta_transform`, `fast_mobius_transform`, `lattice_join_convolve`, `lattice_meet_convolve`), which runs in
    $O(n 2^n)$ time instead of constructing the $2^n \times 2^n$ incidence matrix.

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

## 6. Non-Classical, Substructural & Quantum Logics

Classical Boolean logic is a single corner of the lattice hierarchy. Dropping excluded middle ($a \vee \neg a = \top$),
idempotent conjunction ($a \odot a = a$), or distributivity yields four foundational non-classical algebraic logics,
each backed by a flat `@runtime_checkable` protocol and exact zero-dependency concrete implementations:

| Logic Family | Protocol | Concrete Structure(s) | Key Dropped Classical Axiom | Canonical Landmark |
| :--- | :--- | :--- | :--- | :--- |
| **Intuitionistic / Pointless Topology** | `HeytingAlgebra` | `FiniteHeytingAlgebra`, `alexandroff_locale` | Excluded middle $a \vee \neg a = \top$ | $H_3$ (`heyting_chain(3)`) |
| **Many-Valued (Łukasiewicz)** | `MVAlgebra` | `LukasiewiczMVAlgebra` (`float`, `Fraction`, $\text{Ł}_n$) | Idempotence $a \odot a = a$ | $\text{Ł}_3$ (`steps=3`) & $[0, 1]$ |
| **Orthologic vs. Quantum Logic** | `Ortholattice`, `OrthomodularLattice` | `FiniteOrtholattice`, `FiniteOrthomodularLattice` | Distributivity (replaced by orthomodular law) | $O_6$ (`benzene_o6`) vs. $MO_2$ (`chinese_lantern_mo(2)`) |
| **Substructural Logic** | `ResiduatedLattice` | `FiniteResiduatedLattice` | Distributivity & $\cdot = \wedge$ | $RL_6 = N_5 \oplus 1$ (`rl6_n5_plus_1`) |

### Intuitionistic Heyting Algebras & Alexandroff Locales

Every finite distributive lattice canonically determines a unique relative pseudo-complement
$a \to b = \bigvee \{ x \mid a \wedge x \le b \}$. Taking the down-sets $\mathcal{O}(P)$ of any finite poset yields
its finite Alexandroff open-set locale, while the Knaster–Tarski fixed points of $\neg\neg$ recover the classical
Boolean skeleton (Glivenko's theorem):

```python
from algebrax.lattice import (
    FiniteHeytingAlgebra,
    FinitePoset,
    HeytingAlgebra,
    alexandroff_locale,
    heyting_chain,
)

# H_3 = {0 < 1 < 2}: minimal non-Boolean Heyting algebra (excluded middle fails at 1)
h3 = heyting_chain(3)
assert isinstance(h3, HeytingAlgebra)
assert not h3.is_boolean()
assert h3.implies(1, 0) == 0
assert h3.join(1, h3.pseudo_complement(1)) == 1  # != 2

# Glivenko's theorem: regular elements {a | ~~a == a} form a Boolean lattice
skeleton = h3.boolean_skeleton()
assert set(skeleton.elements) == {0, 2}
assert h3.residuation_connection(1).lower(2) == 1

# Alexandroff open-set locale O(P) of the 2-chain poset (0 < 1)
loc = alexandroff_locale(FinitePoset.from_covers(('u', 'v'), (('u', 'v'),)))
assert len(loc) == 3
assert loc.double_negation(frozenset({'u'})) == frozenset({'u', 'v'})
```

### Łukasiewicz MV-Algebras & Exact Rational / Discrete Chains

`LukasiewiczMVAlgebra` bridges `algebrax.semiring.logic.LukasiewiczSemiring` into a full Chang MV-algebra supporting
continuous `float` $[0, 1]$, exact `Fraction` rationals, and discrete finite chains $\text{Ł}_n = \{k/n : 0 \le k \le n\}$:

```python
from fractions import Fraction
from algebrax.lattice import LukasiewiczMVAlgebra, MVAlgebra
from algebrax.semiring import LukasiewiczSemiring

mv_float = LukasiewiczMVAlgebra.from_semiring(LukasiewiczSemiring())
assert isinstance(mv_float, MVAlgebra)
assert abs(mv_float.mul(0.7, 0.6) - 0.3) < 1e-12
assert abs(mv_float.implies(0.7, 0.4) - 0.7) < 1e-12

# Exact finite chain L_3 = {0, 1/3, 2/3, 1} with zero floating-point drift
l3 = LukasiewiczMVAlgebra(steps=3)
assert len(l3) == 4 and Fraction(1, 3) in l3
assert l3.mul(Fraction(2, 3), Fraction(2, 3)) == Fraction(1, 3)
assert l3.implies(Fraction(2, 3), Fraction(1, 3)) == Fraction(2, 3)
# Wajsberg axiom: (a -> b) -> b == a v b
assert l3.implies(l3.implies(Fraction(1, 3), Fraction(2, 3)), Fraction(2, 3)) == Fraction(2, 3)
```

### Quantum Logic ($O_6$ Falsification vs. Spin-$\frac{1}{2}$ $MO_2$) & Residuated Lattices

Birkhoff–von Neumann quantum logic replaces distributivity with the **orthomodular law**
($a \le b \implies b = a \vee (a^\perp \wedge b)$). `benzene_o6()` constructs the minimal non-orthomodular
ortholattice with its constructive witness `('a', 'b', 'a')`, whereas `chinese_lantern_mo(2, axis_names=('x', 'z'))`
models two incompatible spin-$\frac{1}{2}$ measurement axes with symmetric Foulis–Holland compatibility and Sasaki
projections $\varphi_a(b) = a \wedge (a^\perp \vee b)$ adjoint to the Sasaki hook $a \to_S b = a^\perp \vee (a \wedge b)$.
Finally, `rl6_n5_plus_1()` constructs $RL_6 = N_5 \oplus 1$, the minimal non-distributive integral commutative
residuated lattice:

```python
from algebrax.lattice import (
    Ortholattice,
    OrthomodularLattice,
    ResiduatedLattice,
    benzene_o6,
    chinese_lantern_mo,
    rl6_n5_plus_1,
)

# Benzene O_6: Ortholattice, NOT OrthomodularLattice
o6 = benzene_o6()
assert isinstance(o6, Ortholattice)
assert not isinstance(o6, OrthomodularLattice)
assert o6.find_o6_witness() == ('a', 'b', 'a')

# Spin-1/2 MO_2: certified OrthomodularLattice with non-commuting X and Z observables
mo2 = chinese_lantern_mo(2, axis_names=('x', 'z'))
assert isinstance(mo2, OrthomodularLattice)
assert mo2.commutes('x+', 'x-') is True
assert mo2.commutes('x+', 'z+') is False
assert mo2.sasaki_projection('x+', 'z+') == 'x+'
assert mo2.sasaki_hook('x+', 'z+') == 'x-'
assert mo2.sasaki_connection('x+').upper('z+') == 'x-'

# Minimal non-distributive integral commutative residuated lattice RL_6 = N_5 + 1
rl6 = rl6_n5_plus_1()
assert isinstance(rl6, ResiduatedLattice)
assert rl6.is_integral() and rl6.is_commutative_monoid()
assert not rl6.lattice.is_distributive()
assert rl6.ldiv('b', 'a') == 'm'
assert rl6.left_residuation_connection('b').upper('a') == 'm'
```

---

## 7. Matroids, Geometric Lattices & Tutte Polynomials (`FiniteMatroid`)

A **finite matroid** $M = (E, r)$ abstracts linear independence and graphic acyclicity through a submodular rank
function $r: 2^E \to \mathbb{Z}_{\ge 0}$. By the **Whitney–Rota cryptomorphism**, the lattice of flats
$\mathcal{L}(M) = \{ F \subseteq E \mid \mathrm{cl}(F) = F \}$ of any finite matroid is a **geometric lattice**
(atomistic and upper semimodular), and `matroid_from_geometric_lattice(L)` recovers the unique simple matroid on the
atoms of any geometric lattice $L$.

### Graphic Matroid $M(K_4)$: Rota Möbius Chromatic Polynomial & Cayley's Spanning Trees

For a loopless matroid, Rota Möbius inversion on $\mathcal{L}(M)$ directly computes the **characteristic polynomial**
$\chi_M(t) = \sum_{F \in \mathcal{L}(M)} \mu(\bot, F)\, t^{r(M) - r(F)}$, which equals the Tutte specialization
$(-1)^{r(M)} T_M(1 - t, 0)$ (and gives the chromatic polynomial $P_G(t) = t^{c(G)} \chi_{M(G)}(t)$):

```python
from fractions import Fraction
from algebrax.lattice import (
    FiniteMatroid,
    graphic_matroid,
    matroid_from_geometric_lattice,
    partition_lattice,
)

# Complete graph K_4 (6 edges, 4 vertices)
k4_edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
m_k4 = graphic_matroid(k4_edges)
assert m_k4.rank() == 3

# Flat lattice L(M(K_4)) is isomorphic to the partition lattice Pi_4 (Bell number B_4 = 15)
flats_k4 = m_k4.flat_lattice()
assert len(flats_k4) == 15
assert flats_k4.is_geometric()

# Rota Mobius characteristic polynomial: chi_{K_4}(t) = (t - 1)(t - 2)(t - 3)
assert m_k4.characteristic_polynomial() == {3: 1, 2: -6, 1: 11, 0: -6}

# Bivariate Tutte polynomial T_{K_4}(x, y) as an unboxed sparse dict
tutte_k4 = m_k4.tutte_polynomial()
assert m_k4.evaluate_tutte(1, 1) == 16  # Cayley's formula: 4^(4-2) = 16 spanning trees
assert m_k4.evaluate_tutte(2, 1) == 38  # 38 spanning forests
assert m_k4.evaluate_tutte(Fraction(1, 2), Fraction(1, 2)) == Fraction(19, 4)

# Whitney-Rota inverse: Pi_4 recovers a simple matroid isomorphic to M(K_4)
m_from_pi4 = matroid_from_geometric_lattice(partition_lattice(4))
assert m_from_pi4.tutte_polynomial() == tutte_k4
```

### Fano ($F_7$) vs. Non-Fano ($F_7^-$): Characteristic-2 Representability Split

`linear_matroid` delegates exact column-rank computation directly to `algebrax.matrix.eliminate.rank` over any
`Field[V]` (`ModularField`, `GaloisField`, `StandardField(Fraction)`). Evaluating the **exact same 7 binary
$\{0, 1\}$-columns** over `ModularField(2)` vs. `ModularField(3)` separates the Fano matroid $F_7$ (modular flat
lattice $\cong \operatorname{Sub}(\mathbb{F}_2^3)$, 28 bases) from the non-Fano matroid $F_7^-$ (non-modular flat
lattice, 29 bases, where $\{3, 4, 5\}$ has determinant $-2 \equiv 1 \pmod 3$):

```python
from algebrax.algebra import ModularField, StandardField
from algebrax.lattice import fano_matroid, linear_matroid, non_fano_matroid

f7 = fano_matroid()          # 7 nonzero vectors of F_2^3 over ModularField(2)
f7_minus = non_fano_matroid()  # Same 7 columns over ModularField(3)

assert len(f7.bases()) == 28 and not f7.is_independent([3, 4, 5])
assert len(f7_minus.bases()) == 29 and f7_minus.is_independent([3, 4, 5])

assert f7.flat_lattice().is_modular()        # 16 flats, modular geometric lattice
assert not f7_minus.flat_lattice().is_modular()  # 18 flats, geometric yet non-modular

assert f7.characteristic_polynomial() == {3: 1, 2: -7, 1: 14, 0: -8}        # (t-1)(t-2)(t-4)
assert f7_minus.characteristic_polynomial() == {3: 1, 2: -7, 1: 15, 0: -9}  # (t-1)(t-3)^2

# Also works over Q via StandardField(Fraction) -> reproduces F_7^- (char 0 != 2)
cols_q = [
    {0: Fraction(1)}, {1: Fraction(1)}, {2: Fraction(1)},
    {0: Fraction(1), 1: Fraction(1)}, {0: Fraction(1), 2: Fraction(1)},
    {1: Fraction(1), 2: Fraction(1)}, {0: Fraction(1), 1: Fraction(1), 2: Fraction(1)},
]
assert linear_matroid(cols_q, StandardField(Fraction)).bases() == f7_minus.bases()
```

---

## 8. Quantales, Scott Domains & Subtraction-Free Non-Associative Algebras

Complete lattices equipped with a join-preserving product unify order theory with Kleene algebras, action algebras,
non-associative algebras, Hopf bialgebras, and derivations—all **without additive inverses (`HasNeg`)**.

| Named Protocol | Distinguishing Mixins & Witnesses | Algebraic Signature | Defining Property |
|:---------------|:----------------------------------|:--------------------|:------------------|
| `Quantale[V]` | `HasJoin`, `HasMeet`, `HasBounds`, `HasMul`, `HasResiduals`, `LawComplete`, `LawAssociative` | $\langle Q, \bigvee, \cdot, \backslash, / \rangle$ | Original (Mulvey/Rosenthal) quantale: complete lattice with associative, bilaterally join-preserving product and exact Galois residuals; **no unit required** |
| `UnitalQuantale[V]` | `Quantale[V]` + `HasOne` | $\langle Q, \bigvee, \cdot, \mathbf{1}, \backslash, / \rangle$ | The Kleene / action-algebra setting: `HasStar` and Pratt induction need the unit |
| `NonAssocQuantale[V]` | `HasJoin`, `HasMeet`, `HasBounds`, `HasMul`, `HasResiduals`, `LawComplete` (no `LawAssociative`) | $\langle Q, \bigvee, \cdot, \backslash, / \rangle$ | Join-preserving product without associativity; residuals still exist |
| `UnitalNonAssocQuantale[V]` | `NonAssocQuantale[V]` + `HasOne` | $\langle Q, \bigvee, \cdot, \mathbf{1}, \backslash, / \rangle$ | Common base of the Jordan, alternative, flexible and Moufang quantales below |
| `JordanQuantale[V]` | `HasZero`, `HasOne`, `HasAdd`, `HasMul`, `HasResiduals`, `HasStar`, `HasJoin`, `HasMeet`, `HasBounds`, `LawIdempotent`, `LawCommutative`, `LawJordan`, `LawComplete` | $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \circ, ^*, \multimap_\circ \rangle$ | Subtraction-free commutative Jordan product $(a \circ b) \circ a^2 = a \circ (b \circ a^2)$ |
| `AlternativeQuantale[V]` | `..., LawIdempotent, LawAlternative` | $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$ | Tier-1 Artin split: left/right alternative $(aa)b = a(ab)$ and $(ba)a = b(aa)$ |
| `FlexibleAlternativeQuantale[V]` | `..., LawAlternative, LawFlexible` | $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$ | Tier-2 Artin split: adds flexibility $(ab)a = a(ba)$ |
| `MoufangQuantale[V]` | `..., LawAlternative, LawFlexible, LawMoufang` | $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$ | Tier-3 Artin split: adds left, right, and middle Moufang identities |
| `Semibialgebra[V]` | `HasZero`, `HasOne`, `HasAdd`, `HasMul`, `HasCoproduct`, `HasCounit`, `LawIdempotent` | $\langle B, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \Delta, \epsilon \rangle$ | Idempotent semiring paired with a compatible coassociative, counital coalgebra |
| `KleeneHopfBialgebra[V]` | `Semibialgebra[V]` + `HasConvStar[V]` | $\langle B, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \Delta, \epsilon, \circledast \rangle$ | Replaces alternating Hopf antipodes with the convolution Kleene star $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$ |

The two axes (unit and associativity) are independent, so each combination is its own flat protocol. Because
`ActionAlgebra`, `Quantale` and `UnitalQuantale` all require `LawAssociative`, strictly non-associative residuated
structures (such as $J_4$, $E_5$, $A_5$, $F_5$, and $M_7$) never spuriously satisfy `isinstance(x, ActionAlgebra)`,
`isinstance(x, UnitalQuantale)` or `isinstance(x, Quantale)`; they are `UnitalNonAssocQuantale`s.

!!! note "Kleene star without associativity"
    For associative unital quantales $a^* = \bigvee_{n \ge 0} a^n$. Without associativity powers depend on bracketing, so
    `star(a)` is defined as the least fixed point of $y \mapsto \mathbf{1} \vee a \cdot y$ (left-nested) and
    $a^+ = a \cdot a^*$. For a non-commutative non-associative product the right-nested fixed point
    $y \mapsto \mathbf{1} \vee y \cdot a$ can differ; for commutative products (Jordan) they coincide.

### Finite Unital Quantales & Scott Domains

`FiniteUnitalQuantale` turns any `FiniteLattice[T]` with a validated associative join-preserving multiplication table
into a complete residuated `UnitalQuantale` and `ActionAlgebra`, automatically deriving exact Galois residuals (`ldiv`,
`rdiv`, `jdiv`) and least fixed-point Kleene closure (`star`, `plus`). A non-associative table is rejected with
`ValueError`; use `FiniteUnitalNonAssocQuantale` (never an `ActionAlgebra`) or the Jordan / Alternative classes for
those.

`ScottDomain` models finite **bounded-complete algebraic dcpos** $\langle D, \le, \bot, \ll \rangle$ that need not
possess a top element $\top$—such as flat domains $\mathbb{Z}_\bot$—providing `is_consistent`, `join_if_bounded`,
`way_below`, `compact_elements`, `is_scott_continuous`, and Kleene ascending-chain fixed-point iteration
`kleene_fixpoint(fn)`:

```python
from algebrax.algebra import ActionAlgebra, UnitalQuantale
from algebrax.lattice import FinitePoset, FiniteUnitalQuantale, ScottDomain, rl6_n5_plus_1

# 1. Associative unital quantale on the 6-element non-modular residuated lattice RL_6
rl6 = rl6_n5_plus_1()
mul_table = {(a, b): rl6.mul(a, b) for a in rl6.elements for b in rl6.elements}
q = FiniteUnitalQuantale(rl6.lattice, mul_table, one=rl6.one)
assert isinstance(q, UnitalQuantale) and isinstance(q, ActionAlgebra)
assert q.star('a') == q.join(q.one, q.mul('a', q.star('a')))

# 2. Finite Scott domain without a top element (flat domain {bot < 0, bot < 1, bot < 2})
flat_poset = FinitePoset(
    ('bot', 0, 1, 2),
    [('bot', 0), ('bot', 1), ('bot', 2)],
)
dom = ScottDomain(flat_poset)
assert not dom.is_consistent([0, 1]) and dom.join_if_bounded(0, 1) is None
assert dom.join_if_bounded('bot', 1) == 1
assert dom.kleene_fixpoint(lambda _x: 1) == 1
```

### Special vs. Exceptional Jordan Quantales (`TropicalMatrixJordanQuantale`, $J_4$, $E_5$)

Symmetrizing an associative idempotent matrix algebra $M_n(S)$ under the anticommutator $A \circ B = AB \oplus BA$
produces a **special** Jordan quantale (`TropicalMatrixJordanQuantale`) with symmetric Jordan residual
$A \multimap_\circ C = (A \backslash C) \wedge (C / A)$. Every special Jordan quantale satisfies Pratt's pure
induction **Endomorphism-Square Specialness Criterion**:

$$(a \multimap_\circ a) \circ (a \multimap_\circ a) \le a \multimap_\circ a.$$

While the minimal 4-element non-associative Jordan quantale `j4_jordan_quantale()` ($J_4$) satisfies this criterion,
the 5-element Jordan quantale `e5_exceptional_jordan_quantale()` ($E_5$, carried on the non-modular pentagon $N_5$)
explicitly violates it at $a = 2$, where $e = 2 \multimap_\circ 2 = 4$ yields $e \circ e = 3 \not\le 4$. Thus $E_5$
acts as a **5-element subtraction-free Albert algebra**—provably non-embeddable into any associative $Q^+$:

```python
from algebrax.algebra import ActionAlgebra, JordanQuantale
from algebrax.lattice import (
    TropicalMatrixJordanQuantale,
    e5_exceptional_jordan_quantale,
    j4_jordan_quantale,
)

jq_mat = TropicalMatrixJordanQuantale(dim=2)  # TropicalSemiring by default
j4 = j4_jordan_quantale()
e5 = e5_exceptional_jordan_quantale()

assert isinstance(jq_mat, JordanQuantale) and not isinstance(jq_mat, ActionAlgebra)
assert j4.is_special_jordan_compatible()
assert not e5.is_special_jordan_compatible()
assert (2, 4, 3) in e5.endomorphism_square_violations()
```

### The 3-Tier Shattered Artin–Moufang Hierarchy ($A_5 \subsetneq F_5 \subsetneq M_7$)

Over rings with additive inverses, Artin's theorem collapses left/right alternativity, flexibility, and the Moufang
identities into a single equivalence class. Without `HasNeg`, these laws shatter into three strictly separated tiers,
witnessed by minimal pure-Python finite quantales:

- **Tier 1 (`a5_alternative_non_flexible`, $A_5$):** Satisfies left & right alternativity (`LawAlternative`), but
  violates flexibility: $(4 \cdot 3) \cdot 4 = 4 \ne 2 = 4 \cdot (3 \cdot 4)$.
- **Tier 2 (`f5_flexible_non_moufang`, $F_5$):** Satisfies alternativity and flexibility (`LawFlexible`), but violates
  the Moufang identities on $(4, 3, 2)$.
- **Tier 3 (`m7_moufang_quantale`, $M_7$):** Satisfies alternativity, flexibility, and all three Moufang identities
  (`LawMoufang`), yet remains strictly non-associative: $(5 \cdot 4) \cdot 2 = 0 \ne 1 = 5 \cdot (4 \cdot 2)$—a
  subtraction-free octonion analogue on a 7-element integral chain.

```python
from algebrax.lattice import (
    a5_alternative_non_flexible,
    f5_flexible_non_moufang,
    m7_moufang_quantale,
)
from algebrax.verification import verify_artin_moufang_tier

assert verify_artin_moufang_tier(a5_alternative_non_flexible())['tier'] == 'Alternative'
assert verify_artin_moufang_tier(f5_flexible_non_moufang())['tier'] == 'Flexible'
assert verify_artin_moufang_tier(m7_moufang_quantale())['tier'] == 'Moufang'
```

### Kleene–Hopf Bialgebras (2×2 Phase Diagram) & Unital-Drift Differential Kleene Algebras

In an idempotent `Semibialgebra`, alternating Takeuchi antipodes cannot exist because there are no negative signs.
Replacing the antipode with the **convolution Kleene star** $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$
(`conv_star`) produces a sharp 2×2 phase diagram across three concrete `KleeneHopfBialgebra` models:

- **`ShuffleDeconcatBialgebra`** (commutative, non-cocommutative): $\circledast(w)$ is the full multiset permutation
  closure of $w$; $\circledast^2 = \circledast$ and $\circledast(a \shuffle b) = \circledast(a) \shuffle \circledast(b)$
  (exact homomorphism).
- **`ConcatUnshuffleBialgebra`** (non-commutative, cocommutative): $\circledast^2 = \circledast$ holds, while
  multiplicativity relaxes to a strict lax homomorphism $\circledast(a) \cdot \circledast(b) \le \circledast(a \cdot b)$.
- **`NonCommMatrixBialgebra`** ($\mathcal{O}_{\mathrm{nc}}(M_n)$, neither commutative nor cocommutative):
  $\circledast(e_{i,j})$ generates all $i \to j$ graph walks, whereas $\circledast^2$ jumps to 2-strand braided walks
  (strictly non-idempotent).

Similarly, on associative idempotent Kleene algebras with a positive Leibniz derivation
$\partial(ab) = \partial(a)b \oplus a\partial(b)$ (`FiniteDifferentialKleene`), idempotence
$\partial(\mathbf{1}) = \partial(\mathbf{1}) \oplus \partial(\mathbf{1})$ no longer forces $\partial(\mathbf{1}) = \mathbf{0}$.
`d3_non_inner_drift()` ($D_3$) exhibits non-zero unital drift on a 3-element dual-number chain, and
`dk4_unital_drift_kleene()` ($DK_4$) falsifies naive commutation $\partial^*(a^*) = (\partial^*(a))^*$ while obeying
the exact **unital-drift conservation law**:

$$\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*.$$

```python
from algebrax.lattice import (
    ConcatUnshuffleBialgebra,
    NonCommMatrixBialgebra,
    ShuffleDeconcatBialgebra,
    dk4_unital_drift_kleene,
)
from algebrax.verification import classify_kleene_hopf_phase, verify_unital_drift_star_law

shuf = ShuffleDeconcatBialgebra(max_conv_depth=4)
words = [shuf.zero, shuf.one, frozenset({'a'}), frozenset({'ab'})]
assert classify_kleene_hopf_phase(shuf, words)['conv_star_exact_homomorphism']

nc = NonCommMatrixBialgebra(dim=2, max_conv_depth=2)
e01 = nc.basis_edge(0, 1)
assert not classify_kleene_hopf_phase(nc, [nc.zero, nc.one, e01])['conv_star_idempotent']

dk4 = dk4_unital_drift_kleene()
assert dk4.has_unital_drift()
assert not dk4.satisfies_naive_star_commutation()
assert all(verify_unital_drift_star_law(dk4).values())
```

---

## 9. Falsifiability: Law Verification & Counterexamples

```python
from algebrax.verification import (
    verify_alternative_quantale_laws,
    verify_boolean_algebra_laws,
    verify_distributive_laws,
    verify_duquenne_guigues_basis,
    verify_flexible_alternative_quantale_laws,
    verify_galois_connection,
    verify_heyting_laws,
    verify_jordan_quantale_laws,
    verify_jordan_specialness_criterion,
    verify_kleene_hopf_laws,
    verify_matroid_cryptomorphism,
    verify_matroid_rank_axioms,
    verify_moufang_quantale_laws,
    verify_mv_algebra_laws,
    verify_ortholattice_laws,
    verify_orthomodular_laws,
    verify_residuated_lattice_laws,
    verify_rota_mobius_inversion,
    verify_tarski_fixpoints,
    verify_tutte_identities,
    verify_unital_drift_star_law,
    verify_unital_quantale_laws,
)

samples = [
    frozenset(),
    frozenset({1}),
    frozenset({1, 2}),
    frozenset({1, 2, 3}),
]
audit = verify_boolean_algebra_laws(ba, samples)
assert all(audit.values())

# Finite lattices, posets, adjunctions, fixed points, FCA bases, non-classical logics, matroids, and quantales
assert all(verify_distributive_laws(d12).values())
assert all(verify_rota_mobius_inversion(poset).values())
assert all(verify_galois_connection(conn).values())
assert all(verify_tarski_fixpoints(c3, double_neg).values())
assert all(verify_duquenne_guigues_basis(ctx, dg_basis).values())
assert all(verify_heyting_laws(h3).values())
assert all(verify_mv_algebra_laws(l3, tol=0.0).values())
assert all(verify_ortholattice_laws(o6).values())
assert all(verify_orthomodular_laws(mo2).values())
assert all(verify_residuated_lattice_laws(rl6).values())
assert all(verify_matroid_rank_axioms(m_k4).values())
assert all(verify_matroid_cryptomorphism(m_k4).values())
assert all(verify_tutte_identities(m_k4).values())
assert all(verify_unital_quantale_laws(q).values())
assert all(verify_jordan_quantale_laws(j4).values())
assert verify_jordan_specialness_criterion(j4)['endomorphism_square_closed']
assert not verify_jordan_specialness_criterion(e5)['endomorphism_square_closed']
assert all(verify_alternative_quantale_laws(a5_alternative_non_flexible()).values())
assert all(verify_flexible_alternative_quantale_laws(f5_flexible_non_moufang()).values())
assert all(verify_moufang_quantale_laws(m7_moufang_quantale()).values())
assert all(verify_kleene_hopf_laws(shuf, words).values())
assert all(verify_unital_drift_star_law(dk4).values())

# Counterexample: Standard (+, *) fails the Lattice Absorption Law a ∧ (a ∨ b) = a
# 2 * (2 + 3) = 10 != 2!
assert 2 * (2 + 3) != 2
```

From the command line, `python -m algebrax catalog --domain lattice` lists all registered lattice, non-classical
logic, matroid, and quantale structures, and `python -m algebrax verify e5_exceptional_jordan_quantale` runs every
applicable axiom check.

---

## 10. Frontier Horizons & Cross-Domain Bridges

- **Distributive Lattices $\to$ Semirings**: Every bounded distributive lattice $\langle V, \vee, \wedge, \bot, \top \rangle$ is simultaneously an idempotent commutative semiring where $\oplus = \vee, \ \otimes = \wedge, \ \mathbf{0} = \bot, \ \mathbf{1} = \top$ (e.g., `BooleanSemiring` and `BottleneckSemiring`).
- **Poset Sheaves**: A [Cellular Sheaf](../topology/sheaf.md) assigns vector spaces to the face poset (a graded lattice) of a simplicial complex.
- **Groups $\to$ Lattices**: `subgroup_lattice` projects any `FiniteGroup` onto its lattice of subgroups $\operatorname{Sub}(G)$; `subspace_lattice_fq` does the same for vector spaces over $\mathbb{F}_p$.
- **Order Ideals $\leftrightarrow$ Distributive Lattices**: `FinitePoset.order_ideal_lattice()` and `FiniteLattice.birkhoff_dual()` are mutually inverse (Birkhoff's representation theorem), and `alexandroff_locale(P)` equips $\mathcal{O}(P)$ with its canonical Heyting implication.
- **Matroids $\leftrightarrow$ Geometric Lattices & Sparse Linear Algebra**: `FiniteMatroid.flat_lattice()` and `matroid_from_geometric_lattice()` realize the bidirectional Whitney–Rota cryptomorphism, `graphic_matroid` accepts both edge lists and `algebrax.analysis` sparse adjacency matrices, and `linear_matroid` delegates directly to `algebrax.matrix.eliminate.rank` over exact finite and rational fields.
- **Galois Adjunctions & Residuation**: `GaloisConnection` and `tarski_fixpoints` unify Heyting implication ($\wedge \dashv \to$), Glivenko double-negation skeletons, Łukasiewicz residuation ($\odot \dashv \to$), Sasaki quantum adjunctions ($\varphi_a \dashv \to_S$), and general residuated lattices ($\cdot \dashv \backslash, /$), while `FormalContext.from_registry()` mines canonical protocol and law implications directly from AlgebraX's live catalog.
- **Quantales, Scott Domains & Subtraction-Free Algebras**: `FiniteUnitalQuantale` bridges complete lattices directly to `ActionAlgebra` and Kleene closure, `ScottDomain` extends fixed-point semantics to bounded-complete dcpos without top elements, `TropicalMatrixJordanQuantale` connects tropical sparse matrices to special Jordan quantales (contrasting with exceptional $E_5$), `ShuffleDeconcatBialgebra` / `ConcatUnshuffleBialgebra` / `NonCommMatrixBialgebra` extend Hopf convolution into subtraction-free Kleene–Hopf bialgebras, and `FiniteDifferentialKleene` brings positive Leibniz derivations (`HasDerivation`) to idempotent Kleene algebras.
