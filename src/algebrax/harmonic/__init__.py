"""
Generalized Harmonic Analysis, Spectral Transforms & Non-Abelian Peter-Weyl Duality.

This continent unifies classical abelian signal transforms, algebraic signal models,
exact finite-field NTTs, fast Boolean-lattice Möbius transforms, and non-commutative harmonic analysis
over sparse dictionary mappings:
- Classical & Abelian Transforms (`_classical`): `dft`, `idft`, `hilbert`, `walsh_hadamard`,
  `iwalsh_hadamard`, `z_transform`, `iz_transform`, `convolve`, `deconvolve`,
  `legendre_fenchel`, `gelfand_transform`.
- Algebraic Signal Processing & DCT (`_algebraic`): `AlgebraicSignalModel`, `dct`, `idct`.
- Exact Finite-Field Number-Theoretic Transforms (`_ntt`): `find_primitive_root_of_unity`,
  `ntt`, `intt`, `ntt_convolve`.
- Fast Boolean-Lattice Zeta / Möbius & Convolutions (`_mobius`): `fast_zeta_transform`,
  `fast_mobius_transform`, `lattice_join_convolve`, `lattice_meet_convolve`.
- Non-Abelian Group Fourier & Peter-Weyl Duality (`_group`): `group_fourier_transform`,
  `inverse_group_fourier_transform`, `group_spectral_convolve`, `plancherel_inner_product`,
  `plancherel_energy`, `group_power_spectrum`, `spectral_markov_walk`, `diaconis_upper_bound`.

### Algebraic Properties Summary

```markdown
| Transform / Operation     | Morphism / Type                                    | What it Preserves                       | Operations Mapped                         |
|:--------------------------|:---------------------------------------------------|:----------------------------------------|:------------------------------------------|
| `dft` / `idft`            | Linear Isomorphism                                 | Vector addition, scalar multiplication  | Circular convolution -> pointwise product |
| `dct` / `idct`            | Orthogonal Isomorphism (Chebyshev boundary)        | Euclidean inner product & L2 energy     | Symmetric reflection shift -> spectrum    |
| `ntt` / `intt`            | Exact Finite-Field Ring Isomorphism over F_p       | Exact modular arithmetic (zero drift)   | Cyclic/negacyclic poly mul -> pointwise   |
| `fast_zeta` / `mobius`    | Rota Incidence Algebra Isomorphism on 2^[n]        | Subset / superset order structure       | Join/meet convolution -> pointwise prod   |
| `hilbert`                 | Linear Operator / Filter                           | Inner product projection / geometry     | Frequency phase shift                     |
| `walsh_hadamard`          | Unitary / Symmetric Isomorphism                    | Inner products, norms, vector addition  | Orthogonal parity mappings                |
| `z_transform`             | Discrete Algebraic Isomorphism / Ring Homomorphism | Polynomial structure, sequence scaling  | Discrete convolution -> multiplication    |
| `legendre_fenchel`        | Legendre-Fenchel / Convex Conjugate                | Convexity, tropical semiring geometry   | Infimal convolution -> addition           |
| `gelfand_transform`       | Scalar Character Evaluation / Isomorphism          | Abelian spectrum                        | Abelian convolution -> scalar product     |
| `group_fourier_transform` | Peter-Weyl Algebra Isomorphism                     | Non-abelian group algebra & Plancherel  | Group convolution -> block matrix product |
| `convolve`                | Bilinear Mapping                                   | Vector space linearity                  | Direct tensor / group product keys        |
```
"""  # noqa: E501

from algebrax.harmonic._algebraic import (
    AlgebraicSignalModel,
    dct,
    idct,
)
from algebrax.harmonic._classical import (
    convolve,
    deconvolve,
    dft,
    gelfand_transform,
    hilbert,
    idft,
    iwalsh_hadamard,
    iz_transform,
    legendre_fenchel,
    walsh_hadamard,
    z_transform,
)
from algebrax.harmonic._group import (
    diaconis_upper_bound,
    group_fourier_transform,
    group_power_spectrum,
    group_spectral_convolve,
    inverse_group_fourier_transform,
    plancherel_energy,
    plancherel_inner_product,
    spectral_markov_walk,
)
from algebrax.harmonic._mobius import (
    fast_mobius_transform,
    fast_zeta_transform,
    lattice_join_convolve,
    lattice_meet_convolve,
)
from algebrax.harmonic._ntt import (
    find_primitive_root_of_unity,
    intt,
    ntt,
    ntt_convolve,
)

__all__ = [
    'AlgebraicSignalModel',
    'convolve',
    'dct',
    'deconvolve',
    'dft',
    'diaconis_upper_bound',
    'fast_mobius_transform',
    'fast_zeta_transform',
    'find_primitive_root_of_unity',
    'gelfand_transform',
    'group_fourier_transform',
    'group_power_spectrum',
    'group_spectral_convolve',
    'hilbert',
    'idct',
    'idft',
    'intt',
    'inverse_group_fourier_transform',
    'iwalsh_hadamard',
    'iz_transform',
    'lattice_join_convolve',
    'lattice_meet_convolve',
    'legendre_fenchel',
    'ntt',
    'ntt_convolve',
    'plancherel_energy',
    'plancherel_inner_product',
    'spectral_markov_walk',
    'walsh_hadamard',
    'z_transform',
]
