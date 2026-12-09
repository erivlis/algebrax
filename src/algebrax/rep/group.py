r"""
Group Representation Protocols, Constructions, and Intertwining Operators.

Algebraic Signatures:
    Group Representation: $\rho : G \longrightarrow \mathrm{GL}(V)$,
                          $\rho(gh) = \rho(g)\rho(h), \quad \rho(e) = \mathbf{I}$
    Isotypic Projector:   $P_\chi = \frac{d_\chi}{|G|} \sum_{g \in G} \overline{\chi(g)} \, \rho(g)$
    Intertwiner Space:    $\mathrm{Hom}_G(V_1, V_2) =
                          \{T : V_1 \to V_2 \mid T \rho_1(g) = \rho_2(g) T \ \forall g \in G\}$
"""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Generic, Protocol, TypeAlias, TypeVar, runtime_checkable

from algebrax.converters import prune_sparse
from algebrax.group.finite import FiniteGroup
from algebrax.matrix.core import add, conjugate_transpose, dot, trace, transpose
from algebrax.matrix.decompose import cholesky, inv
from algebrax.typing import SparseMatrix

K = TypeVar('K')
K_co = TypeVar('K_co', covariant=True)
G = TypeVar('G', bound=Hashable)

RepOperator: TypeAlias = Callable[[G], SparseMatrix[int, K]]
"""Functional signature of a group representation mapping elements to sparse matrices."""


def _resolve_elements(elements_or_group: Iterable[G] | FiniteGroup[G]) -> list[G]:
    if isinstance(elements_or_group, FiniteGroup):
        return list(elements_or_group.elements)
    return list(elements_or_group)


def _prune_matrix(mat: SparseMatrix[int, Any], tol: float = 1e-13) -> dict[int, dict[int, Any]]:
    """Remove near-zero numeric entries from a sparse matrix while preserving exact non-numeric carriers."""
    return prune_sparse(mat, tol=tol, strip_imag=True)  # type: ignore[return-value]


def _scale_matrix(mat: SparseMatrix[int, Any], scalar: Any, tol: float = 1e-13) -> dict[int, dict[int, Any]]:
    """Scale a sparse matrix by a scalar coefficient with sparsity pruning."""
    if scalar == 0:
        return {}
    result: dict[int, dict[int, Any]] = {}
    for r, row in mat.items():
        new_row: dict[int, Any] = {}
        for c, val in row.items():
            prod = scalar * val
            if isinstance(prod, (int, float, complex)):
                if abs(prod) > tol:
                    if isinstance(prod, complex) and abs(prod.imag) <= tol:
                        new_row[c] = prod.real
                    else:
                        new_row[c] = prod
            elif prod != 0:
                new_row[c] = prod
        if new_row:
            result[r] = new_row
    return result


@runtime_checkable
class GroupRepresentation(Protocol[K_co, G]):
    r"""Protocol for a linear representation $\rho : G \to \mathrm{GL}(V)$ over sparse matrices.

    Structurally conforms to `GroupHom[G, SparseMatrix[int, K_co]]` with representation space dimension.

    Algebraic Signature:
        $\rho : G \longrightarrow \mathrm{GL}_d(\mathbb{K}), \quad
        \rho(gh) = \rho(g)\rho(h), \quad \rho(e) = \mathbf{I}_d$

    Carrier:
        Group elements `G` mapped to sparse matrices `SparseMatrix[int, K_co]` acting on `K^d`.
    """

    @property
    def dimension(self) -> int:
        """Dimension of the representation vector space $V$."""
        ...

    def __call__(self, g: G) -> SparseMatrix[int, K_co]:
        r"""Evaluate representation operator $\rho(g)$ as a sparse matrix."""
        ...


def _freeze_sparse_matrix(mat: SparseMatrix[int, K]) -> Mapping[int, Mapping[int, K]]:
    """Freeze a nested sparse matrix mapping once via read-only MappingProxyType views."""
    return MappingProxyType({r: MappingProxyType(dict(row)) for r, row in mat.items()})


def _unfreeze_sparse_matrix(mat: Mapping[int, Mapping[int, K]]) -> dict[int, dict[int, K]]:
    """Convert a frozen sparse matrix back into plain picklable dicts."""
    return {r: dict(row) for r, row in mat.items()}


# Note: ExplicitGroupRep conforms structurally to GroupRepresentation[K, G] rather than
# subclassing it directly, because GroupRepresentation.dimension is a read-only @property
# data descriptor that conflicts with @dataclass(frozen=True) field assignment. Freezing
# prevents rebinding `dimension` or `matrices` out of sync after verification or sharing.
@dataclass(frozen=True)
class ExplicitGroupRep(Generic[K, G]):
    r"""Explicit finite-group representation backed by precomputed sparse matrices.

    Algebraic Signature:
        $\rho : G \longrightarrow \mathrm{GL}_d(\mathbb{K}), \quad
        g \longmapsto M_g \in \mathrm{SparseMatrix}[d \times d]$

    Attributes:
        matrices: Read-only mapping from group element $g \in G$ to its frozen sparse matrix $\rho(g)$.
        dimension: Dimension $d = \dim V$ of the representation space.
    """

    matrices: Mapping[G, SparseMatrix[int, K]]
    dimension: int

    def __post_init__(self) -> None:
        frozen_mats = MappingProxyType({g: _freeze_sparse_matrix(mat) for g, mat in self.matrices.items()})
        object.__setattr__(self, 'matrices', frozen_mats)

    def __getstate__(self) -> dict[str, Any]:
        return {
            'matrices': {g: _unfreeze_sparse_matrix(mat) for g, mat in self.matrices.items()},
            'dimension': self.dimension,
        }

    def __setstate__(self, state: dict[str, Any]) -> None:
        object.__setattr__(self, 'matrices', state['matrices'])
        object.__setattr__(self, 'dimension', state['dimension'])
        self.__post_init__()

    def __call__(self, g: G) -> SparseMatrix[int, K]:
        return self.matrices[g]

    def evaluate(self, g: G) -> SparseMatrix[int, K]:
        r"""Evaluate the representation matrix $\rho(g)$ for group element $g \in G$ (alias for `self(g)`)."""
        return self(g)

    def trace(self, g: G) -> K:
        r"""Compute the character value $\chi_\rho(g) = \operatorname{tr}(\rho(g))$."""
        return trace(self.matrices[g])

    def character_values(self, class_representatives: Mapping[Any, G] | Iterable[G]) -> dict[Any, complex]:
        r"""Evaluate $\chi_\rho(g) = \operatorname{tr}(\rho(g))$ on class representatives or elements."""
        if isinstance(class_representatives, Mapping):
            return {label: complex(self.trace(rep_el)) for label, rep_el in class_representatives.items()}
        return {el: complex(self.trace(el)) for el in class_representatives}

    def direct_sum(
        self,
        other: GroupRepresentation[K, G],
        elements: Iterable[G] | FiniteGroup[G] | None = None,
    ) -> ExplicitGroupRep[K, G]:
        r"""Form the direct sum representation $(\rho_1 \oplus \rho_2)(g) = \mathrm{diag}(\rho_1(g), \rho_2(g))$."""
        elems = list(self.matrices.keys()) if elements is None else _resolve_elements(elements)
        return direct_sum_rep([self, other], elems)

    def tensor_product(
        self,
        other: GroupRepresentation[K, G],
        elements: Iterable[G] | FiniteGroup[G] | None = None,
    ) -> ExplicitGroupRep[K, G]:
        r"""Form the tensor product representation $(\rho_1 \otimes \rho_2)(g) = \rho_1(g) \otimes \rho_2(g)$."""
        elems = list(self.matrices.keys()) if elements is None else _resolve_elements(elements)
        return tensor_product_rep(self, other, elems)

    def dual(
        self,
        inv_fn: Callable[[G], G] | None = None,
        elements: Iterable[G] | FiniteGroup[G] | None = None,
    ) -> ExplicitGroupRep[K, G]:
        r"""Form the contragredient (dual) representation $\rho^*(g) = \rho(g^{-1})^T$.

        Args:
            inv_fn: Optional group inversion function $g \mapsto g^{-1}$. If omitted and `elements`
                is a `FiniteGroup`, `elements.inv` is used; otherwise each matrix $\rho(g)$ is inverted
                directly via sparse Gauss-Jordan elimination.
            elements: Optional `FiniteGroup` or subset/ordering of group elements.

        Returns:
            Explicit contragredient representation $\rho^*$.
        """
        resolved_inv = inv_fn
        if resolved_inv is None and isinstance(elements, FiniteGroup):
            resolved_inv = elements.inv
        elems = list(self.matrices.keys()) if elements is None else _resolve_elements(elements)
        dual_mats: dict[G, SparseMatrix[int, K]] = {}
        for g in elems:
            if resolved_inv is not None:
                dual_mats[g] = transpose(self(resolved_inv(g)))
            else:
                inv_mat = inv(self(g))  # type: ignore[arg-type]
                dual_mats[g] = transpose(inv_mat)  # type: ignore[assignment]
        return ExplicitGroupRep(matrices=dual_mats, dimension=self.dimension)


def direct_sum_rep(
    reps: Sequence[GroupRepresentation[K, G]],
    elements: Iterable[G] | FiniteGroup[G],
) -> ExplicitGroupRep[K, G]:
    r"""Construct the direct sum $\bigoplus_k \rho_k$ over a sequence of representations.

    Args:
        reps: Non-empty sequence of group representations sharing the same group $G$.
        elements: `FiniteGroup` or elements on which to materialize the block-diagonal matrices.

    Returns:
        `ExplicitGroupRep` of dimension $\sum_k \dim \rho_k$.
    """
    if not reps:
        raise ValueError('direct_sum_rep requires at least one representation.')

    elem_list = _resolve_elements(elements)
    dims = [r.dimension for r in reps]
    total_dim = sum(dims)
    mats: dict[G, SparseMatrix[int, K]] = {}

    for g in elem_list:
        shifted: dict[int, dict[int, K]] = {}
        offset = 0
        for rep, dim in zip(reps, dims):
            m = rep(g)
            for r_idx, row in m.items():
                shifted[r_idx + offset] = {c_idx + offset: val for c_idx, val in row.items()}
            offset += dim
        mats[g] = shifted

    return ExplicitGroupRep(matrices=mats, dimension=total_dim)


def tensor_product_rep(
    rep_a: GroupRepresentation[K, G],
    rep_b: GroupRepresentation[K, G],
    elements: Iterable[G] | FiniteGroup[G],
) -> ExplicitGroupRep[K, G]:
    r"""Construct the tensor product representation $(\rho_a \otimes \rho_b)(g) = \rho_a(g) \otimes \rho_b(g)$.

    Uses lexicographical index encoding $(i, j) \mapsto i \cdot \dim(V_b) + j$.
    Character satisfies $\chi_{\rho_a \otimes \rho_b}(g) = \chi_{\rho_a}(g)\,\chi_{\rho_b}(g)$.
    """
    elem_list = _resolve_elements(elements)
    d_b = rep_b.dimension
    total_dim = rep_a.dimension * d_b
    mats: dict[G, SparseMatrix[int, K]] = {}

    for g in elem_list:
        ma = rep_a(g)
        mb = rep_b(g)
        prod_mat: dict[int, dict[int, K]] = {}
        for r_a, row_a in ma.items():
            for r_b, row_b in mb.items():
                r_out = r_a * d_b + r_b
                out_row: dict[int, K] = {}
                for c_a, va in row_a.items():
                    for c_b, vb in row_b.items():
                        val = va * vb  # type: ignore[operator]
                        if val != 0:
                            out_row[c_a * d_b + c_b] = val
                if out_row:
                    prod_mat[r_out] = out_row
        mats[g] = prod_mat

    return ExplicitGroupRep(matrices=mats, dimension=total_dim)


def isotypic_projector(
    rep: GroupRepresentation[Any, G],
    elements: Sequence[G] | FiniteGroup[G],
    irrep_chi: Mapping[G, complex] | Callable[[G], complex],
    irrep_dim: int,
) -> SparseMatrix[int, complex]:
    r"""Compute the Schur-Maschke canonical projection operator onto an isotypic component.

    Algebraic Signature:
        $P_\chi = \frac{d_\chi}{|G|} \sum_{g \in G} \overline{\chi(g)} \, \rho(g)$

    Properties:
        - Idempotence: $P_\chi^2 = P_\chi$.
        - Orthogonality: $P_{\chi_i} P_{\chi_j} = \mathbf{0}$ for $i \ne j$.
        - Completeness: $\sum_i P_{\chi_i} = \mathbf{I}_V$.
        - Multiplicity Extraction: $\operatorname{tr}(P_{\chi_i}) = m_i \cdot d_{\chi_i}$.

    Args:
        rep: Reducible (or irreducible) group representation $\rho$.
        elements: `FiniteGroup` or sequence of all elements of $G$.
        irrep_chi: Mapping or callable returning irreducible character $\chi(g)$ for each $g \in G$.
        irrep_dim: Degree $d_\chi = \chi(e)$ of the target irreducible representation.

    Returns:
        Sparse projection matrix $P_\chi$ of size $\dim(\rho) \times \dim(\rho)$.
    """
    elem_list = _resolve_elements(elements)
    if not elem_list:
        raise ValueError('elements must be a non-empty sequence of group elements.')

    order = len(elem_list)
    coeff = complex(irrep_dim) / order
    acc: dict[int, dict[int, Any]] = {}

    for g in elem_list:
        chi_g = irrep_chi[g] if isinstance(irrep_chi, Mapping) else irrep_chi(g)
        weight = coeff * complex(chi_g).conjugate()
        if abs(weight) <= 1e-15:
            continue
        term = _scale_matrix(rep(g), weight)
        if term:
            acc = dict(add(acc, term))  # type: ignore[arg-type]

    return _prune_matrix(acc)


def is_intertwiner(
    op: SparseMatrix[int, Any],
    rep1: GroupRepresentation[Any, G],
    rep2: GroupRepresentation[Any, G],
    elements: Iterable[G] | FiniteGroup[G],
    tol: float = 1e-9,
) -> bool:
    r"""Check whether a linear map $T: V_1 \to V_2$ is a $G$-equivariant intertwiner.

    Verifies $T \rho_1(g) = \rho_2(g) T$ for every $g \in G$ within tolerance `tol`.
    """
    for g in _resolve_elements(elements):
        lhs = dot(op, rep1(g))
        rhs = dot(rep2(g), op)
        all_rows = set(lhs.keys()) | set(rhs.keys())
        for r in all_rows:
            row_l = lhs.get(r, {})
            row_r = rhs.get(r, {})
            for c in set(row_l.keys()) | set(row_r.keys()):
                diff = complex(row_l.get(c, 0)) - complex(row_r.get(c, 0))
                if abs(diff) > tol:
                    return False
    return True


def reynolds_average(
    op: SparseMatrix[int, Any],
    rep1: GroupRepresentation[Any, G],
    rep2: GroupRepresentation[Any, G],
    elements: Sequence[G] | FiniteGroup[G],
    inv_fn: Callable[[G], G] | None = None,
) -> SparseMatrix[int, complex]:
    r"""Average an arbitrary linear map into an equivariant intertwiner via the Reynolds operator.

    Algebraic Signature:
        $\overline{T} = \frac{1}{|G|} \sum_{g \in G} \rho_2(g)^{-1} T \rho_1(g) \in \mathrm{Hom}_G(V_1, V_2)$

    By Schur's Lemma, for irreducible complex representations $\rho_1, \rho_2$:
        - If $\rho_1 \not\cong \rho_2$, then $\overline{T} = \mathbf{0}$.
        - If $\rho_1 = \rho_2$, then $\overline{T} = \frac{\operatorname{tr}(T)}{\dim V} \mathbf{I}$.
    """
    resolved_inv = inv_fn
    if resolved_inv is None and isinstance(elements, FiniteGroup):
        resolved_inv = elements.inv
    elem_list = _resolve_elements(elements)
    if not elem_list:
        raise ValueError('elements must be a non-empty sequence of group elements.')

    order = len(elem_list)
    acc: dict[int, dict[int, Any]] = {}
    for g in elem_list:
        r2_inv = rep2(resolved_inv(g)) if resolved_inv is not None else inv(rep2(g))
        conj_term = dot(r2_inv, dot(op, rep1(g)))
        if conj_term:
            acc = dict(add(acc, conj_term))  # type: ignore[arg-type]

    return _prune_matrix(_scale_matrix(acc, 1.0 / order))


def _validate_tol(tol: float) -> None:
    if isinstance(tol, bool) or not isinstance(tol, (int, float)):
        raise TypeError(f'tol must be a real float, got {type(tol).__name__}.')
    if not math.isfinite(tol) or tol < 0.0:
        raise ValueError(f'tol must be a finite non-negative float, got {tol!r}.')


def _validate_scalar(val: Any) -> complex:
    if isinstance(val, bool) or not isinstance(val, (int, float, complex)):
        raise TypeError(f'Expected a numeric scalar, got {type(val).__name__}.')
    vc = complex(val)
    if not (math.isfinite(vc.real) and math.isfinite(vc.imag)):
        raise ValueError(f'Non-finite scalar value encountered: {val!r}.')
    return vc


def _validate_rep_dimension(rep: GroupRepresentation[Any, Any]) -> int:
    dim = rep.dimension
    if isinstance(dim, bool) or not isinstance(dim, int):
        raise TypeError(f'Representation dimension must be an int, got {dim!r}.')
    if dim < 0:
        raise ValueError(f'Representation dimension must be non-negative, got {dim!r}.')
    return dim


def _is_unitary_matrix(mat: SparseMatrix[int, Any], dim: int, tol: float) -> bool:
    for r, row in mat.items():
        if isinstance(r, bool) or not isinstance(r, int):
            return False
        for c, val in row.items():
            if isinstance(c, bool) or not isinstance(c, int):
                return False
            if isinstance(val, bool) or not isinstance(val, (int, float, complex)):
                return False
            vc = complex(val)
            if not (math.isfinite(vc.real) and math.isfinite(vc.imag)):
                return False
            if (r < 0 or r >= dim or c < 0 or c >= dim) and abs(vc) > tol:
                return False

    prod = dot(conjugate_transpose(mat), mat)
    for i in range(dim):
        diag = complex(prod.get(i, {}).get(i, 0.0))
        if not (math.isfinite(diag.real) and math.isfinite(diag.imag)) or abs(diag - 1.0) > tol:
            return False
    for r, row in prod.items():
        for c, val in row.items():
            if r != c or r < 0 or r >= dim:
                off = complex(val)
                if not (math.isfinite(off.real) and math.isfinite(off.imag)) or abs(off) > tol:
                    return False
    return True


def is_unitary_representation(
    rep: GroupRepresentation[Any, G],
    group: FiniteGroup[G],
    *,
    tol: float = 1e-9,
) -> bool:
    r"""Return True iff $\rho(g)^\dagger \rho(g) = I_d$ for all $g \in G$ within ``tol``.

    Args:
        rep: Group representation $\rho : G \to \mathrm{GL}_d(\mathbb{C})$.
        group: Finite group $G$ over which unitarity is verified.
        tol: Non-negative absolute tolerance for entry-wise comparison against $I_d$.

    Returns:
        ``True`` if every matrix $\rho(g)$ is finite and unitary within ``tol``, else ``False``.

    Raises:
        TypeError: If ``tol`` is not a real number or ``rep.dimension`` is not an ``int``.
        ValueError: If ``tol < 0`` or non-finite, ``group`` is empty, or ``rep.dimension < 0``.
    """
    _validate_tol(tol)
    elems = list(group.elements)
    if not elems:
        raise ValueError('group must be non-empty.')
    dim = _validate_rep_dimension(rep)

    return all(_is_unitary_matrix(rep(g), dim, tol) for g in elems)


def _validate_rep_matrix_strict(mat: SparseMatrix[int, Any], dim: int, g: Any) -> None:
    for r, row in mat.items():
        if isinstance(r, bool) or not isinstance(r, int):
            raise TypeError(f'Representation matrix at {g!r} has non-int row key {r!r}.')
        if r < 0 or r >= dim:
            raise ValueError(f'Representation matrix at {g!r} has row index {r} out of bounds for dimension {dim}.')
        for c, val in row.items():
            if isinstance(c, bool) or not isinstance(c, int):
                raise TypeError(f'Representation matrix at {g!r} has non-int column key {c!r}.')
            if c < 0 or c >= dim:
                raise ValueError(
                    f'Representation matrix at {g!r} has column index {c} out of bounds for dimension {dim}.'
                )
            _validate_scalar(val)


def _hermitian_gram_matrix(
    cached_mats: list[tuple[G, SparseMatrix[int, Any]]],
    dim: int,
) -> dict[int, dict[int, complex]]:
    gram_acc: dict[int, dict[int, complex]] = {}
    for _, mat in cached_mats:
        term = dot(conjugate_transpose(mat), mat)
        for r, row in term.items():
            acc_row = gram_acc.setdefault(r, {})
            for c, val in row.items():
                acc_row[c] = acc_row.get(c, 0.0 + 0.0j) + complex(val)

    inv_order = 1.0 / len(cached_mats)
    cols_by_row: dict[int, set[int]] = {i: {i} for i in range(dim)}
    for r, row in gram_acc.items():
        for c in row:
            cols_by_row[r].add(c)
            cols_by_row[c].add(r)

    h_mat: dict[int, dict[int, complex]] = {}
    for i in range(dim):
        row_h: dict[int, complex] = {}
        row_i_acc = gram_acc.get(i, {})
        for j in cols_by_row[i]:
            hij = row_i_acc.get(j, 0.0 + 0.0j) * inv_order
            hji = gram_acc.get(j, {}).get(i, 0.0 + 0.0j) * inv_order
            sym_val = 0.5 * (hij + hji.conjugate())
            if not (math.isfinite(sym_val.real) and math.isfinite(sym_val.imag)):
                raise ValueError(f'Gram matrix entry at ({i}, {j}) overflowed to non-finite value {sym_val!r}.')
            if i == j:
                row_h[j] = complex(sym_val.real, 0.0)
            elif sym_val != 0.0:
                row_h[j] = sym_val
        if row_h:
            h_mat[i] = row_h
    return h_mat


def _invert_upper_triangular(
    r_mat: dict[int, dict[int, complex]],
    dim: int,
) -> dict[int, dict[int, complex]]:
    r_inv: dict[int, dict[int, complex]] = {}
    for j in range(dim):
        col: dict[int, complex] = {}
        for i in range(j, -1, -1):
            row_i = r_mat.get(i, {})
            diag = row_i.get(i, 0.0 + 0.0j)
            if not (math.isfinite(diag.real) and math.isfinite(diag.imag)) or diag == 0.0:
                raise ValueError(f'Upper-triangular factor is singular at pivot {i}.')
            rhs = (1.0 + 0.0j) if i == j else (0.0 + 0.0j)
            acc = 0.0 + 0.0j
            for k, r_ik in row_i.items():
                if i < k <= j and k in col:
                    acc += r_ik * col[k]
            val = (rhs - acc) / diag
            if not (math.isfinite(val.real) and math.isfinite(val.imag)):
                raise ValueError(f'Triangular inversion overflowed at ({i}, {j}).')
            if val != 0.0:
                col[i] = val
        for i, val in col.items():
            r_inv.setdefault(i, {})[j] = val
    return r_inv


def _prune_complex_matrix(mat: SparseMatrix[int, Any], tol: float) -> dict[int, dict[int, complex]]:
    pruned: dict[int, dict[int, complex]] = {}
    for r, row in mat.items():
        new_row: dict[int, complex] = {}
        for c, val in row.items():
            vc = _validate_scalar(val)
            if abs(vc) > tol:
                if abs(vc.imag) <= tol:
                    vc = complex(vc.real, 0.0)
                new_row[c] = vc
        if new_row:
            pruned[r] = new_row
    return pruned


def unitarize_representation(
    rep: GroupRepresentation[Any, G],
    group: FiniteGroup[G],
    *,
    tol: float = 1e-12,
) -> ExplicitGroupRep[complex, G]:
    r"""Apply Weyl's unitarian trick to construct a unitarily equivalent representation.

    Computes the positive-definite Hermitian Gram matrix
    $H = \frac{1}{|G|} \sum_{g \in G} \rho(g)^\dagger \rho(g) = L L^\dagger$
    (via Hermitian Cholesky factorization) and returns
    $\tilde{\rho}(g) = L^\dagger \rho(g) (L^\dagger)^{-1}$,
    which is equivalent to $\rho$ (identical character) and satisfies
    $\tilde{\rho}(g)^\dagger \tilde{\rho}(g) = I_d$ for all $g \in G$.

    Args:
        rep: Invertible finite-group representation $\rho : G \to \mathrm{GL}_d(\mathbb{C})$.
        group: Finite group $G$.
        tol: Non-negative tolerance for Cholesky validation and sparsity pruning.

    Returns:
        An ``ExplicitGroupRep[complex, G]`` unitarily equivalent to ``rep``.

    Raises:
        TypeError: If ``tol`` is not a real number, ``rep.dimension`` is not an ``int``,
            or a representation matrix has non-``int`` keys or non-numeric entries.
        ValueError: If ``tol < 0`` or non-finite, ``group`` is empty, ``rep.dimension < 0``,
            ``rep`` contains out-of-bounds or non-finite entries, the averaged Gram matrix
            $H$ is not Hermitian positive-definite, or the resulting matrices are not unitary
            (e.g., ``rep`` is not a valid group homomorphism).
    """
    _validate_tol(tol)
    elems = list(group.elements)
    if not elems:
        raise ValueError('group must be non-empty.')
    dim = _validate_rep_dimension(rep)

    cached_mats: list[tuple[G, SparseMatrix[int, Any]]] = [(g, rep(g)) for g in elems]
    for g, mat in cached_mats:
        _validate_rep_matrix_strict(mat, dim, g)

    if dim == 0:
        return ExplicitGroupRep(matrices={g: {} for g in elems}, dimension=0)

    h_mat = _hermitian_gram_matrix(cached_mats, dim)
    l_mat = cholesky(h_mat, tol=tol)
    r_mat = conjugate_transpose(l_mat)
    r_inv = _invert_upper_triangular(r_mat, dim)

    unitary_mats: dict[G, dict[int, dict[int, complex]]] = {
        g: _prune_complex_matrix(dot(r_mat, dot(mat, r_inv)), tol) for g, mat in cached_mats
    }
    result = ExplicitGroupRep(matrices=unitary_mats, dimension=dim)

    check_tol = max(tol * 10.0, 1e-7)
    if not is_unitary_representation(result, group, tol=check_tol):
        raise ValueError(
            'Unitarized matrices failed unitarity verification; ensure rep is a valid group homomorphism.'
        )

    return result



__all__ = [
    'ExplicitGroupRep',
    'GroupRepresentation',
    'RepOperator',
    'direct_sum_rep',
    'is_intertwiner',
    'is_unitary_representation',
    'isotypic_projector',
    'reynolds_average',
    'tensor_product_rep',
    'unitarize_representation',
]
