"""
Generalized Harmonic Analysis, Spectral Transforms & Non-Abelian Peter-Weyl Duality.

This continent unifies classical abelian signal transforms and non-commutative harmonic analysis
over sparse dictionary mappings:
- Classical & Abelian Transforms (`_classical`): `dft`, `idft`, `hilbert`, `walsh_hadamard`,
  `iwalsh_hadamard`, `z_transform`, `iz_transform`, `convolve`, `deconvolve`,
  `legendre_fenchel`, `gelfand_transform`.
- Non-Abelian Group Fourier & Peter-Weyl Duality (`_group`): `group_fourier_transform`,
  `inverse_group_fourier_transform`, `group_spectral_convolve`, `plancherel_inner_product`,
  `plancherel_energy`, `group_power_spectrum`, `spectral_markov_walk`, `diaconis_upper_bound`.

### Algebraic Properties Summary

```markdown
| Transform / Operation     | Morphism / Type                                    | What it Preserves                       | Operations Mapped                         |
|:--------------------------|:---------------------------------------------------|:----------------------------------------|:------------------------------------------|
| `dft` / `idft`            | Linear Isomorphism                                 | Vector addition, scalar multiplication  | Circular convolution -> pointwise product |
| `hilbert`                 | Linear Operator / Filter                           | Inner product projection / geometry     | Frequency phase shift                     |
| `walsh_hadamard`          | Unitary / Symmetric Isomorphism                    | Inner products, norms, vector addition  | Orthogonal parity mappings                |
| `z_transform`             | Discrete Algebraic Isomorphism / Ring Homomorphism | Polynomial structure, sequence scaling  | Discrete convolution -> multiplication    |
| `legendre_fenchel`        | Legendre-Fenchel / Convex Conjugate                | Convexity, tropical semiring geometry   | Infimal convolution -> addition           |
| `gelfand_transform`       | Scalar Character Evaluation / Isomorphism          | Abelian spectrum                        | Abelian convolution -> scalar product     |
| `group_fourier_transform` | Peter-Weyl Algebra Isomorphism                     | Non-abelian group algebra & Plancherel  | Group convolution -> block matrix product |
| `convolve`                | Bilinear Mapping                                   | Vector space linearity                  | Direct tensor / group product keys        |
```
"""  # noqa: E501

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

__all__ = [
    'convolve',
    'deconvolve',
    'dft',
    'diaconis_upper_bound',
    'gelfand_transform',
    'group_fourier_transform',
    'group_power_spectrum',
    'group_spectral_convolve',
    'hilbert',
    'idft',
    'inverse_group_fourier_transform',
    'iwalsh_hadamard',
    'iz_transform',
    'legendre_fenchel',
    'plancherel_energy',
    'plancherel_inner_product',
    'spectral_markov_walk',
    'walsh_hadamard',
    'z_transform',
]
