"""Comparative (Differential) verification — Signal Transforms, Gelfand, Legendre-Fenchel & Lorentz Boost.

Verifies AlgebraX signal processing and harmonic analysis transforms (DFT/IDFT, Hilbert,
convolution/deconvolution, Walsh-Hadamard, Z-transform, Gelfand, Legendre-Fenchel, Lorentz boost)
against NumPy FFT, SciPy signal/linalg, and analytical oracles.
"""

from __future__ import annotations

import math

import pytest

import algebrax as ax
from algebrax.verification import semiring_elements_equal

np = pytest.importorskip('numpy')
spla = pytest.importorskip('scipy.linalg')
spsig = pytest.importorskip('scipy.signal')
hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_dft_idft_and_hilbert() -> None:
    """Verify ax.transforms.dft, idft, and hilbert against np.fft and scipy.signal.hilbert."""
    rng = np.random.default_rng(777)
    n = 8
    signal_arr = rng.standard_normal(n)
    signal_dict = {i: float(signal_arr[i]) for i in range(n)}

    # 1. Forward DFT vs np.fft.fft
    ax_freq = ax.transforms.dft(signal_dict, n=n)
    np_freq = np.fft.fft(signal_arr)
    for k in range(n):
        ax_val = ax_freq.get(k, 0.0j)
        np_val = complex(np_freq[k])
        assert math.isclose(ax_val.real, np_val.real, rel_tol=1e-10, abs_tol=1e-10)
        assert math.isclose(ax_val.imag, np_val.imag, rel_tol=1e-10, abs_tol=1e-10)

    # 2. Inverse IDFT vs np.fft.ifft (and exact signal recovery)
    ax_time = ax.transforms.idft(ax_freq, n=n)
    for i in range(n):
        rec_val = ax_time.get(i, 0.0j)
        assert math.isclose(rec_val.real, float(signal_arr[i]), rel_tol=1e-10, abs_tol=1e-10)
        assert abs(rec_val.imag) < 1e-10

    # 3. Analytic Hilbert signal vs scipy.signal.hilbert
    ax_hilb = ax.transforms.hilbert(signal_dict, n=n)
    sp_hilb = spsig.hilbert(signal_arr)
    for i in range(n):
        ax_val = ax_hilb.get(i, 0.0j)
        sp_val = complex(sp_hilb[i])
        assert math.isclose(ax_val.real, sp_val.real, rel_tol=1e-10, abs_tol=1e-10)
        assert math.isclose(ax_val.imag, sp_val.imag, rel_tol=1e-10, abs_tol=1e-10)


def test_differential_convolve_and_deconvolve() -> None:
    """Verify ax.transforms.convolve against np.convolve and deconvolve circular inversion."""
    f_arr = np.array([1.5, -2.0, 3.0, 0.5, 4.0])
    g_arr = np.array([0.5, 2.0, -1.0])

    f_dict = {i: float(f_arr[i]) for i in range(len(f_arr))}
    g_dict = {i: float(g_arr[i]) for i in range(len(g_arr))}

    ax_conv = ax.transforms.convolve(f_dict, g_dict)
    np_conv = np.convolve(f_arr, g_arr)
    for k, expected in enumerate(np_conv):
        assert math.isclose(ax_conv.get(k, 0.0), float(expected), rel_tol=1e-12, abs_tol=1e-12)

    n = 8
    f_pad = {i: float(f_arr[i]) if i < len(f_arr) else 0.0 for i in range(n)}
    g_pad = {i: float(g_arr[i]) if i < len(g_arr) else 0.0 for i in range(n)}
    circ_conv = ax.transforms.convolve(f_pad, g_pad, key_op=lambda x, y: (x + y) % n)
    recovered = ax.transforms.deconvolve(circ_conv, g_pad)
    for i in range(len(f_arr)):
        assert math.isclose(recovered.get(i, 0.0j).real, float(f_arr[i]), rel_tol=1e-9, abs_tol=1e-9)


def test_differential_walsh_hadamard_vs_scipy_hadamard() -> None:
    """Verify ax.transforms.walsh_hadamard and iwalsh_hadamard against scipy.linalg.hadamard."""
    rng = np.random.default_rng(888)
    n = 8
    sig_arr = rng.standard_normal(n)
    sig_dict = {i: float(sig_arr[i]) for i in range(n)}

    h_mat = spla.hadamard(n)
    expected_wht = h_mat @ sig_arr

    ax_wht = ax.transforms.walsh_hadamard(sig_dict, n=n)
    for k in range(n):
        assert math.isclose(ax_wht.get(k, 0.0), float(expected_wht[k]), rel_tol=1e-11, abs_tol=1e-11)

    ax_iwht = ax.transforms.iwalsh_hadamard(ax_wht, n=n)
    for i in range(n):
        assert math.isclose(ax_iwht.get(i, 0.0), float(sig_arr[i]), rel_tol=1e-11, abs_tol=1e-11)


def test_differential_z_transform_and_convolution_theorem() -> None:
    """Verify ax.transforms.z_transform against polynomial evaluation and Z-convolution theorem."""
    f = {0: 1.0, 1: -0.5, 2: 2.0, 3: 1.5}
    g = {0: 2.0, 1: 1.0, 2: -1.0}
    z = 1.2 + 0.5j

    f_coeffs_desc = [f[3], f[2], f[1], f[0]]
    np_z_val = complex(np.polyval(f_coeffs_desc, 1.0 / z))
    ax_z_val = ax.transforms.z_transform(f, z)
    assert math.isclose(ax_z_val.real, np_z_val.real, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(ax_z_val.imag, np_z_val.imag, rel_tol=1e-12, abs_tol=1e-12)

    conv_fg = ax.transforms.convolve(f, g)
    z_conv = ax.transforms.z_transform(conv_fg, z)
    z_prod = ax.transforms.z_transform(f, z) * ax.transforms.z_transform(g, z)
    assert math.isclose(z_conv.real, z_prod.real, rel_tol=1e-11, abs_tol=1e-11)
    assert math.isclose(z_conv.imag, z_prod.imag, rel_tol=1e-11, abs_tol=1e-11)

    rec = ax.transforms.iz_transform(lambda z_pt: ax.transforms.z_transform(f, z_pt), signal_length=4, radius=1.0)
    for k, expected in f.items():
        assert math.isclose(rec.get(k, 0j).real, expected, rel_tol=1e-9, abs_tol=1e-9)


def test_differential_lorentz_boost_minkowski_invariance() -> None:
    """Verify ax.transforms.lorentz_boost preserves Minkowski spacetime interval s^2 = t^2 - x^2 - y^2 - z^2."""
    vec = {0: 5.0, 1: 2.0, 2: -1.0, 3: 1.5}
    beta = 0.6

    boosted = ax.transforms.lorentz_boost(vec, beta=beta, axis=1)

    s2_orig = vec[0] ** 2 - vec[1] ** 2 - vec[2] ** 2 - vec[3] ** 2
    s2_boost = boosted[0] ** 2 - boosted[1] ** 2 - boosted[2] ** 2 - boosted[3] ** 2
    assert math.isclose(s2_orig, s2_boost, rel_tol=1e-11, abs_tol=1e-11)

    recovered = ax.transforms.lorentz_boost(boosted, beta=-beta, axis=1)
    assert semiring_elements_equal(recovered, vec, tol=1e-11)


def test_differential_gelfand_and_legendre_fenchel_transforms() -> None:
    """Verify gelfand_transform against DFT/WHT characters and legendre_fenchel convex conjugation."""
    n = 8
    sig = {0: 1.5, 1: -0.5, 3: 2.0, 5: -1.0, 7: 0.75}
    fourier_chars = {k: (lambda m, freq=k: complex(np.exp(-2j * np.pi * freq * m / n))) for k in range(n)}
    gelfand_dft = ax.transforms.gelfand_transform(sig, fourier_chars)
    direct_dft = ax.transforms.dft(sig, n=n)
    for k in range(n):
        assert abs(gelfand_dft.get(k, 0j) - direct_dft.get(k, 0j)) < 1e-11

    walsh_chars = {k: (lambda m, freq=k: -1.0 if (freq & m).bit_count() % 2 == 1 else 1.0) for k in range(n)}
    gelfand_wht = ax.transforms.gelfand_transform(sig, walsh_chars)
    direct_wht = ax.transforms.walsh_hadamard(sig, n=n)
    for k in range(n):
        assert math.isclose(float(gelfand_wht.get(k, 0.0)), direct_wht.get(k, 0.0), rel_tol=1e-12, abs_tol=1e-12)

    quad_signal = {x: 0.5 * float(x * x) for x in range(-10, 11)}
    f_conj: dict[int, float] = {}
    for s in range(-8, 9):
        val = ax.transforms.legendre_fenchel(quad_signal, slope=float(s))
        f_conj[s] = val
        assert math.isclose(val, 0.5 * float(s * s), rel_tol=1e-12, abs_tol=1e-12)
        for x, fx in quad_signal.items():
            assert fx + val >= s * x - 1e-12

    for x in range(-6, 7):
        f_biconj = ax.transforms.legendre_fenchel(f_conj, slope=float(x))
        assert math.isclose(f_biconj, quad_signal[x], rel_tol=1e-12, abs_tol=1e-12)


small_float_st = st.floats(min_value=-20.0, max_value=20.0, allow_nan=False, allow_infinity=False)


@given(sig_list=st.lists(small_float_st, min_size=8, max_size=8))
@settings(max_examples=25)
def test_hypothesis_differential_dft_and_wht(sig_list: list[float]) -> None:
    """Property-test ax.transforms.dft and walsh_hadamard against np.fft.fft and scipy.linalg.hadamard."""
    sig_np = np.array(sig_list, dtype=np.float64)
    sig_sp = {i: float(sig_np[i]) for i in range(8) if abs(sig_np[i]) > 1e-12}

    ax_dft = ax.transforms.dft(sig_sp, n=8)
    np_dft = np.fft.fft(sig_np)
    for k in range(8):
        v_ax = ax_dft.get(k, 0.0j)
        v_np = complex(np_dft[k])
        assert math.isclose(v_ax.real, v_np.real, rel_tol=1e-8, abs_tol=1e-8)
        assert math.isclose(v_ax.imag, v_np.imag, rel_tol=1e-8, abs_tol=1e-8)

    ax_wht = ax.transforms.walsh_hadamard(sig_sp, n=8)
    sp_wht = spla.hadamard(8) @ sig_np
    for k in range(8):
        assert math.isclose(ax_wht.get(k, 0.0), float(sp_wht[k]), rel_tol=1e-8, abs_tol=1e-8)
