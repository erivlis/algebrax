import cmath
import math

import pytest

import algebrax as ax
from algebrax.group import cyclic_group, dihedral_group, quaternion_group, symmetric_group
from algebrax.harmonic import (
    convolve,
    deconvolve,
    dft,
    diaconis_upper_bound,
    gelfand_transform,
    group_fourier_transform,
    group_power_spectrum,
    group_spectral_convolve,
    hilbert,
    idft,
    inverse_group_fourier_transform,
    iwalsh_hadamard,
    iz_transform,
    legendre_fenchel,
    plancherel_energy,
    plancherel_inner_product,
    spectral_markov_walk,
    walsh_hadamard,
    z_transform,
)
from algebrax.matrix import cholesky, conjugate_transpose, dot, recompose_cholesky
from algebrax.rep import (
    ExplicitGroupRep,
    GroupRepresentation,
    alternating_standard_rep,
    cyclic_rep,
    dihedral_rep,
    is_unitary_representation,
    quaternion_rep,
    symmetric_sign_rep,
    symmetric_standard_rep,
    trivial_rep,
    unitarize_representation,
)
from algebrax.verification import (
    verify_peter_weyl_laws,
    verify_representation_unitarity,
)

# =============================================================================
# Helper Irrep Families (C_4, S_3, D_8, Q_8)
# =============================================================================


def _s3_unitary_irreps():
    s3 = symmetric_group(3)
    return s3, {
        'triv': trivial_rep(s3),
        'sign': symmetric_sign_rep(3),
        'std': unitarize_representation(symmetric_standard_rep(3), s3),
    }


def _d8_unitary_irreps():
    d8 = dihedral_group(4)
    a2 = ExplicitGroupRep(
        matrices={g: {0: {0: 1.0 if g.startswith('r') else -1.0}} for g in d8.elements},
        dimension=1,
    )
    b1 = ExplicitGroupRep(
        matrices={g: {0: {0: float((-1) ** int(g[1:]))}} for g in d8.elements},
        dimension=1,
    )
    b2 = ExplicitGroupRep(
        matrices={
            g: {0: {0: float((-1) ** int(g[1:])) * (1.0 if g.startswith('r') else -1.0)}}
            for g in d8.elements
        },
        dimension=1,
    )
    return d8, {
        'A1': trivial_rep(d8),
        'A2': a2,
        'B1': b1,
        'B2': b2,
        'E': dihedral_rep(4, k=1),
    }


def _q8_unitary_irreps():
    q8 = quaternion_group()

    def _sign_rep(pos_set: set[str]) -> ExplicitGroupRep[float, str]:
        return ExplicitGroupRep(
            matrices={g: {0: {0: 1.0 if g in pos_set else -1.0}} for g in q8.elements},
            dimension=1,
        )

    return q8, {
        'triv': trivial_rep(q8),
        'chi_i': _sign_rep({'1', '-1', 'i', '-i'}),
        'chi_j': _sign_rep({'1', '-1', 'j', '-j'}),
        'chi_k': _sign_rep({'1', '-1', 'k', '-k'}),
        'pauli': quaternion_rep(),
    }


# =============================================================================
# Classical Harmonic Transforms (Migrated from legacy transforms module)
# =============================================================================


def test_convolve():
    from algebrax.semiring import TropicalSemiring

    f = {0: 1, 1: 2}
    g = {0: 1, 1: 1}
    h = convolve(f, g)
    assert h == {0: 1, 1: 3, 2: 2}

    f_str = {'a': 2, 'b': 3}
    g_str = {'x': 1, 'y': 4}
    h_str = convolve(f_str, g_str, key_op=lambda k1, k2: k1 + k2)
    assert h_str == {'ax': 2, 'ay': 8, 'bx': 3, 'by': 12}

    h_trop = convolve(f, g, semiring=TropicalSemiring())
    assert h_trop == {0: 2.0, 1: 2.0, 2: 3.0}


def test_dft_idft():
    sig = {0: 1}
    spec = dft(sig, n=4)
    assert len(spec) == 4
    for k in range(4):
        assert spec[k] == 1 + 0j

    recon = idft(spec, n=4)
    assert recon[0].real == pytest.approx(1.0)
    assert abs(recon.get(1, 0)) < 1e-9


def test_dft_empty():
    assert dft({}) == {}
    assert idft({}) == {}


def test_hilbert():
    sig = {0: 1}
    h = hilbert(sig, n=4)
    assert h[0] == 1 + 0j
    assert h[1] == pytest.approx(0.5j)


def test_hilbert_empty():
    assert hilbert({}) == {}


def test_hilbert_odd_n():
    n = 3
    signal = {0: 1.0, 1: -0.5, 2: -0.5}
    analytic_sig = hilbert(signal, n=n)
    expected = {
        0: 1.0 + 0.0j,
        1: -0.5 + 1j * (math.sqrt(3) / 2),
        2: -0.5 - 1j * (math.sqrt(3) / 2),
    }
    assert set(analytic_sig.keys()) == set(expected.keys())
    for m in range(n):
        assert analytic_sig[m].real == pytest.approx(signal[m])
        assert analytic_sig[m] == pytest.approx(expected[m])


def test_z_transform():
    from algebrax.semiring import ArcticSemiring, StandardSemiring, TropicalSemiring

    sig = {0: 1.0, 1: 2.0}
    assert z_transform(sig, z=2.0) == pytest.approx(2.0)
    assert z_transform(sig, z=2.0, semiring=StandardSemiring()) == pytest.approx(2.0)

    sig_trop = {0: 5.0, 1: 3.0}
    assert z_transform(sig_trop, z=1.0, semiring=TropicalSemiring()) == 2.0
    assert z_transform(sig_trop, z=1.0, semiring=ArcticSemiring()) == 5.0


def test_walsh_hadamard_transform():
    sig = {0: 4.0, 1: 2.0}
    out = walsh_hadamard(sig, n=2)
    assert out[0] == pytest.approx(6.0)
    assert out[1] == pytest.approx(2.0)

    sig2 = {0: 1.0, 2: 1.0}
    out2 = walsh_hadamard(sig2, n=4)
    assert out2[0] == pytest.approx(2.0)
    assert out2[1] == pytest.approx(2.0)
    assert 2 not in out2
    assert 3 not in out2

    with pytest.raises(ValueError):
        walsh_hadamard(sig2, n=3)


def test_legendre_fenchel_transform():
    from algebrax.semiring import ArcticSemiring, StandardSemiring, TropicalSemiring

    signal = {0: 0.0, 1: 1.0, 2: 4.0, 3: 9.0}
    assert legendre_fenchel(signal, slope=2.0) == pytest.approx(1.0)
    assert legendre_fenchel(signal, slope=2.0, semiring=StandardSemiring()) == pytest.approx(1.0)
    assert legendre_fenchel(signal, slope=2.0, semiring=TropicalSemiring()) == pytest.approx(-4.0)
    assert legendre_fenchel(signal, slope=2.0, semiring=ArcticSemiring()) == pytest.approx(2.0)


def test_gelfand_transform():
    from algebrax.semiring import TropicalSemiring

    signal = {0: 1.0, 1: 2.0}
    characters = {
        'chi_0': lambda x: 1.0,
        'chi_1': lambda x: -1.0 if x % 2 == 1 else 1.0,
    }
    out = gelfand_transform(signal, characters)
    assert out['chi_0'] == pytest.approx(3.0)
    assert out['chi_1'] == pytest.approx(-1.0)

    signal_trop = {0: 5.0, 1: 3.0}
    characters_trop = {
        'chi_0': lambda x: 0.0,
        'chi_1': lambda x: 2.0 * x,
    }
    out_trop = gelfand_transform(signal_trop, characters_trop, semiring=TropicalSemiring())
    assert out_trop['chi_0'] == 3.0
    assert out_trop['chi_1'] == 5.0

    assert gelfand_transform({}, characters) == {}
    assert gelfand_transform(signal, {}) == {}


def test_convolve_empty_and_thresholds():
    assert convolve({}, {}) == {}
    assert dft({0: 1e-10}) == {}
    assert idft({0: 1e-10}) == {}
    assert hilbert({0: 1e-10}) == {}
    assert z_transform({-1: 1}, 1) == 0j
    assert z_transform({-1: 1, 0: 1}, 1) == pytest.approx(1.0)
    assert z_transform({}, 1) == 0j


def test_classical_harmonic_edge_cases():
    from algebrax.semiring import BooleanSemiring, Semiring, StandardSemiring, TropicalSemiring

    assert legendre_fenchel({}, slope=2.0) == float('-inf')
    assert legendre_fenchel({}, slope=2.0, semiring=TropicalSemiring()) == float('inf')
    assert legendre_fenchel({'non_num': 1}, slope=2.0) == float('-inf')
    assert legendre_fenchel({'non_num': 1}, slope=2.0, semiring=BooleanSemiring()) is False
    assert legendre_fenchel({1: 2.0}, slope=2.0, semiring=TropicalSemiring()) == 1.0
    assert legendre_fenchel({1: 2.0}, slope=2.0, semiring=StandardSemiring(float)) == pytest.approx(0.0)

    assert walsh_hadamard({}) == {}
    assert walsh_hadamard({1: 2.0}) == {0: 2.0, 1: -2.0}
    assert iwalsh_hadamard({}) == {}
    with pytest.raises(ValueError, match='power of 2'):
        walsh_hadamard({1: 2.0}, n=3)
    with pytest.raises(ValueError, match='power of 2'):
        iwalsh_hadamard({1: 2.0}, n=3)

    signal = {0: 1.0, 1: 2.0, 2: 3.0, 3: 4.0}
    freq = dft(signal, n=4)
    rec = idft(freq, n=4)
    assert rec[0] == pytest.approx(1.0)
    assert len(hilbert(signal, n=4)) == 4

    assert z_transform({}, z=1.0, semiring=TropicalSemiring()) == float('inf')
    assert z_transform({1: 2.0, 2: 3.0}, z=1.0, semiring=TropicalSemiring()) == 1.0
    assert z_transform({1: 2.0}, z=2.0, semiring=StandardSemiring(float)) == pytest.approx(1.0)
    assert z_transform({-1: 1.0}, z=2.0, semiring=TropicalSemiring()) == float('inf')
    assert iz_transform(lambda z: z, signal_length=0) == {}

    class NonFloat:
        def __mul__(self, other):
            return self

        def __rmul__(self, other):
            return self

        def __radd__(self, other):
            return self

        def __abs__(self):
            raise TypeError()

        def __eq__(self, other):
            return True

    assert gelfand_transform({'a': 1}, {'c': lambda k: NonFloat()}, semiring=StandardSemiring()) == {}
    assert gelfand_transform({'a': True}, {'c': lambda k: False}, semiring=BooleanSemiring()) == {}
    assert gelfand_transform({'a': 1.0}, {'c1': lambda k: 0.0}, semiring=StandardSemiring(float)) == {}

    class CustomSlopeSemiring(Semiring[float]):
        @property
        def zero(self):
            return 0.0

        @property
        def one(self):
            return 1.0

        def add(self, a, b):
            return a + b

        def mul(self, a, b):
            if isinstance(b, int) or b == 0.5:
                raise TypeError()
            return float(a) * float(b)

        def power(self, a, n):
            raise RuntimeError()

    assert legendre_fenchel({1: 2.0}, slope=2.0, semiring=CustomSlopeSemiring()) == 0.0
    assert z_transform({1: 2.0}, z=2.0, semiring=CustomSlopeSemiring()) == pytest.approx(1.0)


def test_iwalsh_hadamard_iz_transform_and_deconvolve():
    x = {0: 1.0, 1: 2.0, 2: -1.0, 3: 4.0}
    recovered = iwalsh_hadamard(walsh_hadamard(x, n=4), n=4)
    for k in x:
        assert math.isclose(recovered.get(k, 0.0), x[k], abs_tol=1e-7)

    x_orig = {0: 1.0, 1: 2.0, 2: 3.0}
    rec_z = iz_transform(lambda z: z_transform(x_orig, z), signal_length=4)
    for k in range(3):
        assert math.isclose(abs(rec_z.get(k, 0j)), x_orig[k], abs_tol=1e-5)

    f = {0: 1.0, 1: 2.0, 2: 1.0}
    kernel = {0: 1.0, 1: 0.5}
    f_rec = deconvolve(convolve(f, kernel), kernel)
    for k in f:
        assert math.isclose(f_rec[k].real, f[k], abs_tol=1e-5)
        assert math.isclose(f_rec[k].imag, 0.0, abs_tol=1e-5)


def test_classical_domain_and_key_boundary_validation():
    for bad_n in (0, -4, True):
        with pytest.raises(ValueError):
            dft({0: 1.0}, n=bad_n)
        with pytest.raises(ValueError):
            idft({0: 1.0}, n=bad_n)
        with pytest.raises(ValueError):
            hilbert({0: 1.0}, n=bad_n)

    for bad_sig in ({-1: 1.0}, {True: 1.0}):
        with pytest.raises(ValueError):
            dft(bad_sig)
        with pytest.raises(ValueError):
            idft(bad_sig)
        with pytest.raises(ValueError):
            hilbert(bad_sig)
        with pytest.raises(ValueError):
            deconvolve(bad_sig, {0: 1.0})
        with pytest.raises(ValueError):
            deconvolve({0: 1.0}, bad_sig)


# =============================================================================
# Prerequisites: conjugate_transpose, Hermitian cholesky, Weyl Unitarization
# =============================================================================


def test_conjugate_transpose_and_hermitian_cholesky():
    mat = {0: {0: 1.0 + 2.0j, 1: 3.0 - 4.0j}, 1: {0: -5.0j, 1: 2.0}}
    adj = conjugate_transpose(mat)
    assert adj == {
        0: {0: 1.0 - 2.0j, 1: 5.0j},
        1: {0: 3.0 + 4.0j, 1: 2.0},
    }
    assert conjugate_transpose(adj) == mat

    # Complex Hermitian positive-definite matrix H = [[4, 1+2j], [1-2j, 5]]
    h_mat = {
        0: {0: 4.0 + 0.0j, 1: 1.0 + 2.0j},
        1: {0: 1.0 - 2.0j, 1: 5.0 + 0.0j},
    }
    l_mat = cholesky(h_mat)
    # L is lower-triangular with positive real diagonal
    assert 1 not in l_mat.get(0, {})
    assert l_mat[0][0] == pytest.approx(2.0)
    recomp = recompose_cholesky(l_mat)
    for r in (0, 1):
        for c in (0, 1):
            assert cmath.isclose(recomp[r][c], h_mat[r][c], abs_tol=1e-10)

    # Real SPD matrix still returns real float entries
    real_spd = {0: {0: 4.0, 1: 2.0}, 1: {0: 2.0, 1: 5.0}}
    l_real = cholesky(real_spd)
    assert isinstance(l_real[0][0], float)
    assert isinstance(l_real[1][0], float)
    assert isinstance(l_real[1][1], float)

    # Non-Hermitian and non-PD matrices rejected
    with pytest.raises(ValueError, match='Hermitian'):
        cholesky({0: {0: 2.0, 1: 1.0 + 1.0j}, 1: {0: 1.0 + 1.0j, 1: 2.0}})
    with pytest.raises(ValueError, match='positive-definite'):
        cholesky({0: {0: 1.0, 1: 2.0j}, 1: {0: -2.0j, 1: 1.0}})
    with pytest.raises(ValueError, match='non-finite'):
        cholesky({0: {0: float('nan')}})


def test_unitarize_representation_weyl_trick_and_covariance():
    s3 = symmetric_group(3)
    std_raw = symmetric_standard_rep(3)

    # Integral standard representation of S_3 is NOT unitary
    assert not is_unitary_representation(std_raw, s3)
    assert not verify_representation_unitarity(std_raw, s3)

    # Weyl unitarization produces a unitary equivalent representation with identical character
    std_unitary = unitarize_representation(std_raw, s3)
    assert is_unitary_representation(std_unitary, s3)
    assert verify_representation_unitarity(std_unitary, s3)
    assert isinstance(std_unitary, GroupRepresentation)

    for g in s3.elements:
        assert cmath.isclose(std_unitary.trace(g), complex(std_raw.trace(g)), abs_tol=1e-10)
        for h in s3.elements:
            gh = s3.mul(g, h)
            lhs = std_unitary(gh)
            rhs = dot(std_unitary(g), std_unitary(h))
            for r in range(std_unitary.dimension):
                for c in range(std_unitary.dimension):
                    assert cmath.isclose(
                        lhs.get(r, {}).get(c, 0j),
                        rhs.get(r, {}).get(c, 0j),
                        abs_tol=1e-10,
                    )

    # Alternating standard rep A_4 unitarization
    a4_std = alternating_standard_rep(4)
    from algebrax.group import alternating_group

    a4 = alternating_group(4)
    assert not is_unitary_representation(a4_std, a4)
    a4_std_u = unitarize_representation(a4_std, a4)
    assert is_unitary_representation(a4_std_u, a4)


# =============================================================================
# Non-Abelian Group Fourier Transform, Peter-Weyl & Plancherel
# =============================================================================


def test_abelian_cyclic_group_ft_matches_dft_with_sign_reversal():
    """Verify group_fourier_transform on C_n matches dft with frequency reversal k <-> (-k) % n."""
    n = 4
    c4 = cyclic_group(n)
    irreps = {k: cyclic_rep(n, k) for k in range(n)}
    signal = {0: 1.5, 1: -2.0 + 0.5j, 2: 0.75, 3: 3.0 - 1.0j}

    gft = group_fourier_transform(signal, irreps)
    classical_dft = dft(signal, n=n)
    for k in range(n):
        gft_val = gft[k].get(0, {}).get(0, 0j)
        dft_val = classical_dft.get((-k) % n, 0j)
        assert cmath.isclose(gft_val, dft_val, abs_tol=1e-10)

    laws = verify_peter_weyl_laws(signal, {0: 0.5, 2: 2.0j, 3: -1.0}, c4, irreps)
    assert all(laws.values()), f'Peter-Weyl laws failed on C_4: {laws}'


def test_s3_character_collision_vs_peter_weyl_recovery():
    """Demonstrate scalar character collision on S_3 transpositions vs exact matrix FT recovery."""
    s3, irreps = _s3_unitary_irreps()
    e = (0, 1, 2)
    tau12 = (1, 0, 2)
    tau23 = (0, 2, 1)

    sig1 = {e: 2.0, tau12: 0.5}
    sig2 = {e: 2.0, tau23: 0.5}

    # Scalar character (Gelfand) transform CANNOT distinguish sig1 and sig2
    chars = {
        lam: (lambda g, r=rho: complex(r.trace(g)))
        for lam, rho in irreps.items()
    }
    assert gelfand_transform(sig1, chars) == pytest.approx(gelfand_transform(sig2, chars))

    # Non-Abelian matrix Group Fourier Transform distinguishes them and inverts both exactly
    spec1 = group_fourier_transform(sig1, irreps)
    spec2 = group_fourier_transform(sig2, irreps)
    assert spec1['std'] != spec2['std']

    rec1 = inverse_group_fourier_transform(spec1, s3, irreps)
    rec2 = inverse_group_fourier_transform(spec2, s3, irreps)
    assert set(rec1.keys()) == set(sig1.keys())
    assert set(rec2.keys()) == set(sig2.keys())
    for k, v in sig1.items():
        assert cmath.isclose(rec1[k], v, abs_tol=1e-10)
    for k, v in sig2.items():
        assert cmath.isclose(rec2[k], v, abs_tol=1e-10)


@pytest.mark.parametrize('group_factory', [_s3_unitary_irreps, _d8_unitary_irreps, _q8_unitary_irreps])
def test_peter_weyl_laws_across_non_abelian_groups(group_factory):
    """Verify full Peter-Weyl duality, convolution homomorphism, and Plancherel isometry on S_3, D_8, Q_8."""
    group, irreps = group_factory()
    elems = list(group.elements)
    sig_a = {elems[0]: 1.5 + 0.5j, elems[1]: -2.0, elems[2]: 0.75j, elems[-1]: 1.0}
    sig_b = {elems[1]: 0.5 - 1.0j, elems[3]: 2.25, elems[-1]: -0.5 + 0.25j}

    laws = verify_peter_weyl_laws(sig_a, sig_b, group, irreps)
    assert all(laws.values()), f'Failed Peter-Weyl laws: {laws}'

    # Verify non-commutativity of convolution (f * h != h * f)
    conv_ab = group_spectral_convolve(sig_a, sig_b, group, irreps)
    conv_ba = group_spectral_convolve(sig_b, sig_a, group, irreps)
    assert any(
        abs(conv_ab.get(g, 0j) - conv_ba.get(g, 0j)) > 1e-6 for g in elems
    ), 'Expected non-commutative convolution on non-Abelian group'

    # Verify sesquilinear convention: linear in 1st arg, conjugate-linear in 2nd arg
    hat_a = group_fourier_transform(sig_a, irreps)
    hat_b = group_fourier_transform(sig_b, irreps)
    alpha = 2.0 + 3.0j
    hat_alpha_a = group_fourier_transform({k: alpha * v for k, v in sig_a.items()}, irreps)
    hat_alpha_b = group_fourier_transform({k: alpha * v for k, v in sig_b.items()}, irreps)
    ip_ab = plancherel_inner_product(hat_a, hat_b, len(elems), irreps)
    ip_alpha_a_b = plancherel_inner_product(hat_alpha_a, hat_b, len(elems), irreps)
    ip_a_alpha_b = plancherel_inner_product(hat_a, hat_alpha_b, len(elems), irreps)
    assert cmath.isclose(ip_alpha_a_b, alpha * ip_ab, abs_tol=1e-10)
    assert cmath.isclose(ip_a_alpha_b, alpha.conjugate() * ip_ab, abs_tol=1e-10)

    # Verify dims dict works interchangeably with irreps dict
    dims = {lam: rho.dimension for lam, rho in irreps.items()}
    assert plancherel_energy(hat_a, len(elems), dims) == pytest.approx(
        plancherel_energy(hat_a, len(elems), irreps)
    )


def test_group_power_spectrum_left_and_right_translation_invariance():
    """Verify ||F(L_h f)(rho)||_F^2 == ||F(R_h f)(rho)||_F^2 == ||F(f)(rho)||_F^2 for unitary irreps."""
    s3, irreps = _s3_unitary_irreps()
    sig = {(0, 1, 2): 1.0, (1, 0, 2): -2.5, (1, 2, 0): 0.75 + 1.25j}
    p_orig = group_power_spectrum(group_fourier_transform(sig, irreps))

    for shift in s3.elements:
        left_shifted = {s3.mul(shift, g): v for g, v in sig.items()}
        right_shifted = {s3.mul(g, shift): v for g, v in sig.items()}
        p_left = group_power_spectrum(group_fourier_transform(left_shifted, irreps))
        p_right = group_power_spectrum(group_fourier_transform(right_shifted, irreps))
        for lam in irreps:
            assert p_left[lam] == pytest.approx(p_orig[lam], abs=1e-10)
            assert p_right[lam] == pytest.approx(p_orig[lam], abs=1e-10)


def test_non_unitary_inversion_and_sequence_inv_fn_contract():
    """Verify non-unitary irreps invert exactly using group.inv, while Plancherel detects non-unitarity."""
    s3 = symmetric_group(3)
    raw_irreps = {
        'triv': trivial_rep(s3),
        'sign': symmetric_sign_rep(3),
        'std': symmetric_standard_rep(3),  # non-unitary!
    }
    sig = {(0, 1, 2): 1.0, (1, 0, 2): 2.0, (2, 0, 1): -1.5}

    laws = verify_peter_weyl_laws(sig, {(0, 2, 1): 1.0}, s3, raw_irreps)
    assert laws['burnside_dimension_sum'] is True
    assert laws['irreps_unitary'] is False
    assert laws['inversion_a'] is True
    assert laws['inversion_b'] is True
    assert laws['convolution_homomorphism'] is True
    assert laws['plancherel_energy_a'] is False  # Non-unitary basis breaks Plancherel isometry!

    # Raw Sequence without inv_fn must raise ValueError (never silently approximate via conjugate transpose)
    spec = group_fourier_transform(sig, raw_irreps)
    with pytest.raises(ValueError, match='inv_fn'):
        inverse_group_fourier_transform(spec, list(s3.elements), raw_irreps)

    # Raw Sequence WITH explicit inv_fn reconstructs exactly
    rec = inverse_group_fourier_transform(spec, list(s3.elements), raw_irreps, inv_fn=s3.inv)
    for k, v in sig.items():
        assert cmath.isclose(rec[k], v, abs_tol=1e-10)


# =============================================================================
# Diaconis Spectral Random-Walk Mixing & Edge-Case Guards
# =============================================================================


def test_spectral_markov_walk_and_diaconis_bound_including_steps_zero():
    """Verify spectral_markov_walk and diaconis_upper_bound on S_3 random transpositions and steps == 0."""
    s3, irreps = _s3_unitary_irreps()
    e = (0, 1, 2)
    transpositions = [(1, 0, 2), (0, 2, 1), (2, 1, 0)]
    # Lazy random transposition walk: 1/4 stay, 1/4 each transposition
    step_dist = {e: 0.25, **dict.fromkeys(transpositions, 0.25)}
    non_trivial = {k: v for k, v in irreps.items() if k != 'triv'}

    # steps == 0 must return delta_e EVEN for uniform step distribution (zero non-trivial blocks!)
    uniform = dict.fromkeys(s3.elements, 1.0 / 6.0)
    walk_0_unif = spectral_markov_walk(uniform, 0, s3, irreps)
    assert list(walk_0_unif.keys()) == [e]
    assert walk_0_unif[e] == pytest.approx(1.0)

    # steps == 1 on uniform stays uniform
    walk_1_unif = spectral_markov_walk(uniform, 1, s3, irreps)
    for g in s3.elements:
        assert walk_1_unif[g] == pytest.approx(1.0 / 6.0)

    # Diaconis bound at steps == 0 on uniform must be sqrt((6-1)/4) = sqrt(1.25), NOT 0.0!
    assert diaconis_upper_bound(uniform, 0, 6, non_trivial, squared=True) == pytest.approx(1.25)
    assert diaconis_upper_bound(uniform, 0, 6, non_trivial, squared=False) == pytest.approx(math.sqrt(1.25))
    assert diaconis_upper_bound(uniform, 1, 6, non_trivial) == pytest.approx(0.0)

    # Verify Diaconis bound dominates exact Total Variation distance for k = 0..8
    for k in range(9):
        pk = spectral_markov_walk(step_dist, k, s3, irreps)
        assert sum(pk.values()) == pytest.approx(1.0)
        exact_tv = 0.5 * sum(abs(pk.get(g, 0.0) - 1.0 / 6.0) for g in s3.elements)
        bound_tv = diaconis_upper_bound(step_dist, k, 6, non_trivial)
        bound_sq = diaconis_upper_bound(step_dist, k, 6, non_trivial, squared=True)
        assert bound_tv == pytest.approx(math.sqrt(bound_sq))
        assert exact_tv <= bound_tv + 1e-12
    # Rapid mixing: by k=8, lazy transposition walk on S_3 is very close to uniform
    assert diaconis_upper_bound(step_dist, 8, 6, non_trivial) < 0.02


def test_group_harmonic_defensive_validation_guards():
    """Verify Golem/Popper guards for empty, bool, negative, NaN/Inf, and invalid probability inputs."""
    s3, irreps = _s3_unitary_irreps()
    e = (0, 1, 2)
    non_trivial = {k: v for k, v in irreps.items() if k != 'triv'}

    # Empty signal round-trips cleanly
    empty_spec = group_fourier_transform({}, irreps)
    assert empty_spec == {lam: {} for lam in irreps}
    assert inverse_group_fourier_transform(empty_spec, s3, irreps) == {}
    assert group_spectral_convolve({}, {e: 1.0}, s3, irreps) == {}

    # Empty irreps rejected
    with pytest.raises(ValueError, match='non-empty'):
        group_fourier_transform({e: 1.0}, {})
    with pytest.raises(ValueError, match='non-empty'):
        inverse_group_fourier_transform({}, s3, {})

    # NaN / Inf / bool signal entries rejected
    for bad_val in (float('nan'), float('inf'), complex(1.0, float('nan'))):
        with pytest.raises(ValueError):
            group_fourier_transform({e: bad_val}, irreps)
    with pytest.raises(TypeError):
        group_fourier_transform({e: True}, irreps)  # type: ignore[dict-item]

    # Invalid steps (negative -> ValueError, bool -> TypeError) rejected
    with pytest.raises(ValueError, match='steps'):
        spectral_markov_walk({e: 1.0}, -1, s3, irreps)
    with pytest.raises(ValueError, match='steps'):
        diaconis_upper_bound({e: 1.0}, -1, 6, non_trivial)
    for bad_steps_type in (True, False):
        with pytest.raises(TypeError, match='steps'):
            spectral_markov_walk({e: 1.0}, bad_steps_type, s3, irreps)
        with pytest.raises(TypeError, match='steps'):
            diaconis_upper_bound({e: 1.0}, bad_steps_type, 6, non_trivial)

    # Invalid group_order (<= 0 -> ValueError, bool -> TypeError) rejected
    spec = group_fourier_transform({e: 1.0}, irreps)
    for bad_order in (0, -6):
        with pytest.raises(ValueError, match='group_order'):
            plancherel_energy(spec, bad_order, irreps)
        with pytest.raises(ValueError, match='group_order'):
            plancherel_inner_product(spec, spec, bad_order, irreps)
        with pytest.raises(ValueError, match='group_order'):
            diaconis_upper_bound({e: 1.0}, 1, bad_order, non_trivial)
    with pytest.raises(TypeError, match='group_order'):
        plancherel_energy(spec, True, irreps)
    with pytest.raises(TypeError, match='group_order'):
        plancherel_inner_product(spec, spec, True, irreps)
    with pytest.raises(TypeError, match='group_order'):
        diaconis_upper_bound({e: 1.0}, 1, True, non_trivial)

    # Non-bool squared and invalid irreps_or_dims entries -> TypeError
    with pytest.raises(TypeError, match='squared'):
        diaconis_upper_bound({e: 1.0}, 1, 6, non_trivial, squared=1)  # type: ignore[arg-type]
    triv_only_spec = {'triv': spec['triv']}
    with pytest.raises(TypeError):
        plancherel_energy(triv_only_spec, 6, {'triv': True})  # type: ignore[dict-item]
    with pytest.raises(TypeError):
        plancherel_energy(triv_only_spec, 6, {'triv': 2.0})  # type: ignore[dict-item]

    # Invalid probability distributions rejected by diaconis_upper_bound
    with pytest.raises(ValueError, match='non-empty'):
        diaconis_upper_bound({}, 1, 6, non_trivial)
    with pytest.raises(ValueError, match='non-negative'):
        diaconis_upper_bound({e: 1.5, (1, 0, 2): -0.5}, 1, 6, non_trivial)
    with pytest.raises(ValueError, match='sum to 1'):
        diaconis_upper_bound({e: 0.5}, 1, 6, non_trivial)
    with pytest.raises(ValueError, match='Burnside'):
        diaconis_upper_bound({e: 1.0}, 1, 6, {})

    # Trivial group |G|=1 with empty non_trivial_irreps returns 0.0
    assert diaconis_upper_bound({0: 1.0}, 0, 1, {}) == 0.0

    # Verification non-vacuity guard on empty irreps or empty signals
    with pytest.raises(ValueError):
        verify_peter_weyl_laws({e: 1.0}, {e: 1.0}, s3, {})
    with pytest.raises(ValueError, match='at least 1'):
        verify_peter_weyl_laws({}, {e: 1.0}, s3, irreps)
    with pytest.raises(ValueError, match='at least 1'):
        verify_peter_weyl_laws({e: 1.0}, {}, s3, irreps)

    # Namespace export check
    assert hasattr(ax.harmonic, 'group_fourier_transform')
    assert hasattr(ax.clifford, 'lorentz_boost')


def test_cholesky_hardening_guards_and_scale_invariance():
    """Verify Hermitian cholesky guards for tol, bool, non-finite, rank-1 singular, and tiny SPD."""
    with pytest.raises(TypeError, match='tol'):
        cholesky({0: {0: 1.0}}, tol=True)  # type: ignore[arg-type]
    for bad_tol in (-1e-6, float('nan'), float('inf')):
        with pytest.raises(ValueError, match='tol'):
            cholesky({0: {0: 1.0}}, tol=bad_tol)

    with pytest.raises(ValueError, match='Hermitian'):
        cholesky({0: {0: 4.0 + 1.0j}})
    with pytest.raises(ValueError, match='non-finite'):
        cholesky({0: {0: float('inf')}})
    with pytest.raises(TypeError):
        cholesky({0: {0: True}})  # type: ignore[dict-item]

    # Rank-1 singular PSD matrix [[7, 1], [1, 1/7]] must be rejected (pivot ~ 0)
    with pytest.raises(ValueError, match='positive-definite'):
        cholesky({0: {0: 7.0, 1: 1.0}, 1: {0: 1.0, 1: 1.0 / 7.0}})

    # Tiny valid SPD matrix {0: {0: 1e-26}} must NOT lose its diagonal to pruning
    l_tiny = cholesky({0: {0: 1e-26}})
    assert 0 in l_tiny
    assert 0 in l_tiny[0]
    assert l_tiny[0][0] == pytest.approx(1e-13, rel=1e-12)


def test_unitary_representation_guards_and_complex_unitarization():
    """Verify unitarity guards (float keys, bool values, complex A^T A=I) and complex Q_8 unitarization."""
    c2 = cyclic_group(2)

    # Float-key out-of-bounds exploit and bool entry return False without crashing
    float_key_rep = ExplicitGroupRep(
        matrices={0: {0: {0: 1.0}, 0.5: {0.5: 100.0}}, 1: {0: {0: 1.0}}},  # type: ignore[dict-item]
        dimension=1,
    )
    assert not is_unitary_representation(float_key_rep, c2)
    assert not verify_representation_unitarity(float_key_rep, c2)

    bool_rep = ExplicitGroupRep(matrices={0: {0: {0: True}}, 1: {0: {0: True}}}, dimension=1)
    assert not is_unitary_representation(bool_rep, c2)

    # Complex orthogonal (A^T A = I) but NOT unitary (A^dagger A != I): cosh(1), i*sinh(1)
    ch, sh = math.cosh(1.0), math.sinh(1.0)
    complex_non_unitary = ExplicitGroupRep(
        matrices={
            0: {0: {0: 1.0}, 1: {1: 1.0}},
            1: {0: {0: ch, 1: 1j * sh}, 1: {0: -1j * sh, 1: ch}},
        },
        dimension=2,
    )
    assert not is_unitary_representation(complex_non_unitary, c2)

    # NaN / Inf entries return False; invalid tol raises
    nan_rep = ExplicitGroupRep(matrices={0: {0: {0: float('nan')}}, 1: {0: {0: 1.0}}}, dimension=1)
    assert not is_unitary_representation(nan_rep, c2)
    inf_rep = ExplicitGroupRep(matrices={0: {0: {0: float('inf')}}, 1: {0: {0: 1.0}}}, dimension=1)
    assert not is_unitary_representation(inf_rep, c2)
    with pytest.raises(TypeError):
        is_unitary_representation(trivial_rep(c2), c2, tol=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        is_unitary_representation(trivial_rep(c2), c2, tol=-1e-9)
    with pytest.raises(ValueError):
        is_unitary_representation(trivial_rep(c2), c2, tol=float('nan'))

    # Complex non-unitary representation: conjugate Q_8 Pauli rep by P = [[1, 1+2j], [0, 2]]
    q8 = quaternion_group()
    pauli = quaternion_rep()
    p_mat = {0: {0: 1.0 + 0.0j, 1: 1.0 + 2.0j}, 1: {1: 2.0 + 0.0j}}
    p_inv = {0: {0: 1.0 + 0.0j, 1: -0.5 - 1.0j}, 1: {1: 0.5 + 0.0j}}
    q8_skewed = ExplicitGroupRep(
        matrices={g: dot(p_mat, dot(pauli(g), p_inv)) for g in q8.elements},
        dimension=2,
    )
    assert not is_unitary_representation(q8_skewed, q8)
    q8_unitarized = unitarize_representation(q8_skewed, q8)
    assert is_unitary_representation(q8_unitarized, q8)
    for g in q8.elements:
        assert cmath.isclose(q8_unitarized.trace(g), complex(pauli.trace(g)), abs_tol=1e-10)

    # Singular all-zero rep, non-homomorphism rho(g)=2I, dim=0, out-of-bounds, and NaN
    zero_rep = ExplicitGroupRep(matrices={0: {}, 1: {}}, dimension=2)
    with pytest.raises(ValueError, match='positive-definite'):
        unitarize_representation(zero_rep, c2)

    non_hom = ExplicitGroupRep(matrices={0: {0: {0: 2.0}}, 1: {0: {0: 2.0}}}, dimension=1)
    with pytest.raises(ValueError, match='unitarity'):
        unitarize_representation(non_hom, c2)

    dim0_rep = ExplicitGroupRep(matrices={0: {}, 1: {}}, dimension=0)
    assert unitarize_representation(dim0_rep, c2).dimension == 0
    dim0_bad = ExplicitGroupRep(matrices={0: {0: {0: 1.0}}, 1: {}}, dimension=0)
    with pytest.raises(ValueError, match='out of bounds'):
        unitarize_representation(dim0_bad, c2)
    with pytest.raises(ValueError, match='Non-finite'):
        unitarize_representation(nan_rep, c2)


def test_verify_peter_weyl_laws_falsification_all_eight_axioms():
    """Verify every one of the 8 keys in verify_peter_weyl_laws can return False without crashing."""
    s3, irreps = _s3_unitary_irreps()
    e = (0, 1, 2)
    sig_a = {e: 1.5, (1, 0, 2): -2.0, (1, 2, 0): 0.5j}
    sig_b = {(1, 0, 2): 0.75, (0, 2, 1): -1.25 + 0.5j}

    # Baseline: all 8 keys present and True
    ok = verify_peter_weyl_laws(sig_a, sig_b, s3, irreps)
    expected_keys = {
        'burnside_dimension_sum',
        'irreps_unitary',
        'inversion_a',
        'inversion_b',
        'convolution_homomorphism',
        'plancherel_energy_a',
        'plancherel_energy_b',
        'plancherel_inner_product',
    }
    assert set(ok.keys()) == expected_keys
    assert all(ok.values())

    # 1. Incomplete irreps falsify Burnside, inversions, convolution, Plancherel energy a/b, and inner product
    incomplete = {'triv': irreps['triv'], 'sign': irreps['sign']}
    inc_verdicts = verify_peter_weyl_laws(sig_a, sig_b, s3, incomplete)
    assert inc_verdicts['burnside_dimension_sum'] is False
    assert inc_verdicts['irreps_unitary'] is True
    assert inc_verdicts['inversion_a'] is False
    assert inc_verdicts['inversion_b'] is False
    assert inc_verdicts['convolution_homomorphism'] is False
    assert inc_verdicts['plancherel_energy_a'] is False
    assert inc_verdicts['plancherel_energy_b'] is False
    assert inc_verdicts['plancherel_inner_product'] is False

    # 2. Non-homomorphic unitary rep falsifies convolution_homomorphism while irreps_unitary stays True
    neg_triv = ExplicitGroupRep(
        matrices={g: {0: {0: -1.0}} for g in s3.elements},
        dimension=1,
    )
    bad_hom_irreps = {'triv': neg_triv, 'sign': irreps['sign'], 'std': irreps['std']}
    hom_verdicts = verify_peter_weyl_laws(sig_a, sig_b, s3, bad_hom_irreps)
    assert hom_verdicts['irreps_unitary'] is True
    assert hom_verdicts['convolution_homomorphism'] is False

    # 3. Broken NaN irrep degrades gracefully (returns False per axiom, never crashes)
    nan_triv = ExplicitGroupRep(
        matrices={g: {0: {0: float('nan')}} for g in s3.elements},
        dimension=1,
    )
    nan_irreps = {'triv': nan_triv, 'sign': irreps['sign'], 'std': irreps['std']}
    nan_verdicts = verify_peter_weyl_laws(sig_a, sig_b, s3, nan_irreps)
    assert set(nan_verdicts.keys()) == expected_keys
    assert nan_verdicts['irreps_unitary'] is False
    assert nan_verdicts['inversion_a'] is False
    assert nan_verdicts['plancherel_energy_b'] is False


def test_group_harmonic_edge_cases_and_burnside_completeness():
    """Verify tiny sub-tol signal linearity, extra spectrum keys, bounds, duplicates, tol=0, and Burnside check."""
    s3, irreps = _s3_unitary_irreps()
    e = (0, 1, 2)

    # Linearity on tiny uniform signal where each entry < tol (1e-12) but sum > tol
    tiny_val = 5e-13
    tiny_sig = dict.fromkeys(s3.elements, tiny_val)
    tiny_spec = group_fourier_transform(tiny_sig, irreps, tol=1e-12)
    assert tiny_spec['triv'][0][0] == pytest.approx(6.0 * tiny_val, rel=1e-12)

    # Extra spectrum keys rejected in inverse_group_fourier_transform, plancherel_energy, plancherel_inner_product
    valid_spec = group_fourier_transform({e: 1.0}, irreps)
    extra_spec = {**valid_spec, 'rogue': {0: {0: 1.0}}}
    with pytest.raises(ValueError, match='unexpected irrep key'):
        inverse_group_fourier_transform(extra_spec, s3, irreps)
    with pytest.raises(ValueError, match='unexpected irrep key'):
        plancherel_energy(extra_spec, 6, irreps)
    with pytest.raises(ValueError, match='unexpected irrep key'):
        plancherel_inner_product(extra_spec, valid_spec, 6, irreps)

    # Out-of-bounds matrix keys in spectrum rejected
    oob_spec = {**valid_spec, 'triv': {5: {0: 1.0}}}
    with pytest.raises(ValueError, match='out of bounds'):
        inverse_group_fourier_transform(oob_spec, s3, irreps)
    with pytest.raises(ValueError, match='out of bounds'):
        plancherel_energy(oob_spec, 6, irreps)

    # Duplicate elements in raw Sequence rejected
    dup_elems = [*list(s3.elements), e]
    with pytest.raises(ValueError, match='duplicate'):
        inverse_group_fourier_transform(valid_spec, dup_elems, irreps, inv_fn=s3.inv)

    # spectral_markov_walk rejects unknown group key even at steps == 0
    with pytest.raises(ValueError, match='not an element'):
        spectral_markov_walk({'not_a_perm': 1.0}, 0, s3, irreps)  # type: ignore[dict-item]

    # spectral_markov_walk works cleanly with tol=0.0 on Q_8
    q8, q8_irreps = _q8_unitary_irreps()
    q8_step = {'1': 0.5, 'i': 0.25, 'j': 0.25}
    q8_walk = spectral_markov_walk(q8_step, 3, q8, q8_irreps, tol=0.0)
    assert sum(q8_walk.values()) == pytest.approx(1.0, abs=1e-12)

    # diaconis_upper_bound enforces Burnside completeness sum(d_lambda^2) == |G| - 1
    with pytest.raises(ValueError, match='Burnside'):
        diaconis_upper_bound({e: 1.0}, 1, 6, {'sign': irreps['sign']})
    with pytest.raises(ValueError, match='Burnside'):
        diaconis_upper_bound({e: 1.0}, 1, 6, irreps)  # includes trivial rep -> sum d^2 = 6 != 5
    with pytest.raises(ValueError, match='Burnside'):
        diaconis_upper_bound({0: 1.0}, 1, 1, {'sign': irreps['sign']})

