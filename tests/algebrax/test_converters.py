import pytest

from algebrax.converters import (
    dense_to_sparse_matrix,
    dense_to_sparse_tensor,
    dense_to_sparse_vector,
    flat_to_nested,
    get_matrix_keys,
    grid_to_sparse,
    nested_to_flat,
    prune_sparse,
    sample,
    sample_tensor,
    sparse_to_dense_matrix,
    sparse_to_dense_tensor,
    sparse_to_dense_vector,
    sparse_to_grid,
)


def test_dense_to_sparse_vector():
    dense = [0, 1, 0, 2]
    sparse = dense_to_sparse_vector(dense)
    assert sparse == {1: 1, 3: 2}


def test_sparse_to_dense_vector():
    sparse = {1: 1, 3: 2}
    dense = sparse_to_dense_vector(sparse, size=4)
    assert dense == [0, 1, 0, 2]


def test_sparse_to_dense_vector_inferred_size():
    sparse = {1: 1, 3: 2}
    dense = sparse_to_dense_vector(sparse)
    assert dense == [0, 1, 0, 2]


def test_dense_to_sparse_matrix():
    dense = [[0, 1], [2, 0]]
    sparse = dense_to_sparse_matrix(dense)
    assert sparse == {0: {1: 1}, 1: {0: 2}}


def test_dense_to_sparse_matrix_all_defaults():
    # Row 1 is all zeros -> should be skipped in sparse result
    dense = [[0, 1], [0, 0]]
    sparse = dense_to_sparse_matrix(dense)
    assert sparse == {0: {1: 1}}


def test_sparse_to_dense_matrix():
    sparse = {0: {1: 1}, 1: {0: 2}}
    dense = sparse_to_dense_matrix(sparse, shape=(2, 2))
    assert dense == [[0, 1], [2, 0]]


def test_sparse_to_dense_matrix_inferred_shape():
    sparse = {0: {1: 1}, 1: {0: 2}}
    dense = sparse_to_dense_matrix(sparse)
    assert dense == [[0, 1], [2, 0]]


def test_converters_empty():
    assert dense_to_sparse_vector([]) == {}
    assert sparse_to_dense_vector({}) == []
    assert dense_to_sparse_matrix([]) == {}
    assert sparse_to_dense_matrix({}) == []


def test_sparse_to_dense_vector_out_of_bounds():
    # Key 5 is outside size 4 -> Ignored
    sparse = {1: 1, 5: 5}
    dense = sparse_to_dense_vector(sparse, size=4)
    assert dense == [0, 1, 0, 0]


def test_sparse_to_dense_matrix_empty_with_shape():
    # Empty matrix but explicit shape -> Returns zero matrix
    dense = sparse_to_dense_matrix({}, shape=(2, 2))
    assert dense == [[0, 0], [0, 0]]


def test_sparse_to_dense_matrix_empty_rows():
    # Matrix has rows, but some are empty/None
    # {0: {}, 1: {0: 1}}
    sparse = {0: {}, 1: {0: 1}}
    dense = sparse_to_dense_matrix(sparse)
    # Max row 1, max col 0 -> 2x1
    assert dense == [[0], [1]]


def test_sparse_to_dense_matrix_out_of_bounds():
    # Shape 1x1
    # 0: {0: 1} -> In bounds
    # 0: {5: 5} -> Col out of bounds
    # 5: {0: 5} -> Row out of bounds
    sparse = {0: {0: 1, 5: 5}, 5: {0: 5}}
    dense = sparse_to_dense_matrix(sparse, shape=(1, 1))
    # Only (0,0) fits
    assert dense == [[1]]


def test_dense_to_sparse_tensor():
    # 3D Tensor: 2x2x2
    # [ [[0, 1], [0, 0]], [[2, 0], [0, 3]] ]
    dense = [[[0, 1], [0, 0]], [[2, 0], [0, 3]]]
    sparse = dense_to_sparse_tensor(dense)
    # 0 -> 0 -> 1: 1
    # 1 -> 0 -> 0: 2
    # 1 -> 1 -> 1: 3
    expected = {0: {0: {1: 1}}, 1: {0: {0: 2}, 1: {1: 3}}}
    assert sparse == expected


def test_sparse_to_dense_tensor():
    sparse = {0: {0: {1: 1}}, 1: {0: {0: 2}, 1: {1: 3}}}
    # Inferred shape: (2, 2, 2)
    dense = sparse_to_dense_tensor(sparse)
    expected = [[[0, 1], [0, 0]], [[2, 0], [0, 3]]]
    assert dense == expected


def test_sparse_to_dense_tensor_explicit_shape():
    sparse = {0: {0: {0: 1}}}
    # Shape 1x1x2 -> [[1, 0]]
    dense = sparse_to_dense_tensor(sparse, shape=(1, 1, 2))
    assert dense == [[[1, 0]]]


def test_sparse_to_dense_tensor_1d():
    # 1D Tensor (Vector)
    sparse = {0: 1, 2: 3}
    # Inferred shape: (3,)
    dense = sparse_to_dense_tensor(sparse)
    assert dense == [1, 0, 3]


def test_sparse_to_dense_tensor_deep():
    # Force recursion in get_shape
    # 2D Tensor: {0: {0: 1}}
    sparse = {0: {0: 1}}
    # get_shape({0: {0: 1}}) -> calls get_shape({0: 1}) -> calls get_shape(1)
    dense = sparse_to_dense_tensor(sparse)
    assert dense == [[1]]


def test_sample():
    # f(x) = x^2
    # domain = [-1, 0, 1, 2]
    # default = 0
    # f(-1)=1, f(0)=0 (skip), f(1)=1, f(2)=4

    def func(x):
        return x**2

    domain = [-1, 0, 1, 2]
    sparse = sample(func, domain, default=0)

    assert sparse == {-1: 1, 1: 1, 2: 4}
    assert 0 not in sparse


def test_flat_to_nested():
    # {(0, 0): 1, (0, 1): 2, (1, 0): 3}
    flat = {(0, 0): 1, (0, 1): 2, (1, 0): 3}
    nested = flat_to_nested(flat)
    expected = {0: {0: 1, 1: 2}, 1: {0: 3}}
    assert nested == expected


def test_flat_to_nested_scalar_keys():
    # Test with scalar keys (depth 1)
    flat = {0: 1, 1: 2}
    nested = flat_to_nested(flat)
    assert nested == {0: 1, 1: 2}


def test_nested_to_flat():
    nested = {0: {0: 1, 1: 2}, 1: {0: 3}}
    flat = nested_to_flat(nested)
    expected = {(0, 0): 1, (0, 1): 2, (1, 0): 3}
    assert flat == expected


def test_sample_tensor():
    # f(x, y) = x + y
    # x in [0, 1], y in [0, 1]
    # (0,0)->0 (skip), (0,1)->1, (1,0)->1, (1,1)->2

    def func(p):
        return p[0] + p[1]

    ranges = [range(2), range(2)]

    tensor = sample_tensor(func, ranges, default=0)

    # Expected nested structure
    expected = {0: {1: 1}, 1: {0: 1, 1: 2}}
    assert tensor == expected


def test_dense_to_sparse_tensor_base_case():
    # Scalar input
    assert dense_to_sparse_tensor(5) == 5
    # String input (treated as scalar)
    assert dense_to_sparse_tensor('hello') == 'hello'


def test_flat_to_nested_conflict():
    # Conflict: (0,) -> 1 vs (0, 1) -> 2
    # EP-0145 specifies raising ValueError on key depth collision.
    flat = {(0,): 1, (0, 1): 2}
    with pytest.raises(ValueError, match='Key collision'):
        flat_to_nested(flat)

    flat2 = {(0, 1): 2, (0,): 1}
    with pytest.raises(ValueError, match='Key collision'):
        flat_to_nested(flat2)


def test_converters_edge_cases():
    from algebrax.converters import (
        dense_to_sparse_tensor,
        flat_to_nested,
        nested_to_flat,
        sample,
        sample_tensor,
        sparse_to_dense_tensor,
    )

    dense_tensor = [[[1.0, 0.0], [0.0, 2.0]]]
    sparse_t = dense_to_sparse_tensor(dense_tensor)
    assert sparse_t == {0: {0: {0: 1.0}, 1: {1: 2.0}}}
    dense_rec = sparse_to_dense_tensor(sparse_t, shape=(1, 2, 2))
    assert dense_rec == dense_tensor

    nested = {'a': {'b': 1, 'c': 2}}
    flat = nested_to_flat(nested)
    assert flat[('a', 'b')] == 1
    rec_nested = flat_to_nested(flat)
    assert rec_nested == nested

    sampled = sample(lambda x: x * 2, domain=[1, 2, 3])
    assert sampled == {1: 2, 2: 4, 3: 6}

    sampled_t = sample_tensor(lambda coords: coords[0] + coords[1], ranges=[[0, 1], [0, 1]], default=None)
    assert sampled_t == {0: {0: 0, 1: 1}, 1: {0: 1, 1: 2}}

    assert sparse_to_dense_tensor({}) == []


def test_converters_branch_coverage():
    from algebrax.converters import dense_to_sparse_tensor, sparse_to_dense_tensor

    assert dense_to_sparse_tensor([5], default=0) == {0: 5}
    assert dense_to_sparse_tensor([0, [1]], default=0) == {1: {0: 1}}
    assert dense_to_sparse_tensor([[0, 0]], default=0) == {}
    assert dense_to_sparse_tensor(['hello'], default='') == {0: 'hello'}
    assert dense_to_sparse_tensor([''], default='') == {}
    assert sparse_to_dense_tensor(42) == 42
    assert sparse_to_dense_tensor({10: 1.0}, shape=(2,)) == [0, 0]


def test_grid_converters():
    graph_mat = {
        'node_B': {'node_A': 2.0},
        'node_A': {'node_A': 1.0, 'node_B': 3.0},
    }
    rows, cols = get_matrix_keys(graph_mat)
    assert rows == ['node_A', 'node_B']
    assert cols == ['node_A', 'node_B']

    grid = sparse_to_grid(graph_mat, rows, cols)
    assert grid == [[1.0, 3.0], [2.0, 0.0]]

    reconstructed = grid_to_sparse(grid, rows, cols)
    assert reconstructed == graph_mat

    pruned = prune_sparse({'a': {'b': 1e-15, 'c': 4.0}})
    assert pruned == {'a': {'c': 4.0}}


def test_prune_sparse_vector_and_sparse_matrices_equal():
    """Verify prune_sparse_vector and sparse_matrices_equal edge cases (NaN, inf, Fraction, complex, bool)."""
    from fractions import Fraction

    from algebrax.converters import prune_sparse_vector, sparse_matrices_equal

    assert prune_sparse_vector({'a': 1e-15, 'b': 2.5, 'c': 0.0}) == {'b': 2.5}
    assert prune_sparse_vector({'a': 0.05, 'b': 0.5}, tol=0.1) == {'b': 0.5}

    assert sparse_matrices_equal({0: {0: 1.0}}, {0: {0: 1.0 + 1e-13}})
    assert not sparse_matrices_equal({0: {0: float('nan')}}, {0: {0: float('nan')}})
    assert sparse_matrices_equal({0: {0: float('inf')}}, {0: {0: float('inf')}})
    assert not sparse_matrices_equal({0: {0: float('inf')}}, {0: {0: float('-inf')}})
    assert sparse_matrices_equal({0: {0: Fraction(1, 3)}}, {0: {0: Fraction(2, 6)}}, tol=0.0)
    assert not sparse_matrices_equal(
        {0: {0: Fraction(10**20 + 1, 10**20)}},
        {0: {0: Fraction(1, 1)}},
        tol=0.0,
    )
    assert not sparse_matrices_equal({0: {0: 10**20 + 1}}, {0: {0: 10**20}}, tol=0.0)
    assert sparse_matrices_equal({0: {0: 1 + 2j}}, {0: {0: 1 + 2j + 1e-13}})
    assert not sparse_matrices_equal({0: {0: True}}, {0: {0: 1}})
    assert sparse_matrices_equal({0: {0: True}}, {0: {0: True}})


def test_to_numpy_and_from_numpy_validation_and_return_keys():
    """Verify to_numpy/from_numpy reject invalid keys/types and support return_keys for arbitrary hashable keys."""
    np = pytest.importorskip('numpy')

    from algebrax.converters import from_numpy, to_numpy

    # Reject negative, bool, and non-int keys when return_keys=False
    with pytest.raises(ValueError):
        to_numpy({-1: {0: 1.0}})
    with pytest.raises(ValueError):
        to_numpy({0: {-2: 1.0}})
    with pytest.raises(ValueError):
        to_numpy({True: {0: 1.0}})
    with pytest.raises(ValueError):
        to_numpy({0: {False: 1.0}})
    with pytest.raises(ValueError):
        to_numpy({'a': {'b': 1.0}})
    with pytest.raises(ValueError):
        to_numpy({-1: {0: 1.0}}, shape=(2, 2))
    with pytest.raises(ValueError):
        to_numpy({True: {0: 1.0}}, shape=(2, 2))

    # Explicit shape on empty matrix and empty-row parity
    arr_empty = to_numpy({}, shape=(2, 3))
    assert arr_empty.shape == (2, 3)
    assert np.all(arr_empty == 0.0)
    assert to_numpy({2: {}}).shape == (0, 0)

    # return_keys=True supports arbitrary hashable keys (strings, tuples)
    labeled = {('v0', 0): {'b': 2.0, 'a': 1.0}, ('v1', 1): {'b': 3.0}}
    arr, row_keys, col_keys = to_numpy(labeled, return_keys=True)
    assert row_keys == [('v0', 0), ('v1', 1)]
    assert col_keys == ['a', 'b']
    assert arr.shape == (2, 2)
    assert np.allclose(arr, [[1.0, 2.0], [0.0, 3.0]])

    # return_keys=True validates explicit shape against discovered keys
    arr_shaped, rk_s, ck_s = to_numpy(labeled, shape=(2, 2), return_keys=True)
    assert arr_shaped.shape == (len(rk_s), len(ck_s)) == (2, 2)
    with pytest.raises(ValueError, match='discovered key dimensions'):
        to_numpy(labeled, shape=(1, 2), return_keys=True)

    # Empty matrix with return_keys=True
    empty_arr, empty_r, empty_c = to_numpy({}, return_keys=True)
    assert empty_arr.shape == (0, 0)
    assert empty_r == []
    assert empty_c == []

    # from_numpy raises TypeError on non-ndarray, ValueError on non-2D ndarray
    with pytest.raises(TypeError):
        from_numpy([[1.0, 2.0], [3.0, 4.0]])
    with pytest.raises(ValueError):
        from_numpy(np.array([1.0, 2.0]))
    with pytest.raises(ValueError):
        from_numpy(np.zeros((2, 2, 2)))


def test_to_scipy_and_from_scipy_validation_and_empty_format():
    """Verify to_scipy/from_scipy key validation, return_keys, empty format honoring, and type checks."""
    sp = pytest.importorskip('scipy.sparse')

    from algebrax.converters import from_scipy, to_scipy

    # Reject negative, bool, and non-int keys when return_keys=False
    with pytest.raises(ValueError):
        to_scipy({-1: {0: 1.0}})
    with pytest.raises(ValueError):
        to_scipy({0: {True: 1.0}})
    with pytest.raises(ValueError):
        to_scipy({'u': {'v': 1.0}})

    # Empty matrix honors requested format & empty-row parity with to_numpy
    empty_csc = to_scipy({}, format='csc')
    assert sp.isspmatrix_csc(empty_csc)
    assert empty_csc.shape == (0, 0)
    assert to_scipy({2: {}}).shape == (0, 0)

    empty_coo = to_scipy({}, shape=(2, 3), format='coo')
    assert sp.isspmatrix_coo(empty_coo)
    assert empty_coo.shape == (2, 3)

    # return_keys=True with arbitrary hashable keys & shape mismatch rejection
    graph = {'node_B': {'node_A': 2.0}, 'node_A': {'node_B': 5.0}}
    mat, r_keys, c_keys = to_scipy(graph, format='csc', return_keys=True)
    assert sp.isspmatrix_csc(mat)
    assert r_keys == ['node_A', 'node_B']
    assert c_keys == ['node_A', 'node_B']
    assert mat.toarray().tolist() == [[0.0, 5.0], [2.0, 0.0]]
    with pytest.raises(ValueError, match='discovered key dimensions'):
        to_scipy(graph, shape=(3, 3), return_keys=True)

    # from_scipy rejects non-scipy objects with TypeError
    with pytest.raises(TypeError):
        from_scipy([[1.0, 0.0], [0.0, 1.0]])


def test_to_graphblas_and_from_graphblas_dtypes_and_structural_sparsity():
    """Verify GraphBLAS matrix dtype inference, structural 0.0 preservation, and semiring-aware pruning."""
    import math

    gb = pytest.importorskip('graphblas')

    from algebrax.converters import from_graphblas, to_graphblas
    from algebrax.semiring import ArcticSemiring, BooleanSemiring, StandardSemiring, TropicalSemiring

    # FP64 with explicit 0.0 (preserved structurally by default)
    mat_fp64 = {0: {0: 0.0, 2: 3.5}, 2: {1: -2.0}}
    gb_fp64 = to_graphblas(mat_fp64)
    assert gb_fp64.dtype == gb.dtypes.FP64
    assert gb_fp64.shape == (3, 3)
    assert gb_fp64.nvals == 3
    assert from_graphblas(gb_fp64) == mat_fp64
    assert from_graphblas(gb_fp64, prune_zeros=True) == {0: {2: 3.5}, 2: {1: -2.0}}
    assert from_graphblas(gb_fp64, semiring=StandardSemiring()) == {0: {2: 3.5}, 2: {1: -2.0}}

    # Semiring-aware pruning: Tropical keeps 0.0 and prunes +inf (instance, class, and string alias)
    gb_trop = to_graphblas({0: {0: 0.0, 1: math.inf, 2: 4.0}})
    assert from_graphblas(gb_trop, semiring=TropicalSemiring()) == {0: {0: 0.0, 2: 4.0}}
    assert from_graphblas(gb_trop, semiring=TropicalSemiring) == {0: {0: 0.0, 2: 4.0}}
    assert from_graphblas(gb_trop, semiring='tropical') == {0: {0: 0.0, 2: 4.0}}
    with pytest.raises(ValueError, match='not both'):
        from_graphblas(gb_trop, semiring=TropicalSemiring(), prune_zeros=True)

    gb_arc = to_graphblas({0: {0: 0.0, 1: -math.inf, 2: -1.5}})
    assert from_graphblas(gb_arc, semiring=ArcticSemiring()) == {0: {0: 0.0, 2: -1.5}}

    # INT64 inference and explicit dtype override
    mat_int = {0: {1: 7}, 1: {0: -3}}
    gb_int = to_graphblas(mat_int)
    assert gb_int.dtype == gb.dtypes.INT64
    assert from_graphblas(gb_int) == mat_int
    assert to_graphblas(mat_int, dtype='FP64').dtype == gb.dtypes.FP64

    # BOOL inference and BooleanSemiring pruning
    mat_bool = {0: {0: True, 1: False}, 1: {1: True}}
    gb_bool = to_graphblas(mat_bool)
    assert gb_bool.dtype == gb.dtypes.BOOL
    assert from_graphblas(gb_bool) == mat_bool
    assert from_graphblas(gb_bool, semiring=BooleanSemiring()) == {0: {0: True}, 1: {1: True}}

    # FC64 complex inference
    mat_complex = {0: {1: 1.0 + 2.0j}, 1: {0: -3.0j}}
    gb_complex = to_graphblas(mat_complex)
    assert gb_complex.dtype == gb.dtypes.FC64
    assert from_graphblas(gb_complex) == mat_complex


def test_to_graphblas_validation_keys_and_empty():
    """Verify to_graphblas/from_graphblas validation, return_keys=True, explicit shape, and empty matrices."""
    gb = pytest.importorskip('graphblas')

    from algebrax.converters import from_graphblas, to_graphblas

    with pytest.raises(ValueError):
        to_graphblas({-1: {0: 1.0}})
    with pytest.raises(ValueError):
        to_graphblas({0: {True: 1.0}})
    with pytest.raises(ValueError):
        to_graphblas({'u': {'v': 1.0}})
    with pytest.raises(ValueError):
        to_graphblas({}, shape=(-1, 2))
    with pytest.raises(ValueError):
        to_graphblas({}, shape=(1, 2, 3))  # type: ignore[arg-type]

    # Empty matrices
    empty = to_graphblas({})
    assert empty.shape == (0, 0)
    assert empty.dtype == gb.dtypes.FP64
    assert from_graphblas(empty) == {}
    assert to_graphblas({2: {}}).shape == (0, 0)

    empty_shaped = to_graphblas({}, shape=(2, 3), dtype='BOOL')
    assert empty_shaped.shape == (2, 3)
    assert empty_shaped.dtype == gb.dtypes.BOOL
    assert empty_shaped.nvals == 0

    # Explicit shape bounds clip out-of-range entries (matching to_scipy)
    clipped = to_graphblas({0: {0: 1.0, 3: 5.0}, 2: {0: 2.0}}, shape=(2, 2))
    assert clipped.shape == (2, 2)
    assert from_graphblas(clipped) == {0: {0: 1.0}}

    # return_keys=True with string/tuple keys
    labeled = {('v1', 1): {'b': 3.0}, ('v0', 0): {'a': 0.0, 'b': 2.0}}
    gb_mat, row_keys, col_keys = to_graphblas(labeled, return_keys=True)
    assert row_keys == [('v0', 0), ('v1', 1)]
    assert col_keys == ['a', 'b']
    assert gb_mat.shape == (2, 2)
    assert from_graphblas(gb_mat) == {0: {0: 0.0, 1: 2.0}, 1: {1: 3.0}}

    gb_empty, rk_e, ck_e = to_graphblas({}, return_keys=True)
    assert gb_empty.shape == (0, 0)
    assert rk_e == []
    assert ck_e == []

    with pytest.raises(ValueError, match='discovered key dimensions'):
        to_graphblas(labeled, shape=(1, 2), return_keys=True)

    # from_graphblas rejects non-Matrix objects
    with pytest.raises(TypeError):
        from_graphblas([[1.0, 0.0], [0.0, 1.0]])
    with pytest.raises(TypeError):
        from_graphblas(gb.Vector(gb.dtypes.FP64, size=2))


def test_to_graphblas_vector_and_from_graphblas_vector():
    """Verify GraphBLAS 1D vector bridges across dtypes, structural sparsity, keys, and validation."""
    import math

    gb = pytest.importorskip('graphblas')

    from algebrax.converters import from_graphblas_vector, to_graphblas_vector
    from algebrax.semiring import BooleanSemiring, TropicalSemiring

    # FP64 structural sparsity & pruning (including string semiring alias and conflicting-flag guard)
    vec_fp64 = {0: 0.0, 3: 4.5, 5: math.inf}
    gb_v = to_graphblas_vector(vec_fp64)
    assert gb_v.dtype == gb.dtypes.FP64
    assert gb_v.size == 6
    assert from_graphblas_vector(gb_v) == vec_fp64
    assert from_graphblas_vector(gb_v, semiring=TropicalSemiring()) == {0: 0.0, 3: 4.5}
    assert from_graphblas_vector(gb_v, semiring='tropical') == {0: 0.0, 3: 4.5}
    assert from_graphblas_vector(gb_v, prune_zeros=True) == {3: 4.5, 5: math.inf}
    with pytest.raises(ValueError, match='not both'):
        from_graphblas_vector(gb_v, semiring='tropical', prune_zeros=True)

    # INT64, BOOL, FC64 inference
    assert to_graphblas_vector({0: 1, 2: -4}).dtype == gb.dtypes.INT64
    gb_b = to_graphblas_vector({0: True, 1: False})
    assert gb_b.dtype == gb.dtypes.BOOL
    assert from_graphblas_vector(gb_b, semiring=BooleanSemiring()) == {0: True}
    assert from_graphblas_vector(to_graphblas_vector({1: 2.0 - 1.0j})) == {1: 2.0 - 1.0j}

    # Empty vector & explicit size
    empty_v = to_graphblas_vector({}, size=4, dtype='INT64')
    assert empty_v.size == 4
    assert empty_v.dtype == gb.dtypes.INT64
    assert from_graphblas_vector(empty_v) == {}

    # return_keys=True
    labeled_v = {'z': 0.0, 'a': 2.5}
    gb_lv, keys = to_graphblas_vector(labeled_v, return_keys=True)
    assert keys == ['a', 'z']
    assert from_graphblas_vector(gb_lv) == {0: 2.5, 1: 0.0}
    with pytest.raises(ValueError, match='discovered key count'):
        to_graphblas_vector(labeled_v, size=5, return_keys=True)

    # Validation errors
    with pytest.raises(ValueError):
        to_graphblas_vector({-1: 1.0})
    with pytest.raises(ValueError):
        to_graphblas_vector({True: 1.0})
    with pytest.raises(ValueError):
        to_graphblas_vector({'a': 1.0})
    with pytest.raises(ValueError):
        to_graphblas_vector({}, size=-2)
    with pytest.raises(ValueError):
        to_graphblas_vector({}, size=True)
    with pytest.raises(TypeError):
        from_graphblas_vector([1.0, 2.0])
    with pytest.raises(TypeError):
        from_graphblas_vector(gb.Matrix(gb.dtypes.FP64, nrows=2, ncols=2))


def test_graphblas_converters_missing_dependency_error(monkeypatch):
    """All four GraphBLAS converters raise actionable ImportError when python-graphblas is absent."""
    import sys

    from algebrax.converters import (
        from_graphblas,
        from_graphblas_vector,
        to_graphblas,
        to_graphblas_vector,
    )

    monkeypatch.setitem(sys.modules, 'graphblas', None)
    for fn in (to_graphblas, from_graphblas, to_graphblas_vector, from_graphblas_vector):
        with pytest.raises(ImportError, match='python-graphblas'):
            fn({})


def test_graphblas_import_is_strictly_lazy():
    """Importing algebrax and algebrax.converters must not eagerly import graphblas."""
    import subprocess
    import sys

    code = (
        'import sys, algebrax, algebrax.converters; '
        "assert 'graphblas' not in sys.modules, 'graphblas was imported eagerly!'"
    )
    proc = subprocess.run([sys.executable, '-c', code], check=False, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


