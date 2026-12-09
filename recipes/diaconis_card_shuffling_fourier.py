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
# # Non-Abelian Card Shuffling & Peter-Weyl Harmonic Analysis on $S_3$
#
# ## Weyl Unitarization, Block-Matrix Fourier Transforms & Diaconis-Shahshahani Mixing Bounds
# Classical discrete Fourier analysis decomposes periodic signals over cyclic (Abelian) groups into scalar
# frequencies. When states live on a **non-Abelian** symmetry group—such as deck permutations $S_n$, molecular
# point groups $D_{2n}$, or orientation lattices—scalar characters collapse distinct non-central signals.
# Non-Abelian harmonic analysis replaces scalar frequencies with **matrix-valued Fourier blocks** over the
# unitary dual $\widehat{G}$:
#
# 1. **Weyl's Unitarian Trick (`unitarize_representation`, `verify_peter_weyl_laws`)**: Converts the non-unitary
#    2D standard representation of $S_3$ into a unitary irreducible representation via Hermitian Gram averaging and
#    Cholesky factorization, certifying all eight Peter-Weyl and Plancherel duality laws.
# 2. **Non-Commutative Convolution & Power Spectra (`group_fourier_transform`, `group_spectral_convolve`,
#    `group_power_spectrum`)**: Demonstrates non-commutative signal composition $f * h \ne h * f$ via block-matrix
#    multiplication $\hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda)$ and verifies bi-translation invariance of the
#    Frobenius power spectrum.
# 3. **Diaconis-Shahshahani Mixing Times (`spectral_markov_walk`, `diaconis_upper_bound`)**: Computes exact
#    $k$-step shuffle distributions $P^{*k}$ on a 3-card deck and contrasts a bipartite parity-trapped shuffle
#    against the classic Diaconis-Shahshahani random transposition walk ($P(e)=1/3$, $P(\tau)=2/9$), verifying
#    $\|P^{*k} - U\|_{\mathrm{TV}} \le \frac{1}{2}\sqrt{\sum_{\lambda \ne \mathrm{triv}}
#    d_\lambda \|\hat{P}(\rho_\lambda)^k\|_F^2}$ at every step.

# %%
from __future__ import annotations

import math

import algebrax as ax
from algebrax.group import symmetric_group
from algebrax.harmonic import (
    diaconis_upper_bound,
    group_fourier_transform,
    group_power_spectrum,
    group_spectral_convolve,
    inverse_group_fourier_transform,
    plancherel_energy,
    plancherel_inner_product,
    spectral_markov_walk,
)
from algebrax.rep import (
    is_unitary_representation,
    symmetric_sign_rep,
    symmetric_standard_rep,
    trivial_rep,
    unitarize_representation,
)
from algebrax.verification import (
    verify_peter_weyl_laws,
    verify_representation_unitarity,
)

# %% [markdown]
# ## 1. Unitarizing the Dual $\widehat{S_3}$ via Weyl's Unitarian Trick
#
# The symmetric group $S_3$ ($|S_3| = 6$) has three irreducible representations: the 1D trivial representation
# ($d=1$), the 1D sign representation ($d=1$), and the 2D standard representation ($d=2$), satisfying Burnside's
# identity $1^2 + 1^2 + 2^2 = 6$. In its default integer basis, `symmetric_standard_rep(3)` is non-unitary;
# Plancherel isometry and the Diaconis Upper Bound Lemma require unitary irreps ($\rho(g)^\dagger \rho(g) = I$).

# %%
s3 = symmetric_group(3)
e = s3.identity

triv_rep = trivial_rep(s3)
sign_rep = symmetric_sign_rep(3)
raw_std_rep = symmetric_standard_rep(3)

print(f'Raw symmetric_standard_rep(3) unitary? {is_unitary_representation(raw_std_rep, s3)}')
assert not is_unitary_representation(raw_std_rep, s3)

std_rep = unitarize_representation(raw_std_rep, s3)
print(f'Unitarized standard rep unitary?       {is_unitary_representation(std_rep, s3)}')
assert verify_representation_unitarity(std_rep, s3)

irreps = {
    'triv': triv_rep,
    'sign': sign_rep,
    'std': std_rep,
}
non_trivial_irreps = {
    'sign': sign_rep,
    'std': std_rep,
}

# Verify all 8 Peter-Weyl and Plancherel laws on asymmetric non-central signals
sig_a = {(0, 1, 2): 1.5, (1, 0, 2): -0.5, (1, 2, 0): 2.0 + 0.5j}
sig_b = {(0, 1, 2): 0.25, (0, 2, 1): 1.0, (2, 0, 1): -1.25j}

verdicts = verify_peter_weyl_laws(sig_a, sig_b, s3, irreps)
print('\nPeter-Weyl & Plancherel Axiomatic Verification:')
for law, passed in verdicts.items():
    print(f'  {law:<26s}: {passed}')
assert len(verdicts) == 8
assert all(verdicts.values())

# %% [markdown]
# ## 2. Non-Commutative Spectral Convolution & Bi-Invariant Power Spectrum
#
# Under the Peter-Weyl isomorphism $\mathbb{C}[S_3] \cong \mathbb{C} \oplus \mathbb{C} \oplus M_2(\mathbb{C})$,
# group convolution becomes block-wise matrix multiplication:
# $$\widehat{f * h}(\rho_\lambda) = \hat{f}(\rho_\lambda)\,\hat{h}(\rho_\lambda).$$
# Because $2 \times 2$ matrices do not commute, non-central convolutions are order-sensitive ($f * h \ne h * f$).
# Meanwhile, the Frobenius power spectrum $\lambda \mapsto \|\hat{f}(\rho_\lambda)\|_F^2$ is strictly invariant
# under both left shifts $(L_u f)(g) = f(u^{-1}g)$ and right shifts $(R_u f)(g) = f(gu)$.

# %%
# Point-mass indicators on two non-commuting transpositions
t01 = (1, 0, 2)
t12 = (0, 2, 1)
f_sig = {e: 0.4, t01: 0.6}
h_sig = {e: 0.3, t12: 0.7}

conv_fh = group_spectral_convolve(f_sig, h_sig, s3, irreps)
conv_hf = group_spectral_convolve(h_sig, f_sig, s3, irreps)

prod_fh = s3.mul(t01, t12)
prod_hf = s3.mul(t12, t01)
assert prod_fh != prod_hf

c_fh = conv_fh.get(prod_fh, 0.0).real
c_hf = conv_hf.get(prod_fh, 0.0).real
print('\nNon-Commutative Convolution on S_3:')
print(f'  t01 * t12 = {prod_fh},  t12 * t01 = {prod_hf}')
print(f'  (f * h)[{prod_fh}] = {c_fh:.4f}  vs  (h * f)[{prod_fh}] = {c_hf:.4f}')
assert math.isclose(c_fh, 0.42, abs_tol=1e-12)
assert math.isclose(c_hf, 0.0, abs_tol=1e-12)

# Verify Plancherel isometry and bi-translation invariance of the power spectrum
spec_a = group_fourier_transform(sig_a, irreps)
spec_b = group_fourier_transform(sig_b, irreps)
energy_spatial = sum(abs(v) ** 2 for v in sig_a.values())
energy_spectral = plancherel_energy(spec_a, s3.order, irreps)
inner_spectral = plancherel_inner_product(spec_a, spec_b, s3.order, irreps)
inner_spatial = sum(sig_a[g] * sig_b[g].conjugate() for g in sig_a.keys() & sig_b.keys())

assert math.isclose(energy_spatial, energy_spectral, abs_tol=1e-12)
assert abs(inner_spatial - inner_spectral) < 1e-12

shift_u = (1, 2, 0)
left_shifted = {s3.mul(shift_u, g): v for g, v in sig_a.items()}
right_shifted = {s3.mul(g, s3.inv(shift_u)): v for g, v in sig_a.items()}

ps_base = group_power_spectrum(spec_a)
ps_left = group_power_spectrum(group_fourier_transform(left_shifted, irreps))
ps_right = group_power_spectrum(group_fourier_transform(right_shifted, irreps))

print('\nBi-Translation Invariant Power Spectrum ||f_hat(rho)||_F^2:')
for lam in irreps:
    print(f'  {lam:<4s}: base={ps_base[lam]:.4f}, left-shift={ps_left[lam]:.4f}, right-shift={ps_right[lam]:.4f}')
    assert math.isclose(ps_base[lam], ps_left[lam], abs_tol=1e-11)
    assert math.isclose(ps_base[lam], ps_right[lam], abs_tol=1e-11)

# Exact recovery check via inverse_group_fourier_transform
recovered_a = inverse_group_fourier_transform(spec_a, s3, irreps)
assert all(abs(recovered_a.get(g, 0.0) - sig_a.get(g, 0.0)) < 1e-12 for g in s3.elements)

# %% [markdown]
# ## 3. Diaconis-Shahshahani Card Shuffling & Mixing Time Bounds
#
# In the classic **random transposition** shuffle on $n$ cards (Diaconis & Shahshahani, 1981), we pick two indices
# $i, j \in \{0, \dots, n-1\}$ independently and uniformly and swap cards $i$ and $j$:
# - With probability $1/n$ we pick $i = j$ (identity permutation $e$).
# - With probability $2/n^2$ we pick each distinct pair $\{i, j\}$ (a transposition $\tau$).
#
# For $n = 3$, this gives $P_{\text{DS}}(e) = 1/3$ and $P_{\text{DS}}(\tau) = 2/9$ for each of the three
# transpositions $(1,0,2), (2,1,0), (0,2,1)$. By contrast, a *strict* (non-lazy) transposition shuffle
# $P_{\text{strict}}(\tau) = 1/3$ flips deck parity on every step ($\hat{P}_{\text{strict}}(\mathrm{sign}) = -1$),
# trapping total variation distance at $\|P_{\text{strict}}^{*k} - U\|_{\mathrm{TV}} = 0.5$ forever.

# %%
transpositions = [(1, 0, 2), (2, 1, 0), (0, 2, 1)]
uniform_prob = 1.0 / s3.order


def total_variation_to_uniform(dist: dict[tuple[int, ...], float]) -> float:
    return 0.5 * sum(abs(dist.get(g, 0.0) - uniform_prob) for g in s3.elements)


# 1. Parity-trapped non-lazy transposition shuffle
p_strict: dict[tuple[int, ...], float] = dict.fromkeys(transpositions, 1.0 / 3.0)
walk_strict_6 = spectral_markov_walk(p_strict, 6, s3, irreps)
tv_strict_6 = total_variation_to_uniform(walk_strict_6)
bound_strict_6 = diaconis_upper_bound(p_strict, 6, s3.order, non_trivial_irreps)
print(f'\nParity-Trapped Strict Transpositions at k=6: TV={tv_strict_6:.4f}, Diaconis bound={bound_strict_6:.4f}')
assert math.isclose(tv_strict_6, 0.5, abs_tol=1e-12)
assert tv_strict_6 <= bound_strict_6 + 1e-12

# 2. Classic Diaconis-Shahshahani random transposition shuffle on 3 cards
p_ds: dict[tuple[int, ...], float] = {
    e: 1.0 / 3.0,
    **dict.fromkeys(transpositions, 2.0 / 9.0),
}

print('\nDiaconis-Shahshahani Random Transposition Shuffle on S_3 (3-Card Deck):')
print(f'  {"Step k":>6s} | {"Exact TV":>10s} | {"Diaconis Bound":>14s} | {"P^{*k}(e)":>10s}')
print('  ' + '-' * 49)

prev_tv = float('inf')
for k in range(9):
    dist_k = spectral_markov_walk(p_ds, k, s3, irreps)
    tv_k = total_variation_to_uniform(dist_k)
    bound_k = diaconis_upper_bound(p_ds, k, s3.order, non_trivial_irreps)
    p_id = dist_k.get(e, 0.0)
    print(f'  {k:6d} | {tv_k:10.6f} | {bound_k:14.6f} | {p_id:10.6f}')
    assert math.isclose(sum(dist_k.values()), 1.0, abs_tol=1e-12)
    assert tv_k <= bound_k + 1e-12
    assert tv_k <= prev_tv + 1e-12
    prev_tv = tv_k

# After 8 shuffles, deck is mixed within 1e-3 of uniform 1/6
assert prev_tv < 1e-3
assert ax.harmonic.diaconis_upper_bound(p_ds, 8, s3.order, non_trivial_irreps) < 2e-3
print('\nDeck converged to uniform distribution U(g) = 1/6 within 1e-3 total variation.')
