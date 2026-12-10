# %%
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "algebrax",
# ]
# [tool.uv.sources]
# algebrax = { path = ".." }
# ///

# %% [markdown]
# # Exact NTT, Ring-LWE & Algebraic Signal Models
#
# ## Unifying Spectral Signal Processing, Post-Quantum Cryptography & Lattice Convolutions
# Classical signal processing treats the DFT, DCT, Ring-LWE polynomial multiplication, and Boolean subset
# convolutions as unrelated algorithms. AlgebraX unifies them under **polynomial quotient modules**
# $\mathcal{A} = R[x]/\langle P(x) \rangle$ and **incidence algebras**:
#
# 1. **Bit-Exact Cyclic NTT vs. Float64 FFT Corruption (`ntt`, `intt`, `ntt_convolve`)**:
#    Show why IEEE-754 `float64` FFT silently corrupts 9-digit modular convolution mod $p = 998244353$, while
#    $O(n \log n)$ radix-2 Cooley-Tukey NTT achieves **zero errors** — even over the 64-bit Goldilocks prime
#    $p = 2^{64} - 2^{32} + 1$.
# 2. **Post-Quantum Ring-LWE Negacyclic Multiplication (`negacyclic=True`)**:
#    Implement a toy Ring-LWE public-key encryption & decryption cycle in
#    $\mathbb{F}_{7681}[x]/\langle x^{16} + 1 \rangle$, multiplying polynomials directly via negacyclic NTT
#    without $2n$ zero-padding.
# 3. **Püschel-Moura Algebraic Signal Models & Orthonormal DCT (`AlgebraicSignalModel`, `dct`, `idct`)**:
#    Construct the exact rational Chebyshev $T_4(x) = 8x^4 - 8x^2 + 1$ shift model, verify its Stickelberger
#    companion matrix matches `algebrax.variety.companion_matrix(model.to_affine_variety(), 0)`, and certify
#    Parseval energy conservation under orthonormal `dct` / `idct`.
# 4. **Fast $O(n 2^n)$ Boolean-Lattice Zeta / Möbius & Divisor Convolutions**:
#    Compute subset union (`lattice_join_convolve`), intersection (`lattice_meet_convolve`), subtraction-free
#    Tropical min-plus `fast_zeta_transform`, and exact LCM/GCD convolutions on `divisor_lattice(12)`.

# %%
from __future__ import annotations

import math
from fractions import Fraction

import algebrax as ax
from algebrax.algebra import (
    CommPolynomialAlgebra,
    CommQuotientRing,
    ModularField,
    PolynomialModulusIdeal,
    StandardField,
)
from algebrax.harmonic import (
    AlgebraicSignalModel,
    dct,
    dft,
    fast_mobius_transform,
    fast_zeta_transform,
    idct,
    idft,
    lattice_join_convolve,
    lattice_meet_convolve,
    ntt_convolve,
)
from algebrax.lattice import divisor_lattice
from algebrax.semiring import TropicalSemiring
from algebrax.verification import (
    verify_algebraic_signal_laws,
    verify_boolean_mobius_laws,
    verify_ntt_laws,
)

# %% [markdown]
# ## 1. Why Float64 FFT Fails on 9-Digit Modular Convolution — and Exact NTT Succeeds
#
# Multiplying two polynomials with coefficients near $p = 998244353 \approx 10^9$ produces intermediate sums
# around $n \cdot p^2 \approx 8 \times 10^{18} > 2^{53} \approx 9 \times 10^{15}$, destroying the low bits of
# every IEEE-754 `float64` mantissa. Exact `ntt_convolve` performs every butterfly inside $\mathbb{F}_p$.

# %%
PRIME = 998244353
N = 8

a_big = {0: 912345678, 1: 876543210, 2: 555555555, 3: 444444444}
b_big = {0: 777777777, 1: 666666666, 2: 333333333, 3: 987654321}

# Exact reference via quotient ring F_p[x] / <x^8 - 1>
fp = ModularField(PRIME)
poly_fp = CommPolynomialAlgebra(fp)
cyclic_ring = CommQuotientRing(poly_fp, PolynomialModulusIdeal(poly_fp, {N: 1, 0: PRIME - 1}))
exact_conv = cyclic_ring.mul(a_big, b_big)

# 1a. Attempt via float64 complex DFT + rounding
fa_c = dft(a_big, n=N)
fb_c = dft(b_big, n=N)
fc_c = {k: fa_c[k] * fb_c[k] for k in fa_c.keys() & fb_c.keys()}
fft_rounded = {k: round(v.real) % PRIME for k, v in idft(fc_c, n=N).items() if round(v.real) % PRIME != 0}
fft_errors = sum(1 for i in range(N) if fft_rounded.get(i, 0) != exact_conv.get(i, 0))

# 1b. Bit-exact O(n log n) Number-Theoretic Transform (standalone ntt/intt and ntt_convolve)
omega = ax.harmonic.find_primitive_root_of_unity(PRIME, N)
fa_ntt = ax.harmonic.ntt(a_big, N, PRIME, omega)
fb_ntt = ax.harmonic.ntt(b_big, N, PRIME, omega)
fc_ntt = {k: (fa_ntt[k] * fb_ntt[k]) % PRIME for k in fa_ntt.keys() & fb_ntt.keys()}
ntt_manual = ax.harmonic.intt(fc_ntt, N, PRIME, omega)
ntt_result = ntt_convolve(a_big, b_big, N, PRIME, negacyclic=False)
assert ntt_manual == ntt_result == exact_conv
ntt_errors = sum(1 for i in range(N) if ntt_result.get(i, 0) != exact_conv.get(i, 0))

print(f'Float64 FFT modular errors : {fft_errors}/{N} coefficients corrupted!')
print(f'Exact NTT modular errors   : {ntt_errors}/{N} (bit-exact)')
assert fft_errors > 0
assert ntt_errors == 0
assert all(verify_ntt_laws(a_big, b_big, N, PRIME).values())

# Bonus: 64-bit Goldilocks prime p = 2^64 - 2^32 + 1 (instant deterministic Miller-Rabin)
GOLDILOCKS = (1 << 64) - (1 << 32) + 1
g_laws = verify_ntt_laws({0: 10**18 + 7, 3: 5 * 10**17}, {1: 9 * 10**17 + 3, 2: 42}, 16, GOLDILOCKS)
assert all(g_laws.values())
print(f'64-bit Goldilocks prime NTT verified: {g_laws}')

# %% [markdown]
# ## 2. Post-Quantum Ring-LWE Negacyclic Multiplication in $\mathbb{F}_{7681}[x]/\langle x^{16} + 1 \rangle$
#
# Lattice-based post-quantum cryptosystems (Kyber, Dilithium, NewHope) operate in the cyclotomic ring
# $R_q = \mathbb{F}_q[x] / \langle x^n + 1 \rangle$ where $x^n \equiv -1$. Passing `negacyclic=True` to
# `ntt_convolve` pre-twists by a primitive $2n$-th root $\psi$ ($\psi^2 = \omega$), performing exact
# negacyclic multiplication directly at length $n$ with zero padding.

# %%
Q_LWE = 7681  # Classic Ring-LWE prime: 2*16 = 32 divides 7680
N_LWE = 16
HALF_Q = Q_LWE // 2


def poly_add_mod(p1: dict[int, int], p2: dict[int, int], q: int) -> dict[int, int]:
    out = dict(p1)
    for k, v in p2.items():
        s = (out.get(k, 0) + v) % q
        if s == 0:
            out.pop(k, None)
        else:
            out[k] = s
    return out


def poly_sub_mod(p1: dict[int, int], p2: dict[int, int], q: int) -> dict[int, int]:
    return poly_add_mod(p1, {k: (-v) % q for k, v in p2.items()}, q)


# Key generation: public (a, b = a*s + e) in F_7681[x] / <x^16 + 1>
a_pub = {i: (i * 431 + 109) % Q_LWE for i in range(N_LWE)}
s_secret = {0: 1, 3: Q_LWE - 1, 7: 1, 12: Q_LWE - 1}   # small ternary secret in {-1, 0, +1}
e_key = {1: 1, 5: Q_LWE - 1, 14: 1}                   # small Gaussian-like error

b_pub = poly_add_mod(ntt_convolve(a_pub, s_secret, N_LWE, Q_LWE, negacyclic=True), e_key, Q_LWE)

# Encrypt a 16-bit binary message m in {0, 1}^16 scaled by floor(q / 2)
message_bits = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1]
m_encoded = {i: HALF_Q for i, bit in enumerate(message_bits) if bit == 1}

r_ephem = {0: 1, 4: 1, 9: Q_LWE - 1, 15: 1}
e1 = {2: 1, 8: Q_LWE - 1}
e2 = {0: Q_LWE - 1, 6: 1, 11: 1}

u_ct = poly_add_mod(ntt_convolve(a_pub, r_ephem, N_LWE, Q_LWE, negacyclic=True), e1, Q_LWE)
v_ct = poly_add_mod(
    poly_add_mod(ntt_convolve(b_pub, r_ephem, N_LWE, Q_LWE, negacyclic=True), e2, Q_LWE),
    m_encoded,
    Q_LWE,
)

# Decrypt: compute v - u*s = m*(q/2) + (e*r + e2 - e1*s) and threshold around q/2
noisy = poly_sub_mod(v_ct, ntt_convolve(u_ct, s_secret, N_LWE, Q_LWE, negacyclic=True), Q_LWE)
decoded_bits = [
    1 if (Q_LWE // 4) < noisy.get(i, 0) < (3 * Q_LWE // 4) else 0
    for i in range(N_LWE)
]

print(f'Original message bits : {message_bits}')
print(f'Decoded  message bits : {decoded_bits}')
assert decoded_bits == message_bits
assert all(verify_ntt_laws(a_pub, s_secret, N_LWE, Q_LWE, negacyclic=True).values())

# %% [markdown]
# ## 3. Püschel-Moura Algebraic Signal Models & Orthonormal DCT-II / DCT-III
#
# Defining a Chebyshev signal model $\mathcal{A} = \mathbb{Q}[x]/\langle T_4(x) \rangle$ ($T_4(x) = 8x^4 - 8x^2 + 1$)
# links polynomial shift filtering directly to `algebrax.variety.AffineVariety` via `.to_affine_variety()`, while
# `dct` / `idct` provide the exact orthonormal Type-II / Type-III cosine basis.

# %%
q_field = StandardField(Fraction)
poly_q = CommPolynomialAlgebra(q_field)
cheb4 = AlgebraicSignalModel(poly_q, {4: Fraction(8), 2: Fraction(-8), 0: Fraction(1)})

# Verify exact Stickelberger companion matrix equivalence with AffineVariety
variety = cheb4.to_affine_variety()
stickelberger_mx = ax.variety.companion_matrix(variety, 0)
assert cheb4.shift_matrix() == stickelberger_mx

asp_laws = verify_algebraic_signal_laws(
    cheb4,
    {0: Fraction(1), 2: Fraction(3)},
    {1: Fraction(-2), 3: Fraction(1)},
    {0: Fraction(5), 1: Fraction(-1), 2: Fraction(2), 3: Fraction(4)},
)
assert all(asp_laws.values())
print(f'Chebyshev T_4(x) ASP model laws verified: {asp_laws}')

# Orthonormal DCT-II / DCT-III round-trip & Parseval energy conservation
audio_frame = {0: 1.5, 1: -2.0, 2: 0.25, 3: 0.75, 5: 3.25, 7: -1.0}
dct_spec = dct(audio_frame, n=8)
audio_rec = idct(dct_spec, n=8)
time_energy = sum(v * v for v in audio_frame.values())
freq_energy = sum(v * v for v in dct_spec.values())
assert all(math.isclose(audio_rec.get(i, 0.0), audio_frame.get(i, 0.0), abs_tol=1e-11) for i in range(8))
assert math.isclose(time_energy, freq_energy, abs_tol=1e-11)
print(f'DCT-II Parseval energy: time={time_energy:.6f}, spectral={freq_energy:.6f}')

# %% [markdown]
# ## 4. Fast $O(n 2^n)$ Boolean-Lattice Zeta / Möbius & General Lattice Convolutions
#
# On $2^{[n]}$, Sum-over-Subsets (SOS) turns union/intersection convolutions into $O(n 2^n)$ pointwise products,
# while `FiniteLattice.join_convolve` / `meet_convolve` generalize the same Rota zeta-domain trick to any finite
# lattice (such as LCM and GCD convolutions on `divisor_lattice(12)`).

# %%
f_sets = {0b000: 2, 0b001: 3, 0b010: -1, 0b101: 4}
g_sets = {0b001: 5, 0b011: -2, 0b100: 7, 0b110: 1}

mob_laws = verify_boolean_mobius_laws(f_sets, g_sets, n_bits=3)
assert all(mob_laws.values())
print(f'Boolean-lattice FZT/FMT laws verified: {mob_laws}')

union_conv = lattice_join_convolve(f_sets, g_sets, n_bits=3)
inter_conv = lattice_meet_convolve(f_sets, g_sets, n_bits=3)
print(f'Subset union (join) convolution       : {union_conv}')
print(f'Subset intersection (meet) convolution: {inter_conv}')

# Subtraction-free Tropical min-plus FZT: minimum subset cost over A <= S
trop_costs = {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 9.0}
min_subset_cost = fast_zeta_transform(trop_costs, n_bits=2, direction='down', semiring=TropicalSemiring())
assert min_subset_cost == {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 4.0}
assert fast_mobius_transform(fast_zeta_transform(f_sets, 3), 3) == f_sets

# Exact LCM & GCD convolution on the divisor lattice D_12
d12 = divisor_lattice(12)
lcm_conv = d12.join_convolve({2: 3, 3: 5}, {2: 2, 4: 7})
gcd_conv = d12.meet_convolve({2: 3, 3: 5}, {2: 2, 4: 7})
assert lcm_conv == {2: 6, 4: 21, 6: 10, 12: 35}
assert gcd_conv == {1: 45, 2: 27}
print(f'Divisor lattice D_12 LCM convolution  : {lcm_conv}')
print(f'Divisor lattice D_12 GCD convolution  : {gcd_conv}')
