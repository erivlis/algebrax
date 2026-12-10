---
title: Harmonic Analysis & Spectral Transforms
description: Classical discrete transforms (DFT, DCT, WHT, Hilbert, Z-Transform, Fenchel-Legendre), Non-Abelian Group Fourier Transforms (Peter-Weyl), Püschel-Moura algebraic signal models, exact finite-field NTT (cyclic & negacyclic), and fast Boolean-lattice Zeta/Möbius transforms.
---

# Harmonic Analysis & Spectral Transforms (`algebrax.harmonic`)

The `harmonic` namespace unifies classical discrete spectral transforms, non-Abelian harmonic analysis over finite groups, polynomial algebraic signal processing, exact finite-field number-theoretic transforms, and fast Boolean-lattice Möbius transforms:

### Classical Spectral & Integral Transforms

* **`dft` & `idft`**: Discrete Fourier Transform and inverse for cyclic frequency spectra.
* **`dct` & `idct`**: Orthonormal Type-II / Type-III Discrete Cosine Transforms over unboxed sparse vectors.
* **`walsh_hadamard` & `iwalsh_hadamard`**: Orthogonal Walsh–Hadamard dyadic spectral decomposition and inverse over $\mathbb{Z}_2^n$.
* **`hilbert`**: Hilbert transform for analytical signal envelope extraction.
* **`z_transform` & `iz_transform`**: Complex frequency $Z$-plane transfer function evaluation and contour inversion.
* **`convolve` & `deconvolve`**: Generalized multi-dimensional spatial convolution and exact spectral deconvolution over arbitrary semirings.
* **`gelfand_transform`**: Generalized 1D character transform over Abelian monoid algebras.
* **`legendre_fenchel`**: Convex dual conjugate transformation (tropical Fourier transform).

### Non-Abelian Group Fourier Transforms & Peter–Weyl Duality

* **`group_fourier_transform` & `inverse_group_fourier_transform`**: Matrix-valued Fourier transform $\hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\,\rho_\lambda(g)$ and exact Peter–Weyl inversion over any finite group $G$.
* **`group_spectral_convolve`**: Non-commutative group convolution via block-matrix multiplication $\widehat{f * h}(\rho_\lambda) = \hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$.
* **`plancherel_inner_product` & `plancherel_energy`**: $O(\mathrm{nnz})$ spectral Plancherel isometry over unitary irreducible representations.
* **`group_power_spectrum`**: Left- and right-translation-invariant Frobenius power spectrum $\lambda \mapsto \|\hat{f}(\rho_\lambda)\|_F^2$.
* **`spectral_markov_walk` & `diaconis_upper_bound`**: Exact $k$-step random-walk distributions $P^{*k}$ on finite groups and the Diaconis–Shahshahani Total Variation upper bound.

### Algebraic Signal Processing, Exact NTT & Fast Boolean-Lattice Möbius

* **`AlgebraicSignalModel`**: Püschel–Moura polynomial signal model $(\mathcal{A} = R[x]/\langle P(x) \rangle, M_x)$ unifying cyclic, negacyclic, and Chebyshev shift operators with a `.to_affine_variety()` bridge into `algebrax.variety`.
* **`find_primitive_root_of_unity`, `ntt`, `intt`, `ntt_convolve`**: Bit-exact $O(n \log n)$ radix-2 Cooley–Tukey (with exact general-$n$ fallback) cyclic ($\langle x^n - 1 \rangle$) and negacyclic ($\langle x^n + 1 \rangle$, Ring-LWE) Number-Theoretic Transforms over prime finite fields $\mathbb{F}_p$ (including 64-bit Goldilocks primes).
* **`fast_zeta_transform`, `fast_mobius_transform`, `lattice_join_convolve`, `lattice_meet_convolve`**: $O(n 2^n)$ Sum-over-Subsets (SOS) downward/upward Zeta & Möbius transforms and union/intersection convolutions on the Boolean lattice $2^{[n]}$.

---

## 1. Non-Abelian Group Fourier Transforms & Peter–Weyl Duality

Over an Abelian group like $C_n$, every irreducible representation is 1-dimensional (a scalar character $g \mapsto e^{2\pi i k g / n}$), so the scalar `gelfand_transform` is invertible. Over a **non-Abelian** group such as $S_3$, $D_8$ (`dihedral_group(4)`), or $Q_8$ (`quaternion_group()`), scalar characters $\chi_\lambda(g) = \operatorname{Tr}(\rho_\lambda(g))$ are constant on conjugacy classes and **cannot distinguish** non-central signals. For example, the two transpositions $(1, 0, 2)$ and $(0, 2, 1)$ in $S_3$ lie in the same conjugacy class, so every scalar character projects them to the exact same number—yet their $2 \times 2$ matrix blocks $\hat{f}(\rho_{\mathrm{std}}) \in M_2(\mathbb{C})$ differ and invert losslessly via Peter–Weyl:

$$\hat{f}(\rho_\lambda) = \sum_{g \in G} f(g)\,\rho_\lambda(g), \qquad f(g) = \frac{1}{|G|} \sum_{\lambda \in \widehat{G}} d_\lambda \operatorname{Tr}\!\left(\hat{f}(\rho_\lambda)\,\rho_\lambda(g^{-1})\right)$$

**Why $+\rho_\lambda(g)$ (not $\rho_\lambda(g^{-1})$)?** Summing with $\rho_\lambda(g)$ turns non-commutative group convolution directly into left-to-right block-matrix multiplication:

$$\widehat{f * h}(\rho_\lambda) = \sum_{u, v \in G} f(u) h(v)\,\rho_\lambda(uv) = \left(\sum_{u \in G} f(u)\,\rho_\lambda(u)\right)\left(\sum_{v \in G} h(v)\,\rho_\lambda(v)\right) = \hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$$

!!! note "Weyl's Unitarian Trick & Sign Conventions"
    - **Why `symmetric_standard_rep(3)` requires unitarization**: In its default integer basis, `symmetric_standard_rep(3)` acts on the hyperplane $\sum x_i = 0$ using oblique coordinates, so its matrices satisfy $\rho(g)^\dagger \rho(g) \ne I_2$. Peter–Weyl inversion still holds for any invertible irrep using exact $\rho_\lambda(g^{-1})$, whereas **Plancherel isometry** and **`diaconis_upper_bound`** require **unitary** irreps ($\rho(g)^\dagger \rho(g) = I$). Use `algebrax.rep.unitarize_representation(rep, group)` to construct an exact unitary equivalent via Hermitian Gram averaging $H = \frac{1}{|G|}\sum_g \rho(g)^\dagger \rho(g) = L L^\dagger$. By contrast, `dihedral_rep(n, k)` (for $D_{2n}$) and `quaternion_rep()` (for $Q_8$) are already unitary out of the box.
    - **Abelian specialization ($C_n$ vs `dft`)**: `algebrax.rep.cyclic_rep(n, k)` evaluates $g \mapsto e^{+2\pi i k g / n}$, whereas `dft` uses the standard negative exponent $e^{-2\pi i k g / n}$. Over $C_n$, the `group_fourier_transform` spectrum at frequency $k$ matches `dft` at frequency $(-k) \bmod n$.

<!-- name: test_non_abelian_group_fourier_guide -->

```python linenums="1"
import math
import algebrax as ax
from algebrax.group import symmetric_group
from algebrax.rep import (
    symmetric_sign_rep,
    symmetric_standard_rep,
    trivial_rep,
    unitarize_representation,
)

s3 = symmetric_group(3)
irreps = {
    'triv': trivial_rep(s3),
    'sign': symmetric_sign_rep(3),
    'std': unitarize_representation(symmetric_standard_rep(3), s3),
}
non_trivial = {'sign': irreps['sign'], 'std': irreps['std']}

# 1. Why scalar characters fail on S_3: distinct transpositions collide under gelfand_transform
chars = {lam: (lambda g, r=rho: complex(r.trace(g))) for lam, rho in irreps.items()}
sig_t1 = {(1, 0, 2): 1.0}
sig_t2 = {(0, 2, 1): 1.0}
assert ax.harmonic.gelfand_transform(sig_t1, chars) == ax.harmonic.gelfand_transform(sig_t2, chars)
assert ax.harmonic.group_fourier_transform(sig_t1, irreps)['std'] != ax.harmonic.group_fourier_transform(sig_t2, irreps)['std']

# 2. Exact Peter-Weyl inversion and Plancherel isometry on a non-central signal
signal = {(0, 1, 2): 1.5, (1, 0, 2): -0.5, (1, 2, 0): 2.0}
spectrum = ax.harmonic.group_fourier_transform(signal, irreps)
recovered = ax.harmonic.inverse_group_fourier_transform(spectrum, s3, irreps)
assert all(abs(recovered.get(g, 0.0) - signal.get(g, 0.0)) < 1e-12 for g in s3.elements)

spatial_energy = sum(abs(v) ** 2 for v in signal.values())
spectral_energy = ax.harmonic.plancherel_energy(spectrum, s3.order, irreps)
assert math.isclose(spatial_energy, spectral_energy, abs_tol=1e-12)

# 3. Bi-translation-invariant Frobenius power spectrum
ps = ax.harmonic.group_power_spectrum(spectrum)
shifted = {s3.mul((1, 2, 0), g): v for g, v in signal.items()}
ps_shifted = ax.harmonic.group_power_spectrum(ax.harmonic.group_fourier_transform(shifted, irreps))
assert all(math.isclose(ps[k], ps_shifted[k], abs_tol=1e-11) for k in irreps)

# 4. Diaconis-Shahshahani random transposition card shuffle on S_3
p_shuffle = {
    s3.identity: 1.0 / 3.0,
    (1, 0, 2): 2.0 / 9.0,
    (2, 1, 0): 2.0 / 9.0,
    (0, 2, 1): 2.0 / 9.0,
}
dist_5 = ax.harmonic.spectral_markov_walk(p_shuffle, 5, s3, irreps)
tv_5 = 0.5 * sum(abs(dist_5.get(g, 0.0) - 1.0 / 6.0) for g in s3.elements)
bound_5 = ax.harmonic.diaconis_upper_bound(p_shuffle, 5, s3.order, non_trivial)
assert tv_5 <= bound_5 + 1e-12
```

---

## 2. Algebraic Signal Processing & Orthonormal DCT (`AlgebraicSignalModel`, `dct`, `idct`)

Under the Püschel–Moura **Algebraic Signal Processing (ASP)** framework, every linear 1D signal model is a polynomial quotient module $\mathcal{A} = R[x]/\langle P(x) \rangle$ equipped with its Stickelberger shift companion matrix $M_x$:

- **Cyclic DFT**: $P(x) = x^N - 1$ (periodic boundary shift)
- **Negacyclic / Ring-LWE**: $P(x) = x^N + 1$ (skew-periodic wrap with sign flip)
- **Symmetric Chebyshev / DCT-II**: $P(x) = T_N(x)$ (whose roots $\cos\frac{(2k+1)\pi}{2N}$ are the exact DCT-II spectral nodes)

!!! note "Monomial Basis vs. Chebyshev Basis"
    `AlgebraicSignalModel.shift_matrix()` encodes multiplication by $x$ in the **monomial basis** $\{1, x, \dots, x^{N-1}\}$, matching `algebrax.variety.companion_matrix(model.to_affine_variety(), 0)` identically over any `Field` carrier. Its eigenvalues are the exact roots of $P(x)$, whereas the orthonormal `dct` / `idct` basis diagonalizes the symmetric Chebyshev-basis $\{T_k\}$ shift operator.

<!-- name: test_algebraic_signal_model_and_dct -->

```python linenums="1"
import math
from fractions import Fraction
import algebrax as ax
from algebrax.algebra import CommPolynomialAlgebra, StandardField
from algebrax.verification import verify_algebraic_signal_laws

# 1. Exact rational Chebyshev T_4(x) = 8x^4 - 8x^2 + 1 signal model
q_field = StandardField(Fraction)
poly_q = CommPolynomialAlgebra(q_field)
model = ax.harmonic.AlgebraicSignalModel(poly_q, {4: Fraction(8), 2: Fraction(-8), 0: Fraction(1)})

assert model.dimension == 4
assert model.shift_matrix() == ax.variety.companion_matrix(model.to_affine_variety(), 0)
assert all(
    verify_algebraic_signal_laws(
        model,
        {0: Fraction(1), 2: Fraction(3)},
        {1: Fraction(-2), 3: Fraction(1)},
        {0: Fraction(5), 1: Fraction(-1), 2: Fraction(2), 3: Fraction(4)},
    ).values()
)

# 2. Orthonormal DCT-II / DCT-III with Parseval energy conservation
sig = {0: 1.5, 1: -2.0, 3: 0.75, 5: 3.25, 7: -1.0}
spec = ax.harmonic.dct(sig, n=8)
rec = ax.harmonic.idct(spec, n=8)
assert all(math.isclose(rec.get(i, 0.0), sig.get(i, 0.0), abs_tol=1e-11) for i in range(8))
assert math.isclose(sum(v * v for v in sig.values()), sum(v * v for v in spec.values()), abs_tol=1e-11)
```

---

## 3. Exact Finite-Field Number-Theoretic Transforms (`ntt`, `intt`, `ntt_convolve`)

IEEE-754 `float64` has only 53 bits of significand precision, so multiplying 9-digit modular polynomials mod $p = 998244353$ via complex FFT + rounding overflows and corrupts coefficients. The **Number-Theoretic Transform (NTT)** replaces $e^{-2\pi i / n} \in \mathbb{C}$ with an exact primitive $n$-th root of unity $\omega \in \mathbb{F}_p^\times$ (found automatically via `find_primitive_root_of_unity`), achieving **bit-exact** $O(n \log n)$ radix-2 Cooley–Tukey convolution (with exact fallback for arbitrary $n \mid (p - 1)$):

- **Cyclic mode (`negacyclic=False`)**: multiplies in $\mathbb{F}_p[x] / \langle x^n - 1 \rangle$ (requires $n \mid (p - 1)$).
- **Negacyclic mode (`negacyclic=True`)**: pre-twists by a primitive $2n$-th root $\psi$ ($\psi^2 \equiv \omega \pmod p$) to multiply directly in the Ring-LWE / Kyber / Dilithium ring $\mathbb{F}_p[x] / \langle x^n + 1 \rangle$ without zero-padding to $2n$ (requires $2n \mid (p - 1)$).

<!-- name: test_exact_ntt_cyclic_and_negacyclic -->

```python linenums="1"
import algebrax as ax
from algebrax.verification import verify_ntt_laws

# 1. Zero-drift 9-digit modular convolution mod 998244353
p = 998244353
a = {0: 912345678, 1: 876543210, 2: 555555555, 3: 444444444}
b = {0: 777777777, 1: 666666666, 2: 333333333, 3: 987654321}
assert all(verify_ntt_laws(a, b, n=8, prime=p, negacyclic=False).values())

# 2. Negacyclic Ring-LWE polynomial multiplication in F_7681[x] / <x^16 + 1>
assert all(verify_ntt_laws({0: 120, 15: 7}, {1: 3}, n=16, prime=7681, negacyclic=True).values())
# x^15 * x = x^16 === -1 === 7680 (mod 7681)
assert ax.harmonic.ntt_convolve({15: 1}, {1: 1}, n=16, prime=7681, negacyclic=True) == {0: 7680}
```

---

## 4. Fast $O(n 2^n)$ Boolean-Lattice Zeta / Möbius Transforms

On the Boolean power-set lattice $2^{[n]}$ indexed by integer bitmasks $0 \dots 2^n - 1$, `fast_zeta_transform` and `fast_mobius_transform` execute Yates / Sum-over-Subsets (SOS) sweeps in $O(n 2^n)$ time instead of materializing a $2^n \times 2^n$ incidence matrix:

- **`direction='down'`**: Subset sum $(Z_\downarrow f)(S) = \bigoplus_{A \subseteq S} f(A)$ and union convolution `lattice_join_convolve` $(f *_\vee g)(S) = \sum_{A \cup B = S} f(A)g(B)$.
- **`direction='up'`**: Superset sum $(Z_\uparrow f)(S) = \bigoplus_{A \supseteq S} f(A)$ and intersection convolution `lattice_meet_convolve` $(f *_\wedge g)(S) = \sum_{A \cap B = S} f(A)g(B)$.
- `fast_zeta_transform` accepts subtraction-free `Semiring` carriers (e.g., `TropicalSemiring`, `BooleanSemiring`), while `fast_mobius_transform` and join/meet convolutions accept Python arithmetic or any `Ring[V]`. For general non-Boolean finite posets and lattices (such as divisor or partition lattices), see [`FinitePoset.zeta_transform` & `FiniteLattice.join_convolve`](../algebra/lattices_and_order.md).

<!-- name: test_fast_boolean_mobius_transforms -->

```python linenums="1"
import algebrax as ax
from algebrax.semiring import TropicalSemiring
from algebrax.verification import verify_boolean_mobius_laws

f = {0b000: 2, 0b001: 3, 0b010: -1, 0b101: 4}
g = {0b001: 5, 0b011: -2, 0b100: 7, 0b110: 1}
assert all(verify_boolean_mobius_laws(f, g, n_bits=3).values())

# Subtraction-free Tropical min-plus downward zeta transform: min_{A <= S} cost(A)
trop_z = ax.harmonic.fast_zeta_transform(
    {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 9.0},
    n_bits=2,
    direction='down',
    semiring=TropicalSemiring(),
)
assert trop_z == {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 4.0}
```

---

## 5. Walsh-Hadamard Transform (Boolean Hypercube Parity)

The **Walsh-Hadamard Transform (WHT)** computes orthogonal hypercube transformations over $\mathbb{Z}_2^n$ using bitwise AND parity (inner product over $\mathbb{F}_2^n$).

It maps a discrete signal $x[m]$ to frequency Walsh coefficients:

$$X[k] = \sum_{m=0}^{N-1} x[m] \cdot (-1)^{\text{popcount}(k \,\&\, m)}$$

where $\text{popcount}(k \,\&\, m)$ is the parity of the bitwise AND `(k & m).bit_count()`.

<!-- name: test_walsh_hadamard_transform -->

```python linenums="1"
import algebrax as ax

# Signal on 2-bit hypercube (Z_2^2)
f = {0: 1.0, 1: 2.0, 2: 3.0, 3: 4.0}
wht = ax.harmonic.walsh_hadamard(f, n=4)

print('Walsh-Hadamard Spectrum:', wht)
# Output: {0: 10.0, 1: -2.0, 2: -4.0}

# Dual Self-Inverse Property: WHT(WHT(f)) / N = f
reconstructed = {k: v / 4.0 for k, v in ax.harmonic.walsh_hadamard(wht, n=4).items()}
print('Reconstructed Signal:   ', reconstructed)
# Output: {0: 1.0, 1: 2.0, 2: 3.0, 3: 4.0}
```

---

## 6. Morphological Operations (Tropical & Arctic Semirings)

By swapping the underlying algebraic semiring, `convolve` performs non-linear **Mathematical Morphology**:

- **Morphological Dilation** (Max-Plus / Arctic Semiring $(\max, +)$): Computes max-pooling over the kernel footprint.
- **Morphological Erosion** (Min-Plus / Tropical Semiring $(\min, +)$): Computes min-pooling over the kernel footprint.

<!-- name: test_image_convolution_morphology -->

```python linenums="1"
import algebrax as ax


def add_2d(p1: tuple[int, int], p2: tuple[int, int]) -> tuple[int, int]:
    return (p1[0] + p2[0], p1[1] + p2[1])


image = {(3, 3): 1.0, (3, 4): 1.0, (4, 3): 1.0, (4, 4): 1.0}

# 3x3 Cross Footprint Kernel
cross_kernel = {
    (-1, 0): 0.0,
    (0, -1): 0.0,
    (0, 0): 0.0,
    (0, 1): 0.0,
    (1, 0): 0.0,
}

# Morphological Dilation
dilated = ax.harmonic.convolve(
    image,
    cross_kernel,
    key_op=add_2d,
    semiring=ax.semiring.ArcticSemiring(),
)

print(f'Dilated image contains {len(dilated)} non-zero pixels (expanded footprint).')
assert len(dilated) == 12
```

---

## 7. Fenchel-Legendre Transform (Tropical Fourier)

The "Fourier Transform" for the Min-Plus semiring. It analyzes the "slope content" of a signal.

<!-- name: test_fenchel_transform -->

```python linenums="1"
import algebrax as ax


# A convex signal (like a potential well)
signal = {0: 0, 1: 1, 2: 4, 3: 9}  # f(x) = x^2

# Analyze slope at s=2
# f*(s) = sup(s*x - f(x))
# at s=2: max(2*0-0, 2*1-1, 2*2-4, 2*3-9) = max(0, 1, 0, -3) = 1
val = ax.harmonic.legendre_fenchel(signal, slope=2)
print(f'Convex Conjugate at slope 2: {val}')
```

---

## Boundary Preconditions

- **`dft`, `idft`, `dct`, `idct`, `hilbert`, `deconvolve`**:
  - Explicit transform sizes `n` must be strictly positive integers (`n <= 0` or `bool` raises `ValueError`/`TypeError`). `dct` / `idct` enforce an overridable `max_n=100_000` cap, require finite real values and `tol >= 0`, and require passing explicit `n` to both `dct` and `idct` for lossless sparse round-trips (pruned trailing zeros otherwise shorten inferred `n`).
  - Input signal/spectrum keys must be non-negative integers (`< 0`, `>= n`, `bool`, or non-`int` keys raise `ValueError`/`TypeError`).
- **`ntt`, `intt`, `ntt_convolve`**:
  - `prime` must be an `int` prime (deterministic 13-base Miller–Rabin via `ModularField`); cyclic mode requires $n \mid (p - 1)$ and negacyclic mode requires $2n \mid (p - 1)$, with an overridable `max_n=2**20` cap.
  - Signal/spectrum keys must be non-`bool` integers in `[0, n)` and values must be non-`bool` integers (reduced modulo `prime`).
  - Explicitly supplied `omega` (reduced modulo `prime`) is validated as a true **primitive** $n$-th (or $2n$-th when `negacyclic=True`) root of unity modulo `prime`; non-primitive roots raise `ValueError`.
- **`fast_zeta_transform`, `fast_mobius_transform`, `lattice_join_convolve`, `lattice_meet_convolve`**:
  - `n_bits` is capped at `max_bits=20` by default to prevent accidental memory allocation of $2^n$ dense states; pass a larger `max_bits` explicitly to override.
  - All bitmask keys must be non-`bool` integers in `[0, 2**n_bits)`, and `bool` values require passing `semiring=BooleanSemiring()` explicitly.
- **`group_fourier_transform`, `inverse_group_fourier_transform`, `group_spectral_convolve`**:
  - `irreps` must be a non-empty mapping; all scalars and matrix entries must be finite numeric values (`bool`/non-numeric raises `TypeError`; `NaN`/`Inf` raises `ValueError`).
  - When passing a raw `Sequence[G]` rather than a `FiniteGroup[G]` to inversion or convolution, duplicate elements are rejected and an explicit `inv_fn` is required (inversion never silently approximates $\rho(g^{-1})$ by $\rho(g)^\dagger$).
- **`spectral_markov_walk`, `diaconis_upper_bound`**:
  - `steps` must be a non-negative integer (`bool` raises `TypeError`; negative integers raise `ValueError`); `steps=0` explicitly sets each Fourier block to $I_{d_\lambda}$.
  - `diaconis_upper_bound` validates that `step_distribution` is a valid non-negative probability distribution summing to $1$ within tolerance and verifies Burnside completeness $\sum_{\lambda \ne \mathrm{triv}} d_\lambda^2 = |G| - 1$ over `non_trivial_irreps`.

---

## Related Recipes & Applications

* [Exact NTT, Ring-LWE & Algebraic Signal Models](../../recipes.md#exact-ntt-ring-lwe-algebraic-signal-models) — Bit-exact cyclic & negacyclic Ring-LWE polynomial multiplication, Püschel–Moura Chebyshev models, and Boolean-lattice subset convolution.
* [Non-Abelian Card Shuffling & Peter–Weyl Harmonic Analysis](../../recipes.md#non-abelian-card-shuffling-peterweyl-harmonic-analysis) — Weyl unitarization, non-commutative convolution, and Diaconis mixing times on $S_3$.
* [Optical Holography Simulation](../../recipes.md#optical-holography-simulation-wavefront-reconstruction) — Diffraction via `dft` & `idft`.
* [Telecommunications & Fractal Networks](../../recipes.md#telecommunications-fractal-dynamics) — Orthogonal multiplexing via `walsh_hadamard`.
* [Vibration Structural Analysis](../../recipes.md#vibration-structural-analysis) — Fatigue envelope detection via `hilbert`.
* [Quantum Convex Optimization](../../recipes.md#quantum-spin-chain-convex-optimization) — Dual loss evaluation via `legendre_fenchel`.
* [Discrete Calculus & Spectral Graph Theory](../analysis/discrete_calculus.md) — Graph Laplacians, Fiedler vectors, Ramanujan expander verification (`is_ramanujan_graph`), and Hecke walk operators (`hecke_graph_operator`).
