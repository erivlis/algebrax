---
title: "EP-0230: Harmonic Package Restructure, Non-Abelian Group Fourier Transforms & Peter–Weyl Duality"
description: "Promote algebrax.transforms to the algebrax.harmonic continent (moving lorentz_boost to algebrax.clifford) and introduce matrix-valued Non-Abelian Group Fourier Transforms, Peter-Weyl inversion, Plancherel isometry, Weyl unitarization, and Diaconis spectral mixing."
icon: lucide/waves
status: final
---

# EP-0230: Harmonic Package Restructure, Non-Abelian Group Fourier Transforms & Peter–Weyl Duality

| Field             | Value                                                                                          |
|:------------------|:-----------------------------------------------------------------------------------------------|
| **EP**            | 0230                                                                                           |
| **Title**         | Harmonic Package Restructure, Non-Abelian Group Fourier Transforms & Peter–Weyl Duality        |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                    |
| **Sponsor**       | Core Maintainers                                                                               |
| **Delegate**      | ⚖️ Noether (Peter–Weyl Duality), 🔬 Popper (Plancherel Oracles) & ⚡ Shannon (Block Spectra)    |
| **Status**        | Final                                                                                          |
| **Type**          | Standards Track                                                                                |
| **Created**       | 2026-11-14                                                                                     |
| **Updated**       | 2026-12-09                                                                                     |
| **Replaces**      | —                                                                                              |
| **Superseded-By** | —                                                                                              |

---

## Abstract

This proposal executes the Phase 10 namespace foundation — promoting the flat `src/algebrax/transforms.py` module into the discipline-named **`algebrax.harmonic`** package (while relocating Minkowski `lorentz_boost` to `algebrax.clifford`) — and generalizes `gelfand_transform` from 1-dimensional scalar characters to full **Matrix-Valued Non-Abelian Group Fourier Transforms** over `FiniteGroup[G]` (`algebrax.group`) and irreducible matrix representations (`algebrax.rep`, [`EP-0210`](EP-0210-group-representations-character-tables-schurs-lemma.md)). Specifically, EP-0230 introduces:

1. **Harmonic Continent Package Restructure (`src/algebrax/harmonic/` & `src/algebrax/clifford.py`)**:
   Promotes `src/algebrax/transforms.py` into a modular package (`_classical.py`, `_group.py`, ready for `_algebraic.py`, `_ntt.py`, `_mobius.py`, `_spectral.py`, and `academic.py`), aligning with AlgebraX's discipline-named top-level namespaces (`topology`, `variety`, `lattice`, `clifford`, `category`) and moving relativistic `lorentz_boost` alongside spacetime `rotor_rotation` in `algebrax.clifford`.
2. **Representation Unitarization & Matrix Adjoint Prerequisites (`algebrax.rep`, `algebrax.matrix`)**:
   Adds `conjugate_transpose` in `algebrax.matrix`, covariant scalar typing on `GroupRepresentation[K_co, G]`, and Weyl's unitarian trick (`unitarize_representation`, `is_unitary_representation`) in `algebrax.rep` — ensuring non-unitary canonical irreps such as `symmetric_standard_rep(n)` can be unitarized cleanly before Plancherel or Diaconis evaluation.
3. **Non-Abelian Group Fourier Transform & Peter–Weyl Inversion (`group_fourier_transform`, `inverse_group_fourier_transform`)**:
   Evaluates a sparse group signal $f \in \mathbb{C}[G]$ at a complete family of irreducible matrix representations $\widehat{G} = \{\rho_\lambda: G \to \operatorname{GL}_{d_\lambda}(\mathbb{C})\}$ and reconstructs $f$ via normalized traces:
   $$\hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\, \rho_\lambda(g) \in M_{d_\lambda}(\mathbb{C}), \qquad f(g) = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\, \rho_\lambda(g^{-1})\right)$$
4. **Spectral Group Convolution, Plancherel Isometry & Power Spectrum (`group_spectral_convolve`, `plancherel_inner_product`, `plancherel_energy`, `group_power_spectrum`)**:
   Realizes the **Peter–Weyl Algebra Isomorphism** $\mathbb{C}[G] \cong \bigoplus_{\lambda \in \widehat{G}} M_{d_\lambda}(\mathbb{C})$, converting non-commutative group convolution $(f * h)(g) = \sum_{u \in G} f(u)h(u^{-1}g)$ into independent block-matrix multiplications $\hat{f}(\rho_\lambda) \cdot \hat{h}(\rho_\lambda)$, plus $O(\text{nnz})$ Plancherel inner products and translation-invariant power spectra.
5. **Diaconis Spectral Markov Mixing (`spectral_markov_walk`, `diaconis_upper_bound`)**:
   Computes $k$-step random-walk distributions $P^{*k}$ on finite groups (such as card-shuffling walks on $S_n$) via spectral matrix powers $\hat{P}(\rho_\lambda)^k$, and evaluates the Diaconis–Shahshahani Upper Bound Lemma on Total Variation distance to uniformity.

---

## Motivation

In [`src/algebrax/transforms.py`](https://github.com/erivlis/algebrax/blob/main/src/algebrax/transforms.py), 11 of 12 functions (`dft`, `idft`, `walsh_hadamard`, `iwalsh_hadamard`, `z_transform`, `iz_transform`, `hilbert`, `convolve`, `deconvolve`, `legendre_fenchel`, `gelfand_transform`) are already harmonic/duality transforms, while `lorentz_boost` is a solitary relativistic spacetime coordinate transformation. Promoting the module to `algebrax.harmonic` and moving `lorentz_boost` to `algebrax.clifford` (which already hosts Spacetime Algebra $\mathcal{C}\ell(1, 3)$ and `rotor_rotation`) establishes a clean, modular continent before adding Phase 10's ~1,000+ LOC of group, algebraic, finite-field, order-theoretic, and geometric harmonic analysis.

Mathematically, `gelfand_transform(signal, characters)` evaluates a sparse signal against scalar functions $\chi: G \to \mathbb{C}$. While this suffices for **Abelian** groups (where every irreducible representation is 1-dimensional, e.g., $\mathbb{Z}/N\mathbb{Z}$ for `dft` and $(\mathbb{Z}/2\mathbb{Z})^n$ for `walsh_hadamard`), it fails fundamentally on **Non-Abelian** groups ($S_n, D_{2n}, Q_8, A_n, \operatorname{SL}_2(\mathbb{F}_p)$):

1. **Empirical Falsification of Scalar Characters on $S_3$ ([`EXP-0010`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) Experiment 1)**:
   Irreducible characters $\chi_\lambda(g) = \operatorname{Tr}(\rho_\lambda(g))$ are class functions ($\chi_\lambda(hgh^{-1}) = \chi_\lambda(g)$). Consequently, two distinct signals $f_1 \ne f_2 \in \mathbb{C}[S_3]$ supported on different transpositions $(12)$ vs. $(23)$ produce **100% identical scalar Gelfand spectra** `{'triv': 2.5, 'sign': -1.5, 'std': 2.5}`, losing $d_\lambda^2 - 1 = 3$ degrees of freedom on the 2D standard representation and making signal inversion impossible.
2. **Unlocking Phase 8 Representation Theory & Fixing Non-Unitary Canonical Reps**:
   [`EP-0210`](EP-0210-group-representations-character-tables-schurs-lemma.md), [`EP-0213`](EP-0213-induced-representations-and-frobenius-reciprocity.md), and [`EP-0266`](EP-0266-quiver-categorical-alignment-and-symmetric-representations.md) provide `FiniteGroup[G]` (`algebrax.group`) and `GroupRepresentation` (`algebrax.rep`). However, `symmetric_standard_rep(n)` and `alternating_standard_rep(n)` use an integral (non-orthogonal) basis where $\|M\|_F^2 \ne d_\lambda$ — causing Plancherel energy on $S_3$ to return $\frac{4}{3} \ne 1.0$ unless unitarized first! Adding Weyl's unitarian trick (`unitarize_representation`) makes every finite-group representation in AlgebraX immediately ready for unitary harmonic analysis, Diaconis random-walk mixing, and Group-Equivariant Neural Convolutions (`G-CNN`s).

---

## Rationale

Validated in [**EXP-0010**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) (Experiment 1) and hardened by the Grand Council against AlgebraX `v0.20.0` (`EP-0250`–`EP-0269`):

- **⚖️ Emmy Noether (Peter–Weyl Isomorphism, Unitarity Contract & Inner-Product Symmetry)**:
  Restores exact duality between non-commutative `MonoidAlgebra` $\mathbb{C}[G]$ (`Ring`, [`EP-0250`](EP-0250-protocol-integrity-law-witnesses-and-algebraic-soundness.md)) and $\widehat{G}$:
  $$\langle f, h \rangle_G = \sum_{g \in G} f(g)\,\overline{h(g)} = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)^\dagger\right)$$
  Explicitly separates **inversion & convolution** (valid for any invertible irreps via `group.inv(g)` — never silently approximating $\rho(g^{-1})$ by $\rho(g)^\dagger$) from **Plancherel & Diaconis bounds** (which strictly require unitary irreps). Aligns `plancherel_inner_product` to be linear in the first argument and conjugate-linear in the second (matching `InnerProductSpace` and `CharacterTable.inner_product`, calling `frobenius_inner(B, A)` since `matrix.frobenius_inner` conjugates its first argument).
- **⚡ Claude Shannon (Block-Diagonal Spectral Compression & $O(\text{nnz})$ Norms)**:
  Convolving two signals on $G$ costs $O(|G|^2)$ directly vs. $\sum_\lambda d_\lambda^3 \ll |G|^2$ in the Peter–Weyl basis, and $k$-step Markov convolution $P^{*k}$ reduces to $O(\log k)$ binary exponentiation $\hat{P}(\rho_\lambda)^k$. Plancherel norms and Diaconis bounds compute $\|\hat{f}(\rho_\lambda)\|_F^2 = \operatorname{Tr}(M^* M)$ directly via `matrix.frobenius_inner(M, M).real` in **$O(\text{nnz})$** instead of allocating $M^* M$ in $O(d_\lambda^3)$.
- **🧩 Bertrand Russell (Zero-Alias Discipline & Covariant Protocol Typing)**:
  Follows [`EP-0195`](EP-0195-canonical-core-consolidation.md) / `EXP-0007` by making a clean beta rename `transforms` → `harmonic` (zero permanent redirect aliases) and making `GroupRepresentation[K_co, G]` covariant in its read-only scalar type `K_co` so `ExplicitGroupRep[float, G]` passes `pyrefly` checking anywhere `GroupRepresentation[complex, G]` is expected.
- **🔬 Karl Popper (Falsifiable Oracles & Differential Verification)**:
  Every non-Abelian transform is verified against `MonoidAlgebra(ComplexField(), group).mul`, Burnside dimension sum, irrep unitarity, exact inversion, Plancherel inner product, and NumPy differential oracles (`np.fft.fft` on $C_n$, `np.linalg.matrix_power` on Cayley transition matrices), obeying [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) non-vacuous contracts and `NaN`-safe finite predicates.
- **🛡️ The Golem (Defensive Bounds & `steps == 0` Zero-Block Safety)**:
  Guards against `matrix.power({}, 0) == {}` (explicitly constructing $I_{d_\lambda}$ when `steps == 0` for pruned zero blocks such as uniform distributions), rejects `bool`, negative `steps`, non-positive `group_order`, `NaN`/`Inf` signal entries, empty `irreps`, and invalid probability distributions in `diaconis_upper_bound`.
- **💡 Richard Feynman (The Freshman Test)**:
  *"On a circle, shifting a wave only changes its phase, so frequencies are single complex numbers $e^{i\omega t}$. On a non-commutative group like triangle symmetries $S_3$, flipping and rotating don't commute—so each 'frequency' $\rho_\lambda$ is a tiny matrix, and multiplying Fourier coefficients is just matrix multiplication!"*

---

## Specification

### 0. Package Restructure (`src/algebrax/transforms.py` → `src/algebrax/harmonic/` & `src/algebrax/clifford.py`)

Following the [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md) package-promotion pattern:

1. Replace `src/algebrax/transforms.py` with package `src/algebrax/harmonic/`:
   - `src/algebrax/harmonic/__init__.py` — canonical public façade exporting all legacy harmonic transforms plus Phase 10 symbols (and `academic` submodule in [`EP-0232`](EP-0232-geometric-hodge-and-sheaf-spectral-wavelets.md)).
   - `src/algebrax/harmonic/_classical.py` — legacy `convolve`, `deconvolve`, `dft`, `idft`, `walsh_hadamard`, `iwalsh_hadamard`, `z_transform`, `iz_transform`, `hilbert`, `legendre_fenchel`, `gelfand_transform`.
   - `src/algebrax/harmonic/_group.py` — EP-0230 Non-Abelian Group FT, Peter–Weyl, Plancherel, and Diaconis mixing.
2. Move `lorentz_boost` from `transforms.py` to `src/algebrax/clifford.py` (exported in `algebrax.clifford.__all__` alongside `rotor_rotation`).
3. Update `src/algebrax/__init__.py` (`'harmonic'` replacing `'transforms'`), `docs/development/architecture.md`, `docs/concepts.md`, `docs/verification.md`, and `tests/algebrax/test_hygiene.py` (adding `test_harmonic_never_imports_verification`).

### 1. Representation Unitarization & Matrix Adjoint Prerequisites (`src/algebrax/matrix/`, `src/algebrax/rep/`)

```python
# src/algebrax/matrix/core.py (exported in algebrax.matrix)
def conjugate_transpose(matrix: SparseMatrix[K, N]) -> SparseMatrix[K, N]:
    r"""Return the Hermitian adjoint (conjugate transpose) $A^\dagger = \overline{A^T}$."""
    ...

# src/algebrax/rep/group.py (exported in algebrax.rep)
K_co = TypeVar('K_co', covariant=True)

@runtime_checkable
class GroupRepresentation(Protocol[K_co, G]):
    """Read-only GroupRepresentation protocol with covariant scalar parameter K_co."""
    @property
    def dimension(self) -> int: ...
    def __call__(self, g: G) -> SparseMatrix[int, K_co]: ...

def is_unitary_representation(
    rep: GroupRepresentation[Any, G],
    group: FiniteGroup[G],
    *,
    tol: float = 1e-9,
) -> bool:
    r"""Return True iff $\rho(g)^\dagger \rho(g) = I_d$ for all $g \in G$ within ``tol``."""
    ...

def unitarize_representation(
    rep: GroupRepresentation[Any, G],
    group: FiniteGroup[G],
    *,
    tol: float = 1e-12,
) -> ExplicitGroupRep[complex, G]:
    r"""Apply Weyl's unitarian trick to construct a unitarily equivalent representation.

    Computes the positive-definite Hermitian Gram matrix
    $H = \frac{1}{|G|} \sum_{g \in G} \rho(g)^\dagger \rho(g) = L L^\dagger$
    (via Hermitian Cholesky factorization) and returns $\tilde{\rho}(g) = L^\dagger \rho(g) (L^\dagger)^{-1}$,
    which satisfies $\tilde{\rho}(g)^\dagger \tilde{\rho}(g) = I_d$ for all $g \in G$.
    """
    ...
```

*(Note: `algebrax.matrix.decompose.cholesky` will be extended to handle Hermitian complex matrices cleanly — conjugating off-diagonal products $L_{ik} \overline{L_{jk}}$ — or an internal Hermitian Cholesky helper will be shared.)*

### 2. Non-Abelian Group Fourier Transform & Peter–Weyl Inversion (`src/algebrax/harmonic/_group.py`)

```python
from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping, Sequence
from typing import Any, TypeVar

from algebrax.group import FiniteGroup
from algebrax.rep import GroupRepresentation
from algebrax.typing import SparseMatrix, SparseVector

G = TypeVar('G', bound=Hashable)
IrrepId = TypeVar('IrrepId')
Scalar = int | float | complex


def group_fourier_transform(
    signal: SparseVector[G, Scalar],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    tol: float = 1e-12,
) -> dict[IrrepId, SparseMatrix[int, complex]]:
    r"""Compute the Non-Abelian Group Fourier Transform $\hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\,\rho_\lambda(g)$.

    Algebraic Signature:
        $\mathcal{F}_G: \mathbb{C}[G] \xrightarrow{\sim} \bigoplus_{\lambda \in \widehat{G}} M_{d_\lambda}(\mathbb{C})$

    Raises:
        ValueError: If ``irreps`` is empty, ``tol < 0`` / non-finite, or any signal value is ``NaN``/``Inf``.
    """
    ...


def inverse_group_fourier_transform(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, complex]:
    r"""Reconstruct $f(g) = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\rho_\lambda(g^{-1})\right)$.

    Uses ``group.inv(g)`` when ``group`` is a ``FiniteGroup``. If a raw ``Sequence[G]`` is
    supplied, ``inv_fn`` MUST be provided (raises ``ValueError`` otherwise); never silently
    approximates $\rho(g^{-1})$ via $\rho(g)^\dagger$.
    """
    ...


def group_spectral_convolve(
    f: SparseVector[G, Scalar],
    h: SparseVector[G, Scalar],
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, complex]:
    r"""Compute non-commutative group convolution $(f * h)(g) = \sum_{u \in G} f(u)h(u^{-1}g)$ via Peter–Weyl block-matrix multiplication $\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$."""
    ...


def plancherel_inner_product(
    spectrum_f: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    spectrum_h: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group_order: int,
    irreps_or_dims: Mapping[IrrepId, GroupRepresentation[Any, Any] | int],
) -> complex:
    r"""Compute spectral Plancherel inner product $\frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)^\dagger\right)$.

    Linear in ``spectrum_f`` and conjugate-linear in ``spectrum_h`` (matching ``InnerProductSpace``).
    Requires unitary irreps for isometry with $\sum_{g \in G} f(g)\overline{h(g)}$.
    Computed in $O(\text{nnz})$ via ``matrix.frobenius_inner(B, A)``.
    """
    ...


def plancherel_energy(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group_order: int,
    irreps_or_dims: Mapping[IrrepId, GroupRepresentation[Any, Any] | int],
) -> float:
    r"""Compute spectral Plancherel energy $\frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \|\hat{f}(\rho_\lambda)\|_F^2$."""
    ...


def group_power_spectrum(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
) -> dict[IrrepId, float]:
    r"""Compute the left- and right-translation-invariant power spectrum $\lambda \mapsto \|\hat{f}(\rho_\lambda)\|_F^2$."""
    ...
```

### 3. Diaconis Spectral Random-Walk Mixing (`src/algebrax/harmonic/_group.py`)

```python
def spectral_markov_walk(
    step_distribution: SparseVector[G, float],
    steps: int,
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, float]:
    r"""Compute the $k$-step Markov distribution $P^{*k}$ on $G$ via spectral matrix powers $\hat{P}(\rho_\lambda)^k$.

    Explicitly sets $\hat{P}(\rho_\lambda)^0 = I_{d_\lambda}$ when ``steps == 0`` (avoiding sparse
    zero-block collapse), rejects ``bool`` / negative ``steps`` and non-finite inputs, and strips
    numerical imaginary noise within ``tol`` (raising ``ValueError`` if genuinely complex).
    """
    ...


def diaconis_upper_bound(
    step_distribution: SparseVector[G, float],
    steps: int,
    group_order: int,
    non_trivial_irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    squared: bool = False,
    tol: float = 1e-12,
) -> float:
    r"""Evaluate the Diaconis–Shahshahani Upper Bound Lemma on Total Variation distance to uniformity:

    $$\|P^{*k} - U\|_{\mathrm{TV}}^2 \le \frac{1}{4} \sum_{\lambda \ne \mathrm{triv}} d_\lambda \|\hat{P}(\rho_\lambda)^k\|_F^2$$

    Returns the upper bound on $\|P^{*k} - U\|_{\mathrm{TV}}$ ($\sqrt{\cdot}$) by default, or the
    squared bound $\|P^{*k} - U\|_{\mathrm{TV}}^2$ when ``squared=True``. Validates that
    ``step_distribution`` is a valid finite probability distribution ($\ge 0$, summing to $1$ within ``tol``),
    enforces Burnside completeness $\sum_{\lambda \ne \mathrm{triv}} d_\lambda^2 = |G| - 1$ over
    ``non_trivial_irreps``, requires unitary non-trivial irreps, and explicitly uses $I_{d_\lambda}$ when ``steps == 0``.
    """
    ...
```

### 4. Mathematical Conventions & Implementation Guardrails

1. **Permutation Composition Convention**: AlgebraX's `symmetric_group(n)` (`src/algebrax/group/canonical.py`) uses **left-to-right** diagrammatic composition `symmetric_mul(p, q)(i) = q[p[i]]` (`EP-0250`). The earlier `EXP-0010` prototype used right-to-left composition and MUST NOT be copied verbatim; all tests and recipes must use `unitarize_representation(symmetric_standard_rep(3), symmetric_group(3))` or verified left-to-right homomorphisms.
2. **Abelian Sign Convention vs. `dft`**: Because `group_fourier_transform` uses $\hat{f}(\rho) = \sum_g f(g)\rho(g)$ (making $\widehat{f*h} = \hat{f}\hat{h}$ an algebra homomorphism) while `cyclic_rep(n, k)` uses $e^{+2\pi i k g / n}$ and `dft` uses $e^{-2\pi i k m / N}$, on $C_n$ we have `group_fourier_transform(f, {k: cyclic_rep(n, k)})[k][0][0] == dft(f)[(-k) % n]`. This frequency reversal $k \leftrightarrow -k \bmod n$ must be documented explicitly in docstrings and user guides.
3. **Dihedral Notation**: `dihedral_group(n)` in `algebrax.group` has order $2n$ (`dihedral_group(4)` is $D_8$ of order 8). Guides and tests use $D_{2n}$ notation consistently.
4. **Exception & Validation Contract (`TypeError` vs. `ValueError`)**: All new EP-0230 functions (`algebrax.harmonic._group`, `unitarize_representation`, `is_unitary_representation`, Hermitian `cholesky`, `verification._harmonic`) raise `TypeError` for wrong types (including `bool` where numeric/`int` is expected, non-`bool` `squared`, non-`int` sparse matrix keys, invalid `irreps_or_dims` entries) and `ValueError` for domain/range errors (negative/non-finite `tol`, negative `steps`, non-positive `group_order` or irrep `dimension`, `NaN`/`Inf` scalars or overflow, empty `irreps`, duplicate elements in raw `Sequence[G]`, extra spectrum keys, out-of-bounds matrix indices, missing `inv_fn`, Burnside dimension mismatch in `diaconis_upper_bound`, non-Hermitian/non-PD matrices, or non-unitary output from a non-homomorphism in `unitarize_representation`).
5. **Empty, Linearity & `NaN` Guards**: `group_fourier_transform({}, irreps)` validates `irreps` dimensions and returns `{lam: {} for lam in irreps}` (round-tripping cleanly to `{}`); signal entries are only skipped before accumulation when exactly zero (`vc == 0.0`) so sub-`tol` signals remain linear under summation and pruning occurs strictly post-accumulation; pruning is strictly `NaN`-preserving.

### 5. Verification Oracles, Differential Tests & Benchmarks

- **Axiomatic Oracles (`src/algebrax/verification/_harmonic.py`, re-exported in `algebrax.verification`)**:
  - `verify_representation_unitarity(rep, group, *, tol: float = 1e-9) -> bool`
  - `verify_peter_weyl_laws(signal_a, signal_b, group, irreps, *, tol: float = 1e-9) -> dict[str, bool]`:
    Adheres to [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) §1.1–1.4 (non-vacuous `_require_samples` plus non-empty `signal_a` and `signal_b` guards, `NaN`-safe finite predicates, independent per-axiom error isolation so broken/`NaN` irreps return `False` per axiom rather than crashing) and returns 8 verdicts:
    - `'burnside_dimension_sum'`: $\sum_\lambda d_\lambda^2 = |G|$
    - `'irreps_unitary'`: `all(is_unitary_representation(rho, group, tol=tol) for rho in irreps.values())`
    - `'inversion_a'`, `'inversion_b'`: exact Peter–Weyl reconstruction of `signal_a` and `signal_b`
    - `'convolution_homomorphism'`: `group_spectral_convolve(a, b, group, irreps)` matches `MonoidAlgebra(StandardField(complex, tol=...), key_op=group.mul, zero_key=group.identity).mul(a, b)`
    - `'plancherel_energy_a'`, `'plancherel_energy_b'`: $\sum_g |f(g)|^2 = \mathrm{plancherel\_energy}(\hat{f})$ for both `signal_a` and `signal_b`
    - `'plancherel_inner_product'`: $\sum_g a(g)\overline{b(g)} = \mathrm{plancherel\_inner\_product}(\hat{a}, \hat{b})$
- **Differential Oracles (`tests/verifications/differential/test_harmonic.py`)**:
  - $C_n$ vs. `np.fft.fft` (accounting for $k \leftrightarrow -k \bmod n$),
  - $S_3, D_8, Q_8$ spectral convolution vs. dense `np.matmul` on `regular_rep(G)` and `MonoidAlgebra.mul`,
  - `spectral_markov_walk` vs. `np.linalg.matrix_power` on Cayley transition matrices,
  - `diaconis_upper_bound` empirically bounding exact $\|P^{*k} - U\|_{\mathrm{TV}}$ and matching an exact dense NumPy Frobenius-norm oracle on $S_3, D_8, Q_8$,
  - Complex Hermitian `cholesky` and complex `unitarize_representation` on conjugated $Q_8$ vs. `np.linalg.cholesky`,
  - Hypothesis property-based differential verification of $S_3$ Peter–Weyl inversion, Plancherel energy, and non-commutative convolution.
- **Traceability & Benchmarks**:
  - Update `docs/verification.md` Section 2.4 (AST-verified by `tests/algebrax/test_hygiene.py`) and `EP-0003` Section 2 directory tree.
  - Add `harmonic-peter-weyl-convolve`, `harmonic-peter-weyl-convolve-d20`, `rep-unitarize`, and `harmonic-diaconis-bound` benchmarks in `benchmarks/test_benchmarks.py`.
  - Add `test_harmonic_never_imports_verification` in `tests/algebrax/test_hygiene.py` and keep zero `EP-XXXX`/`EXP-XXXX` tags in `src/` and `docs/guide/`.

---

## Backwards Compatibility

**Intentional Beta Restructure (`0.21.0`)**:
- `algebrax.transforms` is renamed and promoted to **`algebrax.harmonic`** (`algebrax.harmonic.dft`, `algebrax.harmonic.gelfand_transform`, etc.).
- `lorentz_boost` is relocated from `algebrax.transforms` to **`algebrax.clifford.lorentz_boost`**.
- All existing classical transform function signatures remain unchanged inside `algebrax.harmonic`.
- `GroupRepresentation` scalar covariance (`K_co`) and `unitarize_representation` / `conjugate_transpose` are strictly backwards-compatible additions.

---

## How to Teach This / Documentation Plan

- **User Guide**: Move/update `docs/guide/transforms/spectral.md` → `docs/guide/harmonic/spectral.md` (registered in `zensical.toml` Section 6) with sections on Non-Abelian Group Fourier Transforms ($S_3$, $D_8$, $Q_8$), Weyl unitarization of `symmetric_standard_rep`, why 1D characters collide on non-central signals, and the `cyclic_rep` vs. `dft` sign convention. Document `lorentz_boost` in the Clifford guide.
- **Recipe**: Add `recipes/diaconis_card_shuffling_fourier.py` (and synced `.ipynb`) analyzing random transposition / riffle shuffles on $S_n$ via Peter–Weyl spectral decay.

---

## Reference Implementation

Prototyped in [`references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py) (Experiment 1; note left-to-right permutation adaptation required for `v0.20+`).

---

## Rejected Ideas

1. **Overloading `gelfand_transform` to Return Mixed Scalar/Matrix Dicts**:
   - *Rejected*: Violates Golem type safety (`dict[C, complex]` vs. `dict[IrrepId, SparseMatrix[int, complex]]`). Keeping `gelfand_transform` typed for 1D characters and `group_fourier_transform` typed for matrix representations preserves static type clarity.
2. **Keeping Both `algebrax.harmonic` and Permanent `algebrax.transforms.harmonic` / `algebrax.transforms.spatial` Redirects**:
   - *Rejected*: Violates Russell's canonical-surface / zero-alias rule (`EP-0195` / `EXP-0007`) by introducing dual import paths for every function and a 1-function `spatial` subpackage for `lorentz_boost`. Since AlgebraX is in `0.x` beta, a clean rename to `algebrax.harmonic` + moving `lorentz_boost` to `algebrax.clifford` avoids permanent alias debt.
3. **Including Full Non-Abelian `group_bispectrum` in EP-0230**:
   - *Rejected / Deferred*: Computing a general non-Abelian bispectrum requires explicit Clebsch–Gordan intertwiners $C_{\lambda_1, \lambda_2 \to \mu}$ and multiplicity indexing when $m_\mu > 1$. Shipping the clean translation-invariant `group_power_spectrum` now and deferring Clebsch–Gordan bispectra avoids an ad-hoc API.
4. **Silently Approximating $\rho(g^{-1}) \approx \rho(g)^\dagger$ When Given a Raw `Sequence[G]`**:
   - *Rejected*: Mathematically unsound for non-unitary representations (including AlgebraX's own `symmetric_standard_rep(n)`). Requiring `FiniteGroup[G]` or explicit `inv_fn` guarantees exact inversion for all invertible representations.

---

## Open Questions

- [ ] Adding Clausen's subgroup-chain FFT ($S_n \supset S_{n-1} \supset \dots \supset S_1$) and Young's Orthogonal Form canonical irrep generators for $S_n$ ($n \ge 4$) in a future representation-theory enhancement.
- [ ] Adding canonical unitary irrep-set helpers (`dihedral_irreps`, `quaternion_irreps`, `symmetric_3_irreps`) in `algebrax.rep.canonical` alongside `EP-0230` to make tutorials and tests ergonomics-first.
- [ ] Clebsch–Gordan non-Abelian `group_bispectrum` built on `rep.tensor_product_rep`, `reynolds_average`, and `algebrax.tensor.einsum`.

---

## Change Log

* **2026-11-14:**
  * Initial Draft authored for Phase 10 from `EXP-0010`.
* **2026-11-15:**
  * Updated imports and signatures to reference `algebrax.rep.GroupRepresentation[complex, G]` and `algebrax.group.FiniteGroup[G]`.
* **2026-11-26:**
  * Aligned with Phase 8.5 (`EP-0250`–`EP-0254`): noted non-commutative `MonoidAlgebra`, flat `GroupRepresentation`, unified permutation composition, immutable `ExplicitGroupRep` returns, public `algebrax.group` import, modular `src/algebrax/verification/` path, and `docs/guide/transforms/spectral.md`.
* **2026-12-08:**
  * Incorporated Grand Council v0.20.0 pre-implementation audit revisions: promoted `algebrax.transforms` → `algebrax.harmonic` package and relocated `lorentz_boost` to `algebrax.clifford`; added `unitarize_representation` / `is_unitary_representation` (resolving non-unitary `symmetric_standard_rep`), `matrix.conjugate_transpose`, and covariant `GroupRepresentation[K_co, G]`; fixed `steps == 0` zero-block bug, `Sequence[G]` inversion contract, `plancherel_inner_product` conjugation convention, and `diaconis_upper_bound` TV vs. squared-TV clarity; reconciled Abstract/Spec symbols (`group_power_spectrum`, deferred `group_bispectrum`); added full `EP-0003` / `EP-0268` verification, differential oracle, hygiene, and benchmark deliverables.
* **2026-12-09:**
  * Promoted to **Final**. Implemented `algebrax.harmonic` (`_classical.py`, `_group.py`, `__init__.py`), relocated `lorentz_boost` to `algebrax.clifford`, added `matrix.conjugate_transpose`, Hermitian `cholesky`, covariant `GroupRepresentation[K_co, G]`, `unitarize_representation` / `is_unitary_representation`, `verification._harmonic` (`verify_representation_unitarity`, `verify_peter_weyl_laws`), NumPy differential oracles, hygiene invariants, benchmarks, `recipes/diaconis_card_shuffling_fourier.{py,ipynb}`, and `docs/guide/harmonic/spectral.md`.
  * Applied post-implementation Grand Council hardening pass: scale-relative PSD floor & sparse inner-product in Hermitian `cholesky`; strict key/type/finiteness validation, single-evaluation Gram caching, sparse symmetrization, direct upper-triangular back-substitution, and post-unitarization verification in `rep/group.py`; unified `TypeError`/`ValueError` contract, Burnside completeness in `diaconis_upper_bound`, post-accumulation signal pruning, $O(\min(\mathrm{nnz}))$ trace product, and single-pass Frobenius norms in `harmonic/_group.py`; symmetric `'plancherel_energy_b'`, non-empty signal guards, and per-axiom exception isolation in `verification._harmonic`; expanded unit/falsification/differential/Hypothesis tests, $D_{20}$/unitarization/Diaconis benchmarks, and documentation/recipe accuracy fixes.
