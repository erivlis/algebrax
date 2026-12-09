"""Comparative (Differential) verification — Harmonic Analysis, Peter-Weyl Duality & Lorentz Boost.

Verifies AlgebraX classical transforms (DFT/IDFT, Hilbert, convolution/deconvolution,
Walsh-Hadamard, Z-transform, Gelfand, Legendre-Fenchel), relativistic Lorentz boost
(`ax.clifford.lorentz_boost`), and Non-Abelian Group Fourier Transforms / Peter-Weyl duality /
Diaconis spectral mixing against NumPy FFT, SciPy signal/linalg, dense regular-representation
matrix algebra, and analytical oracles.
"""

from __future__ import annotations

import cmath
import math

import pytest

import algebrax as ax
from algebrax.verification import semiring_elements_equal, verify_peter_weyl_laws

np = pytest.importorskip('numpy')
spla = pytest.importorskip('scipy.linalg')
spsig = pytest.importorskip('scipy.signal')
hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_dft_idft_and_hilbert() -> None:
    """Verify ax.harmonic.dft, idft, and hilbert against np.fft and scipy.signal.hilbert."""
    rng = np.random.default_rng(777)
    n = 8
    signal_arr = rng.standard_normal(n)
    signal_dict = {i: float(signal_arr[i]) for i in range(n)}

    # 1. Forward DFT vs np.fft.fft
    ax_freq = ax.harmonic.dft(signal_dict, n=n)
    np_freq = np.fft.fft(signal_arr)
    for k in range(n):
        ax_val = ax_freq.get(k, 0.0j)
        np_val = complex(np_freq[k])
        assert math.isclose(ax_val.real, np_val.real, rel_tol=1e-10, abs_tol=1e-10)
        assert math.isclose(ax_val.imag, np_val.imag, rel_tol=1e-10, abs_tol=1e-10)

    # 2. Inverse IDFT vs np.fft.ifft (and exact signal recovery)
    ax_time = ax.harmonic.idft(ax_freq, n=n)
    for i in range(n):
        rec_val = ax_time.get(i, 0.0j)
        assert math.isclose(rec_val.real, float(signal_arr[i]), rel_tol=1e-10, abs_tol=1e-10)
        assert abs(rec_val.imag) < 1e-10

    # 3. Analytic Hilbert signal vs scipy.signal.hilbert
    ax_hilb = ax.harmonic.hilbert(signal_dict, n=n)
    sp_hilb = spsig.hilbert(signal_arr)
    for i in range(n):
        ax_val = ax_hilb.get(i, 0.0j)
        sp_val = complex(sp_hilb[i])
        assert math.isclose(ax_val.real, sp_val.real, rel_tol=1e-10, abs_tol=1e-10)
        assert math.isclose(ax_val.imag, sp_val.imag, rel_tol=1e-10, abs_tol=1e-10)


def test_differential_convolve_and_deconvolve() -> None:
    """Verify ax.harmonic.convolve against np.convolve and deconvolve circular inversion."""
    f_arr = np.array([1.5, -2.0, 3.0, 0.5, 4.0])
    g_arr = np.array([0.5, 2.0, -1.0])

    f_dict = {i: float(f_arr[i]) for i in range(len(f_arr))}
    g_dict = {i: float(g_arr[i]) for i in range(len(g_arr))}

    ax_conv = ax.harmonic.convolve(f_dict, g_dict)
    np_conv = np.convolve(f_arr, g_arr)
    for k, expected in enumerate(np_conv):
        assert math.isclose(ax_conv.get(k, 0.0), float(expected), rel_tol=1e-12, abs_tol=1e-12)

    n = 8
    f_pad = {i: float(f_arr[i]) if i < len(f_arr) else 0.0 for i in range(n)}
    g_pad = {i: float(g_arr[i]) if i < len(g_arr) else 0.0 for i in range(n)}
    circ_conv = ax.harmonic.convolve(f_pad, g_pad, key_op=lambda x, y: (x + y) % n)
    recovered = ax.harmonic.deconvolve(circ_conv, g_pad)
    for i in range(len(f_arr)):
        assert math.isclose(recovered.get(i, 0.0j).real, float(f_arr[i]), rel_tol=1e-9, abs_tol=1e-9)


def test_differential_walsh_hadamard_vs_scipy_hadamard() -> None:
    """Verify ax.harmonic.walsh_hadamard and iwalsh_hadamard against scipy.linalg.hadamard."""
    rng = np.random.default_rng(888)
    n = 8
    sig_arr = rng.standard_normal(n)
    sig_dict = {i: float(sig_arr[i]) for i in range(n)}

    h_mat = spla.hadamard(n)
    expected_wht = h_mat @ sig_arr

    ax_wht = ax.harmonic.walsh_hadamard(sig_dict, n=n)
    for k in range(n):
        assert math.isclose(ax_wht.get(k, 0.0), float(expected_wht[k]), rel_tol=1e-11, abs_tol=1e-11)

    ax_iwht = ax.harmonic.iwalsh_hadamard(ax_wht, n=n)
    for i in range(n):
        assert math.isclose(ax_iwht.get(i, 0.0), float(sig_arr[i]), rel_tol=1e-11, abs_tol=1e-11)


def test_differential_z_transform_and_convolution_theorem() -> None:
    """Verify ax.harmonic.z_transform against polynomial evaluation and Z-convolution theorem."""
    f = {0: 1.0, 1: -0.5, 2: 2.0, 3: 1.5}
    g = {0: 2.0, 1: 1.0, 2: -1.0}
    z = 1.2 + 0.5j

    f_coeffs_desc = [f[3], f[2], f[1], f[0]]
    np_z_val = complex(np.polyval(f_coeffs_desc, 1.0 / z))
    ax_z_val = ax.harmonic.z_transform(f, z)
    assert math.isclose(ax_z_val.real, np_z_val.real, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(ax_z_val.imag, np_z_val.imag, rel_tol=1e-12, abs_tol=1e-12)

    conv_fg = ax.harmonic.convolve(f, g)
    z_conv = ax.harmonic.z_transform(conv_fg, z)
    z_prod = ax.harmonic.z_transform(f, z) * ax.harmonic.z_transform(g, z)
    assert math.isclose(z_conv.real, z_prod.real, rel_tol=1e-11, abs_tol=1e-11)
    assert math.isclose(z_conv.imag, z_prod.imag, rel_tol=1e-11, abs_tol=1e-11)

    rec = ax.harmonic.iz_transform(lambda z_pt: ax.harmonic.z_transform(f, z_pt), signal_length=4, radius=1.0)
    for k, expected in f.items():
        assert math.isclose(rec.get(k, 0j).real, expected, rel_tol=1e-9, abs_tol=1e-9)


def test_differential_lorentz_boost_minkowski_invariance() -> None:
    """Verify ax.clifford.lorentz_boost preserves Minkowski spacetime interval s^2 = t^2 - x^2 - y^2 - z^2."""
    vec = {0: 5.0, 1: 2.0, 2: -1.0, 3: 1.5}
    beta = 0.6

    boosted = ax.clifford.lorentz_boost(vec, beta=beta, axis=1)

    s2_orig = vec[0] ** 2 - vec[1] ** 2 - vec[2] ** 2 - vec[3] ** 2
    s2_boost = boosted[0] ** 2 - boosted[1] ** 2 - boosted[2] ** 2 - boosted[3] ** 2
    assert math.isclose(s2_orig, s2_boost, rel_tol=1e-11, abs_tol=1e-11)

    recovered = ax.clifford.lorentz_boost(boosted, beta=-beta, axis=1)
    assert semiring_elements_equal(recovered, vec, tol=1e-11)


def test_differential_gelfand_and_legendre_fenchel_transforms() -> None:
    """Verify gelfand_transform against DFT/WHT characters and legendre_fenchel convex conjugation."""
    n = 8
    sig = {0: 1.5, 1: -0.5, 3: 2.0, 5: -1.0, 7: 0.75}
    fourier_chars = {k: (lambda m, freq=k: complex(np.exp(-2j * np.pi * freq * m / n))) for k in range(n)}
    gelfand_dft = ax.harmonic.gelfand_transform(sig, fourier_chars)
    direct_dft = ax.harmonic.dft(sig, n=n)
    for k in range(n):
        assert abs(gelfand_dft.get(k, 0j) - direct_dft.get(k, 0j)) < 1e-11

    walsh_chars = {k: (lambda m, freq=k: -1.0 if (freq & m).bit_count() % 2 == 1 else 1.0) for k in range(n)}
    gelfand_wht = ax.harmonic.gelfand_transform(sig, walsh_chars)
    direct_wht = ax.harmonic.walsh_hadamard(sig, n=n)
    for k in range(n):
        assert math.isclose(float(gelfand_wht.get(k, 0.0)), direct_wht.get(k, 0.0), rel_tol=1e-12, abs_tol=1e-12)

    quad_signal = {x: 0.5 * float(x * x) for x in range(-10, 11)}
    f_conj: dict[int, float] = {}
    for s in range(-8, 9):
        val = ax.harmonic.legendre_fenchel(quad_signal, slope=float(s))
        f_conj[s] = val
        assert math.isclose(val, 0.5 * float(s * s), rel_tol=1e-12, abs_tol=1e-12)
        for x, fx in quad_signal.items():
            assert fx + val >= s * x - 1e-12

    for x in range(-6, 7):
        f_biconj = ax.harmonic.legendre_fenchel(f_conj, slope=float(x))
        assert math.isclose(f_biconj, quad_signal[x], rel_tol=1e-12, abs_tol=1e-12)


# =============================================================================
# Non-Abelian Group Fourier, Peter-Weyl & Diaconis Mixing Differential Oracles
# =============================================================================


def _build_non_abelian_group_cases():
    s3 = ax.group.symmetric_group(3)
    s3_irreps = {
        'triv': ax.rep.trivial_rep(s3),
        'sign': ax.rep.symmetric_sign_rep(3),
        'std': ax.rep.unitarize_representation(ax.rep.symmetric_standard_rep(3), s3),
    }

    d8 = ax.group.dihedral_group(4)
    d8_irreps = {
        'A1': ax.rep.trivial_rep(d8),
        'A2': ax.rep.ExplicitGroupRep(
            {g: {0: {0: 1.0 if g.startswith('r') else -1.0}} for g in d8.elements}, 1
        ),
        'B1': ax.rep.ExplicitGroupRep(
            {g: {0: {0: float((-1) ** int(g[1:]))}} for g in d8.elements}, 1
        ),
        'B2': ax.rep.ExplicitGroupRep(
            {
                g: {0: {0: float((-1) ** int(g[1:])) * (1.0 if g.startswith('r') else -1.0)}}
                for g in d8.elements
            },
            1,
        ),
        'E': ax.rep.dihedral_rep(4, k=1),
    }

    q8 = ax.group.quaternion_group()

    def _q8_sign(pos: set[str]):
        return ax.rep.ExplicitGroupRep({g: {0: {0: 1.0 if g in pos else -1.0}} for g in q8.elements}, 1)

    q8_irreps = {
        'triv': ax.rep.trivial_rep(q8),
        'chi_i': _q8_sign({'1', '-1', 'i', '-i'}),
        'chi_j': _q8_sign({'1', '-1', 'j', '-j'}),
        'chi_k': _q8_sign({'1', '-1', 'k', '-k'}),
        'pauli': ax.rep.quaternion_rep(),
    }
    return [('S_3', s3, s3_irreps), ('D_8', d8, d8_irreps), ('Q_8', q8, q8_irreps)]


def test_differential_cyclic_group_ft_vs_numpy_fft() -> None:
    """Verify group_fourier_transform on C_n against np.fft.fft (k <-> -k mod n convention)."""
    rng = np.random.default_rng(230)
    n = 8
    c8 = ax.group.cyclic_group(n)
    irreps = {k: ax.rep.cyclic_rep(n, k) for k in range(n)}
    arr = rng.standard_normal(n) + 1j * rng.standard_normal(n)
    sig = {i: complex(arr[i]) for i in range(n)}

    gft = ax.harmonic.group_fourier_transform(sig, irreps)
    np_fft = np.fft.fft(arr)
    for k in range(n):
        assert cmath.isclose(gft[k].get(0, {}).get(0, 0j), complex(np_fft[(-k) % n]), rel_tol=1e-10, abs_tol=1e-10)

    rec = ax.harmonic.inverse_group_fourier_transform(gft, c8, irreps)
    for i in range(n):
        assert cmath.isclose(rec.get(i, 0j), complex(arr[i]), rel_tol=1e-10, abs_tol=1e-10)


def test_differential_non_abelian_convolution_vs_regular_rep_numpy() -> None:
    """Verify Peter-Weyl spectral convolution on S_3, D_8, Q_8 against dense NumPy regular-rep matmul."""
    rng = np.random.default_rng(2026)
    for name, group, irreps in _build_non_abelian_group_cases():
        elems = list(group.elements)
        order = len(elems)
        idx = {g: i for i, g in enumerate(elems)}
        reg = ax.rep.regular_rep(group)

        f_vals = rng.standard_normal(order) + 1j * rng.standard_normal(order)
        h_vals = rng.standard_normal(order) + 1j * rng.standard_normal(order)
        sig_f = {elems[i]: complex(f_vals[i]) for i in range(order)}
        sig_h = {elems[i]: complex(h_vals[i]) for i in range(order)}

        # Dense left-regular matrix operator sum_g f(g) rho_reg(g) applied to h vector
        reg_op = np.zeros((order, order), dtype=np.complex128)
        for g, fg in sig_f.items():
            mat = reg(g)
            dense_g = np.zeros((order, order), dtype=np.complex128)
            for r, row in mat.items():
                for c, val in row.items():
                    dense_g[r, c] = complex(val)
            reg_op += fg * dense_g
        expected_conv = reg_op @ h_vals

        actual_conv = ax.harmonic.group_spectral_convolve(sig_f, sig_h, group, irreps)
        for g in elems:
            assert cmath.isclose(
                actual_conv.get(g, 0j),
                complex(expected_conv[idx[g]]),
                rel_tol=1e-9,
                abs_tol=1e-9,
            ), f'Mismatch on {name} at element {g!r}'

        laws = verify_peter_weyl_laws(sig_f, sig_h, group, irreps)
        assert all(laws.values()), f'Peter-Weyl laws failed on {name}: {laws}'


def test_differential_spectral_markov_walk_and_diaconis_vs_numpy_matrix_power() -> None:
    """Verify spectral_markov_walk vs np.linalg.matrix_power on Cayley transition matrices and Diaconis bound."""
    for name, group, irreps in _build_non_abelian_group_cases():
        elems = list(group.elements)
        order = len(elems)
        idx = {g: i for i, g in enumerate(elems)}
        e = group.identity

        # Lazy generating walk: 0.4 stay at identity, 0.3 on elems[1], 0.3 on elems[2]
        step_dist = {e: 0.4, elems[1]: 0.3, elems[2]: 0.3}

        # Build dense Cayley transition matrix T_{x, y} = P(x * y^{-1}) so (T^k e_id)_x = P^{*k}(x)
        t_mat = np.zeros((order, order), dtype=np.float64)
        for u, p_u in step_dist.items():
            for y in elems:
                x = group.mul(u, y)
                t_mat[idx[x], idx[y]] += p_u

        e_id = np.zeros(order, dtype=np.float64)
        e_id[idx[e]] = 1.0
        non_triv = {k: v for k, v in irreps.items() if k not in ('triv', 'A1')}

        for k in (0, 1, 2, 5, 10):
            np_pk = np.linalg.matrix_power(t_mat, k) @ e_id
            ax_pk = ax.harmonic.spectral_markov_walk(step_dist, k, group, irreps)
            for g in elems:
                assert math.isclose(
                    ax_pk.get(g, 0.0),
                    float(np_pk[idx[g]]),
                    rel_tol=1e-9,
                    abs_tol=1e-9,
                ), f'Markov walk mismatch on {name} at k={k}, g={g!r}'

            exact_tv = 0.5 * float(np.sum(np.abs(np_pk - 1.0 / order)))
            bound = ax.harmonic.diaconis_upper_bound(step_dist, k, order, non_triv)
            assert exact_tv <= bound + 1e-11, f'Diaconis bound violated on {name} at k={k}'

            # Exact NumPy Frobenius-norm oracle for the Diaconis bound itself
            oracle_sq = 0.0
            for rho in non_triv.values():
                d = rho.dimension
                p_hat = np.zeros((d, d), dtype=np.complex128)
                for g_elem, prob in step_dist.items():
                    mat = rho(g_elem)
                    for r, row in mat.items():
                        for c, val in row.items():
                            p_hat[r, c] += prob * complex(val)
                p_hat_k = np.eye(d, dtype=np.complex128) if k == 0 else np.linalg.matrix_power(p_hat, k)
                oracle_sq += d * float(np.sum(np.abs(p_hat_k) ** 2))
            oracle_bound = 0.5 * math.sqrt(oracle_sq)
            assert math.isclose(bound, oracle_bound, rel_tol=1e-10, abs_tol=1e-10)


def test_differential_complex_cholesky_and_unitarization_vs_numpy() -> None:
    """Verify Hermitian cholesky and complex unitarize_representation against np.linalg.cholesky."""
    rng = np.random.default_rng(2309)
    a_np = rng.standard_normal((4, 4)) + 1j * rng.standard_normal((4, 4))
    h_np = a_np.conj().T @ a_np + np.eye(4, dtype=np.complex128)
    h_sp = {r: {c: complex(h_np[r, c]) for c in range(4)} for r in range(4)}

    l_ax = ax.matrix.cholesky(h_sp)
    l_np = np.linalg.cholesky(h_np)
    for r in range(4):
        for c in range(4):
            assert cmath.isclose(complex(l_ax.get(r, {}).get(c, 0j)), complex(l_np[r, c]), rel_tol=1e-9, abs_tol=1e-9)

    # Complex conjugated Q_8 representation unitarized vs dense NumPy Gram Cholesky
    q8 = ax.group.quaternion_group()
    pauli = ax.rep.quaternion_rep()
    p_np = np.array([[1.0 + 0.5j, -0.75 + 1.25j], [0.5 - 0.25j, 1.5 + 0.0j]], dtype=np.complex128)
    p_inv_np = np.linalg.inv(p_np)

    skew_mats = {}
    for g in q8.elements:
        g_np = np.zeros((2, 2), dtype=np.complex128)
        for r, row in pauli(g).items():
            for c, val in row.items():
                g_np[r, c] = complex(val)
        conj_np = p_np @ g_np @ p_inv_np
        skew_mats[g] = {r: {c: complex(conj_np[r, c]) for c in range(2)} for r in range(2)}

    skew_rep = ax.rep.ExplicitGroupRep(matrices=skew_mats, dimension=2)
    unit_rep = ax.rep.unitarize_representation(skew_rep, q8)
    assert ax.rep.is_unitary_representation(unit_rep, q8)
    for g in q8.elements:
        u_np = np.zeros((2, 2), dtype=np.complex128)
        for r, row in unit_rep(g).items():
            for c, val in row.items():
                u_np[r, c] = complex(val)
        assert np.allclose(u_np.conj().T @ u_np, np.eye(2), atol=1e-10)
        assert cmath.isclose(complex(np.trace(u_np)), complex(pauli.trace(g)), abs_tol=1e-10)


small_float_st = st.floats(min_value=-20.0, max_value=20.0, allow_nan=False, allow_infinity=False)


@given(sig_list=st.lists(small_float_st, min_size=8, max_size=8))
@settings(max_examples=25)
def test_hypothesis_differential_dft_and_wht(sig_list: list[float]) -> None:
    """Property-test ax.harmonic.dft and walsh_hadamard against np.fft.fft and scipy.linalg.hadamard."""
    sig_np = np.array(sig_list, dtype=np.float64)
    sig_sp = {i: float(sig_np[i]) for i in range(8) if abs(sig_np[i]) > 1e-12}

    ax_dft = ax.harmonic.dft(sig_sp, n=8)
    np_dft = np.fft.fft(sig_np)
    for k in range(8):
        v_ax = ax_dft.get(k, 0.0j)
        v_np = complex(np_dft[k])
        assert math.isclose(v_ax.real, v_np.real, rel_tol=1e-8, abs_tol=1e-8)
        assert math.isclose(v_ax.imag, v_np.imag, rel_tol=1e-8, abs_tol=1e-8)

    ax_wht = ax.harmonic.walsh_hadamard(sig_sp, n=8)
    sp_wht = spla.hadamard(8) @ sig_np
    for k in range(8):
        assert math.isclose(ax_wht.get(k, 0.0), float(sp_wht[k]), rel_tol=1e-8, abs_tol=1e-8)


_S3_GROUP = ax.group.symmetric_group(3)
_S3_ELEMS = list(_S3_GROUP.elements)
_S3_IRREPS = {
    'triv': ax.rep.trivial_rep(_S3_GROUP),
    'sign': ax.rep.symmetric_sign_rep(3),
    'std': ax.rep.unitarize_representation(ax.rep.symmetric_standard_rep(3), _S3_GROUP),
}


@given(
    f_vals=st.lists(small_float_st, min_size=6, max_size=6),
    h_vals=st.lists(small_float_st, min_size=6, max_size=6),
)
@settings(max_examples=20)
def test_hypothesis_differential_s3_peter_weyl_and_plancherel(
    f_vals: list[float],
    h_vals: list[float],
) -> None:
    """Property-test S_3 GFT inversion, Plancherel energy, and spectral convolution vs direct group sum."""
    sig_f = {_S3_ELEMS[i]: f_vals[i] for i in range(6) if abs(f_vals[i]) > 1e-12}
    sig_h = {_S3_ELEMS[i]: h_vals[i] for i in range(6) if abs(h_vals[i]) > 1e-12}

    hat_f = ax.harmonic.group_fourier_transform(sig_f, _S3_IRREPS)
    rec_f = ax.harmonic.inverse_group_fourier_transform(hat_f, _S3_GROUP, _S3_IRREPS)
    for g in _S3_ELEMS:
        assert cmath.isclose(rec_f.get(g, 0j), complex(sig_f.get(g, 0.0)), rel_tol=1e-8, abs_tol=1e-8)

    time_energy = sum(abs(v) ** 2 for v in sig_f.values())
    freq_energy = ax.harmonic.plancherel_energy(hat_f, 6, _S3_IRREPS)
    assert math.isclose(time_energy, freq_energy, rel_tol=1e-8, abs_tol=1e-8)

    spec_conv = ax.harmonic.group_spectral_convolve(sig_f, sig_h, _S3_GROUP, _S3_IRREPS)
    direct_conv: dict[tuple[int, ...], complex] = {}
    for x, fx in sig_f.items():
        for y, hy in sig_h.items():
            xy = _S3_GROUP.mul(x, y)
            direct_conv[xy] = direct_conv.get(xy, 0j) + fx * hy
    for g in _S3_ELEMS:
        assert cmath.isclose(spec_conv.get(g, 0j), direct_conv.get(g, 0j), rel_tol=1e-8, abs_tol=1e-8)

