r"""
Non-Abelian Group Fourier Transforms, Peter-Weyl Inversion, Plancherel Isometry & Diaconis Mixing.

Algebraic Signatures:
    Group Fourier Transform:
        $\mathcal{F}_G : \mathbb{C}[G] \xrightarrow{\sim} \bigoplus_{\lambda \in \widehat{G}} M_{d_\lambda}(\mathbb{C}),
        \qquad \hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\,\rho_\lambda(g)$
    Peter-Weyl Inversion:
        $f(g) = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda
        \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\rho_\lambda(g^{-1})\right)$
    Convolution Homomorphism:
        $\widehat{f * h}(\rho_\lambda) = \hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$
    Plancherel Isometry (unitary irreps):
        $\langle f, h \rangle_G = \sum_{g \in G} f(g)\overline{h(g)}
        = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda
        \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)^\dagger\right)$
    Diaconis-Shahshahani Upper Bound Lemma:
        $\|P^{*k} - U\|_{\mathrm{TV}}^2 \le \frac{1}{4} \sum_{\lambda \ne \mathrm{triv}}
        d_\lambda \|\hat{P}(\rho_\lambda)^k\|_F^2$
"""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable, Mapping, Sequence
from typing import Any, TypeVar

from algebrax.group.finite import FiniteGroup
from algebrax.matrix.core import dot, frobenius_inner, power
from algebrax.rep.group import (
    GroupRepresentation,
    _prune_complex_matrix,
    _validate_scalar,
    _validate_tol,
)
from algebrax.typing import SparseMatrix, SparseVector

G = TypeVar('G', bound=Hashable)
IrrepId = TypeVar('IrrepId')
Scalar = int | float | complex

__all__ = [
    'diaconis_upper_bound',
    'group_fourier_transform',
    'group_power_spectrum',
    'group_spectral_convolve',
    'inverse_group_fourier_transform',
    'plancherel_energy',
    'plancherel_inner_product',
    'spectral_markov_walk',
]


def _validate_irreps(irreps: Mapping[IrrepId, GroupRepresentation[Any, G]]) -> None:
    if not irreps:
        raise ValueError('irreps must be a non-empty mapping of irreducible representations.')


def _resolve_dim(entry: GroupRepresentation[Any, Any] | int, lam: Any) -> int:
    if isinstance(entry, bool):
        raise TypeError(f'Irrep dimension for {lam!r} must be a positive integer, got bool {entry!r}.')
    if isinstance(entry, int):
        dim = entry
    elif hasattr(entry, 'dimension'):
        dim = entry.dimension
        if isinstance(dim, bool) or not isinstance(dim, int):
            raise TypeError(f'Irrep dimension for {lam!r} must be a positive integer, got {dim!r}.')
    else:
        raise TypeError(
            f'irreps_or_dims[{lam!r}] must be a GroupRepresentation or positive int, got {type(entry).__name__}.'
        )
    if dim <= 0:
        raise ValueError(f'Irrep dimension for {lam!r} must be a positive integer, got {dim!r}.')
    return dim


def _validate_matrix_block(mat: SparseMatrix[int, Any], dim: int | None = None) -> None:
    for r, row in mat.items():
        if isinstance(r, bool) or not isinstance(r, int):
            raise TypeError(f'Sparse matrix row key must be an int, got {r!r}.')
        if dim is not None and (r < 0 or r >= dim):
            raise ValueError(f'Sparse matrix row index {r} out of bounds for dimension {dim}.')
        for c, val in row.items():
            if isinstance(c, bool) or not isinstance(c, int):
                raise TypeError(f'Sparse matrix column key must be an int, got {c!r}.')
            if dim is not None and (c < 0 or c >= dim):
                raise ValueError(f'Sparse matrix column index {c} out of bounds for dimension {dim}.')
            _validate_scalar(val)


def _check_no_extra_spectrum_keys(
    spectrum: Mapping[IrrepId, Any],
    expected_keys: Mapping[IrrepId, Any],
) -> None:
    for lam in spectrum:
        if lam not in expected_keys:
            raise ValueError(f'Spectrum contains unexpected irrep key {lam!r} not present in irreps.')


def _resolve_group_and_inv(
    group: FiniteGroup[G] | Sequence[G],
    inv_fn: Callable[[G], G] | None,
) -> tuple[list[G], set[G], Callable[[G], G]]:
    if isinstance(group, FiniteGroup):
        elems = list(group.elements)
        elem_set = set(elems)
        resolved_inv = group.inv if inv_fn is None else inv_fn
    else:
        elems = list(group)
        elem_set = set(elems)
        if len(elem_set) != len(elems):
            raise ValueError('group sequence must not contain duplicate elements.')
        if inv_fn is None:
            raise ValueError(
                'inv_fn must be provided when group is a raw Sequence rather than a FiniteGroup; '
                'inversion never silently approximates rho(g^-1) by rho(g)^dagger.'
            )
        resolved_inv = inv_fn
    if not elems:
        raise ValueError('group must be non-empty.')
    return elems, elem_set, resolved_inv


def _identity_matrix(dim: int) -> dict[int, dict[int, complex]]:
    return {i: {i: 1.0 + 0.0j} for i in range(dim)}


def _sparse_nnz(mat: SparseMatrix[int, Any]) -> int:
    return sum(len(row) for row in mat.values())


def _sparse_trace_product(
    mat_a: SparseMatrix[int, Any],
    mat_b: SparseMatrix[int, Any],
    nnz_a: int | None = None,
) -> complex:
    r"""Compute $\operatorname{Tr}(A B) = \sum_{r, k} A_{rk} B_{kr}$ in $O(\min(\mathrm{nnz}(A), \mathrm{nnz}(B)))$."""
    count_a = _sparse_nnz(mat_a) if nnz_a is None else nnz_a
    count_b = _sparse_nnz(mat_b)
    outer, inner = (mat_a, mat_b) if count_a <= count_b else (mat_b, mat_a)
    total = 0.0 + 0.0j
    for r, row_o in outer.items():
        for k, val_o in row_o.items():
            row_i = inner.get(k)
            if row_i is not None:
                val_i = row_i.get(r)
                if val_i is not None:
                    total += val_o * val_i
    return total


def _validate_group_order(group_order: int) -> None:
    if isinstance(group_order, bool) or not isinstance(group_order, int):
        raise TypeError(f'group_order must be a positive integer, got {group_order!r}.')
    if group_order <= 0:
        raise ValueError(f'group_order must be a positive integer, got {group_order!r}.')


def _validate_steps(steps: int) -> None:
    if isinstance(steps, bool) or not isinstance(steps, int):
        raise TypeError(f'steps must be a non-negative integer, got {steps!r}.')
    if steps < 0:
        raise ValueError(f'steps must be a non-negative integer, got {steps!r}.')


def _matrix_frobenius_sq(mat: SparseMatrix[int, Any], dim: int | None = None) -> float:
    """Single-pass validated Frobenius norm squared with overflow detection."""
    total = 0.0
    for r, row in mat.items():
        if isinstance(r, bool) or not isinstance(r, int):
            raise TypeError(f'Sparse matrix row key must be an int, got {r!r}.')
        if dim is not None and (r < 0 or r >= dim):
            raise ValueError(f'Sparse matrix row index {r} out of bounds for dimension {dim}.')
        for c, val in row.items():
            if isinstance(c, bool) or not isinstance(c, int):
                raise TypeError(f'Sparse matrix column key must be an int, got {c!r}.')
            if dim is not None and (c < 0 or c >= dim):
                raise ValueError(f'Sparse matrix column index {c} out of bounds for dimension {dim}.')
            vc = _validate_scalar(val)
            total += vc.real * vc.real + vc.imag * vc.imag
    if not math.isfinite(total):
        raise ValueError('Frobenius norm squared overflowed to non-finite value.')
    return total


def _gft_from_validated(
    validated_signal: list[tuple[G, complex]],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    irrep_dims: dict[IrrepId, int],
    tol: float,
) -> dict[IrrepId, SparseMatrix[int, complex]]:
    if not validated_signal:
        return {lam: {} for lam in irreps}

    spectrum: dict[IrrepId, SparseMatrix[int, complex]] = {}
    for lam, rho in irreps.items():
        dim = irrep_dims[lam]
        acc: dict[int, dict[int, complex]] = {}
        for g, f_g in validated_signal:
            mat = rho(g)
            for r, row in mat.items():
                if not row:
                    continue
                if isinstance(r, bool) or not isinstance(r, int):
                    raise TypeError(f'Representation matrix row key must be an int, got {r!r}.')
                if r < 0 or r >= dim:
                    raise ValueError(f'Representation matrix row index {r} out of bounds for dimension {dim}.')
                acc_row = acc.setdefault(r, {})
                for c, m_val in row.items():
                    if isinstance(c, bool) or not isinstance(c, int):
                        raise TypeError(f'Representation matrix column key must be an int, got {c!r}.')
                    if c < 0 or c >= dim:
                        raise ValueError(f'Representation matrix column index {c} out of bounds for dimension {dim}.')
                    mv = _validate_scalar(m_val)
                    acc_row[c] = acc_row.get(c, 0.0 + 0.0j) + f_g * mv
        spectrum[lam] = _prune_complex_matrix(acc, tol)

    return spectrum


def _igft_from_resolved(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    elems: list[G],
    resolved_inv: Callable[[G], G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    tol: float,
) -> dict[G, complex]:
    _check_no_extra_spectrum_keys(spectrum, irreps)

    active_blocks: list[tuple[int, GroupRepresentation[Any, G], SparseMatrix[int, Scalar], int]] = []
    for lam, rho in irreps.items():
        dim = _resolve_dim(rho, lam)
        hat_f = spectrum.get(lam)
        if hat_f is not None:
            _validate_matrix_block(hat_f, dim)
            if hat_f:
                active_blocks.append((dim, rho, hat_f, _sparse_nnz(hat_f)))

    if not active_blocks:
        return {}

    inv_order = 1.0 / len(elems)
    reconstructed: dict[G, complex] = {}
    for g in elems:
        g_inv = resolved_inv(g)
        total = 0.0 + 0.0j
        for dim, rho, hat_f, nnz_f in active_blocks:
            mat_inv = rho(g_inv)
            _validate_matrix_block(mat_inv, dim)
            total += dim * _sparse_trace_product(hat_f, mat_inv, nnz_a=nnz_f)
        val = total * inv_order
        if not (math.isfinite(val.real) and math.isfinite(val.imag)):
            raise ValueError(f'Inverse Group Fourier Transform overflowed to non-finite value at {g!r}: {val!r}.')
        if abs(val) > tol:
            if abs(val.imag) <= tol:
                val = complex(val.real, 0.0)
            reconstructed[g] = val

    return reconstructed


def group_fourier_transform(
    signal: SparseVector[G, Scalar],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    tol: float = 1e-12,
) -> dict[IrrepId, SparseMatrix[int, complex]]:
    r"""Compute the Non-Abelian Group Fourier Transform $\hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\,\rho_\lambda(g)$.

    Algebraic Signature:
        $\mathcal{F}_G: \mathbb{C}[G] \xrightarrow{\sim} \bigoplus_{\lambda \in \widehat{G}} M_{d_\lambda}(\mathbb{C})$

    Sign Convention Note:
        Because $\hat{f}(\rho) = \sum_{g \in G} f(g)\,\rho(g)$ ensures that group convolution
        maps directly to matrix multiplication ($\widehat{f * h} = \hat{f}\,\hat{h}$), while
        `cyclic_rep(n, k)` uses $e^{+2\pi i k g / n}$ and `dft` uses $e^{-2\pi i k m / N}$,
        on cyclic groups $C_n$ every non-zero Fourier mode satisfies
        ``group_fourier_transform(f, {k: cyclic_rep(n, k)})[k][0][0] == dft(f)[(-k) % n]``.

    Args:
        signal: Sparse mapping $f: G \to \mathbb{C}$ from group elements to scalar weights.
        irreps: Non-empty mapping from irrep identifiers $\lambda$ to `GroupRepresentation` instances.
        tol: Non-negative absolute tolerance for post-accumulation sparsity pruning (default ``1e-12``).

    Returns:
        Dictionary mapping each irrep identifier $\lambda$ to its sparse matrix block $\hat{f}(\rho_\lambda)$.

    Raises:
        TypeError: If ``tol``, signal scalars, representation dimensions, or matrix keys/entries have invalid types.
        ValueError: If ``irreps`` is empty, ``tol`` is negative/non-finite, dimensions are non-positive,
            matrix indices are out of bounds, or any signal/representation entry is non-finite.
    """
    _validate_tol(tol)
    _validate_irreps(irreps)
    irrep_dims = {lam: _resolve_dim(rho, lam) for lam, rho in irreps.items()}

    validated_signal: list[tuple[G, complex]] = []
    for g, val in signal.items():
        vc = _validate_scalar(val)
        if vc != 0.0:
            validated_signal.append((g, vc))

    return _gft_from_validated(validated_signal, irreps, irrep_dims, tol)


def inverse_group_fourier_transform(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, complex]:
    r"""Reconstruct a group signal $f: G \to \mathbb{C}$ via Peter-Weyl inversion.

    Evaluates $f(g) = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda
    \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\rho_\lambda(g^{-1})\right)$.

    Uses ``group.inv(g)`` when ``group`` is a ``FiniteGroup``. If a raw ``Sequence[G]`` is
    supplied, ``inv_fn`` MUST be provided (raises ``ValueError`` otherwise); never silently
    approximates $\rho(g^{-1})$ via $\rho(g)^\dagger$, ensuring exact inversion even for
    non-unitary invertible representations.

    Args:
        spectrum: Mapping from irrep identifiers $\lambda$ to Fourier matrix blocks $\hat{f}(\rho_\lambda)$.
        group: A `FiniteGroup[G]` or an explicit duplicate-free sequence of all group elements $G$.
        irreps: Complete non-empty family of irreducible representations $\widehat{G}$.
        inv_fn: Optional group inversion callable $g \mapsto g^{-1}$ (required when ``group`` is a raw sequence).
        tol: Non-negative absolute tolerance for sparsity pruning (default ``1e-12``).

    Returns:
        Reconstructed sparse signal $f: G \to \mathbb{C}$.

    Raises:
        TypeError: If ``tol``, representation dimensions, or matrix keys/entries have invalid types.
        ValueError: If ``irreps`` or ``group`` is empty, ``group`` contains duplicates, ``inv_fn`` is missing
            for a raw sequence, ``spectrum`` has unknown keys, indices are out of bounds, or non-finite values occur.
    """
    _validate_tol(tol)
    _validate_irreps(irreps)
    elems, _, resolved_inv = _resolve_group_and_inv(group, inv_fn)
    return _igft_from_resolved(spectrum, elems, resolved_inv, irreps, tol)


def group_spectral_convolve(
    f: SparseVector[G, Scalar],
    h: SparseVector[G, Scalar],
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, complex]:
    r"""Compute non-commutative group convolution $(f * h)(g)$ via Peter-Weyl block multiplication.

    Evaluates $(f * h)(g) = \sum_{u \in G} f(u)h(u^{-1}g)$ via $\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$,
    realizing the Peter-Weyl algebra isomorphism
    $\mathbb{C}[G] \cong \bigoplus_{\lambda \in \widehat{G}} M_{d_\lambda}(\mathbb{C})$.

    Args:
        f: First sparse group signal $f \in \mathbb{C}[G]$.
        h: Second sparse group signal $h \in \mathbb{C}[G]$.
        group: A `FiniteGroup[G]` or duplicate-free sequence of all group elements.
        irreps: Complete non-empty family of irreducible representations $\widehat{G}$.
        inv_fn: Optional group inversion callable (required when ``group`` is a raw sequence).
        tol: Non-negative absolute tolerance for sparsity pruning (default ``1e-12``).

    Returns:
        Convolved sparse group signal $f * h: G \to \mathbb{C}$.

    Raises:
        TypeError: If ``tol``, signal scalars, representation dimensions, or matrix keys/entries have invalid types.
        ValueError: If ``irreps`` or ``group`` is empty, ``group`` has duplicates, ``inv_fn`` is missing
            for a raw sequence, or non-finite/out-of-bounds values occur.
    """
    _validate_tol(tol)
    _validate_irreps(irreps)
    elems, _, resolved_inv = _resolve_group_and_inv(group, inv_fn)
    irrep_dims = {lam: _resolve_dim(rho, lam) for lam, rho in irreps.items()}

    val_f = [(g, vc) for g, v in f.items() if (vc := _validate_scalar(v)) != 0.0]
    val_h = [(g, vc) for g, v in h.items() if (vc := _validate_scalar(v)) != 0.0]

    spec_f = _gft_from_validated(val_f, irreps, irrep_dims, tol)
    spec_h = _gft_from_validated(val_h, irreps, irrep_dims, tol)
    spec_prod: dict[IrrepId, SparseMatrix[int, complex]] = {}
    for lam in irreps:
        block_f = spec_f[lam]
        block_h = spec_h[lam]
        if block_f and block_h:
            spec_prod[lam] = _prune_complex_matrix(dot(block_f, block_h), tol)
        else:
            spec_prod[lam] = {}

    return _igft_from_resolved(spec_prod, elems, resolved_inv, irreps, tol)


def plancherel_inner_product(
    spectrum_f: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    spectrum_h: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group_order: int,
    irreps_or_dims: Mapping[IrrepId, GroupRepresentation[Any, Any] | int],
) -> complex:
    r"""Compute spectral Plancherel inner product over the unitary dual $\widehat{G}$.

    Evaluates $\frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda
    \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)^\dagger\right)$.
    Linear in ``spectrum_f`` and conjugate-linear in ``spectrum_h`` (matching ``InnerProductSpace``
    and ``CharacterTable.inner_product``). Requires unitary irreps for isometry with
    $\langle f, h \rangle_G = \sum_{g \in G} f(g)\,\overline{h(g)}$.
    Computed in $O(\mathrm{nnz})$ via ``matrix.frobenius_inner(B, A)``.

    Args:
        spectrum_f: First Fourier spectrum $\hat{f}$.
        spectrum_h: Second Fourier spectrum $\hat{h}$.
        group_order: Positive integer order $|G|$ of the finite group.
        irreps_or_dims: Non-empty mapping from irrep identifiers to either `GroupRepresentation`
            instances or positive integer dimensions $d_\lambda$.

    Returns:
        Complex spectral inner product $\langle \hat{f}, \hat{h} \rangle_{\widehat{G}}$.

    Raises:
        TypeError: If ``group_order``, dimensions, or matrix keys/entries have invalid types.
        ValueError: If ``group_order <= 0``, ``irreps_or_dims`` is empty, either spectrum contains
            unexpected irrep keys or out-of-bounds indices, or non-finite values / overflow occur.
    """
    _validate_group_order(group_order)
    if not irreps_or_dims:
        raise ValueError('irreps_or_dims must be non-empty.')
    _check_no_extra_spectrum_keys(spectrum_f, irreps_or_dims)
    _check_no_extra_spectrum_keys(spectrum_h, irreps_or_dims)

    total = 0.0 + 0.0j
    for lam, entry in irreps_or_dims.items():
        dim = _resolve_dim(entry, lam)
        mat_f = spectrum_f.get(lam, {})
        mat_h = spectrum_h.get(lam, {})
        _validate_matrix_block(mat_f, dim)
        _validate_matrix_block(mat_h, dim)
        if mat_f and mat_h:
            # frobenius_inner(B, A) computes Tr(B^dagger A) = Tr(A B^dagger)
            total += dim * complex(frobenius_inner(mat_h, mat_f))

    result = total / group_order
    if not (math.isfinite(result.real) and math.isfinite(result.imag)):
        raise ValueError('plancherel_inner_product overflowed to non-finite value.')
    return result


def plancherel_energy(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
    group_order: int,
    irreps_or_dims: Mapping[IrrepId, GroupRepresentation[Any, Any] | int],
) -> float:
    r"""Compute spectral Plancherel energy $\frac{1}{|G|} \sum_\lambda d_\lambda \|\hat{f}(\rho_\lambda)\|_F^2$.

    Equals $\sum_{g \in G} |f(g)|^2$ when the spectrum is computed over a complete family
    of unitary irreducible representations.

    Args:
        spectrum: Fourier spectrum $\hat{f}$.
        group_order: Positive integer order $|G|$.
        irreps_or_dims: Non-empty mapping from irrep identifiers to `GroupRepresentation`
            instances or positive integer dimensions $d_\lambda$.

    Returns:
        Non-negative real spectral energy.

    Raises:
        TypeError: If ``group_order``, dimensions, or matrix keys/entries have invalid types.
        ValueError: If ``group_order <= 0``, ``irreps_or_dims`` is empty, ``spectrum`` contains
            unexpected irrep keys or out-of-bounds indices, or non-finite values / overflow occur.
    """
    _validate_group_order(group_order)
    if not irreps_or_dims:
        raise ValueError('irreps_or_dims must be non-empty.')
    _check_no_extra_spectrum_keys(spectrum, irreps_or_dims)

    total = 0.0
    for lam, entry in irreps_or_dims.items():
        dim = _resolve_dim(entry, lam)
        mat = spectrum.get(lam, {})
        total += dim * _matrix_frobenius_sq(mat, dim)

    result = total / group_order
    if not math.isfinite(result):
        raise ValueError('plancherel_energy overflowed to non-finite value.')
    return result


def group_power_spectrum(
    spectrum: Mapping[IrrepId, SparseMatrix[int, Scalar]],
) -> dict[IrrepId, float]:
    r"""Compute the bi-translation-invariant power spectrum $\lambda \mapsto \|\hat{f}(\rho_\lambda)\|_F^2$.

    For any unitary representation $\rho_\lambda$ and any shift $h \in G$, both left-translated
    signals $L_h f$ and right-translated signals $R_h f$ satisfy
    $\|\widehat{L_h f}(\rho_\lambda)\|_F^2 = \|\widehat{R_h f}(\rho_\lambda)\|_F^2 = \|\hat{f}(\rho_\lambda)\|_F^2$.

    Args:
        spectrum: Fourier spectrum mapping irrep identifiers to sparse matrix blocks.

    Returns:
        Dictionary mapping each irrep identifier $\lambda$ to $\|\hat{f}(\rho_\lambda)\|_F^2$.

    Raises:
        TypeError: If matrix keys or entries have invalid types.
        ValueError: If any matrix entry is non-finite or Frobenius norm squared overflows.
    """
    return {lam: _matrix_frobenius_sq(mat) for lam, mat in spectrum.items()}


def _validate_real_step_scalar(val: Any, key: Any, tol: float) -> float:
    vc = _validate_scalar(val)
    if abs(vc.imag) > tol:
        raise ValueError(f'step_distribution[{key!r}] must be real-valued, got {val!r}.')
    return float(vc.real)


def spectral_markov_walk(
    step_distribution: SparseVector[G, float],
    steps: int,
    group: FiniteGroup[G] | Sequence[G],
    irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    inv_fn: Callable[[G], G] | None = None,
    tol: float = 1e-12,
) -> dict[G, float]:
    r"""Compute the $k$-step convolution power $P^{*k}$ on $G$ via spectral matrix powers $\hat{P}(\rho_\lambda)^k$.

    Supports any real-valued group kernel/distribution $P: G \to \mathbb{R}$ supported on ``group``
    (in particular probability transition distributions for random walks on finite groups).
    Explicitly sets $\hat{P}(\rho_\lambda)^0 = I_{d_\lambda}$ when ``steps == 0`` (avoiding sparse
    zero-block collapse), validates that all keys belong to ``group``, and strips numerical imaginary
    noise within ``max(tol, 1e-12)`` (raising ``ValueError`` if genuinely complex).

    Args:
        step_distribution: Real-valued one-step distribution/kernel $P: G \to \mathbb{R}$ supported on ``group``.
        steps: Non-negative integer number of steps $k \ge 0$.
        group: A `FiniteGroup[G]` or explicit duplicate-free sequence of all group elements.
        irreps: Complete non-empty family of irreducible representations $\widehat{G}$.
        inv_fn: Optional group inversion callable (required when ``group`` is a raw sequence).
        tol: Non-negative absolute tolerance for pruning and imaginary-part validation.

    Returns:
        Real-valued sparse $k$-step distribution $P^{*k}: G \to \mathbb{R}$.

    Raises:
        TypeError: If ``steps``, ``tol``, representation dimensions, or matrix/distribution values have invalid types.
        ValueError: If ``steps < 0``, ``group`` or ``irreps`` is empty, ``step_distribution`` contains keys
            outside ``group`` or genuinely complex values, ``inv_fn`` is missing for a raw sequence,
            or non-finite values occur.
    """
    _validate_tol(tol)
    _validate_steps(steps)
    _validate_irreps(irreps)
    elems, elem_set, resolved_inv = _resolve_group_and_inv(group, inv_fn)
    irrep_dims = {lam: _resolve_dim(rho, lam) for lam, rho in irreps.items()}

    real_step: list[tuple[G, complex]] = []
    for g, v in step_distribution.items():
        if g not in elem_set:
            raise ValueError(f'step_distribution key {g!r} is not an element of the group.')
        rv = _validate_real_step_scalar(v, g, tol)
        if rv != 0.0:
            real_step.append((g, complex(rv, 0.0)))

    if steps == 0:
        spec_k: dict[IrrepId, SparseMatrix[int, complex]] = {
            lam: _identity_matrix(dim) for lam, dim in irrep_dims.items()
        }
    else:
        spec_p = _gft_from_validated(real_step, irreps, irrep_dims, tol)
        if steps == 1:
            spec_k = spec_p
        else:
            spec_k = {
                lam: (_prune_complex_matrix(power(block, steps), tol) if block else {})
                for lam, block in spec_p.items()
            }

    reconstructed = _igft_from_resolved(spec_k, elems, resolved_inv, irreps, tol)
    imag_guard = max(tol, 1e-12)
    result: dict[G, float] = {}
    for g, val in reconstructed.items():
        if abs(val.imag) > imag_guard:
            raise ValueError(
                f'spectral_markov_walk produced non-real value at {g!r}: {val!r} (imag exceeds {imag_guard}).'
            )
        if abs(val.real) > tol:
            result[g] = float(val.real)
    return result


def diaconis_upper_bound(
    step_distribution: SparseVector[G, float],
    steps: int,
    group_order: int,
    non_trivial_irreps: Mapping[IrrepId, GroupRepresentation[Any, G]],
    *,
    squared: bool = False,
    tol: float = 1e-12,
) -> float:
    r"""Evaluate the Diaconis-Shahshahani Upper Bound Lemma on Total Variation distance to uniformity:

    $$\|P^{*k} - U\|_{\mathrm{TV}}^2 \le \frac{1}{4} \sum_{\lambda \ne \mathrm{triv}}
    d_\lambda \|\hat{P}(\rho_\lambda)^k\|_F^2$$

    Returns the upper bound on $\|P^{*k} - U\|_{\mathrm{TV}}$ ($\sqrt{\cdot}$) by default, or the
    squared bound $\|P^{*k} - U\|_{\mathrm{TV}}^2$ when ``squared=True``. Enforces Burnside
    completeness $\sum_{\lambda \ne \mathrm{triv}} d_\lambda^2 = |G| - 1$, validates that
    ``step_distribution`` is a valid finite probability distribution ($\ge 0$, summing to $1$
    within ``tol``), requires unitary non-trivial irreps for mathematical validity, and explicitly
    uses $I_{d_\lambda}$ when ``steps == 0``.

    Args:
        step_distribution: Valid probability distribution $P: G \to [0, 1]$ summing to $1$.
        steps: Non-negative integer number of steps $k \ge 0$.
        group_order: Positive integer order $|G|$.
        non_trivial_irreps: Complete mapping of all non-trivial unitary irreducible representations
            of $G$, satisfying $\sum_{\lambda \ne \mathrm{triv}} d_\lambda^2 = |G| - 1$.
            Must be empty iff ``group_order == 1``.
        squared: If ``True``, return the squared bound $\|P^{*k} - U\|_{\mathrm{TV}}^2$;
            otherwise return the TV bound $\sqrt{\cdot}$ (default ``False``).
        tol: Non-negative absolute tolerance for probability validation and sparsity pruning.

    Returns:
        Upper bound on $\|P^{*k} - U\|_{\mathrm{TV}}$ (or its square if ``squared=True``).

    Raises:
        TypeError: If ``steps``, ``group_order``, ``squared``, ``tol``, dimensions, or entries have invalid types.
        ValueError: If ``steps < 0``, ``group_order <= 0``, ``step_distribution`` is not a valid probability
            distribution summing to 1, ``non_trivial_irreps`` violates Burnside completeness
            $\sum d_\lambda^2 = |G| - 1$, or non-finite values / overflow occur.
    """
    _validate_tol(tol)
    _validate_steps(steps)
    _validate_group_order(group_order)
    if not isinstance(squared, bool):
        raise TypeError(f'squared must be a bool, got {squared!r}.')

    if not step_distribution:
        raise ValueError('step_distribution must be a non-empty probability distribution summing to 1.')

    prob_sum = 0.0
    clean_dist: list[tuple[G, complex]] = []
    for g, raw_val in step_distribution.items():
        p = _validate_real_step_scalar(raw_val, g, tol)
        if p < -tol:
            raise ValueError(f'step_distribution probabilities must be non-negative, got {p!r} at {g!r}.')
        if p > 0.0:
            clean_dist.append((g, complex(p, 0.0)))
            prob_sum += p

    prob_tol = tol if tol == 0.0 else max(tol, 1e-9)
    if abs(prob_sum - 1.0) > prob_tol:
        raise ValueError(f'step_distribution must sum to 1 within tolerance, got sum={prob_sum!r}.')

    irrep_dims = {lam: _resolve_dim(rho, lam) for lam, rho in non_trivial_irreps.items()}
    dim_sq_sum = sum(d * d for d in irrep_dims.values())
    if dim_sq_sum != group_order - 1:
        raise ValueError(
            f'non_trivial_irreps must satisfy Burnside completeness sum(d^2) == group_order - 1 '
            f'({group_order - 1}), got {dim_sq_sum}.'
        )

    if not non_trivial_irreps:
        return 0.0

    if steps == 0:
        # At k = 0, P^0 = I_d so ||I_d||_F^2 = d and d * ||I_d||_F^2 = d^2
        sum_sq = float(dim_sq_sum)
    else:
        spec_p = _gft_from_validated(clean_dist, non_trivial_irreps, irrep_dims, tol)
        sum_sq = 0.0
        for lam, dim in irrep_dims.items():
            block = spec_p[lam]
            if not block:
                continue
            block_k = block if steps == 1 else power(block, steps)
            sum_sq += dim * _matrix_frobenius_sq(block_k, dim)

    bound_sq = 0.25 * sum_sq
    if not math.isfinite(bound_sq):
        raise ValueError('diaconis_upper_bound overflowed to non-finite value.')
    if squared:
        return float(bound_sq)
    return float(math.sqrt(max(0.0, bound_sq)))
