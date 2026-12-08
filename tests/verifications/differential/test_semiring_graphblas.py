"""Differential verification of AlgebraX sparse semiring operations against SuiteSparse:GraphBLAS."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import pytest

gb = pytest.importorskip('graphblas')
hypothesis = pytest.importorskip('hypothesis')
from hypothesis import given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

import algebrax as ax  # noqa: E402
from algebrax.converters import (  # noqa: E402
    from_graphblas,
    from_graphblas_vector,
    to_graphblas,
    to_graphblas_vector,
)
from algebrax.semiring import (  # noqa: E402
    ArcticSemiring,
    BooleanSemiring,
    BottleneckSemiring,
    MinTimesSemiring,
    ReliabilitySemiring,
    StandardSemiring,
    TropicalSemiring,
    ViterbiSemiring,
)

pytestmark = [pytest.mark.verification, pytest.mark.differential]


@dataclass(frozen=True)
class _SemiringOracleSpec:
    name: str
    ax_semiring: Any
    gb_semiring: Any
    gb_add: Any
    gb_mul: Any
    dtype: Any
    exact: bool = False


def _all_oracle_specs() -> list[_SemiringOracleSpec]:
    return [
        _SemiringOracleSpec(
            'tropical',
            TropicalSemiring(),
            gb.semiring.min_plus,
            gb.binary.min,
            gb.binary.plus,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'arctic',
            ArcticSemiring(),
            gb.semiring.max_plus,
            gb.binary.max,
            gb.binary.plus,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'bottleneck',
            BottleneckSemiring(),
            gb.semiring.max_min,
            gb.binary.max,
            gb.binary.min,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'min_times',
            MinTimesSemiring(),
            gb.semiring.min_times,
            gb.binary.min,
            gb.binary.times,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'viterbi',
            ViterbiSemiring(),
            gb.semiring.max_times,
            gb.binary.max,
            gb.binary.times,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'reliability',
            ReliabilitySemiring(),
            gb.semiring.max_times,
            gb.binary.max,
            gb.binary.times,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'boolean',
            BooleanSemiring(),
            gb.semiring.lor_land,
            gb.binary.lor,
            gb.binary.land,
            gb.dtypes.BOOL,
            exact=True,
        ),
        _SemiringOracleSpec(
            'standard_float',
            StandardSemiring(float),
            gb.semiring.plus_times,
            gb.binary.plus,
            gb.binary.times,
            gb.dtypes.FP64,
        ),
        _SemiringOracleSpec(
            'standard_int',
            StandardSemiring(int),
            gb.semiring.plus_times,
            gb.binary.plus,
            gb.binary.times,
            gb.dtypes.INT64,
            exact=True,
        ),
    ]


def _assert_values_close(actual: Any, expected: Any, *, exact: bool, tol: float = 1e-12) -> None:
    if exact:
        assert actual == expected
        assert type(actual) is type(expected)
        return
    if math.isinf(actual) or math.isinf(expected):
        assert actual == expected
        return
    assert math.isclose(actual, expected, rel_tol=tol, abs_tol=tol), f'{actual!r} != {expected!r}'


def _assert_sparse_matrices_match(
    actual: dict[int, dict[int, Any]],
    expected: dict[int, dict[int, Any]],
    *,
    exact: bool,
    tol: float = 1e-12,
) -> None:
    assert set(actual.keys()) == set(expected.keys()), f'Row support mismatch: {set(actual)} vs {set(expected)}'
    for r in actual:
        assert set(actual[r].keys()) == set(expected[r].keys()), (
            f'Column support mismatch on row {r}: {set(actual[r])} vs {set(expected[r])}'
        )
        for c in actual[r]:
            _assert_values_close(actual[r][c], expected[r][c], exact=exact, tol=tol)


def _assert_sparse_vectors_match(
    actual: dict[int, Any],
    expected: dict[int, Any],
    *,
    exact: bool,
    tol: float = 1e-12,
) -> None:
    assert set(actual.keys()) == set(expected.keys()), f'Vector support mismatch: {set(actual)} vs {set(expected)}'
    for k in actual:
        _assert_values_close(actual[k], expected[k], exact=exact, tol=tol)


def _sample_rectangular_pair(spec: _SemiringOracleSpec) -> tuple[dict[int, dict[int, Any]], dict[int, dict[int, Any]]]:
    """Build domain-valid 4x5 and 5x3 sparse matrices with empty row/column and edge weights."""
    if spec.name == 'boolean':
        a = {0: {0: True, 2: True}, 2: {1: True, 4: True}, 3: {2: True}}
        b = {0: {1: True}, 1: {0: True, 2: True}, 2: {1: True, 2: True}, 4: {0: True}}
        return a, b
    if spec.name == 'standard_int':
        a = {0: {0: 2, 2: -3}, 2: {1: 4, 4: 1}, 3: {0: 2, 2: 2}}
        b = {0: {0: 3, 1: -1}, 1: {2: 5}, 2: {0: -3, 1: 2}, 4: {2: -4}}
        return a, b
    if spec.name in ('viterbi', 'reliability'):
        a = {0: {0: 0.5, 2: 1.0}, 2: {1: 0.25, 4: 0.75}, 3: {2: 0.125}}
        b = {0: {1: 0.5}, 1: {0: 0.8, 2: 1.0}, 2: {1: 0.5, 2: 0.25}, 4: {0: 0.4}}
        return a, b
    if spec.name == 'min_times':
        a = {0: {0: 0.0, 2: 1.5}, 2: {1: 2.0, 4: 1.0}, 3: {2: 0.5}}
        b = {0: {1: 3.0}, 1: {0: 0.0, 2: 2.5}, 2: {1: 1.0, 2: 4.0}, 4: {0: 0.5}}
        return a, b
    if spec.name == 'standard_float':
        # Include exact cancellation: row 3, col 0 -> 2.0 * 1.5 + (-3.0) * 1.0 = 0.0
        a = {0: {0: 1.5, 2: -2.0}, 2: {1: 0.5, 4: 3.0}, 3: {0: 2.0, 2: -3.0}}
        b = {0: {0: 1.5, 1: -0.5}, 1: {2: 4.0}, 2: {0: 1.0, 1: 2.5}, 4: {2: -1.0}}
        return a, b
    # Tropical, Arctic, Bottleneck: include explicit 0.0 and negative weights
    a = {0: {0: 0.0, 2: -1.5}, 2: {1: 2.5, 4: 0.0}, 3: {2: -3.0}}
    b = {0: {1: 0.0}, 1: {0: -2.0, 2: 1.5}, 2: {1: 4.0, 2: 0.0}, 4: {0: 3.5}}
    return a, b


def _sample_vectors(spec: _SemiringOracleSpec) -> tuple[dict[int, Any], dict[int, Any]]:
    """Build domain-valid sparse vectors of size 5 for mxv, vxm, and inner tests."""
    if spec.name == 'boolean':
        return {0: True, 2: True, 4: True}, {1: True, 2: True, 3: True}
    if spec.name == 'standard_int':
        return {0: 3, 2: -2, 4: 5}, {0: 2, 2: 3, 3: 7}
    if spec.name in ('viterbi', 'reliability'):
        return {0: 0.5, 2: 1.0, 4: 0.25}, {1: 0.5, 2: 0.75, 4: 0.5}
    if spec.name == 'min_times':
        return {0: 0.0, 2: 1.5, 4: 2.0}, {1: 3.0, 2: 2.0, 4: 0.5}
    if spec.name == 'standard_float':
        # Disjoint and cancelling entries: 2.0*1.5 + (-3.0)*1.0 = 0.0
        return {0: 2.0, 2: -3.0, 4: 1.25}, {0: 1.5, 2: 1.0}
    return {0: 0.0, 2: -1.5, 4: 2.0}, {0: -2.0, 2: 0.0, 3: 4.5}


@pytest.mark.parametrize('spec', _all_oracle_specs(), ids=lambda s: s.name)
def test_differential_graphblas_mxm_all_semirings(spec: _SemiringOracleSpec) -> None:
    """Cross-check ax.matrix.dot against GraphBLAS mxm across all 7 native semiring families."""
    a, b = _sample_rectangular_pair(spec)
    a_gb = to_graphblas(a, shape=(4, 5), dtype=spec.dtype)
    b_gb = to_graphblas(b, shape=(5, 3), dtype=spec.dtype)

    ax_res = ax.matrix.dot(a, b, semiring=spec.ax_semiring)
    gb_res = from_graphblas(a_gb.mxm(b_gb, spec.gb_semiring).new(), semiring=spec.ax_semiring)
    _assert_sparse_matrices_match(ax_res, gb_res, exact=spec.exact)

    # Empty operand parity
    empty_gb = to_graphblas({}, shape=(4, 5), dtype=spec.dtype)
    assert ax.matrix.dot({}, b, semiring=spec.ax_semiring) == {}
    assert from_graphblas(empty_gb.mxm(b_gb, spec.gb_semiring).new(), semiring=spec.ax_semiring) == {}


@pytest.mark.parametrize('spec', _all_oracle_specs(), ids=lambda s: s.name)
def test_differential_graphblas_mxv_vxm_and_inner(spec: _SemiringOracleSpec) -> None:
    """Cross-check mat_vec, vec_mat, and inner against GraphBLAS mxv, vxm, and Vector.inner."""
    a, _b = _sample_rectangular_pair(spec)
    x5, y5 = _sample_vectors(spec)
    x4 = {k: v for k, v in x5.items() if k < 4}

    a_gb = to_graphblas(a, shape=(4, 5), dtype=spec.dtype)
    x5_gb = to_graphblas_vector(x5, size=5, dtype=spec.dtype)
    y5_gb = to_graphblas_vector(y5, size=5, dtype=spec.dtype)
    x4_gb = to_graphblas_vector(x4, size=4, dtype=spec.dtype)

    # 1. mat_vec (A * x5)
    ax_mv = ax.matrix.mat_vec(a, x5, semiring=spec.ax_semiring)
    gb_mv = from_graphblas_vector(a_gb.mxv(x5_gb, spec.gb_semiring).new(), semiring=spec.ax_semiring)
    _assert_sparse_vectors_match(ax_mv, gb_mv, exact=spec.exact)

    # 2. vec_mat (x4^T * A)
    ax_vm = ax.matrix.vec_mat(x4, a, semiring=spec.ax_semiring)
    gb_vm = from_graphblas_vector(x4_gb.vxm(a_gb, spec.gb_semiring).new(), semiring=spec.ax_semiring)
    _assert_sparse_vectors_match(ax_vm, gb_vm, exact=spec.exact)

    # 3. inner (<x5, y5>) and disjoint inner (<u, v> == sr.zero)
    ax_in = ax.matrix.inner(x5, y5, semiring=spec.ax_semiring)
    gb_scalar = x5_gb.inner(y5_gb, spec.gb_semiring).new().value
    gb_in = spec.ax_semiring.zero if gb_scalar is None else gb_scalar
    _assert_values_close(ax_in, gb_in, exact=spec.exact)

    disjoint_u = {0: x5[0]}
    disjoint_v = {1: x5[0]}
    u_gb = to_graphblas_vector(disjoint_u, size=5, dtype=spec.dtype)
    v_gb = to_graphblas_vector(disjoint_v, size=5, dtype=spec.dtype)
    gb_disj = u_gb.inner(v_gb, spec.gb_semiring).new().value
    assert gb_disj is None
    assert ax.matrix.inner(disjoint_u, disjoint_v, semiring=spec.ax_semiring) == spec.ax_semiring.zero


@pytest.mark.parametrize('spec', _all_oracle_specs(), ids=lambda s: s.name)
def test_differential_graphblas_add_ewise_and_transpose(spec: _SemiringOracleSpec) -> None:
    """Cross-check add, element_wise_binary_op (Hadamard), and transpose against GraphBLAS."""
    a, _ = _sample_rectangular_pair(spec)
    # Build second 4x5 matrix with partial overlap, disjoint entries, and cancellation for Standard
    if spec.name == 'boolean':
        b = {0: {0: True, 1: True}, 1: {3: True}, 2: {4: True}}
    elif spec.name == 'standard_int':
        b = {0: {0: -2, 1: 5}, 1: {3: 7}, 2: {4: -1}}
    elif spec.name in ('viterbi', 'reliability'):
        b = {0: {0: 0.75, 1: 0.25}, 1: {3: 0.5}, 2: {4: 0.5}}
    elif spec.name == 'min_times':
        b = {0: {0: 2.0, 1: 0.0}, 1: {3: 1.5}, 2: {4: 0.25}}
    elif spec.name == 'standard_float':
        b = {0: {0: -1.5, 1: 2.5}, 1: {3: 1.0}, 2: {4: -3.0}}
    else:
        b = {0: {0: 1.5, 1: 0.0}, 1: {3: -2.0}, 2: {4: -0.5}}

    a_gb = to_graphblas(a, shape=(4, 5), dtype=spec.dtype)
    b_gb = to_graphblas(b, shape=(4, 5), dtype=spec.dtype)

    # 1. Element-wise addition (union)
    ax_add = ax.matrix.add(a, b, semiring=spec.ax_semiring)
    gb_add = from_graphblas(a_gb.ewise_add(b_gb, spec.gb_add).new(), semiring=spec.ax_semiring)
    _assert_sparse_matrices_match(ax_add, gb_add, exact=spec.exact)

    # 2. Element-wise multiplication (intersection / Hadamard)
    ax_mul = ax.matrix.element_wise_binary_op(a, b, spec.ax_semiring.mul, zero=spec.ax_semiring.zero)
    gb_mul = from_graphblas(a_gb.ewise_mult(b_gb, spec.gb_mul).new(), semiring=spec.ax_semiring)
    _assert_sparse_matrices_match(ax_mul, gb_mul, exact=spec.exact)

    # 3. Transpose
    ax_t = ax.matrix.transpose(a)
    gb_t = from_graphblas(a_gb.T.new(), semiring=spec.ax_semiring)
    _assert_sparse_matrices_match(ax_t, gb_t, exact=spec.exact)


def _gb_matrix_power(a_gb: Any, k: int, n: int, spec: _SemiringOracleSpec) -> Any:
    """Compute A^k in GraphBLAS via repeated mxm."""
    ident = {i: {i: spec.ax_semiring.one} for i in range(n)}
    res = to_graphblas(ident, shape=(n, n), dtype=spec.dtype)
    for _ in range(k):
        res = res.mxm(a_gb, spec.gb_semiring).new()
    return res


def test_differential_graphblas_matrix_power_and_conway_closure() -> None:
    """Cross-check matrix.power, matrix_star, and matrix_plus against GraphBLAS repeated mxm."""
    specs = {s.name: s for s in _all_oracle_specs()}
    n = 4

    # 1. matrix.power for k in {0, 1, 2, 3, 5}
    power_cases: list[tuple[str, dict[int, dict[int, Any]]]] = [
        ('tropical', {0: {1: 1.0, 2: 4.0}, 1: {2: 2.0}, 2: {3: 0.0}, 3: {0: 3.0}}),
        ('arctic', {0: {1: 2.0, 2: 1.0}, 1: {2: 3.0}, 2: {3: 0.0}}),
        ('bottleneck', {0: {1: 5.0, 2: 2.0}, 1: {2: 4.0}, 2: {3: 3.0}, 3: {1: 1.0}}),
        ('min_times', {0: {1: 2.0, 2: 5.0}, 1: {2: 1.5}, 2: {3: 1.0}, 3: {0: 3.0}}),
        ('viterbi', {0: {1: 0.8, 2: 0.3}, 1: {2: 0.5}, 2: {3: 0.9}, 3: {0: 0.25}}),
        ('boolean', {0: {1: True}, 1: {2: True}, 2: {3: True, 0: True}, 3: {1: True}}),
        ('standard_int', {0: {0: 1, 1: 2}, 1: {2: -1}, 2: {3: 3}, 3: {0: 1}}),
    ]
    for name, mat in power_cases:
        spec = specs[name]
        a_gb = to_graphblas(mat, shape=(n, n), dtype=spec.dtype)
        for k in (0, 1, 2, 3, 5):
            ax_pk = ax.matrix.power(mat, k, semiring=spec.ax_semiring)
            gb_pk = from_graphblas(_gb_matrix_power(a_gb, k, n, spec), semiring=spec.ax_semiring)
            _assert_sparse_matrices_match(ax_pk, gb_pk, exact=spec.exact)

    # 2. Conway closure: matrix_star == (I + A)^(n-1), matrix_plus == A * A*
    closure_cases: list[tuple[str, dict[int, dict[int, Any]]]] = [
        ('tropical', {0: {1: 1.0, 2: 5.0}, 1: {2: 2.0, 3: 6.0}, 2: {3: 0.0}, 3: {1: 4.0}}),
        # Strictly upper-triangular DAG for Arctic (includes negative finite weight and 0.0)
        ('arctic', {0: {1: 2.0, 2: -2.0}, 1: {2: 3.0, 3: 0.0}, 2: {3: 4.0}}),
        ('bottleneck', {0: {1: 5.0, 2: 2.0}, 1: {2: 4.0, 3: 1.0}, 2: {3: 3.0}, 3: {0: 2.0}}),
        ('viterbi', {0: {1: 0.8, 2: 0.2}, 1: {2: 0.5, 3: 0.4}, 2: {3: 0.9}, 3: {0: 0.5}}),
        # Weights >= 1 for MinTimes convergence
        ('min_times', {0: {1: 2.0, 2: 9.0}, 1: {2: 3.0, 3: 5.0}, 2: {3: 1.0}, 3: {0: 4.0}}),
        ('boolean', {0: {1: True}, 1: {2: True}, 2: {3: True}, 3: {1: True}}),
    ]
    for name, mat in closure_cases:
        spec = specs[name]
        sr = spec.ax_semiring
        a_gb = to_graphblas(mat, shape=(n, n), dtype=spec.dtype)
        ident_gb = to_graphblas({i: {i: sr.one} for i in range(n)}, shape=(n, n), dtype=spec.dtype)
        step_gb = ident_gb.ewise_add(a_gb, spec.gb_add).new()

        star_gb = _gb_matrix_power(step_gb, n - 1, n, spec)
        plus_gb = a_gb.mxm(star_gb, spec.gb_semiring).new()

        ax_star = ax.matrix.matrix_star(mat, semiring=sr)
        ax_plus = ax.matrix.matrix_plus(mat, semiring=sr)

        _assert_sparse_matrices_match(ax_star, from_graphblas(star_gb, semiring=sr), exact=spec.exact)
        _assert_sparse_matrices_match(ax_plus, from_graphblas(plus_gb, semiring=sr), exact=spec.exact)


def test_differential_graphblas_structural_absence_vs_explicit_zero() -> None:
    """Verify explicit 0.0 vs structural absence and explicit sr.zero pruning parity."""
    # Tropical: 0.0 is multiplicative identity, +inf is additive zero
    trop = TropicalSemiring()
    a_t = {0: {0: 0.0, 1: 2.0}, 1: {1: 0.0}}
    b_t = {0: {1: 0.0}, 1: {0: 3.0, 1: 0.0}}
    ax_t = ax.matrix.dot(a_t, b_t, semiring=trop)
    gb_t = from_graphblas(
        to_graphblas(a_t, shape=(2, 2)).mxm(to_graphblas(b_t, shape=(2, 2)), gb.semiring.min_plus).new(),
        semiring=trop,
    )
    _assert_sparse_matrices_match(ax_t, gb_t, exact=False)
    assert ax_t[0][1] == 0.0
    assert ax_t[1][1] == 0.0
    assert ax_t[0][0] == 5.0
    assert ax_t[1][0] == 3.0

    # Structural absence must NOT be treated as 0.0 in Tropical / Arctic / Bottleneck / MinTimes
    sparse_a = {0: {0: 0.0}}
    sparse_b = {1: {0: 0.0}}
    for sr, gb_sr in (
        (TropicalSemiring(), gb.semiring.min_plus),
        (ArcticSemiring(), gb.semiring.max_plus),
        (BottleneckSemiring(), gb.semiring.max_min),
        (MinTimesSemiring(), gb.semiring.min_times),
    ):
        assert ax.matrix.dot(sparse_a, sparse_b, semiring=sr) == {}
        res_gb = to_graphblas(sparse_a, shape=(2, 2)).mxm(to_graphblas(sparse_b, shape=(2, 2)), gb_sr).new()
        assert from_graphblas(res_gb, semiring=sr) == {}

    # Explicit sr.zero entries (+inf, -inf, False, 0.0) prune identically
    assert from_graphblas(to_graphblas({0: {0: math.inf, 1: 0.0}}), semiring=TropicalSemiring()) == {0: {1: 0.0}}
    assert from_graphblas(to_graphblas({0: {0: -math.inf, 1: 0.0}}), semiring=ArcticSemiring()) == {0: {1: 0.0}}
    assert from_graphblas(to_graphblas({0: {0: False, 1: True}}), semiring=BooleanSemiring()) == {0: {1: True}}
    assert from_graphblas(to_graphblas({0: {0: 0.0, 1: 0.5}}), semiring=ViterbiSemiring()) == {0: {1: 0.5}}
    assert from_graphblas(to_graphblas({0: {0: 0.0, 1: 2.5}}), semiring=StandardSemiring()) == {0: {1: 2.5}}


@st.composite
def _sparse_pair_for_spec(
    draw: st.DrawFn,
    spec: _SemiringOracleSpec,
) -> tuple[int, int, int, dict[int, dict[int, Any]], dict[int, dict[int, Any]]]:
    """Generate random sparse rectangular matrices (A: m x k, B: k x n) matching the semiring domain."""
    m = draw(st.integers(min_value=1, max_value=7))
    k = draw(st.integers(min_value=1, max_value=7))
    n = draw(st.integers(min_value=1, max_value=7))

    if spec.name == 'boolean':
        val_st: st.SearchStrategy[Any] = st.just(True)
    elif spec.name == 'standard_int':
        val_st = st.integers(min_value=-6, max_value=6).filter(lambda x: x != 0)
    elif spec.name in ('viterbi', 'reliability'):
        val_st = st.sampled_from([0.125, 0.25, 0.5, 0.75, 1.0])
    elif spec.name == 'min_times':
        val_st = st.sampled_from([0.0, 0.25, 0.5, 1.0, 2.0, 4.0])
    elif spec.name == 'standard_float':
        # Use dyadic floats so exact cancellation is IEEE-754 exact across both engines
        val_st = st.sampled_from([-2.0, -1.0, -0.5, -0.25, 0.25, 0.5, 1.0, 2.0])
    else:
        val_st = st.sampled_from([-4.0, -1.5, 0.0, 0.5, 2.0, 5.0])

    def _draw_mat(nrows: int, ncols: int) -> dict[int, dict[int, Any]]:
        coords = [(r, c) for r in range(nrows) for c in range(ncols)]
        chosen = draw(st.lists(st.sampled_from(coords), unique=True, max_size=min(len(coords), 12)))
        mat: dict[int, dict[int, Any]] = {}
        for r, c in chosen:
            mat.setdefault(r, {})[c] = draw(val_st)
        return mat

    return m, k, n, _draw_mat(m, k), _draw_mat(k, n)


@pytest.mark.parametrize(
    'spec',
    [s for s in _all_oracle_specs() if s.name != 'reliability'],
    ids=lambda s: s.name,
)
def test_hypothesis_differential_graphblas_sparse_mxm(spec: _SemiringOracleSpec) -> None:
    """Hypothesis fuzzing of random sparse rectangular matrix multiplication against GraphBLAS."""

    @given(_sparse_pair_for_spec(spec))
    @settings(max_examples=40, deadline=None)
    def _fuzz(case: tuple[int, int, int, dict[int, dict[int, Any]], dict[int, dict[int, Any]]]) -> None:
        m, k, n, a, b = case
        a_gb = to_graphblas(a, shape=(m, k), dtype=spec.dtype)
        b_gb = to_graphblas(b, shape=(k, n), dtype=spec.dtype)

        ax_res = ax.matrix.dot(a, b, semiring=spec.ax_semiring)
        gb_res = from_graphblas(a_gb.mxm(b_gb, spec.gb_semiring).new(), semiring=spec.ax_semiring)
        _assert_sparse_matrices_match(ax_res, gb_res, exact=spec.exact)

    _fuzz()
