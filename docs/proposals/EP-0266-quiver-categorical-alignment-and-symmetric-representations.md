---
title: "EP-0266: Quiver Categorical Alignment, PathAlgebra Relocalization & Symmetric Representation Evaluation"
description: "Relocate FiniteQuiver to algebrax.category, move PathAlgebra and path_algebra to algebrax.rep.quiver, eliminate Layer-2 *Protocol shims, and unify dimension/__call__/evaluate across all representation classes."
icon: lucide/git-branch
status: final
---

# EP-0266: Quiver Categorical Alignment, PathAlgebra Relocalization & Symmetric Representation Evaluation

| Field             | Value                                                                               |
|:------------------|:------------------------------------------------------------------------------------|
| **EP**            | 0266                                                                                |
| **Title**         | Quiver Categorical Alignment, PathAlgebra Relocalization & Symmetric Representation Evaluation |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                         |
| **Sponsor**       | Core Maintainers                                                                    |
| **Delegate**      | ⚖️ Noether (Symmetry), 🧩 Russell (Layer Integrity) & 🧭 Steward (Namespace Clarity) |
| **Status**        | Final                                                                               |
| **Type**          | Standards Track                                                                     |
| **Created**       | 2026-12-03                                                                          |
| **Updated**       | 2026-12-03                                                                          |
| **Replaces**      | —                                                                                   |
| **Superseded-By** | —                                                                                   |

---

## Abstract

This proposal completes the architectural cleanup initiated in [`EP-0250`](EP-0250-protocol-integrity-law-witnesses-and-algebraic-soundness.md) by restoring **Noetherian namespace and evaluation symmetry** across `algebrax.category`, `algebrax.algebra`, and `algebrax.rep`. It relocates the concrete directed multigraph `FiniteQuiver` into its natural categorical home (`algebrax.category.quiver`, exported from `algebrax.category`), moves `PathAlgebra` and `path_algebra` out of Layer-2 `algebrax.algebra._path_algebra` into `algebrax.rep.quiver` (deleting the ad-hoc `FiniteQuiverProtocol` and `QuiverRepProtocol` shims along with Layer-2 lazy upward imports), and unifies representation evaluation across **all** concrete representation classes (`ExplicitGroupRep`, `ExplicitLieRep`, and `QuiverRepresentation`) under the single uniform contract `dimension`, `__call__(x)`, and `evaluate(x)`.

---

## Motivation

During [`EP-0250`](EP-0250-protocol-integrity-law-witnesses-and-algebraic-soundness.md), `algebrax.algebra._path_algebra` was decoupled from `algebrax.rep.quiver` by introducing two structural typing shims (`FiniteQuiverProtocol` and `QuiverRepProtocol`). That left three structural asymmetries:

1. **Inconsistent `*Protocol` Naming Smell:** Across the entire AlgebraX codebase, protocols use pure mathematical nouns (`Semiring`, `Lattice`, `Quiver`, `GroupRepresentation`, `LieRepresentation`, `GeometricVariety`). `FiniteQuiverProtocol` and `QuiverRepProtocol` were the *only* classes carrying a `Protocol` suffix—and existed solely because `PathAlgebra` was stranded in Layer 2 (`algebra/`).
2. **Misplaced Categorical & Domain Structures:**
   - A **quiver** $Q = (V_Q, E_Q, s, t)$ is fundamentally a **categorical** structure (the forgetful image of $\mathbf{Cat} \to \mathbf{Quiv}$, whose left adjoint is the free path category). `algebrax.category` already owned the `Quiver` protocol (`HasQuiver`), and `algebrax.registry` already catalogued `FiniteQuiver` with `kind='category', domain='category'`, yet the class itself lived in `algebrax.rep.quiver`.
   - Every other domain-specific concrete algebra lives in its domain package (`CliffordAlgebra` in `algebrax.clifford`, `IwahoriHeckeAlgebra` in `algebrax.lie.langlands`, `QuantumSL2` in `algebrax.rep.quantum`, `CochainAlgebra` in `algebrax.topology`), whereas `PathAlgebra` sat alone in Layer-2 `algebrax.algebra` and still required lazy upward imports of `StandardSemiring` and `algebrax.matrix.core.dot`.
3. **Asymmetric Representation Evaluation Across `algebrax.rep`:**
   - `ExplicitGroupRep` exposed `dimension` and `__call__(g)`, but lacked `.evaluate(g)`.
   - `ExplicitLieRep` exposed `dimension`, `__call__(x)`, and `.evaluate(x)`.
   - `QuiverRepresentation` exposed `.total_dimension` (not `.dimension`) and had *neither* `__call__` nor `.evaluate`, forcing evaluation onto `PathAlgebra.evaluate_in_rep(element, rep)`—the only representation-evaluation method anywhere in `algebrax.algebra`.

---

## Rationale

- **⚖️ Emmy Noether (True Structural Symmetry):**
  Every `algebra`/`category` ↔ `rep` correspondence now obeys identical ownership and dependency direction (`rep` → `category`/`algebra`, never the reverse):
  - **Categories:** `category.Quiver` (protocol) + `category.FiniteQuiver` (concrete).
  - **Algebras & Representations:** `PathAlgebra` / `path_algebra` live alongside `QuiverRepresentation` in `algebrax.rep.quiver`, matching `QuantumSL2` in `algebrax.rep.quantum`.
  - **Uniform Evaluation Contract:** All three concrete representation classes (`ExplicitGroupRep`, `ExplicitLieRep`, `QuiverRepresentation`) expose `.dimension`, `__call__(x)`, and `.evaluate(x)`.
- **🧩 Bertrand Russell (Layer-2 Purity):**
  Deleting `src/algebrax/algebra/_path_algebra.py` removes the last `*Protocol`-suffixed shims across `src/algebrax/` and eliminates `PathAlgebra`'s lazy upward imports of `matrix.core.dot` and `StandardSemiring` from `src/algebrax/algebra/`.
- **🛡️ The Golem (Soundness, Immutability & Validation):**
  Moving evaluation onto `QuiverRepresentation.__call__(element)` enforces strict path-key validation (checking `Mapping` type, `tuple` edge payloads, valid vertex/arrow membership, and arrow composability) and preserves exact `int`/`Fraction` scalars alongside floating-point representations. Both `FiniteQuiver` and `QuiverRepresentation` reject extra unknown keys, freeze their internal mappings via `MappingProxyType`, and support `pickle` round-tripping on par with `ExplicitGroupRep` and `ExplicitLieRep`.

---

## Specification

### 1. Relocate `FiniteQuiver` to `algebrax.category` (`src/algebrax/category/quiver.py`)

- Move `FiniteQuiver[V, E]` verbatim from `src/algebrax/rep/quiver.py` into `src/algebrax/category/quiver.py`.
- Export `FiniteQuiver` from `algebrax.category.__all__`.
- Do **not** re-export `FiniteQuiver` from `algebrax.rep` (clean cut — single canonical home).
- Keep Gabriel/ADE quiver constructors (`dynkin_quiver`, `kronecker_quiver`, `cycle_quiver`) in `algebrax.rep.quiver`, returning `algebrax.category.FiniteQuiver[int, str]`.

### 2. Relocate `PathAlgebra` & `path_algebra` to `algebrax.rep.quiver`

- Delete `src/algebrax/algebra/_path_algebra.py` (removing `FiniteQuiverProtocol`, `QuiverRepProtocol`, and `PathAlgebra.evaluate_in_rep`).
- Remove `PathAlgebra` and `path_algebra` from `algebrax.algebra.__all__`.
- Define `PathAlgebra[V, E, T]` and `path_algebra(...)` in `src/algebrax/rep/quiver.py`, typed directly against `FiniteQuiver[V, E]` and exported from `algebrax.rep.__all__`.

### 3. Uniform Representation Evaluation Contract (`src/algebrax/rep/`)

All three concrete representation classes in `algebrax.rep` implement the exact same evaluation surface:

| Representation Class | `.dimension` | `__call__(x)` | `.evaluate(x)` |
|:---|:---|:---|:---|
| `ExplicitGroupRep[K, G]` | `int` | `rep(g) -> SparseMatrix[int, K]` | `rep.evaluate(g) -> SparseMatrix[int, K]` |
| `ExplicitLieRep[K]` | `int` | `rep(x) -> SparseMatrix[int, Any]` | `rep.evaluate(x) -> SparseMatrix[int, Any]` |
| `QuiverRepresentation[K, V, E]` | `int` (alias for `total_dimension`) | `rep(elem) -> SparseMatrix[int, Any]` | `rep.evaluate(elem) -> SparseMatrix[int, Any]` |

For `QuiverRepresentation`:
- `rep(element)` and `rep.evaluate(element)` evaluate any unboxed `PathAlgebra` element $\sum c_p p \in KQ$ as the block endomorphism on $\bigoplus_{v \in V_Q} V_v$, satisfying the right-module law $\Phi(p \cdot q) = \Phi(q)\,\Phi(p)$ and $\Phi(\mathbf{1}_{KQ}) = \mathbf{I}_{\dim V}$.
- Validates that `element` is a `Mapping`, that every path key `(start_v, edges)` references valid vertices and composable arrows of `self.quiver`, and preserves exact `Fraction` arithmetic when exact scalars are used.

---

## Backwards Compatibility

This proposal makes intentional, clean breaking cuts (consistent with `EP-0250` and `EP-0265`; no deprecated shims):

- `from algebrax.rep import FiniteQuiver` → **`from algebrax.category import FiniteQuiver`**
- `from algebrax.algebra import PathAlgebra, path_algebra` → **`from algebrax.rep import PathAlgebra, path_algebra`**
- `kq.evaluate_in_rep(elem, rep)` → **`rep(elem)`** or **`rep.evaluate(elem)`**
- `algebrax.algebra._path_algebra`, `FiniteQuiverProtocol`, and `QuiverRepProtocol` are removed.

---

## How to Teach This / Documentation Plan

1. Updated [`docs/guide/algebra/quivers_and_gabriel.md`](../guide/algebra/quivers_and_gabriel.md) to import `FiniteQuiver` from `algebrax.category`, `PathAlgebra`/`path_algebra` from `algebrax.rep`, and demonstrate `rep(elem)` / `rep.evaluate(elem)`.
2. Updated [`recipes/quiver_sensor_calibration_and_sheaf_tda.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quiver_sensor_calibration_and_sheaf_tda.py) (and synced `.ipynb`), [`docs/recipes.md`](../recipes.md), and [`docs/verification.md`](../verification.md).

---

## Reference Implementation

- **Categorical Finite Quiver:** `src/algebrax/category/quiver.py` (exported in `src/algebrax/category/__init__.py`)
- **Path Algebra & Quiver Representation Evaluation:** `src/algebrax/rep/quiver.py` (exported in `src/algebrax/rep/__init__.py`)
- **Group Representation Evaluation Alias:** `src/algebrax/rep/group.py` (`ExplicitGroupRep.evaluate`)
- **Registry & Verification Bridge:** `src/algebrax/registry.py`, `src/algebrax/verification/_registry_bridge.py`
- **Tests:** `tests/algebrax/test_rep_quiver.py`, `tests/algebrax/test_protocol_integrity.py`, `tests/algebrax/test_docstrings.py`, `tests/algebrax/test_registry_invariants.py`, `tests/verifications/differential/test_representations.py`

---

## Rejected Ideas

1. **Hiding `FiniteQuiverProtocol` / `QuiverRepProtocol` as Private `_FiniteQuiver` / `_QuiverRep` Shims in `algebra/_path_algebra.py`:**
   *Rejected*: Merely hides the naming smell without fixing the root cause (a concrete domain algebra stranded in Layer 2 with upward imports and an inverted `evaluate_in_rep` method).
2. **Importing `category.quiver.FiniteQuiver` Directly from `src/algebrax/algebra/_path_algebra.py`:**
   *Rejected*: Executing `algebrax.category.__init__` imports `algebrax.semiring` and `algebrax.matrix.core`, creating a Layer-2 ↔ Layer-3 import cycle.
3. **Keeping Re-Export Shims of `FiniteQuiver` in `algebrax.rep` or `PathAlgebra` in `algebrax.algebra`:**
   *Rejected*: Violates the clean-cut namespace discipline established in `EP-0250` and creates dual canonical homes.

---

## Open Questions & Deferred Future Work

- [x] *Resolved*: Should `FiniteQuiver` be re-exported from `algebrax.rep`? No — `algebrax.category` is its single canonical home.
- [x] *Resolved*: Should `ExplicitGroupRep` also gain `.evaluate(g)` so every representation class in `algebrax.rep` exposes identical `dimension`, `__call__`, and `evaluate`? Yes.
- [ ] *Deferred (🧭 Explorer)*: Add `FiniteQuiver.opposite()` ($Q^{\mathrm{op}}$) and an explicit free path category functor bridge ($\mathbf{FreeCat}(Q) \to \mathbf{Vect}_K$) aligning `FiniteQuiver` with `OppositeCategory` in `algebrax.category`.
- [ ] *Deferred (🧭 Explorer)*: Support an optional `semiring` / scalar ring parameter on `QuiverRepresentation` to evaluate quiver representations over finite fields ($\mathbb{F}_p$) and tropical semirings in addition to `float`, `complex`, `int`, and `Fraction`.

---

## Change Log

* **2026-12-03:**
    * Authored and promoted to `Final`: relocated `FiniteQuiver` to `algebrax.category.quiver`, relocated `PathAlgebra` and `path_algebra` to `algebrax.rep.quiver`, deleted `src/algebrax/algebra/_path_algebra.py` (removing `FiniteQuiverProtocol` and `QuiverRepProtocol`), unified `dimension`, `__call__`, and `evaluate` across `ExplicitGroupRep`, `ExplicitLieRep`, and `QuiverRepresentation`, and updated tests, guide, and recipe.
    * Grand Council hardening pass: rejected phantom/extra keys in `FiniteQuiver` and `QuiverRepresentation`, froze `QuiverRepresentation.dimensions` and `edge_maps` via `MappingProxyType` with `pickle` round-trip support on both `FiniteQuiver` and `QuiverRepresentation`, enforced `tuple` edge payloads and exact `int`/`Fraction` composition in `QuiverRepresentation.__call__`, pre-indexed outgoing adjacency in `FiniteQuiver.all_paths`, synced module docstrings, narrowed Layer-2 import rationale, and added Popperian boundary/negative tests.
