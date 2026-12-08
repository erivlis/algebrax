---
title: "EP-0232: Geometric, Simplicial Hodge & Cellular Sheaf Spectral Wavelets"
description: "Introduce matrix-free Chebyshev spectral filtering, tight-frame spectral wavelets, and Hodge band filtering in algebrax.harmonic (plus O(N^3) exact eigenbasis transforms in algebrax.harmonic.academic) across Graph, Hodge, Sheaf, and Connection Laplacians."
icon: lucide/activity
status: draft
---

# EP-0232: Geometric, Simplicial Hodge & Cellular Sheaf Spectral Wavelets

| Field             | Value                                                                                          |
|:------------------|:-----------------------------------------------------------------------------------------------|
| **EP**            | 0232                                                                                           |
| **Title**         | Geometric, Simplicial Hodge & Cellular Sheaf Spectral Wavelets                                 |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                    |
| **Sponsor**       | Core Maintainers                                                                               |
| **Delegate**      | ⚡ Shannon (Matrix-Free Chebyshev Recurrence), ⚖️ Noether (Hodge Spectral Bands) & 🔬 Popper    |
| **Status**        | Draft                                                                                          |
| **Type**          | Standards Track                                                                                |
| **Created**       | 2026-11-14                                                                                     |
| **Updated**       | 2026-12-08                                                                                     |
| **Replaces**      | —                                                                                              |
| **Superseded-By** | —                                                                                              |

---

## Abstract

This proposal bridges `algebrax.harmonic` ([`EP-0230`](EP-0230-non-abelian-group-fourier-transforms-and-peter-weyl.md)) and `algebrax.analysis` with all **four** positive-semidefinite geometric Laplacians in AlgebraX — Graph ($L_0$, [`EP-0152`](EP-0152-spectral-graph-theory-laplacian.md)), Simplicial Hodge ($L_k$, [`EP-0160`](EP-0160-discrete-exterior-calculus-and-hodge-decomposition.md)), Cellular/Functorial Sheaf ($L_{\mathcal{F}}$, [`EP-0161`](EP-0161-cellular-sheaves-and-network-laplacians.md) / [`EP-0202`](EP-0202-functorial-sheaves-and-categorical-dec.md)), and Orthogonal Connection ($L_\nabla$, [`EP-0203`](EP-0203-discrete-fiber-bundles-and-gauge-connections.md)) — introducing **strictly sparse matrix-free spectral filtering & wavelets** in the core namespace alongside opt-in $O(N^3)$ exact eigenbasis inspection in `algebrax.harmonic.academic`:

1. **Topology Laplacian Component Splitters (`hodge_laplacian_components`, `build_sheaf_laplacian_components`)**:
   Exposes $(L_k^{\text{down}}, L_k^{\text{up}})$ directly from `SparseChainComplex`, `algebrax.topology.dec`, and `algebrax.topology.sheaf` so callers never need to reconstruct $D_k^T D_k$ and $D_{k+1} D_{k+1}^T$ manually.
2. **Matrix-Free Chebyshev Polynomial Spectral Filtering (`estimate_lambda_max`, `chebyshev_coefficients`, `chebyshev_spectral_filter`)**:
   Evaluates any spectral filter $g(\mathcal{L})f \approx \frac{1}{2}c_0 f + \sum_{k=1}^K c_k T_k(\tilde{\mathcal{L}})f$ via sparse Clenshaw/Chebyshev recurrence in **$O(K \cdot \text{nnz})$** — accepting either any sparse PSD Laplacian `SparseMatrix` or a matrix-free callable `LinearOperator` (avoiding $B^T B$ clique fill-in), with guaranteed Gershgorin upper bounds, exact $\lambda_{\max} = 0$ handling, isolated-node preservation, and opt-in Jackson damping.
3. **Tight-Frame Spectral Graph, Hodge, Sheaf & Connection Wavelets (`SpectralWaveletResult`, `spectral_wavelet_transform`, `inverse_spectral_wavelet_transform`)**:
   Constructs multiscale spectral wavelet frames $\{T_g^{t_s} f\}$ using Meyer/Shuman tight-frame kernels by default ($h(\lambda)^2 + \sum_{s} g(t_s \lambda)^2 \equiv 1$), guaranteeing Parseval energy conservation and exact closed-form synthesis via `inverse_spectral_wavelet_transform`, alongside classic Hammond spline/Mexican-hat presets.
4. **Simplicial Hodge Band Spectral Filter (`hodge_spectral_filter`)**:
   Decomposes and filters $k$-cochain signals (preserving `Cochain` carriers) independently across **Harmonic** ($\ker L_k$), **Gradient** ($\operatorname{im} L_k^{\text{down}}$), and **Curl** ($\operatorname{im} L_k^{\text{up}}$) spectral bands using the zero-mode-consistent shifted decomposition and independent upper/lower spectral bounds.
5. **Academic Exact Eigenbasis Fourier Transform (`algebrax.harmonic.academic.spectral_fourier_transform`, `inverse_spectral_fourier_transform`)**:
   Mirrors `algebrax.matrix.academic` (emitting `PerformanceWarning`) to provide exact $O(N^3)$ Jacobi eigenbasis transforms on small complexes ($N \le 150$) uniformly across all 4 Laplacians, while keeping the core `algebrax.harmonic` namespace 100% sparse and basis-invariant.

---

## Motivation

AlgebraX provides four PSD geometric Laplacians (`laplacian_matrix`, `hodge_laplacian`, `sheaf_laplacian` / `build_sheaf_laplacian`, and `build_connection_laplacian`), yet:

1. **No Matrix-Free Spectral Filter or Wavelet Layer**: Users can construct $\mathcal{L}$, but there is no sparse API to evaluate heat/band-pass filters $g(\mathcal{L})f$ or localized multiscale wavelets without paying $O(N^3)$ eigendecomposition cost.
2. **Avoiding $O(N^3)$ Full Eigendecomposition & $B^T B$ Fill-In**: Hammond, Vandergheynst & Gribonval ([HAMMOND-2009]) showed that Chebyshev polynomial approximation $T_k(\tilde{\mathcal{L}})f$ requires **only $K$ sparse matrix-vector products**, running **60x faster** (`0.24 ms` vs. `14.42 ms` with `1.80e-09` relative accuracy in [`EXP-0010`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) Experiment 4). Accepting matrix-free callables `lambda x: mat_vec(B_t, mat_vec(B, x))` also avoids $O(d^2)$ clique fill-in when squaring boundary operators on high-degree hubs.
3. **Zero-Mode-Safe Curl/Gradient Filtering on Edge Flows**: Naive summation $g_{\text{grad}}(L_k^{\text{down}})f + g_{\text{curl}}(L_k^{\text{up}})f$ double-counts $\lambda = 0$ kernels because $L_k^{\text{down}}$ vanishes on both curl and harmonic subspaces while $L_k^{\text{up}}$ vanishes on both gradient and harmonic subspaces. Proper shifted band filtering $g_{\text{harm}} f + \tilde{g}_{\text{grad}}(L_k^{\text{down}}) f + \tilde{g}_{\text{curl}}(L_k^{\text{up}}) f$ with factored $q(L)(Lf)$ zero-mode annihilation eliminates both zero-mode double-counting and Gibbs ringing.

---

## Rationale

Validated in [**EXP-0010**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) (Experiment 4) and hardened by the Grand Council against AlgebraX `v0.20.0` (`EP-0250`–`EP-0269`):

- **⚡ Claude Shannon (Matrix-Free Sparse Clenshaw Recurrence & Unified Operator Interface)**:
  Operates directly on AlgebraX's unboxed `SparseMatrix[K, float]` and `SparseVector[K, float]` via `algebrax.matrix.mat_vec`, `vec_axpy`, and `vec_scale` (`EP-0251` $O(\text{nnz})$ kernels), plus `analysis.normed.norm_operator_inf` for $O(\text{nnz})$ Gershgorin upper bounds. Supports matrix-free callables to avoid materializing $B^T B$ on dense stars.
- **⚖️ Emmy Noether (Hodge Orthogonality, Shifted Band Decomposition & Tight-Frame Inverse Symmetry)**:
  Because $L_k^{\text{down}} L_k^{\text{up}} = \mathbf{0}$, $\mathbb{R}^{N_k} = \operatorname{im}(L_k^{\text{down}}) \oplus \operatorname{im}(L_k^{\text{up}}) \oplus \ker(L_k)$ decomposes orthogonally. Every smooth filter satisfying $g_{\text{grad}}(0) = g_{\text{curl}}(0) = g_{\text{harm}}$ writes uniquely as:
  $$H(f) = g_{\text{harm}}\, f + \tilde{g}_{\text{grad}}(L_k^{\text{down}})\, f + \tilde{g}_{\text{curl}}(L_k^{\text{up}})\, f, \qquad \tilde{g}_{\bullet}(0) = 0$$
  where factoring $\tilde{g}(\lambda) = \lambda\, q(\lambda)$ and evaluating $q(L)(Lf)$ annihilates the orthogonal subspace to machine precision regardless of polynomial order $K$. For wavelets, defaulting to a Meyer/Shuman tight frame gives exact Parseval energy conservation and closed-form `inverse_spectral_wavelet_transform` symmetry.
- **🛡️ The Golem (Guaranteed Spectral Bounds, $\lambda_{\max} = 0$ Safety & Isolated Keys)**:
  Underestimating $\lambda_{\max}$ causes exponential Chebyshev blow-up ($|T_k(1+\epsilon)| \to \infty$), so Gershgorin's guaranteed upper bound $\max_i (L_{ii} + \sum_{j \ne i}|L_{ij}|)$ is the safe default. Zero Laplacians ($\lambda_{\max} = 0$: empty, edgeless, or triangle-free complexes) fast-path cleanly to $g(0) \cdot f$ without `ZeroDivisionError`; isolated vertices/simplices omitted from sparse Laplacians are preserved as exact $\lambda = 0$ modes; `order == 0` is handled without `IndexError`; `NaN`/`Inf` kernel values and parameters are rejected strictly (matching `analysis.metric_geometry._require_finite`).
- **🧩 Bertrand Russell (Typed Result Containers & Academic Isolation)**:
  Replaces heterogeneous `dict[int | str, ...]` returns with frozen `@dataclass(frozen=True, slots=True)` `SpectralWaveletResult[K]`. Isolates $O(N^3)$ basis-dependent eigenbasis transforms inside `algebrax.harmonic.academic` (mirroring `algebrax.matrix.academic` and emitting `PerformanceWarning`), keeping the core namespace strictly $O(K\cdot\text{nnz})$ and basis-invariant.
- **🔬 Karl Popper (Polynomial Exactness, Parseval & SciPy Differential Oracles)**:
  Verifies degree-$\le K$ polynomial exactness, tight-frame Parseval conservation & reconstruction, Hodge band orthogonality, and differential agreement against dense `scipy.linalg.eigh` ($U\, g(\Lambda)\, U^T f$) across Graph, Hodge, Sheaf, and Connection Laplacians using `converters.to_numpy(..., return_keys=True)` (`EP-0268`).
- **💡 Richard Feynman (The Freshman Test)**:
  *"How do you build a wavelet on an irregular network where you can't just 'stretch' $x \to x/s$? You let a drop of heat diffuse across the edges using the Laplacian $e^{-tL}$, and take the difference between two time scales—and with Chebyshev polynomials, you just hop from neighbor to neighbor $K$ times without ever finding a single eigenvalue!"*

---

## Specification

### 1. Topology Laplacian Component Splitters (`src/algebrax/topology/homology.py`, `dec.py`, `sheaf.py`)

```python
# src/algebrax/topology/homology.py — method on SparseChainComplex
def hodge_laplacian_components(
    self,
    k: int,
    semiring: Semiring[Any] | None = None,
) -> tuple[SparseMatrix[int, Any], SparseMatrix[int, Any]]:
    r"""Return $(L_k^{\text{down}}, L_k^{\text{up}}) = (D_k^T D_k,\; D_{k+1} D_{k+1}^T)$ separately."""
    ...

# src/algebrax/topology/dec.py (re-exported via algebrax.topology and algebrax.analysis)
def hodge_laplacian_components(
    complex_obj: SimplicialComplex,
    k: int,
    semiring: Semiring[Any] | None = None,
) -> tuple[SparseMatrix[Simplex, Any], SparseMatrix[Simplex, Any]]:
    r"""Return simplex-keyed $(L_k^{\text{down}}, L_k^{\text{up}})$ components of the $k$-th Hodge Laplacian."""
    ...

# src/algebrax/topology/sheaf.py (re-exported via algebrax.topology)
def build_sheaf_laplacian_components(
    sheaf: FunctorialCellularSheaf,
    k: int = 0,
) -> tuple[SparseMatrix[CellStalkCoord, float], SparseMatrix[CellStalkCoord, float]]:
    r"""Return $(L_k^{\text{down}}, L_k^{\text{up}}) = (\delta^{k-1}(\delta^{k-1})^T,\; (\delta^k)^T \delta^k)$ separately."""
    ...
```

### 2. Matrix-Free Chebyshev Filtering & Tight-Frame Wavelets (`src/algebrax/harmonic/_spectral.py`, re-exported in `algebrax.harmonic` & `algebrax.analysis`)

```python
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

from algebrax.typing import SparseMatrix, SparseVector

K = TypeVar('K')
LinearOp = SparseMatrix[K, float] | Callable[[SparseVector[K, float]], dict[K, float]]


@dataclass(frozen=True, slots=True)
class SpectralWaveletResult(Generic[K]):
    """Typed multiscale spectral wavelet decomposition."""

    scaling: dict[K, float]
    wavelets: tuple[dict[K, float], ...]
    scales: tuple[float, ...]
    lambda_max: float


def estimate_lambda_max(
    laplacian: SparseMatrix[K, float],
    *,
    method: Literal['gershgorin', 'power'] = 'gershgorin',
    safety_factor: float = 1.02,
    max_iter: int = 64,
    tol: float = 1e-6,
) -> float:
    r"""Estimate an upper bound on $\lambda_{\max}(\mathcal{L})$ for a PSD sparse Laplacian.

    - ``method='gershgorin'`` (default): $O(\text{nnz})$ guaranteed upper bound
      $\max_i (L_{ii} + \sum_{j \ne i} |L_{ij}|)$ (returns ``0.0`` for empty/zero Laplacians).
    - ``method='power'``: power-iteration estimate scaled by ``safety_factor`` and capped by Gershgorin.
    """
    ...


def chebyshev_coefficients(
    kernel_fn: Callable[[float], float],
    lambda_max: float,
    order: int = 12,
    *,
    quadrature_points: int | None = None,
    jackson_damping: bool = False,
) -> tuple[float, ...]:
    r"""Compute Gauss–Chebyshev quadrature coefficients $(c_0, c_1, \dots, c_K)$ of $g(\lambda)$ on $[0, \lambda_{\max}]$.

    Validates ``order >= 0`` (rejecting ``bool``), finite ``lambda_max > 0``, and finite kernel outputs.
    Optional ``jackson_damping=True`` applies Jackson attenuation weights to suppress Gibbs ringing.
    """
    ...


def chebyshev_spectral_filter(
    laplacian: LinearOp[K],
    signal: SparseVector[K, float],
    kernel_fn: Callable[[float], float],
    *,
    lambda_max: float | None = None,
    order: int = 12,
    quadrature_points: int | None = None,
    jackson_damping: bool = False,
    tol: float = 1e-12,
) -> dict[K, float]:
    r"""Apply spectral filter $g(\mathcal{L})\,f \approx \frac{1}{2}c_0 f + \sum_{k=1}^K c_k T_k(\tilde{\mathcal{L}})f$ via sparse Clenshaw recurrence.

    Works polymorphically on Graph ($L_0$), Simplicial Hodge ($L_k$), Cellular/Functorial Sheaf ($L_{\mathcal{F}}$),
    and Orthogonal Connection ($L_\nabla$) Laplacians, as well as matrix-free ``Callable`` operators
    (when ``lambda_max`` is supplied). Handles $\lambda_{\max} = 0$ via $g(0) \cdot f$, preserves isolated
    signal keys as exact $\lambda = 0$ modes, handles ``order == 0``, and applies ``NaN``-preserving pruning.
    """
    ...


def meyer_tight_frame_kernels(
    scales: Sequence[float],
    lambda_max: float,
) -> tuple[Callable[[float], float], tuple[Callable[[float], float], ...]]:
    r"""Construct Shuman/Meyer scaling and wavelet kernels satisfying $h(\lambda)^2 + \sum_s g_s(\lambda)^2 = 1$ on $[0, \lambda_{\max}]$."""
    ...


def hammond_wavelet_kernel(x: float) -> float:
    r"""Classic Hammond–Vandergheynst–Gribonval band-pass kernel $g(x) = x^2 e^{-x^2}$ (vanishes at $x = 0$)."""
    ...


def spectral_wavelet_transform(
    laplacian: LinearOp[K],
    signal: SparseVector[K, float],
    scales: Sequence[float],
    *,
    wavelet_kernel: Callable[[float], float] | None = None,
    scaling_kernel: Callable[[float], float] | None = None,
    lambda_max: float | None = None,
    order: int = 20,
    tol: float = 1e-12,
) -> SpectralWaveletResult[K]:
    r"""Compute the multiscale spectral wavelet transform using Chebyshev polynomial approximation.

    When both ``wavelet_kernel`` and ``scaling_kernel`` are ``None``, defaults to the Meyer/Shuman
    tight frame (guaranteeing Parseval energy conservation and exact reconstruction via
    ``inverse_spectral_wavelet_transform``).
    """
    ...


def inverse_spectral_wavelet_transform(
    laplacian: LinearOp[K],
    wavelet_result: SpectralWaveletResult[K],
    *,
    wavelet_kernel: Callable[[float], float] | None = None,
    scaling_kernel: Callable[[float], float] | None = None,
    order: int = 20,
    tol: float = 1e-12,
) -> dict[K, float]:
    r"""Reconstruct $f = T_h(T_h f) + \sum_{s=1}^S T_g^{t_s}(T_g^{t_s} f)$ from a tight-frame ``SpectralWaveletResult``."""
    ...
```

### 3. Simplicial Hodge Band Spectral Filter (`src/algebrax/harmonic/_spectral.py`)

```python
def hodge_spectral_filter(
    lower_laplacian: SparseMatrix[K, float],
    upper_laplacian: SparseMatrix[K, float],
    cochain: SparseVector[K, float],
    *,
    grad_kernel: Callable[[float], float],
    curl_kernel: Callable[[float], float],
    harmonic_gain: float = 1.0,
    lambda_max_down: float | None = None,
    lambda_max_up: float | None = None,
    order: int = 12,
    jackson_damping: bool = False,
    tol: float = 1e-12,
) -> dict[K, float]:
    r"""Filter a $k$-cochain independently across gradient ($\operatorname{im} L_k^{\text{down}}$), curl ($\operatorname{im} L_k^{\text{up}}$), and harmonic ($\ker L_k$) bands.

    Evaluates the zero-mode-consistent shifted decomposition:
        $H(f) = g_{\text{harm}}\, f + \tilde{g}_{\text{grad}}(L_k^{\text{down}})\, f + \tilde{g}_{\text{curl}}(L_k^{\text{up}})\, f$
    with independent spectral bounds ``lambda_max_down`` and ``lambda_max_up``.

    Contract on $\lambda = 0$:
        For smooth band filters satisfying $g_{\text{grad}}(0) = g_{\text{curl}}(0) = g_{\text{harm}}$
        (equivalently $\tilde{g}_{\text{grad}}(0) = \tilde{g}_{\text{curl}}(0) = 0$), factoring
        $\tilde{g}(\lambda) = \lambda\, q(\lambda)$ and evaluating $q(L)(Lf)$ guarantees machine-precision
        annihilation of orthogonal subspaces without zero-mode double counting.
        (For discontinuous step projections where $g_{\text{grad}}(0^+) \ne g_{\text{harm}}$ or
        $g_{\text{curl}}(0^+) \ne g_{\text{harm}}$, use ``algebrax.topology.helmholtz_hodge_decomposition``
        before applying band gains, or pass ``jackson_damping=True`` to suppress Gibbs ringing.)

    Accepts both plain ``Mapping`` vectors and ``Cochain`` instances (preserving ``Cochain``
    return type when given a ``Cochain`` input).
    """
    ...
```

*(Note on Dependency Acyclicity: `src/algebrax/harmonic/_spectral.py` imports ONLY `algebrax.matrix`, `algebrax.analysis.normed` (or computes Gershgorin inline in 4 lines), and `algebrax.typing` — never `algebrax.topology` — preserving `Cochain` via a lightweight structural check or wrapping helper without creating a `topology ↔ harmonic` circular import. Canonical exports live in `algebrax.harmonic` and are re-exported in `algebrax.analysis`.)*

### 4. Academic Exact Eigenbasis Transforms (`src/algebrax/harmonic/academic.py`)

Mirrors `algebrax.matrix.academic` (reusing `algebrax.matrix.academic.PerformanceWarning` and `algebrax.matrix.decompose._symmetric_jacobi_eigh`):

```python
@dataclass(frozen=True, slots=True)
class SpectralFourierResult(Generic[K]):
    """Exact $O(N^3)$ eigenbasis spectral transform result (academic / small complexes)."""

    eigenvalues: tuple[float, ...]
    coefficients: tuple[float, ...]
    basis: tuple[tuple[float, ...], ...]
    keys: tuple[K, ...]


def spectral_fourier_transform(
    laplacian: SparseMatrix[K, float],
    signal: SparseVector[K, float],
    *,
    tol: float = 1e-12,
) -> SpectralFourierResult[K]:
    r"""Compute the exact Laplacian Fourier Transform $\hat{f} = U^T f$ via symmetric Jacobi eigendecomposition.

    WARNING: $O(N^3)$ dense time and $O(N^2)$ memory; emits ``PerformanceWarning``.
    Individual eigenmode coefficients are basis-dependent on degenerate eigenspaces (only
    eigenspace projections and $g(\mathcal{L})f$ are canonical). Works uniformly on Graph,
    Hodge, Sheaf, and Connection Laplacians.
    """
    ...


def inverse_spectral_fourier_transform(
    result: SpectralFourierResult[K],
    *,
    tol: float = 1e-12,
) -> dict[K, float]:
    r"""Reconstruct $f = U \hat{f}$ from a ``SpectralFourierResult``."""
    ...
```

### 5. Verification Oracles, Differential Tests & Benchmarks

- **Axiomatic Oracles (`src/algebrax/verification/_harmonic.py`, re-exported in `algebrax.verification`)**:
  All adhere to [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) §1.1–1.4 (`_require_samples`, `NaN`-safe finite predicates, independent axiom reporting):
  - `verify_chebyshev_spectral_filter(laplacian, signal, *, order: int = 12, tol: float = 1e-9) -> dict[str, bool]`:
    Checks degree-$\le K$ polynomial exactness ($p(\mathcal{L})f$ vs. exact matrix polynomial evaluation), linearity, constant/zero-mode preservation, and $\lambda_{\max} = 0$ handling.
  - `verify_spectral_wavelet_frame(laplacian, signal, scales, *, order: int = 20, tol: float = 1e-6) -> dict[str, bool]`:
    Checks Meyer tight-frame Parseval energy conservation $\|T_h f\|_2^2 + \sum_s \|T_g^{t_s} f\|_2^2 = \|f\|_2^2$ and exact reconstruction `inverse_spectral_wavelet_transform`.
  - `verify_hodge_spectral_filter(lower_laplacian, upper_laplacian, cochain, *, order: int = 12, tol: float = 1e-9) -> dict[str, bool]`:
    Checks shifted zero-mode consistency, factored gradient/curl band orthogonality ($\langle H_{\text{grad}}(f), H_{\text{curl}}(f) \rangle = 0$), and annihilation of orthogonal bands by smooth $\lambda\, q(\lambda)$ band kernels.
- **Differential Oracles (`tests/verifications/differential/test_harmonic.py`)**:
  - Compares `chebyshev_spectral_filter`, `spectral_wavelet_transform`, `hodge_spectral_filter`, and `harmonic.academic.spectral_fourier_transform` against exact `scipy.linalg.eigh` ($U\, g(\Lambda)\, U^T f$) and `scipy.linalg.expm(-t * L) @ f` across all 4 Laplacians (**Graph**, **Simplicial Hodge**, **Cellular & Functorial Sheaf**, and **Orthogonal Connection**) using `converters.to_numpy(..., return_keys=True)` (`EP-0268`).
  - Optional `graphblas` `mxv` cross-check for sparse Chebyshev matvecs (`requires_graphblas`).
- **Traceability & Benchmarks**:
  - Update `docs/verification.md` Section 2.4 (AST-verified by `test_hygiene.py`) and `EP-0003` Section 2 directory tree.
  - Add `harmonic-chebyshev-filter` benchmark comparing $O(K\cdot\text{nnz})$ Chebyshev vs. dense eigendecomposition in `benchmarks/test_benchmarks.py`.
  - Keep zero `EP-XXXX`/`EXP-XXXX` strings in `src/` and `docs/guide/`.

---

## Backwards Compatibility

Strictly additive on top of `EP-0230`'s `algebrax.harmonic` package. Adds `estimate_lambda_max`, `chebyshev_coefficients`, `chebyshev_spectral_filter`, `meyer_tight_frame_kernels`, `hammond_wavelet_kernel`, `SpectralWaveletResult`, `spectral_wavelet_transform`, `inverse_spectral_wavelet_transform`, `hodge_spectral_filter`, and `algebrax.harmonic.academic` (`SpectralFourierResult`, `spectral_fourier_transform`, `inverse_spectral_fourier_transform`), re-exporting core spectral utilities in `algebrax.analysis` and adding `hodge_laplacian_components` / `build_sheaf_laplacian_components` in `algebrax.topology`.

---

## How to Teach This / Documentation Plan

- **User Guide**: Add `docs/guide/topology/spectral_wavelets.md` (registered in `zensical.toml` Section 5) covering Chebyshev spectral filtering, Meyer tight-frame wavelets, zero-mode-safe Hodge band filtering, Connection Laplacians, and `harmonic.academic` exact eigenbasis inspection; cross-link from `docs/guide/harmonic/spectral.md`.
- **Recipe**: Add `recipes/simplicial_hodge_wavelet_denoising.py` (and synced `.ipynb`) demonstrating vortex-preserving edge-flow denoising on a 2D mesh with holes.

---

## Reference Implementation

Prototyped and verified in [`references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py) (Experiment 4; hardened in production to fix the prototype's $\lambda_{\max} = 0$ `ZeroDivisionError`, `order == 0` `IndexError`, and `hodge_spectral_filter` zero-mode double-counting).

---

## Rejected Ideas

1. **Requiring `scipy.sparse.linalg.eigsh` for Graph/Hodge/Sheaf Filtering**:
   - *Rejected*: Violates the zero-heavy-dependency pure-Python mandate and is unnecessary when Clenshaw/Chebyshev polynomial recurrence evaluates $g(\mathcal{L})f$ directly via sparse `dict` matrix-vector products.
2. **Placing $O(N^3)$ Exact Eigenbasis Transforms in the Top-Level `algebrax.harmonic` Namespace**:
   - *Rejected*: Risks users accidentally invoking $O(N^3)$ dense eigendecomposition instead of $O(K\cdot\text{nnz})$ Chebyshev filtering and obscures degenerate-eigenspace basis non-uniqueness. Isolating exact eigenbasis transforms under `algebrax.harmonic.academic` (with `PerformanceWarning`) mirrors `algebrax.matrix.academic` cleanly.
3. **Naive Unshifted Sum $g_{\text{grad}}(L^{\text{down}})f + g_{\text{curl}}(L^{\text{up}})f$ in `hodge_spectral_filter`**:
   - *Rejected*: Mathematically incorrect whenever $g_{\text{grad}}(0) \ne 0$ or $g_{\text{curl}}(0) \ne 0$ because both operators vanish on each other's images and on $\ker L_k$. Replaced with the exact shifted decomposition and factored $q(L)(Lf)$ evaluation.
4. **Returning Heterogeneous `dict[int | str, dict[K, float]]` from `spectral_wavelet_transform`**:
   - *Rejected*: Forces runtime type narrowing on callers; replaced with frozen `SpectralWaveletResult[K]`.

---

## Open Questions

- [ ] Adding optional complex Hermitian Laplacian support (e.g., Magnetic Laplacian) by keeping Clenshaw recurrence generic over `float | complex` without forced `float()` casts.
- [ ] Optional matrix-free Lanczos spectral bound refinement if tight $\lambda_{\max}$ estimates are needed on extremely heterogeneous weighted graphs.

---

## Change Log

* **2026-11-14:**
  * Initial Draft authored for Phase 10 from `EXP-0010`.
* **2026-11-26:**
  * Aligned with Phase 8.5 (`EP-0251`–`EP-0254`): fixed broken symbols (`graph_laplacian` → `laplacian_matrix`, `algebrax.matrix.multiply` → `algebrax.matrix.mat_vec`), documented $O(\text{nnz})$ `mat_vec` & semiring `hodge_laplacian`/`RectSparseMatrix` integration, updated verification path to `src/algebrax/verification/`, and fixed user guide path to `docs/guide/transforms/spectral.md`.
* **2026-12-08:**
  * Incorporated Grand Council v0.20.0 pre-implementation audit revisions: targeted `algebrax.harmonic` (`_spectral.py` + `academic.py`) and `algebrax.analysis` re-exports; added `hodge_laplacian_components` and `build_sheaf_laplacian_components` deliverables; fixed critical zero-mode double-counting & Gibbs discontinuity bug in `hodge_spectral_filter` (with independent `lambda_max_down`/`lambda_max_up` and `Cochain` preservation); added Gershgorin `estimate_lambda_max`, $\lambda_{\max} = 0$ / `order == 0` / isolated-key guards, matrix-free `Callable` operator support, Meyer tight-frame default + `inverse_spectral_wavelet_transform`, frozen `SpectralWaveletResult`, Connection Laplacian coverage, and `EP-0003`/`EP-0268` verification & differential oracle deliverables.
