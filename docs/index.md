---
title: Introduction
description: Explore the algebrax library, providing algebraic primitives for sparse data structures in Python.
icon: lucide/info
---

# Introduction

![AlgebraX Banner](assets/images/banner.png){ align=center }

**Algebraic Primitives for Sparse Data Structures in Python**

`algebrax` treats Python's native `dict` (and `Mapping`) as a first-class sparse algebraic object, unifying linear algebra,
abstract algebra, graph algorithms, discrete geometry & topology, signal transforms, and information metrics under a
single pure-Python polymorphic framework.

---

## Quickstart

Install `algebrax` using your favorite package manager:

```shell
# Using uv (recommended)
uv add algebrax

# Using pip
pip install algebrax
```

---

## Core Philosophy

* ⚡ **Zero Heavy Dependencies**: Pure-Python core requiring no C++ compilation (`mappingtools` is the sole core runtime
  dependency), with optional bridges to NumPy, SciPy, and PIL.
* 🧱 **Deductive Algebraic Hierarchy (`algebrax.algebra`, `algebrax.category`, `algebrax.variety`)**: Lean 4 / Mathlib-aligned
  **65** `@runtime_checkable` protocols composed flatly from **43 orthogonal atomic mixins** (30 algebraic `Has*` + 9
  categorical `Has*` + 4 geometric `Has*`) and **16 equational `Law*` witnesses** — spanning `Magma`, `Monoid`, `Group`
  & `GroupWithZero`, `Lattice` / `CompleteLattice` / `HeytingAlgebra` / `MVAlgebra` / `OrthomodularLattice` /
  `ResiduatedLattice` / `BooleanAlgebra`, `Semiring` / `StarSemiring` / `KleeneAlgebra`, `Ring` / `Field` /
  `GaloisField` / `PAdicField`, `Ideal` / `GroebnerIdeal` / `QuotientRing`, `MultivariatePolynomialAlgebra`,
  `GeometricVariety` / `SmoothableVariety`, `Module` / `Algebra` / `NormedSpace` / `InnerProductSpace`, dual
  `Coalgebra` / `Bialgebra` / `HopfAlgebra`, and `Category` / `Groupoid` / `CartesianClosedCategory`.
* 🔄 **Polymorphic Semiring Computing (`algebrax.semiring`)**: 33 built-in semirings and algebras. Swap $(\oplus, \otimes)$
  in `matrix.dot`, `tensor.einsum`, or `AlgebraicTrie` to compute linear algebra, tropical shortest paths, Viterbi
  probabilities, statistical moments, or symbolic rule provenance with identical code.
* 🎯 **Exact Drift-Free Linear Solvers, Gröbner Ideals, Varieties & $p$-Adic Fields (`algebrax.matrix`, `algebrax.algebra`, `algebrax.variety`)**: Gaussian
  elimination, LU, QR, SVD, Cholesky, determinants, matrix inversion, multivariate polynomials $k[x_1, \dots, x_n]$,
  exact Gröbner bases (Buchberger & Faugère $F_4$), affine algebraic varieties (`AffineVariety`, `PolynomialMap`,
  Stickelberger companion matrix root solvers, finite-field elliptic curves, `CoordinateHopfAlgebra`, and algebraic
  $K$-theory bridges), and piecewise-linear tropical varieties (`TropicalPolynomialAlgebra`, `TropicalHypersurface`,
  dual Newton polytope subdivisions, Noether/Minkowski balancing, and Dressian $\operatorname{Trop}(\operatorname{Gr}(k, n))$
  Plücker relations) — parameterized over exact `Field[V]` implementations including rationals (`StandardField(Fraction)`),
  prime fields (`ModularField(p)`), finite extension fields (`GaloisField`), and non-archimedean $p$-adic numbers
  (`PAdicField(p)`).
* 🔷 **Order Theory, Non-Classical & Quantum Logics, FCA & Matroids (`algebrax.lattice`)**: Bitmask `FinitePoset` and
  `FiniteLattice` (Birkhoff duality, Dedekind–MacNeille completion, Rota Zeta/Möbius transforms), `GaloisConnection`,
  closure/interior operators, Knaster–Tarski fixed points, Formal Concept Analysis (`FormalContext`, `FormalConcept`,
  Duquenne–Guigues implications), intuitionistic/many-valued/quantum/substructural logics (`FiniteHeytingAlgebra` &
  `alexandroff_locale`, `LukasiewiczMVAlgebra`, `FiniteOrthomodularLattice`, `FiniteResiduatedLattice`), and finite
  matroids (`FiniteMatroid`, `graphic_matroid`, `linear_matroid`, Fano $F_7$ & Non-Fano $F_7^-$, geometric flat
  lattices, chromatic & exact Tutte polynomials).
* 🌌 **Geometry, Symmetry, Representation Theory, Tensors & Algebraic Topology**: Multivector Clifford algebras
  $Cl(p,q,r)$ with Grassmann `exterior_wedge` & signed `interior_contraction` CAR operators (`clifford`), Strassen
  multipartite tensor semirings & exact cut-flattening ranks (`tensor`), Alexandrov $\mathrm{CAT}(0)$ curvature,
  nonlinear Poincaré ratios & Cauchy–Crofton planar mean width (`analysis`), classical & exceptional Lie algebras,
  Langlands dual root systems & `IwahoriHeckeAlgebra` (`lie`), finite fields $\operatorname{GF}(p^m)$
  (`algebra.GaloisField`, `galois`), full representation theory (`rep`: finite-group characters, Frobenius induction,
  Clebsch–Gordan tensors, Molien invariants, $U_q(\mathfrak{sl}_2)$ quantum groups, Jones knot invariants, quivers,
  `PathAlgebra` & Gabriel's ADE theorem), and unified algebraic topology (`topology`: homology, cohomology cup products,
  persistent barcodes, DEC, cellular sheaves, fiber bundles, topological K-theory & Chern classes, and path groupoids
  $\Pi_1(K)$).
* 🧪 **Unified 121-structure Registry, CLI & Axiomatic Verification (`algebrax.registry`, `algebrax.verification`)**:
  Discover, inspect, and verify all **121** built-in 0-cell algebraic structures via `ax.registry` or the
  `python -m algebrax` CLI (`catalog`, `describe`, `inspect`, `verify`), cross-checked against NumPy, SciPy, SymPy,
  Hypothesis, Schwartz–Zippel PIT, Ramanujan expander checks, and `z3-solver` SMT proofs.

---

## Overview

### 1. Polymorphic Semiring Matrix Multiplication

By changing the `semiring` parameter in `matrix.dot`, the exact same sparse algorithm switches seamlessly between
**Standard Linear Algebra**, **Tropical Shortest Paths**, and **Symbolic Provenance Tracking**:

```python
import algebrax as ax

# 1. Define a Sparse Graph Adjacency / Distance Matrix
graph = {
    0: {1: 2.0, 2: 10.0},
    1: {2: 3.0},
}

# Standard Linear Matrix Multiplication (+, *)
linear_mult = ax.matrix.dot(graph, graph, semiring=ax.semiring.StandardSemiring())
print('Linear Multiplication (0->2):', linear_mult[0][2])
# Output: 6.0 (2.0 * 3.0)

# Tropical Shortest Path (min, +)
shortest_path = ax.matrix.dot(graph, graph, semiring=ax.semiring.TropicalSemiring())
print('Shortest Path Cost (0->1->2):', shortest_path[0][2])
# Output: 5.0 (min(2.0 + 3.0, 10.0 + inf))

# Symbolic Provenance Rule Tracking
provenance_graph = {
    0: {1: {('rule_A',): 1}, 2: {('rule_C',): 1}},
    1: {2: {('rule_B',): 1}},
}
provenance_mult = ax.matrix.dot(provenance_graph, provenance_graph, semiring=ax.semiring.ProvenanceSemiring())
print('Symbolic Derivation Polynomial:', provenance_mult[0][2])
# Output: {('rule_A', 'rule_B'): 1}
```

### 2. Exact Drift-Free Solvers over Rational & Finite Fields

Parameterize sparse linear solvers over any `Field[V]` to eliminate IEEE-754 floating-point cancellation:

```python
from fractions import Fraction
from algebrax.algebra import ModularField, StandardField
from algebrax.matrix import det, solve

# Exact rational Hilbert matrix determinant over Q
h2 = {0: {0: Fraction(1, 1), 1: Fraction(1, 2)}, 1: {0: Fraction(1, 2), 1: Fraction(1, 3)}}
print(det(h2, field=StandardField(Fraction)))
# Output: Fraction(1, 12)

# Exact sparse linear system over prime field F_11
a = {'eq1': {'x': 3, 'y': 2}, 'eq2': {'x': 4, 'y': 9}}
b = {'eq1': 5, 'eq2': 1}
print(solve(a, b, field=ModularField(11)))
# Output: {'x': 4, 'y': 2}
```

### 3. Explore & Verify the 121-structure Registry (Python & CLI)

Browse, inspect, and empirically verify all **121** built-in 0-cell algebraic structures from Python or the terminal:

```python
import algebrax as ax

print(len(ax.registry.catalog()))  # 121 concrete 0-cell structures
entry = ax.registry.get('TropicalHypersurface')
print(entry.domain, [p.__name__ for p in entry.protocols])
```

```shell
python -m algebrax catalog --domain variety
python -m algebrax describe TropicalHypersurface
python -m algebrax verify TropicalHypersurface
```

---

## Architecture & Module Map

| Pillar | Submodules | Highlights |
|:-------|:-----------|:-----------|
| **Algebraic Foundations** | `algebra`, `semiring`, `group`, `lattice` | 30 algebraic mixins & 16 `Law*` witnesses, `Semiring`/`StarSemiring`/`KleeneAlgebra`, `Ring`/`Field`/`GaloisField`/`PAdicField`, `FiniteGroup`/`ZeroAdjoinedGroup`, `FinitePoset`/`FiniteLattice` (Birkhoff duality, Dedekind–MacNeille, Rota Möbius), `GaloisConnection`/FCA, Heyting/MV/orthomodular/residuated logics, `FiniteMatroid` & Tutte polynomials, `MultivariatePolynomialAlgebra`, `GroebnerIdeal` ($F_4$ & Buchberger), `GrothendieckRing`, `HopfAlgebra`, `ActionAlgebra`, `Ideal` & `QuotientRing` |
| **Linear & Tensor Computing** | `matrix`, `tensor`, `trie` | Sparse `dot`/`power`/`closure`, LU/QR/SVD/Cholesky, exact `Field` solvers, `einsum`, Strassen multipartite tensor semiring (`party_direct_sum`, `party_kronecker`, `flattening_rank`), Clebsch–Gordan 3-tensors, `AlgebraicTrie` |
| **Geometry, Symmetry, Representations & Topology** | `variety`, `clifford`, `lie`, `rep`, `galois`, `topology` | Classical & tropical varieties (`AffineVariety`, `PolynomialMap`, Stickelberger solvers, `CoordinateHopfAlgebra`, `TropicalHypersurface`, `TropicalPolynomialAlgebra`, Newton polytopes & Dressians $\operatorname{Trop}(\operatorname{Gr}(k, n))$), Clifford $Cl(p,q,r)$ rotors & Grassmann `exterior_wedge`/`interior_contraction` (CAR), Lie algebras ($\mathfrak{so}(3)$, $\mathfrak{e}_8$, BCH, Langlands duals, `IwahoriHeckeAlgebra`), group/induced/Lie/invariant/quantum ($U_q(\mathfrak{sl}_2)$, Jones)/quiver (`PathAlgebra`, Gabriel ADE) representations, $\operatorname{GF}(p^m)$, homology, cohomology, persistence, DEC, sheaves, K-theory & path groupoids $\Pi_1(K)$ |
| **Dynamics, Categories, Registry & Tools** | `category`, `automata`, `transforms`, `analysis`, `probability`, `metrics`, `converters`, `display`, `registry`, `verification` | 9 categorical mixins, `FiniteQuiver`, Cartesian Closed Categories, semiring coeffects, Kleisli composition, DFA/NFA, DFT/Walsh–Hadamard/Z-transform, Fiedler/curvature/Ramanujan expanders, RKHS & Alexandrov $\mathrm{CAT}(0)$/Poincaré/mean-width metric geometry, entropy, NumPy/SciPy bridges, 121-structure `registry` & `python -m algebrax` CLI, axiom verifiers |

---

## Next Steps

Explore the documentation sections:

* 💡 [**Core Concepts & Periodic Table of Mixins**](concepts.md): Learn the mathematical foundations of Atomic Mixins, Law Witnesses, Magmas, Monoids, Groups, Lattices, Non-Classical Logics, Semirings, Rings, Fields, Modules, Algebras, Varieties, and Hopf Duality.
* ⚖️ [**Library Comparison**](comparison.md): Feature matrix and trade-off analysis comparing AlgebraX vs SciPy, NumPy, Pandas, NetworkX, and SymPy.
* 🛡️ [**Mathematical Verification & Stamp of Trust**](verification.md): Traceability matrix across differential NumPy/SciPy/SymPy oracles, Hypothesis axioms, Schwartz–Zippel PIT, and `Z3` formal proofs.
* 📖 [**7-Tier User Guide**](guide/index.md): Deductive tour from single-operation Magmas and Monoids to Lattices, Non-Classical Logics & Matroids, Semirings, Rings, Exact Field Solvers, Classical & Tropical Varieties, Clifford & Lie Algebras, Coalgebras & Hopf Algebras, Categories, Topological Sheaves, and the 121-structure Registry & CLI.
* 🍳 [**53 Use Cases, Recipes & GUI Lab**](recipes.md): Executable real-world scripts, synced Jupyter notebooks, and the interactive 12-module DearPyGui laboratory.
* 🪶 [**Philosophical & Architectural Essays**](essays/index.md): Historical epochs and *The Executable Atlas*.
* 📜 [**Architecture, Contributing & EPs**](development/architecture.md): Living invariants, [Contributing & Quality Gates](development/contributing.md), and [Enhancement Proposals](eps.md).
