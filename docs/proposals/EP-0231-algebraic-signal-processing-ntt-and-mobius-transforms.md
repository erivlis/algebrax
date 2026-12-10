---
title: "EP-0231: Algebraic Signal Processing, Exact Finite-Field NTT & Fast Boolean-Lattice Möbius Transforms"
description: "Formalize CommPolynomialAlgebra, PolynomialModulusIdeal, Püschel-Moura signal models (DCT + AffineVariety bridge), exact O(n log n) cyclic and negacyclic NTT over ModularField(p), and O(n 2^n) Boolean-lattice Fast Zeta/Möbius transforms in algebrax.harmonic."
icon: lucide/cpu
status: final
---

# EP-0231: Algebraic Signal Processing, Exact Finite-Field NTT & Fast Boolean-Lattice Möbius Transforms

| Field             | Value                                                                                           |
|:------------------|:------------------------------------------------------------------------------------------------|
| **EP**            | 0231                                                                                            |
| **Title**         | Algebraic Signal Processing, Exact Finite-Field NTT & Fast Boolean-Lattice Möbius Transforms    |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                     |
| **Sponsor**       | Core Maintainers                                                                                |
| **Delegate**      | 🧩 Russell (Signal Algebras), 🔬 Popper (Bit-Exact NTT) & ⚡ Shannon (Fast Zeta/Möbius)         |
| **Status**        | Final                                                                                           |
| **Type**          | Standards Track                                                                                 |
| **Created**       | 2026-11-14                                                                                      |
| **Updated**       | 2026-12-09                                                                                      |
| **Replaces**      | —                                                                                               |
| **Superseded-By** | —                                                                                               |

---

## Abstract

This proposal unifies three exact algebraic transform engines across [`algebrax.algebra`](https://github.com/erivlis/algebrax/tree/main/src/algebrax/algebra) (`ModularField`, `CommPolynomialAlgebra`, `PolynomialModulusIdeal`, `CommQuotientRing`), [`algebrax.variety`](EP-0221-affine-algebraic-varieties-and-stickelberger-solvers.md), [`algebrax.lattice`](https://github.com/erivlis/algebrax/tree/main/src/algebrax/lattice) (building on `FinitePoset` from [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md)), and `algebrax.harmonic` ([`EP-0230`](EP-0230-non-abelian-group-fourier-transforms-and-peter-weyl.md)):

1. **Commutative Univariate Polynomials, General Principal Modulus Ideals & Püschel–Moura Signal Models (`CommPolynomialAlgebra`, `PolynomialModulusIdeal`, `AlgebraicSignalModel`, `dct`, `idct`)**:
   Introduces `CommPolynomialAlgebra` (witnessing `CommRing` over a `CommRing` coefficient carrier so `CommQuotientRing` is type-sound under [`EP-0269`](EP-0269-algebraic-hierarchy-protocol-integrity-and-law-witness-soundness.md)), generalizes `PolynomialTruncationIdeal` ($\langle x^d \rangle$) to arbitrary polynomial moduli $\langle P(x) \rangle \triangleleft k[x]$ (monic over a `CommRing`, or any non-zero $P(x)$ over a `Field`), bridges Püschel–Moura signal models $(\mathcal{A} = k[x]/\langle P(x) \rangle, M_x)$ to [`EP-0221`](EP-0221-affine-algebraic-varieties-and-stickelberger-solvers.md) via `to_affine_variety()`, and provides the orthonormal Type-II/III Discrete Cosine Transform (`dct` / `idct`).
2. **Exact Cyclic & Negacyclic Number-Theoretic Transforms (`find_primitive_root_of_unity`, `ntt`, `intt`, `ntt_convolve`)**:
   Performs bit-exact $O(n \log n)$ radix-2 Cooley–Tukey (with exact general-$n$ fallback) cyclic ($\mathbb{F}_p[x]/\langle x^n - 1 \rangle$) and negacyclic ($\mathbb{F}_p[x]/\langle x^n + 1 \rangle$, via `negacyclic=True`) transforms over `ModularField(p)`, sharing deterministic 64-bit Miller–Rabin primality & Pollard's rho factoring so 64-bit NTT primes run instantaneously without IEEE-754 mantissa overflow.
3. **Fast $O(n 2^n)$ Boolean-Lattice Zeta/Möbius Transforms & Lattice Convolutions (`fast_zeta_transform`, `fast_mobius_transform`, `lattice_join_convolve`, `lattice_meet_convolve`, `FiniteLattice.join_convolve`, `FiniteLattice.meet_convolve`)**:
   Complements the general poset `FinitePoset.zeta_transform` and `FinitePoset.mobius_transform` already shipped in [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md) with $O(n 2^n)$ Yates/SOS bitmask transforms on $2^{[n]}$ (with optional `semiring`/`ring` carriers and `direction='down'|'up'`) plus symmetric join and meet convolutions on both Boolean bitmasks and general `FiniteLattice[T]` instances.

---

## Motivation

1. **`PolynomialTruncationIdeal` & `PolynomialAlgebra` Commutativity Limitations**:
   In `src/algebrax/algebra/_ideals.py`, `PolynomialTruncationIdeal` only accepts an integer `max_degree` (reducing modulo $x^d$), so it cannot represent circular shift models $k[x]/\langle x^N - 1 \rangle$ (DFT), negacyclic models $k[x]/\langle x^N + 1 \rangle$ (Ring-LWE), or Chebyshev boundary models $k[x]/\langle T_N(x) \rangle$ (DCT). Furthermore, `PolynomialAlgebra` inherits non-commutative `MonoidAlgebra` (supporting matrix/quaternion coefficients), so passing it to `CommQuotientRing` rightly raises `TypeError` — requiring a dedicated `CommPolynomialAlgebra` subclass mirroring `CommMonoidAlgebra`.
2. **IEEE-754 Float64 Corruption on Large Integer Convolutions ([`EXP-0010`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) Experiment 3) & 64-Bit Prime Bottleneck**:
   When convolving 9-digit integer polynomials modulo $p = 998244353$, `dft` and `idft` overflow IEEE-754's 53-bit precision ($2^{53} \approx 9 \times 10^{15}$) and corrupt **100% (7/7)** of modular coefficients. An exact `ModularField(p)` NTT achieves **0/7 errors** using pure integer arithmetic. Upgrading `ModularField._is_prime` from $O(\sqrt{p})$ trial division to the deterministic Miller–Rabin already implemented in `algebrax.variety.stickelberger` also enables 64-bit Goldilocks NTT primes ($2^{64} - 2^{32} + 1$) without hanging.
3. **Scaling Beyond Materialized `FinitePoset` for Boolean Subset Lattices**:
   [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md) shipped exact Rota Zeta and Möbius transforms on arbitrary `FinitePoset[T]` instances (with `power_set_lattice` capped at $n \le 10$ due to `frozenset` materialization). Bitmask Yates/SOS transforms (`fast_zeta_transform` / `fast_mobius_transform`) operate directly on integer bitmasks up to $n \le 20$ in $O(n 2^n)$, while `FiniteLattice.join_convolve` / `meet_convolve` unlock exact LCM/GCD convolution on `divisor_lattice(n)` and join convolution on partition lattices.

---

## Rationale

Validated in [**EXP-0010**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/README.md) (Experiments 2, 3, and 5) and hardened by the Grand Council against AlgebraX `v0.20.0` (`EP-0250`–`EP-0269`):

- **🧩 Bertrand Russell (Püschel–Moura Unification, `EP-0269` Protocol Soundness & Zero Duplication)**:
  Preserves strict non-commutative vs. commutative separation (`PolynomialAlgebra` vs. `CommPolynomialAlgebra`), ensuring `CommQuotientRing(CommPolynomialAlgebra(...), PolynomialModulusIdeal(...))` soundly witnesses `CommRing` + `LawCommutative` + `LawAddCommutative` ([`EP-0269`](EP-0269-algebraic-hierarchy-protocol-integrity-and-law-witness-soundness.md)). Deduplicates general poset Zeta/Möbius cleanly against `algebrax.lattice.FinitePoset` ([`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md)) and cleanly documents the monomial-basis companion matrix $M_x$ (whose eigenvalues are the DCT-II cosine nodes $\cos\frac{(2k+1)\pi}{2N}$) vs. the Chebyshev-basis $\{T_k\}$ symmetric shift operator (whose eigenbasis is the orthonormal DCT-II matrix).
- **⚖️ Emmy Noether (Dual Lattice Symmetry & Mode-vs-Type Negacyclic NTT)**:
  Pairs downward subset Zeta/Möbius (`lattice_join_convolve`) with upward superset Zeta/Möbius (`lattice_meet_convolve`) and supports optional `semiring` (on subtraction-free `fast_zeta_transform`, enabling Tropical/Boolean subset transforms) and `ring` (on `fast_mobius_transform` and join/meet convolutions), matching `FinitePoset.zeta_transform(signal, ring=None)`. Uses a clean `negacyclic: bool = False` mode flag on `ntt`/`intt`/`ntt_convolve` rather than duplicating three extra public functions.
- **🔬 Karl Popper (Zero-Drift Bit-Exact NTT & Full Primitivity Verification)**:
  Validates caller-supplied `omega` for true primitivity ($\omega^n \equiv 1 \pmod p$ AND $\omega^{n/q} \not\equiv 1 \pmod p$ for all prime factors $q \mid n$ — preventing silent Vandermonde collapse when $\omega = 1$). Cross-verifies NTT against `CommQuotientRing` and `sympy.discrete.transforms.ntt`, `dct`/`idct` against `scipy.fft.dct`, and Boolean FZT/FMT against `power_set_lattice(range(n))`.
- **⚡ Claude Shannon ($O(n \log n)$ Radix-2 NTT & $O(n 2^n)$ SOS Möbius)**:
  Implements Cooley–Tukey radix-2 butterfly NTT for power-of-2 sizes (with exact general-$n$ fallback for arbitrary $n \mid (p - 1)$), shares deterministic Miller–Rabin & Pollard's rho across `ModularField`, `variety.stickelberger`, and `harmonic._ntt`, and delivers the `14.3x` SOS speedup over naive join convolution.
- **🛡️ The Golem (Memory Caps & Strict Boundary Validation)**:
  Enforces `max_bits: int = 20` on dense $2^{n}$ SOS buffers (preventing accidental OOM), rejects `bool` wherever `int` is expected, rejects out-of-range keys (`k < 0` or `k >= n` / `mask >= 1 << n_bits`), rejects degenerate degree-0 moduli on `AlgebraicSignalModel`, and preserves exact `== 0` / `ring.is_zero` pruning without floating-point coercion.
- **💡 Richard Feynman (The Freshman Test)**:
  *"Why does the Discrete Cosine Transform use cosines instead of complex exponentials? Because at the boundary of an image you reflect the signal instead of wrapping around a circle—so the shift operator obeys the Chebyshev polynomial $T_N(x) = 0$ instead of $x^N - 1 = 0$!"*

---

## Specification

### 1. `CommPolynomialAlgebra`, `PolynomialModulusIdeal`, `AlgebraicSignalModel` & `dct`/`idct`

Placed in `src/algebrax/algebra/_polynomial.py`, `src/algebrax/algebra/_ideals.py`, and `src/algebrax/harmonic/_algebraic.py` (re-exported via `algebrax.algebra` and `algebrax.harmonic`):

```python
from __future__ import annotations

from fractions import Fraction
from typing import Generic, TypeVar

from algebrax.algebra import (
    CommMonoidAlgebra,
    CommQuotientRing,
    CommRing,
    PrincipalIdeal,
)
from algebrax.typing import SparseMatrix, SparseVector

V = TypeVar('V')


class CommPolynomialAlgebra(CommMonoidAlgebra[int, V]):
    r"""Commutative univariate polynomial ring $R[x]$ over a ``CommRing`` $R$.

    Algebraic Signature:
        $\langle R[x], +, \cdot, \emptyset, \{0: 1_R\} \rangle$ (Commutative Ring)
    """

    def __init__(self, coeff_ring: CommRing[V]) -> None: ...


class PolynomialModulusIdeal(PrincipalIdeal[Mapping[int, V]], Generic[V]):
    r"""Principal polynomial ideal $\langle P(x) \rangle \triangleleft R[x]$ reducing modulo a non-zero polynomial $P(x)$.

    Algebraic Signature:
        $\langle P(x) \rangle = \{ Q(x) \cdot P(x) \mid Q(x) \in R[x] \} \triangleleft R[x]$

    Generalizes ``PolynomialTruncationIdeal`` from monomials $x^d$ to arbitrary shift polynomials
    ($x^N - 1$, $x^N + 1$, Chebyshev $T_N(x)$, cyclotomic $\Phi_n(x)$).

    Requires ``coeff_ring`` to be a ``Field`` when $P(x)$ has a general leading coefficient,
    or a ``CommRing`` when the leading coefficient of $P(x)$ is $\pm 1_R$. Rejects empty/zero moduli,
    non-Mapping inputs, bool/non-finite coefficients, and negative/bool degree keys. Canonicalizes all
    coefficients in ``coeff_ring`` and uses ``make_zero_predicate(coeff_ring)`` for exact/tolerant pruning.
    """

    def __init__(self, coeff_ring: CommRing[V], modulus: Mapping[int, V]) -> None: ...
    @property
    def coeff_ring(self) -> CommRing[V]: ...
    @property
    def generator(self) -> dict[int, V]: ...
    @property
    def modulus(self) -> dict[int, V]: ...
    @property
    def degree(self) -> int: ...
    def reduce(self, element: Mapping[int, V]) -> dict[int, V]: ...
    def contains(self, element: Mapping[int, V]) -> bool: ...
    def __contains__(self, element: Mapping[int, V]) -> bool: ...
    def _repr_latex_(self) -> str: ...


class AlgebraicSignalModel(Generic[V]):
    r"""Püschel–Moura Algebraic Signal Model $(\mathcal{A} = k[x]/\langle P(x) \rangle, M_x)$.

    Requires ``deg(modulus) >= 1``. The monomial-basis companion matrix ``shift_matrix()``
    encodes multiplication by $x$ on $\{1, x, \dots, x^{N-1}\}$ (sharing exact eigenvalues
    with the transform nodes, e.g., $\cos\frac{(2k+1)\pi}{2N}$ for $T_N(x)$, whereas the
    orthonormal DCT-II basis diagonalizes the symmetric Chebyshev-basis shift operator).
    """

    def __init__(self, ring: CommPolynomialAlgebra[V], modulus: Mapping[int, V]) -> None:
        self.ring = ring
        self.ideal = PolynomialModulusIdeal(ring.coeff_ring, modulus)
        self.filter_algebra = CommQuotientRing(ring, self.ideal)

    @property
    def dimension(self) -> int: ...

    def shift_matrix(self) -> SparseMatrix[int, V]:
        """Return the Stickelberger shift companion matrix M_x on basis {1, x, ..., x^{N-1}}."""
        ...

    def filter_signal(self, filter_poly: dict[int, V], signal: dict[int, V]) -> dict[int, V]:
        """Apply polynomial filter h(M_x) * s via CommQuotientRing multiplication."""
        return self.filter_algebra.mul(filter_poly, signal)

    def to_affine_variety(self) -> Any:
        """Bridge this 1D signal model into ``algebrax.variety.AffineVariety`` (requires an exact Field)."""
        ...

    def _repr_latex_(self) -> str: ...


def dct(
    signal: SparseVector[int, int | float | Fraction],
    n: int | None = None,
    *,
    tol: float = 1e-12,
) -> dict[int, float]:
    r"""Compute the orthonormal Type-II Discrete Cosine Transform (DCT-II)."""
    ...


def idct(
    spectrum: SparseVector[int, int | float | Fraction],
    n: int | None = None,
    *,
    tol: float = 1e-12,
) -> dict[int, float]:
    r"""Compute the orthonormal Inverse Discrete Cosine Transform (DCT-III)."""
    ...
```

*(Registry governance per [`EP-0255`](EP-0255-unified-algebraic-structure-registry-and-cli.md): `CommPolynomialAlgebra` is registered in `src/algebrax/registry.py` with a verification bridge entry in `src/algebrax/verification/_registry_bridge.py`; `PolynomialModulusIdeal` is added to `EXPLICIT_EXCLUSIONS` under `# Subobjects (Ideals)` in `tests/algebrax/test_registry_invariants.py`.)*

### 2. Shared Number Theory & Exact Cyclic/Negacyclic NTT (`src/algebrax/algebra/_number_theory.py`, `_field.py`, `src/algebrax/harmonic/_ntt.py`)

1. Extract deterministic 64-bit Miller–Rabin `_is_probable_prime` and Pollard's rho `_prime_factorization` from `src/algebrax/variety/stickelberger.py` into shared `src/algebrax/algebra/_number_theory.py`, and upgrade `ModularField._is_prime` (`src/algebrax/algebra/_field.py`) to use it.
2. Add multiplicative unit-group helpers directly on `ModularField` (leveraging [`EP-0265`](EP-0265-total-group-invertibility-and-group-with-zero-protocols.md) `CommGroupWithZero`): `primitive_root() -> int`, `multiplicative_order(a: int) -> int`, and `nth_root_of_unity(n: int) -> int`.
3. Implement exact NTT in `src/algebrax/harmonic/_ntt.py` (re-exported via `algebrax.harmonic`):

```python
def find_primitive_root_of_unity(prime: int, n: int) -> int:
    r"""Find an exact primitive $n$-th root of unity $\omega \in \mathbb{F}_p^\times$ (requires $n \mid (p - 1)$)."""
    ...


def ntt(
    signal: SparseVector[int, int],
    n: int,
    prime: int,
    omega: int | None = None,
    *,
    negacyclic: bool = False,
) -> dict[int, int]:
    r"""Compute the exact Number-Theoretic Transform over $\mathbb{F}_p$.

    - When ``negacyclic=False`` (default): cyclic NTT in $\mathbb{F}_p[x]/\langle x^n - 1 \rangle$
      requiring $n \mid (p - 1)$, $X[k] = \sum_{j=0}^{n-1} x[j]\,\omega^{jk} \bmod p$.
    - When ``negacyclic=True``: negacyclic NTT in $\mathbb{F}_p[x]/\langle x^n + 1 \rangle$
      requiring $2n \mid (p - 1)$ with primitive $2n$-th root $\psi$ ($\psi^2 \equiv \omega \pmod p$),
      pre-twisting $x[j] \mapsto x[j]\psi^j$ prior to cyclic NTT.

    Uses $O(n \log n)$ radix-2 Cooley–Tukey butterflies when $n$ is a power of 2 and exact
    fallback for arbitrary $n \mid (p - 1)$. Validates full primitivity of caller-supplied ``omega``,
    strict key bounds $0 \le k < n$, non-``bool`` ints, and exact ``!= 0`` canonical pruning.
    """
    ...


def intt(
    spectrum: SparseVector[int, int],
    n: int,
    prime: int,
    omega: int | None = None,
    *,
    negacyclic: bool = False,
) -> dict[int, int]:
    r"""Compute the exact Inverse Number-Theoretic Transform (cyclic or negacyclic) over $\mathbb{F}_p$."""
    ...


def ntt_convolve(
    a: SparseVector[int, int],
    b: SparseVector[int, int],
    n: int,
    prime: int = 998244353,
    *,
    negacyclic: bool = False,
) -> dict[int, int]:
    r"""Compute exact convolution in $\mathbb{F}_p[x]/\langle x^n - 1 \rangle$ (or $\langle x^n + 1 \rangle$ when ``negacyclic=True``) via NTT."""
    ...
```

### 3. Fast Boolean-Lattice Zeta / Möbius & General Lattice Convolutions (`src/algebrax/harmonic/_mobius.py`, `src/algebrax/lattice/_finite.py`)

General finite-poset Zeta and Möbius transforms are already provided by `FinitePoset.zeta_transform(signal, ring=None)` and `FinitePoset.mobius_transform(spectrum, ring=None)` (`src/algebrax/lattice/_poset.py`, [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md)). This section adds the $O(n 2^n)$ bitmask SOS engine and symmetric join/meet convolutions:

```python
from typing import Literal

from algebrax.algebra import Ring, Semiring


def fast_zeta_transform(
    signal: SparseVector[int, V],
    n_bits: int,
    *,
    direction: Literal['down', 'up'] = 'down',
    semiring: Semiring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute the $O(n 2^n)$ Fast Zeta Transform on Boolean lattice $2^{[n]}$.

    - ``direction='down'``: $(Z_{\downarrow} f)(S) = \bigoplus_{A \subseteq S} f(A)$ (subset sum).
    - ``direction='up'``: $(Z_{\uparrow} f)(S) = \bigoplus_{A \supseteq S} f(A)$ (superset sum).
    Supports subtraction-free ``Semiring`` carriers (e.g., Tropical, Boolean) as well as rings.
    """
    ...


def fast_mobius_transform(
    zeta_spectrum: SparseVector[int, V],
    n_bits: int,
    *,
    direction: Literal['down', 'up'] = 'down',
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute the $O(n 2^n)$ Fast Möbius Transform inverting ``fast_zeta_transform`` on $2^{[n]}$."""
    ...


def lattice_join_convolve(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    *,
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute subset union (join) convolution $(f *_\vee g)(S) = \sum_{A \cup B = S} f(A)g(B)$ via downward FZT/FMT."""
    ...


def lattice_meet_convolve(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    *,
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute subset intersection (meet) convolution $(f *_\wedge g)(S) = \sum_{A \cap B = S} f(A)g(B)$ via upward FZT/FMT."""
    ...
```

Additionally, on `FiniteLattice[T]` (`src/algebrax/lattice/_finite.py`), add direct $O(|\mathrm{supp}(f)| \cdot |\mathrm{supp}(g)|)$ `join_convolve(f, g, ring=None)` and `meet_convolve(f, g, ring=None)` over the precomputed `_join_idx` / `_meet_idx` tables, enabling exact LCM/GCD convolution on `divisor_lattice(n)` and join/meet convolution on partition lattices without rebuilding $O(|L|^3)$ Möbius tables.

### 4. Verification Oracles, Differential Tests & Benchmarks

- **Axiomatic Oracles (`src/algebrax/verification/_harmonic.py`, re-exported in `algebrax.verification`)**:
  All obey [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) §1.1–1.4 (post-reduction `_require_samples`, exact `==` for exact algebraic laws, strict pruned key equality, `NaN`-safe finite checks for float laws, independent axiom reporting):
  - `verify_ntt_laws(a, b, n, prime: int = 998244353, *, negacyclic: bool = False) -> dict[str, bool]`:
    Checks exact `intt(ntt(a)) == a`, `intt(ntt(b)) == b`, and exact equality of `ntt_convolve(a, b, n, prime, negacyclic=negacyclic)` against `CommQuotientRing(CommPolynomialAlgebra(ModularField(prime)), PolynomialModulusIdeal(..., x^n ∓ 1)).mul(a, b)`.
  - `verify_algebraic_signal_laws(model, filter_a, filter_b, signal, *, tol: float = 1e-9) -> dict[str, bool]`:
    Checks filter commutativity, associativity, and shift-matrix consistency $M_x \cdot s = \mathrm{filter\_signal}(\{1: 1\}, s)$.
  - `verify_boolean_mobius_laws(f, g, n_bits, *, ring: Ring[V] | None = None, tol: float = 1e-9, max_bits: int = 20) -> dict[str, bool]`:
    Distinctly named alongside existing `verify_rota_mobius_inversion` (`src/algebrax/verification/_lattice.py`); requires `n_bits >= 1` and verifies direct downward/upward FZT subset/superset sums, FZT/FMT inversion, and join/meet convolution theorems against direct sums.
- **Differential Oracles (`tests/verifications/differential/test_harmonic.py`)**:
  - `dct`/`idct` vs. `scipy.fft.dct(type=2, norm='ortho')` / `scipy.fft.idct`,
  - `ntt`/`intt`/`ntt_convolve` (cyclic & negacyclic) vs. `sympy.discrete.transforms.ntt` / `sympy.Poly.rem` and naive $O(n^2)$ modular convolution,
  - `fast_zeta_transform`/`fast_mobius_transform` vs. `power_set_lattice(range(n)).zeta_transform`/`.mobius_transform`,
  - `AlgebraicSignalModel.to_affine_variety()` companion matrix vs. `variety.stickelberger.companion_matrix`.
- **Traceability & Benchmarks**:
  - Update `docs/verification.md` Section 2.4 and `EP-0003` Section 2 tree.
  - Add `harmonic-ntt-convolve` and `harmonic-fast-mobius` benchmarks in `benchmarks/test_benchmarks.py`.
  - Keep zero `EP-XXXX`/`EXP-XXXX` strings in `src/` and `docs/guide/`.

---

## Backwards Compatibility

100% backwards compatible with `EP-0230`'s `algebrax.harmonic` package and existing `algebrax.algebra` / `algebrax.lattice` modules. `CommPolynomialAlgebra` and `PolynomialModulusIdeal` are additive exports in `algebrax.algebra`; `ModularField` primality upgrade strictly accelerates large primes without changing behavior; `FiniteLattice.join_convolve` / `meet_convolve` are additive methods.

---

## How to Teach This / Documentation Plan

- **User Guides**:
  - Expand `docs/guide/harmonic/spectral.md` with Püschel–Moura polynomial signal models (monomial vs. Chebyshev basis), exact cyclic & negacyclic NTT vs. floating-point FFT, and Boolean-lattice FZT/FMT.
  - Cross-link `CommPolynomialAlgebra` / `PolynomialModulusIdeal` in `docs/guide/algebra/polynomials_and_quotients.md` and Boolean FZT/FMT vs. `FinitePoset.zeta_transform` in `docs/guide/algebra/lattices_and_order.md`.
- **Recipe**: Add `recipes/exact_ntt_and_algebraic_signal_models.py` (and synced `.ipynb`) including a Ring-LWE negacyclic polynomial multiplication walkthrough.

---

## Reference Implementation

Prototyped and verified in [`references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0010-generalized-harmonic-analysis/sources/prototype_harmonic_analysis.py) (Experiments 2, 3, and 5; upgraded in production from $O(n^2)$ NTT to $O(n \log n)$ radix-2 Cooley–Tukey and integrated with `EP-0260` `algebrax.lattice`).

---

## Rejected Ideas

1. **Using Float64 `dft` with Rounding for `ModularField(p)` Convolution**:
   - *Rejected*: Empirically falsified in `EXP-0010` Experiment 3 (7/7 coefficients corrupted at $p = 998244353$ due to 53-bit float64 overflow).
2. **Passing Non-Commutative `PolynomialAlgebra` Directly to `CommQuotientRing`**:
   - *Rejected*: `PolynomialAlgebra` accepts arbitrary `Semiring` coefficients (including non-commutative rings), so `CommQuotientRing` correctly rejects it with `TypeError`. Introducing `CommPolynomialAlgebra` preserves `EP-0269` protocol soundness.
3. **Duplicating `poset_zeta_transform` / `poset_mobius_transform` in `algebrax.harmonic`**:
   - *Rejected*: General finite-poset Zeta and Möbius transforms already shipped in `FinitePoset` (`src/algebrax/lattice/_poset.py`, `EP-0260`). Keeping general posets on `FinitePoset` and fast $O(n 2^n)$ bitmask SOS in `algebrax.harmonic` preserves Russell's zero-duplication invariant.
4. **Full Multivariate Variety Fourier Transform & `dst`/`idst` in EP-0231**:
   - *Rejected / Narrowed*: Simultaneous joint diagonalization of $d$ commuting companion matrices over $\mathbb{C}$ (handling multiplicities and coordinate clustering) warrants its own dedicated proposal; `AlgebraicSignalModel.to_affine_variety()` provides the clean bridge into `algebrax.variety` (`EP-0221`) instead. `dst`/`idst` is omitted from this proposal to avoid DST-I through DST-IV convention bloat.

---

## Open Questions

- [ ] Adding multi-prime Chinese Remainder Theorem (`crt_ntt_convolve`) for arbitrary-precision $\mathbb{Z}[x]$ multiplication beyond a single NTT prime.
- [ ] Adding $O(n^2 2^n)$ ranked subset convolution $(f *_{\text{sub}} g)(S) = \sum_{A \sqcup B = S} f(A)g(B)$ on top of `fast_zeta_transform` / `fast_mobius_transform`.
- [ ] Optional $O(n \log n)$ Makhoul FFT-backed `dct`/`idct` acceleration for large $N$.

---

## Change Log

* **2026-11-14:**
  * Initial Draft authored for Phase 10 from `EXP-0010`.
* **2026-11-26:**
  * Aligned with Phase 8.5 (`EP-0250`–`EP-0254`): switched private `algebra._*` imports to public `algebrax.algebra`, aligned `CommQuotientRing` and primality-checked `ModularField`/`GaloisField`, updated verification path to `src/algebrax/verification/`, and fixed user guide path to `docs/guide/transforms/spectral.md`.
* **2026-12-08:**
  * Incorporated Grand Council v0.20.0 pre-implementation audit revisions: added `CommPolynomialAlgebra` (resolving blocking `CommQuotientRing(PolynomialAlgebra)` `TypeError`), `PolynomialModulusIdeal.__contains__` & `EP-0255` registry/exclusion updates, `AlgebraicSignalModel.to_affine_variety()` bridge (replacing multivariate Variety FT) and narrowed out `dst`/`idst`; added `negacyclic: bool = False` NTT mode, $O(n \log n)$ radix-2 Cooley–Tukey, full `omega` primitivity validation, shared Miller–Rabin/Pollard's rho (`ModularField` 64-bit prime fix + unit-group helpers); deduplicated general poset transforms against `EP-0260` `algebrax.lattice.FinitePoset`, added `direction`/`semiring`/`ring`/`max_bits` + `lattice_meet_convolve` + `FiniteLattice.{join,meet}_convolve`; targeted `algebrax.harmonic` and added `EP-0003`/`EP-0268` verification & differential oracle deliverables.
* **2026-12-09:**
  * Implemented full specification (`algebra._number_theory`, `ModularField` 64-bit Miller–Rabin & unit-group helpers, `CommPolynomialAlgebra`, `PolynomialModulusIdeal`, `algebrax.harmonic` `_algebraic`/`_ntt`/`_mobius`, `FiniteLattice.{join,meet}_convolve`, `verification._harmonic` oracles, registry/bridge updates, unit + `scipy.fft`/`sympy.discrete`/`FinitePoset`/`variety.companion_matrix` differential suites, benchmarks, User Guides, and `recipes/exact_ntt_and_algebraic_signal_models.{py,ipynb}`); transitioned status to **Final**.

