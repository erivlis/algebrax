"""
A collection of functions for working with dense and sparse representations of vectors,
matrices, tensors, and related utilities.

This module provides methods to convert between dense and sparse formats for vectors,
matrices, and tensors, ecosystem bridges for NumPy, SciPy, and GraphBLAS, sampling utilities,
key normalization, algebraic zero-pruning, and sparse matrix comparison helpers.

Exported Functions:
- canonical_sort_keys: Canonically sorts sparse container keys with natural ordering and string fallback.
- dense_to_sparse_matrix: Converts a dense matrix to a sparse representation.
- dense_to_sparse_tensor: Converts a dense tensor to a sparse representation.
- dense_to_sparse_vector: Converts a dense vector to a sparse representation.
- flat_to_nested: Converts a flat tuple-keyed mapping into a nested sparse mapping.
- from_graphblas: Converts a GraphBLAS Matrix to a sparse dictionary matrix preserving structural sparsity.
- from_graphblas_vector: Converts a GraphBLAS Vector to a sparse dictionary vector preserving structural sparsity.
- from_numpy: Converts a 2D NumPy ndarray to a pruned sparse dictionary matrix.
- from_scipy: Converts a SciPy sparse matrix to a pruned sparse dictionary matrix.
- get_matrix_keys: Extracts canonically sorted row and column keys from a sparse matrix.
- grid_to_sparse: Converts a 2D dense list back to a pruned sparse matrix mapping.
- is_algebraic_zero: Single-value zero check delegating to an algebraic structure's zero predicate.
- make_zero_predicate: Builds a hoisted zero-check predicate for an algebraic structure.
- nested_to_flat: Converts a nested sparse mapping into a flat tuple-keyed mapping.
- prune_sparse: Prunes zero or near-zero entries from a sparse matrix using a hoisted zero predicate.
- prune_sparse_vector: Prunes zero or near-zero entries from a sparse vector using a hoisted zero predicate.
- sample: Samples values from a function over a finite domain to create a sparse vector.
- sample_tensor: Samples values from a multidimensional function over a grid to create a sparse tensor.
- sparse_matrices_equal: Compares two sparse matrices for entry-wise equality within tolerance.
- sparse_to_dense_matrix: Converts a sparse matrix to a dense representation.
- sparse_to_dense_tensor: Converts a sparse tensor to a dense representation.
- sparse_to_dense_vector: Converts a sparse vector to a dense representation.
- sparse_to_grid: Converts a sparse matrix mapping to a 2D dense list using explicit row/column keys.
- to_graphblas: Converts a sparse matrix to a GraphBLAS Matrix (optionally returning sorted key lists).
- to_graphblas_vector: Converts a sparse vector to a GraphBLAS Vector (optionally returning sorted key list).
- to_numpy: Converts a sparse matrix to a 2D NumPy ndarray (optionally returning sorted key lists).
- to_scipy: Converts a sparse matrix to a SciPy sparse matrix (optionally returning sorted key lists).
"""

import itertools
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from fractions import Fraction
from typing import Any

from algebrax.typing import (
    DenseMatrix,
    DenseVector,
    K,
    SparseMatrix,
    SparseVector,
    V,
)

__all__ = [
    'canonical_sort_keys',
    'dense_to_sparse_matrix',
    'dense_to_sparse_tensor',
    'dense_to_sparse_vector',
    'flat_to_nested',
    'from_graphblas',
    'from_graphblas_vector',
    'from_numpy',
    'from_scipy',
    'get_matrix_keys',
    'grid_to_sparse',
    'is_algebraic_zero',
    'make_zero_predicate',
    'nested_to_flat',
    'prune_sparse',
    'prune_sparse_vector',
    'sample',
    'sample_tensor',
    'sparse_matrices_equal',
    'sparse_to_dense_matrix',
    'sparse_to_dense_tensor',
    'sparse_to_dense_vector',
    'sparse_to_grid',
    'to_graphblas',
    'to_graphblas_vector',
    'to_numpy',
    'to_scipy',
]


# region Vector


def dense_to_sparse_vector(
    vector: Sequence[V],
    default: V = 0,
) -> SparseVector[int, V]:
    """
    Convert a dense vector (sequence) to a sparse vector (mapping).

    Args:
        vector: The dense vector (e.g., list or tuple).
        default: The value to treat as "empty" (not stored).

    Returns:
        A dictionary mapping indices to non-default values.
    """
    return {i: v for i, v in enumerate(vector) if v != default}


def sparse_to_dense_vector(
    vector: SparseVector[int, V],
    size: int | None = None,
    default: V = 0,
) -> DenseVector[V]:
    """
    Convert a sparse vector (mapping) to a dense vector (list).

    Args:
        vector: The sparse vector.
        size: The size of the resulting list. If None, inferred from max key.
        default: The value to fill for missing keys.

    Returns:
        A list of values.
    """
    if not vector:
        return [default] * (size or 0)

    if size is None:
        size = max(vector.keys()) + 1

    result = [default] * size
    for k, v in vector.items():
        if 0 <= k < size:
            result[k] = v
    return result


# endregion


# region Matrix


def dense_to_sparse_matrix(
    matrix: Sequence[Sequence[V]],
    default: V = 0,
) -> SparseMatrix[int, V]:
    """
    Convert a dense matrix (sequence of sequences) to a sparse matrix (mapping of mappings).

    Args:
        matrix: The dense matrix.
        default: The value to treat as "empty".

    Returns:
        A nested dictionary mapping row indices to column indices to values.
    """
    result = {}
    for r, row in enumerate(matrix):
        sparse_row = {c: v for c, v in enumerate(row) if v != default}
        if sparse_row:
            result[r] = sparse_row
    return result


def sparse_to_dense_matrix(
    matrix: SparseMatrix[int, V],
    shape: tuple[int, int] | None = None,
    default: V = 0,
) -> DenseMatrix[V]:
    """
    Convert a sparse matrix (mapping of mappings) to a dense matrix (list of lists).

    Args:
        matrix: The sparse matrix.
        shape: A tuple (rows, cols). If None, inferred from max keys.
        default: The value to fill for missing entries.

    Returns:
        A list of lists representing the matrix.
    """
    if not matrix:
        if shape:
            return [[default] * shape[1] for _ in range(shape[0])]
        return []

    if shape is None:
        max_row = max(matrix.keys())
        max_col = 0
        for row in matrix.values():
            if row:
                max_col = max(max_col, max(row.keys()))
        shape = (max_row + 1, max_col + 1)

    rows = list(range(shape[0]))
    cols = list(range(shape[1]))
    return sparse_to_grid(matrix, rows, cols, fill_value=default)


def canonical_sort_keys(keys: Iterable[K]) -> list[K]:
    r"""Sort sparse container keys using natural comparison with safe string fallback.

    Algebraic Signature:
        $\operatorname{sort}: \mathcal{P}_{\text{fin}}(K) \to K^*$

    Preserves native total orderings for homogeneous comparable keys (`int`, `str`,
    `tuple[int, ...]`, etc.) so integer indices satisfy $2 < 10$ instead of lexicographic
    `'10' < '2'`, falling back to `key=str` only when `TypeError` arises from mixed
    incomparable key types.

    Args:
        keys: Any finite iterable of sparse container keys.

    Returns:
        A canonically ordered list of keys.
    """
    key_list = list(keys)
    try:
        return sorted(key_list)  # type: ignore[type-var]
    except TypeError:
        return sorted(key_list, key=str)


def get_matrix_keys(matrix: SparseMatrix) -> tuple[list[Any], list[Any]]:
    """
    Extract canonically sorted row keys and column keys from a sparse matrix.

    Args:
        matrix: A sparse matrix dict[i, dict[j, val]].

    Returns:
        A tuple (sorted_rows, sorted_cols).
    """
    rows = canonical_sort_keys(matrix.keys())
    cols_set: set[Any] = set()
    for r in rows:
        cols_set.update(matrix[r].keys())
    cols = canonical_sort_keys(cols_set)
    return rows, cols


def sparse_to_grid(
    matrix: SparseMatrix,
    rows: list[Any],
    cols: list[Any],
    fill_value: Any = 0.0,
) -> list[list[Any]]:
    """
    Convert a sparse matrix mapping to a 2D dense float list for fast indexing.

    Args:
        matrix: Sparse matrix mapping.
        rows: Ordered list of row keys.
        cols: Ordered list of column keys.
        fill_value: Value for missing entries (default: 0.0).

    Returns:
        A 2D list grid[row_idx][col_idx].
    """
    return [[matrix.get(r, {}).get(c, fill_value) for c in cols] for r in rows]


def grid_to_sparse(
    grid: list[list[Any]],
    rows: list[Any],
    cols: list[Any],
    tol: float = 1e-12,
) -> SparseMatrix:
    """
    Convert a 2D dense list back to a pruned sparse matrix mapping.

    Args:
        grid: A 2D list grid[row_idx][col_idx].
        rows: Ordered list of row keys.
        cols: Ordered list of column keys.
        tol: Absolute tolerance below which values are pruned as zero.

    Returns:
        A sparse matrix dict[row, dict[col, val]].
    """
    is_zero = make_zero_predicate(None, tol=tol)
    res: dict[Any, dict[Any, Any]] = {}
    for i, r in enumerate(rows):
        row_dict: dict[Any, Any] = {}
        for j, c in enumerate(cols):
            val = grid[i][j]
            if not is_zero(val):
                row_dict[c] = val
        if row_dict:
            res[r] = row_dict
    return res


def prune_sparse_vector(
    vector: Mapping[K, V],
    tol: float = 1e-12,
    *,
    semiring: Any | None = None,
    strip_imag: bool = False,
) -> dict[K, Any]:
    """Prune zero or near-zero entries from a sparse vector using a hoisted zero predicate.

    Args:
        vector: A sparse vector mapping.
        tol: Absolute tolerance threshold for floating-point/complex entries.
        semiring: Optional algebraic structure providing `.zero` / `.is_zero`.
        strip_imag: If True, drop negligible imaginary parts (`abs(v.imag) <= tol`) to real floats.

    Returns:
        A new sparse vector dictionary with zero/near-zero entries removed.
    """
    is_zero = make_zero_predicate(semiring, tol=tol)
    res: dict[K, Any] = {}
    for k, v in vector.items():
        if not is_zero(v):
            if strip_imag and isinstance(v, complex) and abs(v.imag) <= tol:
                res[k] = v.real
            else:
                res[k] = v
    return res


def prune_sparse(
    matrix: SparseMatrix[Any, Any],
    tol: float = 1e-12,
    *,
    semiring: Any | None = None,
    strip_imag: bool = False,
) -> SparseMatrix[Any, Any]:
    """Prune zero or near-zero values from a sparse matrix dictionary using a hoisted zero predicate.

    Args:
        matrix: A sparse matrix mapping.
        tol: Absolute tolerance threshold for floating-point/complex entries.
        semiring: Optional algebraic structure providing `.zero` / `.is_zero`.
        strip_imag: If True, drop negligible imaginary parts (`abs(v.imag) <= tol`) to real floats.

    Returns:
        A new sparse matrix with zero/near-zero entries and empty rows removed.
    """
    is_zero = make_zero_predicate(semiring, tol=tol)
    res: dict[Any, dict[Any, Any]] = {}
    for r, row in matrix.items():
        clean_row: dict[Any, Any] = {}
        for c, v in row.items():
            if not is_zero(v):
                if strip_imag and isinstance(v, complex) and abs(v.imag) <= tol:
                    clean_row[c] = v.real
                else:
                    clean_row[c] = v
        if clean_row:
            res[r] = clean_row
    return res


def _entries_close(va: Any, vb: Any, tol: float) -> bool:
    """Compare two sparse matrix entries with finite complex/float tolerance and exact Fraction/int precision."""
    if isinstance(va, bool) or isinstance(vb, bool):
        return type(va) is type(vb) and bool(va == vb)
    if tol == 0.0:
        return bool(va == vb)
    if isinstance(va, (int, Fraction)) and isinstance(vb, (int, Fraction)):
        return abs(va - vb) <= tol
    try:
        ca, cb = complex(va), complex(vb)
        if math.isnan(ca.real) or math.isnan(ca.imag) or math.isnan(cb.real) or math.isnan(cb.imag):
            return False
        if not (
            math.isfinite(ca.real)
            and math.isfinite(ca.imag)
            and math.isfinite(cb.real)
            and math.isfinite(cb.imag)
        ):
            return ca == cb
        return abs(ca - cb) <= tol
    except (TypeError, ValueError):
        return bool(va == vb)


def sparse_matrices_equal(
    a: SparseMatrix[Any, Any],
    b: SparseMatrix[Any, Any],
    tol: float = 1e-12,
) -> bool:
    """Compare two sparse matrices for entry-wise equality within absolute tolerance `tol`.

    Missing keys are treated as numeric zero `0`. Non-numeric entries are compared with `==`.
    NaN entries never compare equal.

    Args:
        a: First sparse matrix mapping.
        b: Second sparse matrix mapping.
        tol: Absolute tolerance for numeric (`int`, `float`, `complex`) comparisons.

    Returns:
        True if all entries match within `tol`, False otherwise.
    """
    for r in a.keys() | b.keys():
        row_a = a.get(r, {})
        row_b = b.get(r, {})
        for c in row_a.keys() | row_b.keys():
            if not _entries_close(row_a.get(c, 0), row_b.get(c, 0), tol):
                return False
    return True


# endregion


# region Tensor


def dense_to_sparse_tensor(
    tensor: Sequence[Any],
    default: V = 0,
) -> Any:
    """
    Convert a dense tensor (nested sequence) to a sparse tensor (nested mapping).
    Recursively processes the structure.

    Args:
        tensor: The dense tensor.
        default: The value to treat as "empty".

    Returns:
        A nested dictionary representing the sparse tensor, or the value itself if scalar.
    """
    # Base case: not a sequence (scalar) or string (treated as scalar here)
    if not isinstance(tensor, Sequence) or isinstance(tensor, (str, bytes)):
        return tensor

    # Recursive case
    result = {}
    for i, item in enumerate(tensor):
        # If item is a scalar equal to default, skip
        if not isinstance(item, Sequence) and item == default:
            continue

        # If item is a sequence, recurse
        if isinstance(item, Sequence) and not isinstance(item, (str, bytes)):
            sparse_item = dense_to_sparse_tensor(item, default)
            if sparse_item:  # Only add if sub-structure is not empty
                result[i] = sparse_item
        elif item != default:
            result[i] = item

    return result


def _get_shape(t: Any) -> list[int]:
    """Helper to find max shape of a sparse tensor."""
    if not isinstance(t, Mapping):
        return []
    if not t:
        return [0]

    max_idx = max(t.keys())
    dim = max_idx + 1

    # Recurse to find sub-shapes
    sub_shapes = [_get_shape(v) for v in t.values()]

    # Merge sub-shapes (take max of each dimension)
    # This assumes all sub-tensors have the same rank.
    # Note: sub_shapes is never empty here because t is not empty.

    max_rank = max(len(s) for s in sub_shapes)
    merged_sub = [0] * max_rank
    for s in sub_shapes:
        for i, val in enumerate(s):
            merged_sub[i] = max(merged_sub[i], val)

    return [dim, *merged_sub]


def sparse_to_dense_tensor(
    tensor: Mapping[int, Any],
    shape: tuple[int, ...] | None = None,
    default: V = 0,
) -> Any:
    """
    Convert a sparse tensor (nested mapping) to a dense tensor (nested list).

    Args:
        tensor: The sparse tensor.
        shape: A tuple representing the dimensions (d1, d2, ...).
               If None, inferred from the keys (assumes rectangular).
        default: The value to fill for missing entries.

    Returns:
        A nested list representing the tensor.
    """
    # Base case: tensor is not a mapping (scalar)
    if not isinstance(tensor, Mapping):
        return tensor

    if shape is None:
        shape = tuple(_get_shape(tensor))

    # Build dense structure
    dim = shape[0]
    sub_shape = shape[1:]

    if not sub_shape:
        # 1D case (Vector)
        result = [default] * dim
        for k, v in tensor.items():
            if 0 <= k < dim:
                result[k] = v
        return result

    # Recursive case
    result = []
    for i in range(dim):
        sub_tensor = tensor.get(i, {})
        # If sub_tensor is missing (empty), we pass empty dict to recurse
        # which will produce a zero-filled dense sub-structure.
        dense_sub = sparse_to_dense_tensor(sub_tensor, shape=sub_shape, default=default)
        result.append(dense_sub)

    return result


# endregion


# region Sampling


def sample(
    func: Callable[[K], V],
    domain: Iterable[K],
    default: V = 0,
) -> SparseVector[K, V]:
    """
    Sample a function over a finite domain to create a sparse vector (mapping).

    Args:
        func: The function to sample (K -> V).
        domain: The set of keys to evaluate.
        default: The value to treat as "empty" (not stored).

    Returns:
        A dictionary {k: func(k)} where func(k) != default.
    """
    result = {}
    for k in domain:
        val = func(k)
        if val != default:
            result[k] = val
    return result


def sample_tensor(
    func: Callable[[tuple[Any, ...]], V],
    ranges: Sequence[Iterable[Any]],
    default: V = 0,
) -> Mapping[Any, Any]:
    """
    Sample a multidimensional function over a grid to create a sparse tensor (nested mapping).

    To sample over the domain of an existing sparse tensor (resampling), use:
    `flat_to_nested(sample(func, nested_to_flat(tensor).keys()))`

    Args:
        func: The function to sample. Takes a tuple of coordinates.
        ranges: A sequence of iterables, one for each dimension.
        default: The value to treat as "empty".

    Returns:
        A nested dictionary representing the sparse tensor.
    """
    # Generate domain as Cartesian product
    domain = itertools.product(*ranges)

    # Sample to flat mapping
    flat = sample(func, domain, default)

    # Convert to nested mapping
    return flat_to_nested(flat)


# endregion


# region Flattening


def flat_to_nested(
    mapping: Mapping[tuple, V],
) -> Mapping[Any, Any]:
    """
    Convert a flat mapping with tuple keys to a nested mapping.
    {(a, b): v} -> {a: {b: v}}

    Args:
        mapping: The flat mapping.

    Returns:
        A nested dictionary.
    """
    result = {}
    for keys, value in mapping.items():
        if not isinstance(keys, tuple):
            # Handle scalar keys (depth 1)
            result[keys] = value
            continue

        current = result
        for i, key in enumerate(keys[:-1]):
            if key not in current:
                current[key] = {}
            elif not isinstance(current[key], dict):
                raise ValueError(f'Key collision: cannot nest dict under existing non-dict leaf at {keys[: i + 1]}')
            current = current[key]

        if keys[-1] in current and isinstance(current[keys[-1]], dict):
            raise ValueError(f'Key collision: cannot assign non-dict value to dict node at {keys}')
        current[keys[-1]] = value

    return result


def nested_to_flat(
    nested: Mapping[Any, Any],
) -> Mapping[tuple, V]:
    """
    Convert a nested mapping to a flat mapping with tuple keys.
    {a: {b: v}} -> {(a, b): v}

    Args:
        nested: The nested mapping.

    Returns:
        A flat dictionary.
    """
    result = {}
    path = []

    def _recurse(current):
        if isinstance(current, Mapping):
            for k, v in current.items():
                path.append(k)
                _recurse(v)
                path.pop()
        else:
            result[tuple(path)] = current

    _recurse(nested)
    return result


def _validate_non_negative_int_key(key: Any, axis_name: str) -> int:
    """Ensure a matrix key is a non-negative integer (rejecting booleans and negative indices)."""
    if isinstance(key, bool) or not isinstance(key, int) or key < 0:
        raise ValueError(
            f'{axis_name} key must be a non-negative int (not bool), got {key!r} ({type(key).__name__}). '
            'Pass return_keys=True to convert sparse matrices with arbitrary hashable keys.'
        )
    return key


def _validate_shape(shape: tuple[int, int]) -> tuple[int, int]:
    """Validate explicit 2D matrix shape dimensions."""
    if len(shape) != 2:
        raise ValueError(f'shape must be a 2-tuple (rows, cols), got {shape!r}')
    h, w = shape
    if isinstance(h, bool) or isinstance(w, bool) or not isinstance(h, int) or not isinstance(w, int) or h < 0 or w < 0:
        raise ValueError(f'shape dimensions must be non-negative ints, got {shape!r}')
    return h, w


def _resolve_keyed_shape(
    row_keys: list[Any],
    col_keys: list[Any],
    shape: tuple[int, int] | None,
) -> tuple[int, int]:
    keyed_shape = (len(row_keys), len(col_keys))
    if shape is None:
        return keyed_shape
    validated = _validate_shape(shape)
    if validated != keyed_shape:
        raise ValueError(
            f"Explicit shape {validated!r} does not match discovered key dimensions {keyed_shape!r} "
            'when return_keys=True.'
        )
    return validated


def _to_numpy_with_keys(
    matrix: SparseMatrix[K, V],
    shape: tuple[int, int] | None,
    np: Any,
) -> tuple[Any, list[Any], list[Any]]:
    row_keys, col_keys = get_matrix_keys(matrix)
    h, w = _resolve_keyed_shape(row_keys, col_keys, shape)
    if not matrix:
        return np.zeros((h, w)), row_keys, col_keys

    is_complex = any(isinstance(val, complex) for row in matrix.values() for val in row.values())
    arr = np.zeros((h, w), dtype=np.complex128 if is_complex else np.float64)
    row_idx = {r: i for i, r in enumerate(row_keys)}
    col_idx = {c: j for j, c in enumerate(col_keys)}
    for r, row in matrix.items():
        ri = row_idx[r]
        for c, val in row.items():
            arr[ri, col_idx[c]] = val
    return arr, row_keys, col_keys


def to_numpy(
    matrix: SparseMatrix[K, V],
    shape: tuple[int, int] | None = None,
    return_keys: bool = False,
) -> Any:
    """
    Convert a sparse dict matrix to a 2D NumPy ndarray.

    Requires `numpy` to be installed.

    Args:
        matrix: Sparse dictionary matrix. When `return_keys=False`, all keys must be
            non-negative `int` (non-`bool`) indices. When `return_keys=True`, arbitrary
            hashable keys (strings, tuples, `StalkCoord`, etc.) are mapped via canonical
            sorted index lists.
        shape: Optional `(rows, cols)` dimensions tuple.
        return_keys: If True, return `(ndarray, row_keys, col_keys)` for arbitrary keys.

    Returns:
        A 2D `numpy.ndarray`, or `(ndarray, row_keys, col_keys)` when `return_keys=True`.

    Raises:
        ImportError: If numpy is not installed.
        ValueError: If keys are negative, `bool`, or non-`int` when `return_keys=False`,
            or if `shape` is invalid or mismatches discovered keys when `return_keys=True`.
    """
    try:
        import numpy as np
    except ImportError as err:
        raise ImportError('to_numpy() requires numpy. Install with: pip install numpy') from err

    if return_keys:
        return _to_numpy_with_keys(matrix, shape, np)

    if not matrix:
        h, w = _validate_shape(shape) if shape is not None else (0, 0)
        return np.zeros((h, w))

    if shape is not None:
        h, w = _validate_shape(shape)
        for r, row in matrix.items():
            _validate_non_negative_int_key(r, 'Row')
            for c in row:
                _validate_non_negative_int_key(c, 'Column')
    else:
        r_max = -1
        c_max = -1
        for r, row in matrix.items():
            ri = _validate_non_negative_int_key(r, 'Row')
            for c in row:
                ci = _validate_non_negative_int_key(c, 'Column')
                if ri > r_max:
                    r_max = ri
                if ci > c_max:
                    c_max = ci
        if r_max < 0:
            return np.zeros((0, 0))
        h, w = r_max + 1, c_max + 1

    is_complex = any(isinstance(val, complex) for row in matrix.values() for val in row.values())
    arr = np.zeros((h, w), dtype=np.complex128 if is_complex else np.float64)
    for r, row in matrix.items():
        if 0 <= r < h:  # type: ignore[operator]
            for c, val in row.items():
                if 0 <= c < w:  # type: ignore[operator]
                    arr[r, c] = val

    return arr


def from_numpy(arr: Any) -> SparseMatrix[int, Any]:
    """
    Convert a 2D NumPy ndarray to a sparse dict matrix (zero entries pruned).

    Requires `numpy` to be installed.

    Args:
        arr: 2D numpy.ndarray.

    Returns:
        Sparse dictionary matrix {r: {c: val}}.

    Raises:
        ImportError: If numpy is not installed.
        TypeError: If `arr` is not a `numpy.ndarray`.
        ValueError: If `arr.ndim != 2`.
    """
    try:
        import numpy as np
    except ImportError as err:
        raise ImportError('from_numpy() requires numpy. Install with: pip install numpy') from err

    if not isinstance(arr, np.ndarray):
        raise TypeError(f"from_numpy requires a numpy.ndarray, got {type(arr).__name__}")
    if arr.ndim != 2:
        raise ValueError(f"from_numpy requires a 2D numpy.ndarray, got {arr.ndim}D")

    mat: dict[int, dict[int, Any]] = {}
    h, w = arr.shape
    for r in range(h):
        row = {}
        for c in range(w):
            val = arr[r, c]
            if val != 0:
                row[c] = val.item() if hasattr(val, 'item') else val
        if row:
            mat[r] = row

    return mat


def _to_scipy_with_keys(
    matrix: SparseMatrix[K, V],
    format: str,
    shape: tuple[int, int] | None,
    sp: Any,
) -> tuple[Any, list[Any], list[Any]]:
    row_keys, col_keys = get_matrix_keys(matrix)
    h, w = _resolve_keyed_shape(row_keys, col_keys, shape)
    row_idx = {r: i for i, r in enumerate(row_keys)}
    col_idx = {c: j for j, c in enumerate(col_keys)}

    rows, cols, data = [], [], []
    for r, row in matrix.items():
        ri = row_idx[r]
        for c, val in row.items():
            rows.append(ri)
            cols.append(col_idx[c])
            data.append(val)

    coo = sp.coo_matrix((data, (rows, cols)), shape=(h, w)) if rows else sp.coo_matrix((h, w))
    return coo.asformat(format), row_keys, col_keys


def to_scipy(
    matrix: SparseMatrix[K, V],
    format: str = 'csr',
    shape: tuple[int, int] | None = None,
    return_keys: bool = False,
) -> Any:
    """
    Convert a sparse dict matrix to a SciPy sparse matrix (csr, csc, coo, etc.).

    Requires `scipy` to be installed.

    Args:
        matrix: Sparse dictionary matrix. When `return_keys=False`, all keys must be
            non-negative `int` (non-`bool`) indices.
        format: SciPy matrix format string ('csr', 'csc', 'coo', 'dok', 'lil').
        shape: Optional `(rows, cols)` dimensions tuple.
        return_keys: If True, return `(sp_matrix, row_keys, col_keys)` for arbitrary keys.

    Returns:
        A `scipy.sparse` matrix instance, or `(sp_matrix, row_keys, col_keys)` when
        `return_keys=True`.

    Raises:
        ImportError: If scipy is not installed.
        ValueError: If keys are negative, `bool`, or non-`int` when `return_keys=False`,
            or if `shape` is invalid.
    """
    try:
        import scipy.sparse as sp
    except ImportError as err:
        raise ImportError('to_scipy() requires scipy. Install with: pip install scipy') from err

    if return_keys:
        return _to_scipy_with_keys(matrix, format, shape, sp)

    validated_shape = _validate_shape(shape) if shape is not None else None
    rows: list[int] = []
    cols: list[int] = []
    data: list[Any] = []
    for r, row in matrix.items():
        ri = _validate_non_negative_int_key(r, 'Row')
        for c, val in row.items():
            ci = _validate_non_negative_int_key(c, 'Column')
            if validated_shape is None or (ri < validated_shape[0] and ci < validated_shape[1]):
                rows.append(ri)
                cols.append(ci)
                data.append(val)

    if not rows:
        h, w = validated_shape if validated_shape is not None else (0, 0)
        return sp.coo_matrix((h, w)).asformat(format)

    h, w = validated_shape if validated_shape is not None else (max(rows) + 1, max(cols) + 1)
    coo = sp.coo_matrix((data, (rows, cols)), shape=(h, w))
    return coo.asformat(format)


def from_scipy(sp_matrix: Any) -> SparseMatrix[int, Any]:
    """
    Convert a SciPy sparse matrix to a sparse dict matrix (zero entries pruned).

    Requires `scipy` to be installed.

    Args:
        sp_matrix: scipy.sparse matrix instance.

    Returns:
        Sparse dictionary matrix {r: {c: val}}.

    Raises:
        ImportError: If scipy is not installed.
        TypeError: If `sp_matrix` is not a `scipy.sparse` matrix/array.
    """
    try:
        import scipy.sparse as sp
    except ImportError as err:
        raise ImportError('from_scipy() requires scipy. Install with: pip install scipy') from err

    if not sp.issparse(sp_matrix):
        raise TypeError(f'from_scipy requires a scipy.sparse matrix, got {type(sp_matrix).__name__}')

    coo = sp_matrix.tocoo()
    mat: dict[int, dict[int, Any]] = {}
    for r, c, val in zip(coo.row, coo.col, coo.data, strict=False):
        if val != 0:
            val_py = val.item() if hasattr(val, 'item') else val
            r_int, c_int = int(r), int(c)
            if r_int not in mat:
                mat[r_int] = {}
            mat[r_int][c_int] = val_py

    return mat


def _import_graphblas(func_name: str) -> Any:
    """Lazily import `graphblas` with an actionable installation hint."""
    try:
        import graphblas as gb
    except ImportError as err:
        raise ImportError(
            f"{func_name}() requires python-graphblas. Install with: pip install 'python-graphblas[default]'"
        ) from err
    return gb


def _resolve_graphblas_dtype(gb: Any, values: Sequence[Any], dtype: Any | None) -> Any:
    """Resolve an explicit GraphBLAS dtype or infer BOOL / INT64 / FC64 / FP64 from values."""
    if dtype is not None:
        return gb.dtypes.lookup_dtype(dtype)
    if not values:
        return gb.dtypes.FP64
    if all(isinstance(v, bool) for v in values):
        return gb.dtypes.BOOL
    if all(isinstance(v, int) and not isinstance(v, bool) for v in values):
        return gb.dtypes.INT64
    if any(isinstance(v, complex) for v in values):
        return gb.dtypes.FC64
    return gb.dtypes.FP64


def _validate_vector_size(size: int) -> int:
    """Validate explicit 1D vector size dimension."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(f'size must be a non-negative int (not bool), got {size!r}')
    return size


def _resolve_keyed_vector_size(keys: list[Any], size: int | None) -> int:
    keyed_size = len(keys)
    if size is None:
        return keyed_size
    validated = _validate_vector_size(size)
    if validated != keyed_size:
        raise ValueError(
            f'Explicit size {validated!r} does not match discovered key count {keyed_size!r} when return_keys=True.'
        )
    return validated


def _resolve_graphblas_zero_predicate(
    semiring: Any | None,
    prune_zeros: bool,
) -> Callable[[Any], bool] | None:
    """Return the pruning predicate for GraphBLAS extraction, or None to keep all structural entries."""
    if semiring is not None and prune_zeros:
        raise ValueError('Specify either semiring or prune_zeros=True, not both.')
    if semiring is not None:
        if isinstance(semiring, str):
            from algebrax.semiring import Semiring

            structure: Any = Semiring.normalize(semiring)
        elif isinstance(semiring, type):
            structure = semiring()
        else:
            structure = semiring
        return make_zero_predicate(structure)
    if prune_zeros:
        return make_zero_predicate(None)
    return None


def _to_graphblas_with_keys(
    matrix: SparseMatrix[K, V],
    shape: tuple[int, int] | None,
    dtype: Any | None,
    gb: Any,
) -> tuple[Any, list[Any], list[Any]]:
    row_keys, col_keys = get_matrix_keys(matrix)
    h, w = _resolve_keyed_shape(row_keys, col_keys, shape)
    row_idx = {r: i for i, r in enumerate(row_keys)}
    col_idx = {c: j for j, c in enumerate(col_keys)}

    rows: list[int] = []
    cols: list[int] = []
    data: list[Any] = []
    for r, row in matrix.items():
        ri = row_idx[r]
        for c, val in row.items():
            rows.append(ri)
            cols.append(col_idx[c])
            data.append(val)

    resolved_dtype = _resolve_graphblas_dtype(gb, data, dtype)
    if not rows:
        return gb.Matrix(resolved_dtype, nrows=h, ncols=w), row_keys, col_keys
    gb_mat = gb.Matrix.from_coo(rows, cols, data, nrows=h, ncols=w, dtype=resolved_dtype)
    return gb_mat, row_keys, col_keys


def to_graphblas(
    matrix: SparseMatrix[K, V],
    shape: tuple[int, int] | None = None,
    dtype: Any | None = None,
    return_keys: bool = False,
) -> Any:
    """Convert a sparse dict matrix to a GraphBLAS Matrix preserving structural sparsity.

    Explicitly stored entries (including ``0.0``) are preserved without zero-filtering so
    non-zero-identity semirings such as ``TropicalSemiring`` and ``ArcticSemiring`` round-trip
    faithfully. Requires ``python-graphblas`` to be installed.

    Args:
        matrix: Sparse dictionary matrix. When ``return_keys=False``, all keys must be
            non-negative ``int`` (non-``bool``) indices.
        shape: Optional ``(rows, cols)`` dimensions tuple.
        dtype: Optional GraphBLAS dtype or name (e.g. ``'FP64'``, ``'INT64'``, ``'BOOL'``,
            ``'FC64'``). Inferred automatically when ``None``.
        return_keys: If True, return ``(gb_matrix, row_keys, col_keys)`` for arbitrary keys.

    Returns:
        A ``graphblas.Matrix`` instance, or ``(gb_matrix, row_keys, col_keys)`` when
        ``return_keys=True``.

    Raises:
        ImportError: If ``python-graphblas`` is not installed.
        ValueError: If keys are negative, ``bool``, or non-``int`` when ``return_keys=False``,
            or if ``shape`` is invalid.
    """
    gb = _import_graphblas('to_graphblas')

    if return_keys:
        return _to_graphblas_with_keys(matrix, shape, dtype, gb)

    validated_shape = _validate_shape(shape) if shape is not None else None
    rows: list[int] = []
    cols: list[int] = []
    data: list[Any] = []
    for r, row in matrix.items():
        ri = _validate_non_negative_int_key(r, 'Row')
        for c, val in row.items():
            ci = _validate_non_negative_int_key(c, 'Column')
            if validated_shape is None or (ri < validated_shape[0] and ci < validated_shape[1]):
                rows.append(ri)
                cols.append(ci)
                data.append(val)

    resolved_dtype = _resolve_graphblas_dtype(gb, data, dtype)
    if not rows:
        h, w = validated_shape if validated_shape is not None else (0, 0)
        return gb.Matrix(resolved_dtype, nrows=h, ncols=w)

    h, w = validated_shape if validated_shape is not None else (max(rows) + 1, max(cols) + 1)
    return gb.Matrix.from_coo(rows, cols, data, nrows=h, ncols=w, dtype=resolved_dtype)


def from_graphblas(
    gb_matrix: Any,
    *,
    semiring: Any | None = None,
    prune_zeros: bool = False,
) -> SparseMatrix[int, Any]:
    """Convert a GraphBLAS Matrix to a sparse dictionary matrix.

    By default (``semiring=None`` and ``prune_zeros=False``), every structurally stored entry
    is preserved verbatim (including ``0.0``). Pass ``semiring=...`` to prune the active
    algebraic additive identity (e.g. ``+inf`` for ``TropicalSemiring``), or ``prune_zeros=True``
    for standard linear algebra ``val == 0`` pruning.

    Requires ``python-graphblas`` to be installed.

    Args:
        gb_matrix: A ``graphblas.Matrix`` instance.
        semiring: Optional algebraic structure (instance, class, or catalog name such as
            ``'tropical'``) whose zero predicate is used to prune additive identity entries.
        prune_zeros: If True (requires ``semiring is None``), prune entries equal to numeric ``0``.

    Returns:
        Sparse dictionary matrix ``{r: {c: val}}``.

    Raises:
        ImportError: If ``python-graphblas`` is not installed.
        TypeError: If ``gb_matrix`` is not a ``graphblas.Matrix``.
        ValueError: If both ``semiring`` and ``prune_zeros=True`` are specified.
    """
    gb = _import_graphblas('from_graphblas')

    if not isinstance(gb_matrix, gb.Matrix):
        raise TypeError(f'from_graphblas requires a graphblas.Matrix, got {type(gb_matrix).__name__}')

    is_zero = _resolve_graphblas_zero_predicate(semiring, prune_zeros)
    rows, cols, vals = gb_matrix.to_coo()
    mat: dict[int, dict[int, Any]] = {}
    for r, c, val in zip(rows, cols, vals, strict=True):
        val_py = val.item() if hasattr(val, 'item') else val
        if is_zero is not None and is_zero(val_py):
            continue
        r_int, c_int = int(r), int(c)
        if r_int not in mat:
            mat[r_int] = {}
        mat[r_int][c_int] = val_py

    return mat


def _to_graphblas_vector_with_keys(
    vector: SparseVector[K, V],
    size: int | None,
    dtype: Any | None,
    gb: Any,
) -> tuple[Any, list[Any]]:
    keys = canonical_sort_keys(vector.keys())
    n = _resolve_keyed_vector_size(keys, size)
    indices = list(range(len(keys)))
    data = [vector[k] for k in keys]
    resolved_dtype = _resolve_graphblas_dtype(gb, data, dtype)
    if not indices:
        return gb.Vector(resolved_dtype, size=n), keys
    gb_vec = gb.Vector.from_coo(indices, data, size=n, dtype=resolved_dtype)
    return gb_vec, keys


def to_graphblas_vector(
    vector: SparseVector[K, V],
    size: int | None = None,
    dtype: Any | None = None,
    return_keys: bool = False,
) -> Any:
    """Convert a sparse dict vector to a GraphBLAS Vector preserving structural sparsity.

    Requires ``python-graphblas`` to be installed.

    Args:
        vector: Sparse dictionary vector. When ``return_keys=False``, all keys must be
            non-negative ``int`` (non-``bool``) indices.
        size: Optional 1D vector size.
        dtype: Optional GraphBLAS dtype or name (e.g. ``'FP64'``, ``'INT64'``, ``'BOOL'``,
            ``'FC64'``). Inferred automatically when ``None``.
        return_keys: If True, return ``(gb_vector, keys)`` for arbitrary keys.

    Returns:
        A ``graphblas.Vector`` instance, or ``(gb_vector, keys)`` when ``return_keys=True``.

    Raises:
        ImportError: If ``python-graphblas`` is not installed.
        ValueError: If keys are negative, ``bool``, or non-``int`` when ``return_keys=False``,
            or if ``size`` is invalid.
    """
    gb = _import_graphblas('to_graphblas_vector')

    if return_keys:
        return _to_graphblas_vector_with_keys(vector, size, dtype, gb)

    validated_size = _validate_vector_size(size) if size is not None else None
    indices: list[int] = []
    data: list[Any] = []
    for k, val in vector.items():
        ki = _validate_non_negative_int_key(k, 'Vector')
        if validated_size is None or ki < validated_size:
            indices.append(ki)
            data.append(val)

    resolved_dtype = _resolve_graphblas_dtype(gb, data, dtype)
    if not indices:
        n = validated_size if validated_size is not None else 0
        return gb.Vector(resolved_dtype, size=n)

    n = validated_size if validated_size is not None else max(indices) + 1
    return gb.Vector.from_coo(indices, data, size=n, dtype=resolved_dtype)


def from_graphblas_vector(
    gb_vector: Any,
    *,
    semiring: Any | None = None,
    prune_zeros: bool = False,
) -> SparseVector[int, Any]:
    """Convert a GraphBLAS Vector to a sparse dictionary vector.

    By default (``semiring=None`` and ``prune_zeros=False``), every structurally stored entry
    is preserved verbatim (including ``0.0``). Pass ``semiring=...`` to prune the active
    algebraic additive identity, or ``prune_zeros=True`` to prune entries equal to numeric ``0``.

    Requires ``python-graphblas`` to be installed.

    Args:
        gb_vector: A ``graphblas.Vector`` instance.
        semiring: Optional algebraic structure (instance, class, or catalog name such as
            ``'tropical'``) whose zero predicate is used to prune additive identity entries.
        prune_zeros: If True (requires ``semiring is None``), prune entries equal to numeric ``0``.

    Returns:
        Sparse dictionary vector ``{idx: val}``.

    Raises:
        ImportError: If ``python-graphblas`` is not installed.
        TypeError: If ``gb_vector`` is not a ``graphblas.Vector``.
        ValueError: If both ``semiring`` and ``prune_zeros=True`` are specified.
    """
    gb = _import_graphblas('from_graphblas_vector')

    if not isinstance(gb_vector, gb.Vector):
        raise TypeError(f'from_graphblas_vector requires a graphblas.Vector, got {type(gb_vector).__name__}')

    is_zero = _resolve_graphblas_zero_predicate(semiring, prune_zeros)
    indices, vals = gb_vector.to_coo()
    vec: dict[int, Any] = {}
    for idx, val in zip(indices, vals, strict=True):
        val_py = val.item() if hasattr(val, 'item') else val
        if is_zero is not None and is_zero(val_py):
            continue
        vec[int(idx)] = val_py

    return vec


# endregion

# region Zero Predicates


def make_zero_predicate(structure: Any | None, tol: float = 0.0) -> Callable[[Any], bool]:
    r"""Return a hoisted zero-check callable for an algebraic structure.

    Algebraic Signature:
        $\mathrm{zero?}_{\mathcal{S}}: V \to \mathbb{B}$

    Uses `structure.is_zero` when present (honoring `HasZeroPred` without per-iteration
    `isinstance` checks). Otherwise compares values against `structure.zero`, applying
    numeric `tol` pruning only when `tol > 0.0`, `structure.zero == 0` (excluding `bool`),
    and the candidate value is a `float` or `complex` so non-zero-identity semirings such
    as `TropicalSemiring` (where `one == 0.0` and `zero == +inf`) never misclassify `0.0`
    as zero. When `structure is None`, returns a default numeric/exact zero predicate.

    Args:
        structure: Algebraic structure exposing `.zero` and optionally `.is_zero(v)`,
            or `None` for standard numeric/zero pruning.
        tol: Optional non-negative tolerance for floating-point/complex zero pruning when
            `structure.zero` is numeric zero.

    Returns:
        A unary predicate `is_zero(value) -> bool`.
    """
    if structure is None:
        if tol > 0.0:
            def _default_tol_zero(value: Any) -> bool:
                if isinstance(value, (float, complex)) and not isinstance(value, bool):
                    return abs(value) <= tol
                return bool(value == 0)

            return _default_tol_zero

        def _default_exact_zero(value: Any) -> bool:
            return bool(value == 0)

        return _default_exact_zero

    is_zero_fn = getattr(structure, 'is_zero', None)
    if callable(is_zero_fn):
        if tol > 0.0:
            zero_val = getattr(structure, 'zero', None)
            if (
                isinstance(zero_val, (int, float, complex))
                and not isinstance(zero_val, bool)
                and zero_val == 0
            ):
                def _pred_with_tol(value: Any) -> bool:
                    if is_zero_fn(value):
                        return True
                    if isinstance(value, (float, complex)) and not isinstance(value, bool):
                        return abs(value) <= tol
                    return False

                return _pred_with_tol
        return is_zero_fn

    zero = structure.zero
    if (
        tol > 0.0
        and isinstance(zero, (int, float, complex))
        and not isinstance(zero, bool)
        and zero == 0
    ):
        def _numeric_tol_zero(value: Any) -> bool:
            if isinstance(value, (float, complex)) and not isinstance(value, bool):
                return abs(value) <= tol
            return bool(value == zero)

        return _numeric_tol_zero

    def _exact_zero(value: Any) -> bool:
        return bool(value == zero)

    return _exact_zero


def is_algebraic_zero(structure: Any, value: Any) -> bool:
    """Single-value zero check delegating to `structure.is_zero` when available, else `value == structure.zero`."""
    is_zero_fn = getattr(structure, 'is_zero', None)
    if callable(is_zero_fn):
        return bool(is_zero_fn(value))
    return bool(value == structure.zero)


# endregion

