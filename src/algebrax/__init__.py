"""
Summary: Pure-Python polymorphic semiring algebra and tensor algorithms for sparse dictionary mappings.

`algebrax` treats Python's native `dict` (and `Mapping`) as a first-class mathematical object,
unifying linear algebra, graph theory, signal processing, formal language theory, and discrete geometry.

Quickstart
----------

>>> import algebrax as ax
>>> graph = {0: {1: 2.0, 2: 10.0}, 1: {2: 3.0}}
>>> shortest_paths = ax.matrix.dot(graph, graph, semiring=ax.semiring.TropicalSemiring())
>>> shortest_paths[0][2]
5.0

Submodules & Domain Taxonomy
----------------------------

1. Core Foundations & Data Structures
   - `matrix`: Core linear algebra (`add`, `dot`, `power`, `transpose`) & academic invariants (`determinant`).
   - `matrix.decompose`: Matrix factorizations (`lu_decompose`, `qr`, `svd`, `cholesky`).
   - `semiring`: 33 polymorphic semirings and algebras (Arithmetic, Optimization, Logic, Statistical, Algebraic).
   - `tensor`: Sparse multidimensional tensor contractions (`einsum`, `permute_tensor`).
   - `trie`: `AlgebraicTrie` tensor prefix trees over semirings.

2. Discrete Geometry, Topology & Fields
   - `topology`: Unified algebraic topology (`homology`, `cohomology`, `persistence`, `dec`, `sheaf`).
   - `clifford`: Clifford Geometric Algebra Cl(p,q,r) multivectors, 3D rotors & Minkowski boosts
     (`rotor_rotation`, `lorentz_boost`).
   - `lie`: Continuous symmetry Lie algebras, structure constants, Killing forms & BCH
     dynamics (`so_n`, `sl_n`, `se_n`).
   - `galois`: Finite field matrix arithmetic GF(p^m) (`GaloisField`, `gf_matrix_mul`).
   - `variety`: Affine and tropical algebraic varieties, coordinate rings & Stickelberger solvers
     (`AffineVariety`, `TropicalHypersurface`, `PolynomialMap`, `CoordinateHopfAlgebra`).
   - `category`: Category theory & monadic Kleisli composition (`kleisli_compose`).

3. Signal Processing, Dynamics & Logic
   - `harmonic`: Generalized harmonic analysis & transforms (`dft`, `idft`, `convolve`, `walsh_hadamard`,
     `z_transform`, `group_fourier_transform`, `inverse_group_fourier_transform`, `spectral_markov_walk`).
   - `analysis`: Graph calculus & spectral theory (`gradient`, `divergence`, `fiedler_vector`, `pagerank`).
   - `probability`: Information theory & Markov chains (`entropy`, `kl_divergence`, `bayes_update`).
   - `automata`: Finite state machines (`simulate_dfa`, `simulate_nfa`).
   - `lattice`: Order theory, finite posets & lattices, Birkhoff duality, Rota Möbius transforms,
     and sparse mapping operations (`FinitePoset`, `FiniteLattice`, `dedekind_macneille`, `join`, `meet`).
   - `algebra`: Pure algebraic hierarchy mixins & universal algebras (`Ring`, `Field`, `HopfAlgebra`, `MonoidAlgebra`).
   - `group`: Finite groups, coset/quotient laws & permutation symmetries (`FiniteGroup`, `symmetric_group`).
   - `rep`: Representation theory across finite groups, induction/Mackey, Lie weights & Clebsch-Gordan,
     invariant theory & Molien series, quantum groups U_q(sl_2)/Jones invariants, and quivers/PathAlgebra/Gabriel ADE.

4. Tools & Ecosystem Bridges
   - `registry`: Unified read-only catalog of algebraic structures (`catalog`, `get`, `describe`, `extend_catalog`).
   - `converters`: Sparse-dense array conversion & PyData bridges (`to_numpy`, `from_numpy`, `to_scipy`).
   - `display`: Rich Jupyter HTML rendering (`display_matrix`, `display_vector`, `display_trie`, `structure_card`).
   - `verification`: Algebraic law verification engine (`verify_semiring_laws`, `verify_structure`).
   - `metrics`: Density, sparsity, and fractal dimension estimators (`box_counting_dimension`).
   - `typing`: Standard generic type aliases (`SparseMatrix[K, V]`, `SparseVector[K, V]`).
"""

import importlib
from typing import TYPE_CHECKING, Any

from algebrax import (
    algebra,
    analysis,
    automata,
    category,
    clifford,
    converters,
    display,
    galois,
    group,
    harmonic,
    lattice,
    lie,
    matrix,
    metrics,
    probability,
    registry,
    rep,
    semiring,
    tensor,
    topology,
    trie,
    typing,
    variety,
)
from algebrax.typing import (
    DenseMatrix,
    DenseVector,
    RectSparseMatrix,
    Simplex,
    SparseMatrix,
    SparseTensor,
    SparseVector,
)

if TYPE_CHECKING:
    from algebrax import verification

_LAZY_SUBMODULES = frozenset({'verification'})


def __getattr__(name: str) -> Any:
    if name in _LAZY_SUBMODULES:
        return importlib.import_module(f'algebrax.{name}')
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


try:
    import importlib.metadata

    __version__ = importlib.metadata.version('algebrax')
except Exception:
    __version__ = '0.20.0'

__all__ = [
    'DenseMatrix',
    'DenseVector',
    'RectSparseMatrix',
    'Simplex',
    'SparseMatrix',
    'SparseTensor',
    'SparseVector',
    '__version__',
    'algebra',
    'analysis',
    'automata',
    'category',
    'clifford',
    'converters',
    'display',
    'galois',
    'group',
    'harmonic',
    'lattice',
    'lie',
    'matrix',
    'metrics',
    'probability',
    'registry',
    'rep',
    'semiring',
    'tensor',
    'topology',
    'trie',
    'typing',
    'variety',
    'verification',
]
