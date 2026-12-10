import sys
from typing import Any

import pytest
from mappingtools.structures import Dictifier, LazyDictifier, dictify

sys.path.insert(0, 'src')
sys.path.insert(0, '.')

from _generators import nested_dict, sparse_matrix, sparse_signal, unbalanced_dict

import algebrax as ax

# region Data Generators


def naive_dense_multiply(a_mat: list[list[float]], b_mat: list[list[float]]) -> list[list[float]]:
    rows_a = len(a_mat)
    cols_a = len(a_mat[0])
    cols_b = len(b_mat[0])
    c_mat = [[0.0 for _ in range(cols_b)] for _ in range(rows_a)]
    for i in range(rows_a):
        for j in range(cols_b):
            total = 0.0
            for k in range(cols_a):
                total += a_mat[i][k] * b_mat[k][j]
            c_mat[i][j] = total
    return c_mat


# endregion


# region Matrix Benchmarks


@pytest.mark.benchmark(group='matrix-dot')
@pytest.mark.parametrize('density', [0.05, 0.25, 0.50, 0.75])
def test_benchmark_matrix_dot(benchmark, density: float):
    m_a = sparse_matrix(80, 80, density, seed=1)
    m_b = sparse_matrix(80, 80, density, seed=2)

    result = benchmark(ax.matrix.dot, m_a, m_b)
    assert result is not None


@pytest.mark.benchmark(group='matrix-dot-vs-naive')
@pytest.mark.parametrize('implementation', ['sparse_dot', 'naive_dense'])
def test_benchmark_matrix_dot_vs_naive(benchmark, implementation: str):
    n_dim = 15
    density = 0.20
    sparse_a = sparse_matrix(n_dim, n_dim, density, seed=1)
    sparse_b = sparse_matrix(n_dim, n_dim, density, seed=2)

    if implementation == 'sparse_dot':
        result = benchmark(ax.matrix.dot, sparse_a, sparse_b)
        assert result is not None
    else:
        dense_a = ax.converters.sparse_to_dense_matrix(sparse_a, shape=(n_dim, n_dim))
        dense_b = ax.converters.sparse_to_dense_matrix(sparse_b, shape=(n_dim, n_dim))
        result = benchmark(naive_dense_multiply, dense_a, dense_b)
        assert result is not None


@pytest.mark.benchmark(group='matrix-dot-tropical')
@pytest.mark.parametrize('density', [0.05, 0.25, 0.50])
def test_benchmark_matrix_dot_tropical(benchmark, density: float):
    m_a = sparse_matrix(60, 60, density, seed=1)
    m_b = sparse_matrix(60, 60, density, seed=2)
    trop = ax.semiring.TropicalSemiring()

    result = benchmark(ax.matrix.dot, m_a, m_b, semiring=trop)
    assert result is not None


@pytest.mark.benchmark(group='matrix-transpose')
@pytest.mark.parametrize('density', [0.10, 0.50])
def test_benchmark_matrix_transpose(benchmark, density: float):
    m_a = sparse_matrix(100, 100, density)

    result = benchmark(ax.matrix.transpose, m_a)
    assert result is not None


# endregion


# region Flatten & Converters Benchmarks


@pytest.mark.benchmark(group='converters-nested-to-flat')
@pytest.mark.parametrize(
    ('scenario', 'tree'),
    [
        ('balanced_d5_w5', nested_dict(depth=5, width=5)),
        ('wide_d2_w100', nested_dict(depth=2, width=100)),
        ('deep_d50_w1', nested_dict(depth=50, width=1)),
        ('unbalanced', unbalanced_dict(depth=6, max_width=4)),
    ],
)
def test_benchmark_nested_to_flat(benchmark, scenario: str, tree: Any):
    result = benchmark(ax.converters.nested_to_flat, tree)
    assert result is not None


# endregion


# region Mappingtools & Dictifier Benchmarks


class Greeter:
    def __init__(self, i: int):
        self.i = i

    def greet(self) -> str:
        return f'Hello {self.i}'


@dictify
class GreeterCollection:
    def __init__(self, i: int):
        self.i = i

    def greet(self) -> str:
        return f'Hello {self.i}'


@pytest.mark.benchmark(group='mappingtools-dictifier')
@pytest.mark.parametrize('mode', ['native_loop', 'dictifier_generic', 'dictify_decorator', 'lazy_dictifier'])
def test_benchmark_dictifier_modes(benchmark, mode: str):
    size = 100
    data = {str(i): Greeter(i) for i in range(size)}

    if mode == 'native_loop':
        result = benchmark(lambda: {k: v.greet() for k, v in data.items()})
        assert len(result) == size
    elif mode == 'dictifier_generic':
        dictifier = Dictifier[Greeter](data)
        result = benchmark(lambda: dictifier.greet())
        assert len(result) == size
    elif mode == 'dictify_decorator':
        dec_data = {str(i): GreeterCollection.Item(i) for i in range(size)}
        collection = GreeterCollection(dec_data)
        result = benchmark(lambda: collection.greet())
        assert len(result) == size
    elif mode == 'lazy_dictifier':
        lazy = LazyDictifier[Greeter](data)
        result = benchmark(lambda: dict(lazy.greet()))
        assert len(result) == size


# endregion


# region Tensor Benchmarks


@pytest.mark.benchmark(group='tensor-einsum')
@pytest.mark.parametrize('density', [0.05, 0.25, 0.50])
def test_benchmark_tensor_einsum(benchmark, density: float):
    t1 = sparse_matrix(50, 50, density, seed=1)
    t2 = sparse_matrix(50, 50, density, seed=2)

    result = benchmark(ax.tensor.einsum, 'ij,jk->ik', t1, t2)
    assert result is not None


# endregion


# region Harmonic Benchmarks


@pytest.mark.benchmark(group='harmonic-dft')
@pytest.mark.parametrize('density', [0.10, 0.50])
def test_benchmark_harmonic_dft(benchmark, density: float):
    sig = sparse_signal(150, density)

    result = benchmark(ax.harmonic.dft, sig, 150)
    assert result is not None


@pytest.mark.benchmark(group='harmonic-convolve')
@pytest.mark.parametrize('density', [0.10, 0.50])
def test_benchmark_harmonic_convolve(benchmark, density: float):
    f = sparse_signal(100, density, seed=1)
    g = sparse_signal(100, density, seed=2)

    result = benchmark(ax.harmonic.convolve, f, g)
    assert result is not None


@pytest.mark.benchmark(group='harmonic-peter-weyl-convolve')
def test_benchmark_harmonic_peter_weyl_convolve(benchmark):
    s3 = ax.group.symmetric_group(3)
    irreps = {
        'triv': ax.rep.trivial_rep(s3),
        'sign': ax.rep.symmetric_sign_rep(3),
        'std': ax.rep.unitarize_representation(ax.rep.symmetric_standard_rep(3), s3),
    }
    elems = list(s3.elements)
    f = {elems[0]: 1.5, elems[1]: -0.75, elems[2]: 2.0, elems[4]: 0.5}
    h = {elems[1]: 0.5, elems[3]: -1.25, elems[5]: 1.0}

    result = benchmark(ax.harmonic.group_spectral_convolve, f, h, s3, irreps)
    assert result


@pytest.mark.benchmark(group='harmonic-peter-weyl-convolve-d20')
def test_benchmark_harmonic_peter_weyl_convolve_d20(benchmark):
    n = 20
    d40 = ax.group.dihedral_group(n)
    irreps = {
        'A1': ax.rep.trivial_rep(d40),
        'A2': ax.rep.ExplicitGroupRep(
            {g: {0: {0: 1.0 if g.startswith('r') else -1.0}} for g in d40.elements}, 1
        ),
        'B1': ax.rep.ExplicitGroupRep(
            {g: {0: {0: float((-1) ** int(g[1:]))}} for g in d40.elements}, 1
        ),
        'B2': ax.rep.ExplicitGroupRep(
            {
                g: {0: {0: float((-1) ** int(g[1:])) * (1.0 if g.startswith('r') else -1.0)}}
                for g in d40.elements
            },
            1,
        ),
        **{f'E{k}': ax.rep.dihedral_rep(n, k=k) for k in range(1, n // 2)},
    }
    elems = list(d40.elements)
    f = {elems[i]: float((i % 5) - 2) for i in range(0, len(elems), 3) if (i % 5) != 2}
    h = {elems[i]: float((i % 4) - 1.5) for i in range(1, len(elems), 4)}

    result = benchmark(ax.harmonic.group_spectral_convolve, f, h, d40, irreps)
    assert result


@pytest.mark.benchmark(group='rep-unitarize')
def test_benchmark_unitarize_representation(benchmark):
    s4 = ax.group.symmetric_group(4)
    std_s4 = ax.rep.symmetric_standard_rep(4)

    result = benchmark(ax.rep.unitarize_representation, std_s4, s4)
    assert result.dimension == 3


@pytest.mark.benchmark(group='harmonic-diaconis-bound')
def test_benchmark_harmonic_diaconis_bound(benchmark):
    s3 = ax.group.symmetric_group(3)
    non_trivial = {
        'sign': ax.rep.symmetric_sign_rep(3),
        'std': ax.rep.unitarize_representation(ax.rep.symmetric_standard_rep(3), s3),
    }
    step_dist = {
        (0, 1, 2): 0.25,
        (1, 0, 2): 0.25,
        (0, 2, 1): 0.25,
        (2, 1, 0): 0.25,
    }

    result = benchmark(ax.harmonic.diaconis_upper_bound, step_dist, 10, 6, non_trivial)
    assert 0.0 <= result < 0.02


@pytest.mark.benchmark(group='harmonic-ntt-convolve')
@pytest.mark.parametrize('negacyclic', [False, True])
def test_benchmark_harmonic_ntt_convolve(benchmark, negacyclic: bool):
    n = 256
    prime = 998244353
    a = {i: (i * 1234567 + 17) % prime for i in range(0, n, 2)}
    b = {i: (i * 7654321 + 29) % prime for i in range(1, n, 2)}

    result = benchmark(ax.harmonic.ntt_convolve, a, b, n, prime, negacyclic=negacyclic)
    assert result


@pytest.mark.benchmark(group='harmonic-fast-mobius')
@pytest.mark.parametrize('n_bits', [10, 12])
def test_benchmark_harmonic_fast_mobius(benchmark, n_bits: int):
    size = 1 << n_bits
    f = {m: (m % 7) - 3 for m in range(0, size, 4) if (m % 7) != 3}
    g = {m: (m % 5) - 2 for m in range(1, size, 4) if (m % 5) != 2}

    result = benchmark(ax.harmonic.lattice_join_convolve, f, g, n_bits)
    assert result


# endregion


# region Homology & Trie Benchmarks


@pytest.mark.benchmark(group='homology-betti')
def test_benchmark_homology_betti(benchmark):
    sc = ax.topology.SimplicialComplex([(0, 1), (1, 2), (2, 0)])

    result = benchmark(sc.betti_numbers, max_k=1)
    assert result == {0: 1, 1: 1}


@pytest.mark.benchmark(group='trie-insertion')
def test_benchmark_trie_insertion(benchmark):
    def insert_keys():
        trie = ax.trie.AlgebraicTrie()
        for i in range(200):
            trie[(i, i + 1, i + 2)] = (i + 1) * 1.5
        return trie

    result = benchmark(insert_keys)
    assert len(result) == 200


# endregion


# region GraphBLAS Benchmarks


@pytest.mark.benchmark(group='matrix-dot-tropical-vs-graphblas')
@pytest.mark.parametrize('implementation', ['algebrax', 'graphblas'])
@pytest.mark.parametrize('density', [0.05, 0.25, 0.50])
def test_benchmark_matrix_dot_tropical_vs_graphblas(benchmark, implementation: str, density: float):
    m_a = sparse_matrix(60, 60, density, seed=1)
    m_b = sparse_matrix(60, 60, density, seed=2)

    if implementation == 'algebrax':
        trop = ax.semiring.TropicalSemiring()
        result = benchmark(ax.matrix.dot, m_a, m_b, semiring=trop)
        assert result is not None
    else:
        gb = pytest.importorskip('graphblas')
        a_gb = ax.converters.to_graphblas(m_a, shape=(60, 60), dtype=gb.dtypes.FP64)
        b_gb = ax.converters.to_graphblas(m_b, shape=(60, 60), dtype=gb.dtypes.FP64)
        result = benchmark(lambda: a_gb.mxm(b_gb, gb.semiring.min_plus).new())
        assert result is not None


@pytest.mark.benchmark(group='matrix-dot-boolean-vs-graphblas')
@pytest.mark.parametrize('implementation', ['algebrax', 'graphblas'])
@pytest.mark.parametrize('density', [0.02, 0.10, 0.25])
def test_benchmark_matrix_dot_boolean_vs_graphblas(benchmark, implementation: str, density: float):
    raw_a = sparse_matrix(100, 100, density, seed=1)
    raw_b = sparse_matrix(100, 100, density, seed=2)
    m_a = {r: dict.fromkeys(row, True) for r, row in raw_a.items()}
    m_b = {r: dict.fromkeys(row, True) for r, row in raw_b.items()}

    if implementation == 'algebrax':
        bool_sr = ax.semiring.BooleanSemiring()
        result = benchmark(ax.matrix.dot, m_a, m_b, semiring=bool_sr)
        assert result is not None
    else:
        gb = pytest.importorskip('graphblas')
        a_gb = ax.converters.to_graphblas(m_a, shape=(100, 100), dtype=gb.dtypes.BOOL)
        b_gb = ax.converters.to_graphblas(m_b, shape=(100, 100), dtype=gb.dtypes.BOOL)
        result = benchmark(lambda: a_gb.mxm(b_gb, gb.semiring.lor_land).new())
        assert result is not None


@pytest.mark.benchmark(group='converters-graphblas')
@pytest.mark.parametrize('direction', ['to_graphblas', 'from_graphblas'])
def test_benchmark_converters_graphblas_roundtrip(benchmark, direction: str):
    gb = pytest.importorskip('graphblas')
    m_a = sparse_matrix(100, 100, 0.05, seed=1)

    if direction == 'to_graphblas':
        result = benchmark(ax.converters.to_graphblas, m_a, shape=(100, 100), dtype=gb.dtypes.FP64)
        assert result.nvals > 0
    else:
        a_gb = ax.converters.to_graphblas(m_a, shape=(100, 100), dtype=gb.dtypes.FP64)
        result = benchmark(ax.converters.from_graphblas, a_gb)
        assert len(result) > 0


# endregion

