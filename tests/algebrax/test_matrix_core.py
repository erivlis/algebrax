from algebrax.matrix.core import (
    add,
    commutator,
    dot,
    element_wise_binary_op,
    frobenius_inner,
    hstack,
    inner,
    kronecker_delta,
    laplacian_matrix,
    mat_vec,
    subtract,
    trace,
    transpose,
    vec_mat,
    vstack,
)
from algebrax.matrix.decompose import SingularMatrixError, inv


def test_add():
    m1 = {0: {0: 1, 1: 2}}
    m2 = {0: {1: 3, 2: 4}, 1: {0: 5}}
    # 0,0: 1+0=1
    # 0,1: 2+3=5
    # 0,2: 0+4=4
    # 1,0: 0+5=5
    res = add(m1, m2)
    assert res == {0: {0: 1, 1: 5, 2: 4}, 1: {0: 5}}


def test_add_cancellation():
    m1 = {0: {0: 1}}
    m2 = {0: {0: -1}}
    # Result should be empty (0 is removed)
    assert add(m1, m2) == {}


def test_dot():
    # [1 2] . [5 6] = [1*5+2*7, 1*6+2*8] = [19, 22]
    # [3 4]   [7 8]   [3*5+4*7, 3*6+4*8]   [43, 50]
    m1 = {0: {0: 1, 1: 2}, 1: {0: 3, 1: 4}}
    m2 = {0: {0: 5, 1: 6}, 1: {0: 7, 1: 8}}
    res = dot(m1, m2)
    assert res == {0: {0: 19, 1: 22}, 1: {0: 43, 1: 50}}


def test_dot_cancellation():
    # m1 = [1 1], m2 = [ 1 ]
    #                  [-1 ]
    # result = 1*1 + 1*(-1) = 0
    m1 = {0: {0: 1, 1: 1}}
    m2 = {0: {0: 1}, 1: {0: -1}}
    assert dot(m1, m2) == {}


def test_transpose():
    m = {0: {1: 2}, 2: {3: 4}}
    t = transpose(m)
    assert t == {1: {0: 2}, 3: {2: 4}}


def test_trace():
    m = {0: {0: 1, 1: 2}, 1: {0: 3, 1: 4}, 2: {2: 5}}
    assert trace(m) == 1 + 4 + 5


def test_inner():
    v1 = {'a': 2, 'b': 3}
    v2 = {'b': 4, 'c': 5}
    # 2*0 + 3*4 + 0*5 = 12
    assert inner(v1, v2) == 12


def test_mat_vec():
    # [1 2] [1] = [1*1 + 2*2] = [5]
    # [3 4] [2]   [3*1 + 4*2]   [11]
    m = {0: {0: 1, 1: 2}, 1: {0: 3, 1: 4}}
    v = {0: 1, 1: 2}
    res = mat_vec(m, v)
    assert res == {0: 5, 1: 11}


def test_mat_vec_cancellation():
    # [1 1] [ 1] = [1*1 + 1*(-1)] = [0]
    #       [-1]
    m = {0: {0: 1, 1: 1}}
    v = {0: 1, 1: -1}
    res = mat_vec(m, v)
    assert res == {}


def test_vec_mat():
    # [1 2] [1 2] = [1*1+2*3, 1*2+2*4] = [7, 10]
    #       [3 4]
    v = {0: 1, 1: 2}
    m = {0: {0: 1, 1: 2}, 1: {0: 3, 1: 4}}
    res = vec_mat(v, m)
    assert res == {0: 7, 1: 10}


def test_vec_mat_cancellation():
    # v = [1, 1]
    # M = [ 1 ]
    #     [-1 ]
    # res = 1*1 + 1*(-1) = 0
    v = {0: 1, 1: 1}
    M = {0: {0: 1}, 1: {0: -1}}  # noqa: N806
    assert vec_mat(v, M) == {}


def test_kronecker():
    assert kronecker_delta(1, 1) == 1
    assert kronecker_delta(1, 2) == 0


def test_add_empty():
    assert add({}, {}) == {}


def test_add_empty_rows():
    m1 = {0: {}}
    m2 = {0: {}}
    assert add(m1, m2) == {}


def test_dot_empty():
    assert dot({}, {}) == {}


def test_dot_empty_rows():
    m1 = {0: {}}
    m2 = {0: {}}
    assert dot(m1, m2) == {}


def test_vec_mat_empty():
    assert vec_mat({}, {}) == {}


def test_power_zero():
    from algebrax.matrix.core import power

    assert power({0: {0: 2.0}}, 0) == {0: {0: 1.0}}


def test_matrix_core_branch_coverage():
    from algebrax.matrix.core import block, block_diag, mat_vec, slice_matrix, vec_mat
    from algebrax.semiring import TropicalSemiring

    assert mat_vec({0: {0: 2.0}}, {0: 1.0}, semiring=TropicalSemiring()) == {0: 3.0}
    assert vec_mat({0: 1.0}, {0: {0: 2.0}}, semiring=TropicalSemiring()) == {0: 3.0}
    assert vec_mat({0: 1.0}, {99: {0: 1.0}}) == {}
    assert slice_matrix({0: {1: 2}}, rows=[99], cols=[1]) == {}
    assert block({0: {10: 1.0}}, slice(0, 1), slice(0, 5)) == {}
    assert block_diag([{0: {}}]) == {0: {}}


def test_subtract():
    m1 = {0: {0: 5, 1: 3}, 1: {0: 2}}
    m2 = {0: {0: 2, 1: 3}, 1: {1: 4}}
    # 0,0: 5 - 2 = 3
    # 0,1: 3 - 3 = 0 (pruned)
    # 1,0: 2 - 0 = 2
    # 1,1: 0 - 4 = -4
    res = subtract(m1, m2)
    assert res == {0: {0: 3}, 1: {0: 2, 1: -4}}


def test_subtract_cancellation():
    m = {0: {0: 10, 1: -5}, 1: {2: 7}}
    assert subtract(m, m) == {}


def test_subtract_empty():
    assert subtract({}, {}) == {}
    assert subtract({0: {}}, {0: {}}) == {}


def test_element_wise_binary_op():
    import operator

    m1 = {0: {0: 3, 1: 4}}
    m2 = {0: {0: 2, 1: 0}}
    res = element_wise_binary_op(m1, m2, operator.mul)
    assert res == {0: {0: 6}}


def test_commutator():
    # Commuting matrices: [A, A] == {}
    a = {0: {0: 1, 1: 2}, 1: {0: 3, 1: 4}}
    assert commutator(a, a) == {}

    # Diagonal matrices commute
    d1 = {0: {0: 2}, 1: {1: 5}}
    d2 = {0: {0: 3}, 1: {1: 7}}
    assert commutator(d1, d2) == {}

    # Non-commuting standard generators:
    # X = [[0, 1], [0, 0]], Y = [[0, 0], [1, 0]]
    # XY = [[1, 0], [0, 0]], YX = [[0, 0], [0, 1]]
    # [X, Y] = [[1, 0], [0, -1]]
    x = {0: {1: 1}}
    y = {1: {0: 1}}
    xy_comm = commutator(x, y)
    assert xy_comm == {0: {0: 1}, 1: {1: -1}}

    # Anti-symmetry: [Y, X] = -[X, Y] => [X, Y] + [Y, X] == {}
    yx_comm = commutator(y, x)
    assert yx_comm == {0: {0: -1}, 1: {1: 1}}
    assert add(xy_comm, yx_comm) == {}


def test_commutator_jacobi_identity():
    # Jacobi identity: [A, [B, C]] + [B, [C, A]] + [C, [A, B]] == 0
    a = {0: {1: 1}, 1: {0: 1}}  # sigma_x
    b = {0: {1: -1}, 1: {0: 1}}  # roughly i * sigma_y
    c = {0: {0: 1}, 1: {1: -1}}  # sigma_z

    term1 = commutator(a, commutator(b, c))
    term2 = commutator(b, commutator(c, a))
    term3 = commutator(c, commutator(a, b))

    jacobi_sum = add(add(term1, term2), term3)
    assert jacobi_sum == {}


def test_hstack_and_vstack():
    m1 = {0: {0: 1, 1: 2}}
    m2 = {0: {0: 3}, 1: {0: 4}}

    # hstack shifts column indices
    h = hstack([m1, m2])
    # m1 has columns 0, 1 -> max_c = 1 -> offset 2 for m2
    assert h[0] == {0: 1, 1: 2, 2: 3}
    assert h[1] == {2: 4}

    # vstack shifts row indices
    v = vstack([m1, m2])
    # m1 has row 0 -> max_r = 0 -> offset 1 for m2
    assert v[0] == {0: 1, 1: 2}
    assert v[1] == {0: 3}
    assert v[2] == {0: 4}

    # Empty inputs
    assert hstack([]) == {}
    assert vstack([]) == {}


def test_matrix_core_untested_branches():
    from algebrax.semiring import Semiring

    # 1. Semiring with zero is None to cover branch 223->225
    class ZeroNoneSemiring(Semiring[int]):
        zero = None
        one = 1

        def add(self, a: int, b: int) -> int:
            return a + b

        def mul(self, a: int, b: int) -> int:
            return a * b

    res = dot({0: {0: 2}}, {0: {0: 3}}, semiring=ZeroNoneSemiring())
    assert res == {0: {0: 6}}

    # 2. Laplacian symmetrize with canceling weights: avg_w == 0 (branch 316)
    canceling = {0: {1: 3.0}, 1: {0: -3.0}}
    lap_cancel = laplacian_matrix(canceling, symmetrize=True)
    assert lap_cancel == {}

    # 3. Laplacian normalized='sym' with isolated node (degrees[u] == 0 and val == 0)
    graph_isolated = {0: {1: 1.0}, 1: {0: 1.0}, 2: {}}
    lap_sym = laplacian_matrix(graph_isolated, normalized='sym')
    assert lap_sym[0][0] == 1.0
    assert lap_sym[1][1] == 1.0
    assert 2 not in lap_sym  # Isolated node has empty row and is pruned

    # 4. Laplacian normalized='rw' with isolated node (d == 0)
    lap_rw = laplacian_matrix(graph_isolated, normalized='rw')
    assert lap_rw[0][0] == 1.0
    assert lap_rw[1][1] == 1.0
    assert 2 not in lap_rw

    # 5. Asymmetric normalized='sym' with sink node (degree[v] == 0 -> val == 0)
    directed_sink = {0: {1: 1.0}, 1: {}}
    lap_directed_sym = laplacian_matrix(directed_sink, symmetrize=False, normalized='sym')
    assert lap_directed_sym[0] == {0: 1.0}
    assert 1 not in lap_directed_sym


def test_frobenius_inner():
    from algebrax.semiring import TropicalSemiring

    # Real matrices: Tr(A^T @ B)
    a = {0: {0: 1.0, 1: 2.0}, 1: {0: 3.0, 1: 4.0}}
    b = {0: {0: 2.0, 1: 1.0}, 1: {0: 0.0, 1: 3.0}}
    # 1*2 + 2*1 + 3*0 + 4*3 = 2 + 2 + 0 + 12 = 16.0
    res = frobenius_inner(a, b)
    assert res == 16.0

    # Complex conjugate inner product: Tr(A^H @ B)
    ac = {0: {0: 1.0 + 2.0j}}
    bc = {0: {0: 1.0 + 2.0j}}
    # conj(1+2j) * (1+2j) = (1-2j)(1+2j) = 1 - 4j^2 = 5.0
    assert frobenius_inner(ac, bc, conjugate=True) == 5.0
    # without conjugate: (1+2j)^2 = 1 + 4j - 4 = -3 + 4j
    assert frobenius_inner(ac, bc, conjugate=False) == -3.0 + 4.0j

    # Semiring Frobenius inner product: sum=min, mul=+
    t1 = {0: {0: 5.0, 1: 3.0}}
    t2 = {0: {0: 2.0, 1: 10.0}}
    # min(5+2, 3+10) = min(7, 13) = 7.0
    res_trop = frobenius_inner(t1, t2, semiring=TropicalSemiring())
    assert res_trop == 7.0


def test_invert_sparse():
    import pytest

    # 1. 2x2 Real matrix inversion
    a = {0: {0: 2.0, 1: 1.0}, 1: {0: 1.0, 1: 3.0}}
    a_inv = inv(a)
    # A^-1 = [[0.6, -0.2], [-0.2, 0.4]]
    assert pytest.approx(a_inv[0][0]) == 0.6
    assert pytest.approx(a_inv[0][1]) == -0.2
    assert pytest.approx(a_inv[1][0]) == -0.2
    assert pytest.approx(a_inv[1][1]) == 0.4

    # Verify A @ A^-1 == I
    prod = dot(a, a_inv)
    assert pytest.approx(prod[0][0]) == 1.0
    assert pytest.approx(prod[1][1]) == 1.0
    assert abs(prod[0].get(1, 0.0)) < 1e-11
    assert abs(prod[1].get(0, 0.0)) < 1e-11

    # 2. String keys
    s = {'u': {'u': 1.0, 'v': 2.0}, 'v': {'u': 3.0, 'v': 4.0}}
    s_inv = inv(s)
    s_prod = dot(s, s_inv)
    assert pytest.approx(s_prod['u']['u']) == 1.0
    assert pytest.approx(s_prod['v']['v']) == 1.0

    # 3. Permuted/Diagonal matrix
    d = {0: {1: 2.0}, 1: {0: 5.0}}
    d_inv = inv(d)
    d_prod = dot(d, d_inv)
    assert pytest.approx(d_prod[0][0]) == 1.0
    assert pytest.approx(d_prod[1][1]) == 1.0

    # 4. Singular matrix error
    singular = {0: {0: 1.0, 1: 2.0}, 1: {0: 2.0, 1: 4.0}}
    with pytest.raises(SingularMatrixError, match='singular'):
        inv(singular)

    # 5. Empty matrix inverse is empty
    assert inv({}) == {}


def test_semiring_add_and_trace():
    import math

    from algebrax.semiring import BooleanSemiring, ProvenanceSemiring, TropicalSemiring

    # Tropical add (min): min(5, 2) = 2, min(3, inf) = 3, min(inf, 4) = 4
    m1 = {0: {0: 5.0, 1: 3.0}}
    m2 = {0: {0: 2.0, 2: 4.0}}
    res_trop = add(m1, m2, semiring=TropicalSemiring)
    assert res_trop == {0: {0: 2.0, 1: 3.0, 2: 4.0}}

    # String alias normalization for add and trace
    assert add(m1, m2, semiring='tropical') == res_trop
    assert trace({0: {0: 5.0}, 1: {1: 2.0}}, semiring='tropical') == 2.0
    assert trace({}, semiring='tropical') == math.inf

    # Boolean add (OR) and trace
    b1 = {0: {0: True, 1: False}}
    b2 = {0: {1: True}}
    assert add(b1, b2, semiring=BooleanSemiring) == {0: {0: True, 1: True}}
    assert trace({}, semiring=BooleanSemiring) is False
    assert trace({0: {0: False}, 1: {1: True}}, semiring='boolean') is True

    # Provenance semiring add (polynomial/monoid-algebra coefficient sum) and trace
    p = ProvenanceSemiring()
    p1 = {0: {0: {'e1': 1}}}
    p2 = {0: {0: {'e2': 2}}}
    p_sum = add(p1, p2, semiring=p)
    assert p_sum == {0: {0: {'e1': 1, 'e2': 2}}}
    assert trace({}, semiring=p) == {}


def test_semiring_distributivity_law():
    from algebrax.semiring import BooleanSemiring, TropicalSemiring

    # Verify A @ (B (+) C) == (A @ B) (+) (A @ C) over TropicalSemiring
    a = {0: {0: 2.0, 1: 5.0}, 1: {0: 1.0, 1: 3.0}}
    b = {0: {0: 4.0, 1: 1.0}, 1: {0: 2.0, 1: 6.0}}
    c = {0: {0: 1.0, 1: 8.0}, 1: {0: 3.0, 1: 2.0}}

    for sem in (TropicalSemiring(), 'tropical'):
        lhs = dot(a, add(b, c, semiring=sem), semiring=sem)
        rhs = add(dot(a, b, semiring=sem), dot(a, c, semiring=sem), semiring=sem)
        assert lhs == rhs

    # Verify over BooleanSemiring
    ba = {0: {0: True, 1: False}, 1: {0: True, 1: True}}
    bb = {0: {1: True}, 1: {0: True}}
    bc = {0: {0: True}, 1: {1: True}}
    b_lhs = dot(ba, add(bb, bc, semiring=BooleanSemiring), semiring=BooleanSemiring)
    b_rhs = add(
        dot(ba, bb, semiring=BooleanSemiring),
        dot(ba, bc, semiring=BooleanSemiring),
        semiring=BooleanSemiring,
    )
    assert b_lhs == b_rhs


def test_semiring_normalize_across_matrix_ops():
    from algebrax.matrix.core import power

    m = {0: {0: 2.0, 1: 3.0}, 1: {0: 1.0, 1: 4.0}}
    v = {0: 1.0, 1: 2.0}

    assert dot(m, m, semiring='tropical') == {0: {0: 4.0, 1: 5.0}, 1: {0: 3.0, 1: 4.0}}
    assert inner(v, v, semiring='tropical') == 2.0
    assert mat_vec(m, v, semiring='tropical') == {0: 3.0, 1: 2.0}
    assert vec_mat(v, m, semiring='tropical') == {0: 3.0, 1: 4.0}
    assert power(m, 2, semiring='tropical') == dot(m, m, semiring='tropical')
    assert frobenius_inner(m, m, semiring='tropical') == 2.0


def test_sparse_vector_primitives():
    import math

    import pytest

    from algebrax.matrix import vec_add, vec_axpy, vec_clean, vec_norm, vec_scale

    u = {'a': 1.0, 'b': -2.0, 'c': 3.0}
    v = {'b': 2.0, 'c': 1.0, 'd': 4.0}

    # vec_add with cancellation on 'b'
    added = vec_add(u, v)
    assert added == {'a': 1.0, 'c': 4.0, 'd': 4.0}

    # vec_scale
    assert vec_scale(u, 2.0) == {'a': 2.0, 'b': -4.0, 'c': 6.0}
    assert vec_scale(u, 0.0) == {}

    # vec_axpy: a * x + y
    assert vec_axpy(0.0, u, v) == {'b': 2.0, 'c': 1.0, 'd': 4.0}
    assert vec_axpy(1.0, u, v) == added
    assert vec_axpy(-0.5, {'a': 2.0}, {'a': 1.0, 'b': 3.0}) == {'b': 3.0}

    # vec_norm: L2, L1, L_inf, general p, empty, and invalid p
    vec34 = {'x': 3.0, 'y': -4.0}
    assert vec_norm(vec34) == pytest.approx(5.0)
    assert vec_norm(vec34, p=1) == pytest.approx(7.0)
    assert vec_norm(vec34, p=math.inf) == pytest.approx(4.0)
    assert vec_norm(vec34, p=3) == pytest.approx((27.0 + 64.0) ** (1.0 / 3.0))
    assert vec_norm({}) == 0.0
    assert vec_norm({}, p=math.inf) == 0.0

    with pytest.raises(ValueError, match='p must be positive'):
        vec_norm(vec34, p=0)

    # vec_clean
    noisy = {'a': 1.0, 'b': 1e-16, 'c': -1e-15}
    assert vec_clean(noisy, tol=1e-14) == {'a': 1.0}


def test_cg_solve_spd_and_singular_laplacian():
    import pytest

    from algebrax.matrix import cg_solve

    # 1. Strictly SPD 2x2 matrix: [[4, 1], [1, 3]] @ [1, 2] = [6, 7]
    a_spd = {0: {0: 4.0, 1: 1.0}, 1: {0: 1.0, 1: 3.0}}
    b_spd = {0: 6.0, 1: 7.0}
    x_spd = cg_solve(a_spd, b_spd, tol=1e-11)
    assert x_spd[0] == pytest.approx(1.0, abs=1e-8)
    assert x_spd[1] == pytest.approx(2.0, abs=1e-8)

    # 2. Singular Laplacian on a 3-cycle (nullspace spanned by [1, 1, 1])
    graph = {0: {1: 1.0, 2: 1.0}, 1: {0: 1.0, 2: 1.0}, 2: {0: 1.0, 1: 1.0}}
    lap = laplacian_matrix(graph)
    rhs = {0: 3.0, 1: -1.0, 2: -2.0}  # orthogonal to [1, 1, 1]
    sol = cg_solve(lap, rhs, tol=1e-11, project_nullspace=True)
    # Mean-zero gauge: sum(sol) == 0 and L @ sol == rhs
    assert sum(sol.values()) == pytest.approx(0.0, abs=1e-9)
    reconstructed = mat_vec(lap, sol)
    for k, val in rhs.items():
        assert reconstructed[k] == pytest.approx(val, abs=1e-7)

    # 3. Empty / zero edge cases
    assert cg_solve({}, {0: 1.0}) == {}
    assert cg_solve(a_spd, {}) == {}
    assert cg_solve(a_spd, {0: 0.0, 1: 0.0}) == {}


def test_dot_fast_path_and_power_copy_semantics(monkeypatch):
    from fractions import Fraction

    import algebrax.matrix.core as matrix_core
    from algebrax.matrix.core import power
    from algebrax.semiring import StandardSemiring, TropicalSemiring

    # Guard that dot(..., semiring=None) does not instantiate StandardSemiring
    def _fail_standard(*args, **kwargs):
        raise AssertionError('StandardSemiring should not be instantiated on semiring=None fast path')

    monkeypatch.setattr(matrix_core, 'StandardSemiring', _fail_standard)

    m1 = {0: {0: 1.0, 1: -2.0}, 1: {0: 3.0, 1: 4.0}, 2: {}}
    m2 = {0: {0: 2.0, 1: 4.0}, 1: {0: 1.0, 1: 2.0}}
    prod = dot(m1, m2)
    assert prod == {1: {0: 10.0, 1: 20.0}}  # Row 0 cancels completely to zero and is pruned
    assert dot({}, m2) == {}
    assert dot(m1, {}) == {}

    # Exact Fraction parity on fast path
    f1 = {0: {0: Fraction(1, 2), 1: Fraction(1, 3)}}
    f2 = {0: {0: Fraction(2, 1)}, 1: {0: Fraction(-3, 1)}}
    assert dot(f1, f2) == {}  # 1 - 1 == 0 pruned

    # power(m, 1) returns a fresh copy with explicit zeros pruned and does not mutate input
    m_with_zero = {0: {0: 0.0, 1: 3.0}, 1: {0: 0.0}}
    p1 = power(m_with_zero, 1)
    assert p1 == {0: {1: 3.0}}
    assert p1 is not m_with_zero
    p1[0][1] = 99.0
    assert m_with_zero[0][1] == 3.0

    # power(m, 1) over TropicalSemiring prunes +inf zero entries
    t_mat = {0: {0: float('inf'), 1: 2.0}, 1: {0: float('inf')}}
    assert power(t_mat, 1, semiring=TropicalSemiring()) == {0: {1: 2.0}}

    # Parity check against explicit StandardSemiring()
    monkeypatch.undo()
    assert dot(m1, m2) == dot(m1, m2, semiring=StandardSemiring())


def test_frobenius_inner_asymmetric_sparsity_and_order():
    from algebrax.clifford import CliffordAlgebra
    from algebrax.semiring import StringSemiring

    # Complex asymmetric row & column counts: conjugate MUST apply strictly to m1
    m_many_rows = {
        0: {0: 1.0 + 2.0j, 1: 3.0 - 1.0j, 2: 5.0 + 0.0j},
        1: {0: 4.0j},
        2: {1: 2.0 + 1.0j},
        3: {3: 7.0},
    }
    m_few_rows = {0: {0: 2.0 - 1.0j}}
    # conj(1+2j) * (2-1j) = (1-2j)(2-1j) = 2 - j - 4j - 2 = -5j
    assert frobenius_inner(m_many_rows, m_few_rows, conjugate=True) == -5.0j
    # conj(2-1j) * (1+2j) = (2+1j)(1+2j) = 2 + 4j + j - 2 = +5j
    assert frobenius_inner(m_few_rows, m_many_rows, conjugate=True) == 5.0j
    # Unconjugated: (1+2j)*(2-1j) = 2 - j + 4j + 2 = 4 + 3j
    assert frobenius_inner(m_many_rows, m_few_rows, conjugate=False) == 4.0 + 3.0j
    assert frobenius_inner(m_few_rows, m_many_rows, conjugate=False) == 4.0 + 3.0j
    assert frobenius_inner({}, m_many_rows) == 0.0
    assert frobenius_inner(m_many_rows, {}) == 0.0

    # Non-commutative StringSemiring: operand order (m1, m2) must NEVER swap
    str_sr = StringSemiring()
    s_dense = {0: {0: {'A'}, 1: {'X'}, 2: {'Y'}}, 1: {0: {'Z'}}, 2: {2: {'W'}}}
    s_sparse = {0: {0: {'B'}}}
    assert frobenius_inner(s_dense, s_sparse, semiring=str_sr) == {'AB'}
    assert frobenius_inner(s_sparse, s_dense, semiring=str_sr) == {'BA'}

    # Non-commutative CliffordAlgebra: e1 * e2 == -e2 * e1
    cl = CliffordAlgebra(2, 0)
    e1, e2 = {(1,): 1.0}, {(2,): 1.0}
    c_dense = {0: {0: e1, 1: e2, 2: e1}, 1: {0: e2}, 2: {1: e1}}
    c_sparse = {0: {0: e2}}
    assert frobenius_inner(c_dense, c_sparse, semiring=cl) == cl.mul(e1, e2)
    assert frobenius_inner(c_sparse, c_dense, semiring=cl) == cl.mul(e2, e1)
    assert frobenius_inner(c_dense, c_sparse, semiring=cl) != frobenius_inner(c_sparse, c_dense, semiring=cl)

