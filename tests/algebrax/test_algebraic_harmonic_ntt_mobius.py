"""Unit and falsification tests for Algebraic Signal Processing, Exact NTT, and Fast Boolean Möbius Transforms."""

from __future__ import annotations

import math
from fractions import Fraction
from unittest.mock import patch

import pytest

import algebrax as ax
from algebrax.algebra import (
    CommPolynomialAlgebra,
    CommQuotientRing,
    IntegerModuloIdeal,
    ModularField,
    PolynomialModulusIdeal,
    StandardField,
)
from algebrax.algebra._number_theory import (
    int_divisors,
    is_probable_prime,
    pollard_rho,
    prime_factorization,
)
from algebrax.harmonic import (
    AlgebraicSignalModel,
    dct,
    fast_mobius_transform,
    fast_zeta_transform,
    find_primitive_root_of_unity,
    idct,
    intt,
    lattice_join_convolve,
    lattice_meet_convolve,
    ntt,
    ntt_convolve,
)
from algebrax.lattice import divisor_lattice, partition_lattice, power_set_lattice
from algebrax.semiring import BooleanSemiring, TropicalSemiring
from algebrax.verification import (
    verify_algebraic_signal_laws,
    verify_boolean_mobius_laws,
    verify_comm_ring_laws,
    verify_ntt_laws,
)

GOLDILOCKS_PRIME = (1 << 64) - (1 << 32) + 1  # 18446744069414584321
NTT_PRIME = 998244353


# =============================================================================
# 1. Shared Number Theory & ModularField Unit-Group Helpers
# =============================================================================


def test_number_theory_primality_and_factorization() -> None:
    for p in (2, 3, 5, 17, 97, 7681, NTT_PRIME, GOLDILOCKS_PRIME):
        assert is_probable_prime(p) is True

    # Include Carmichael numbers (561, 1729), strong pseudoprime 341550071728321,
    # and the smallest 12-base strong pseudoprime 318665857834031151167461 (caught by 13th base 41)
    for c in (
        -7,
        0,
        1,
        4,
        9,
        15,
        49,
        561,
        1729,
        341550071728321,
        318665857834031151167461,
        GOLDILOCKS_PRIME - 2,
    ):
        assert is_probable_prime(c) is False

    assert is_probable_prime(True) is False

    # Perfect squares (regression check for Pollard's rho)
    assert pollard_rho(49) == 7
    assert pollard_rho(997 * 997) == 997
    assert prime_factorization(1) == {}
    assert prime_factorization(360) == {2: 3, 3: 2, 5: 1}
    assert list(prime_factorization(360).keys()) == [2, 3, 5]
    assert prime_factorization(NTT_PRIME - 1) == {2: 23, 7: 1, 17: 1}
    assert int_divisors(12) == [1, 2, 3, 4, 6, 12]
    assert int_divisors(-12) == [1, 2, 3, 4, 6, 12]

    for bad_val in (0, -12):
        with pytest.raises(ValueError):
            prime_factorization(bad_val)
    with pytest.raises(ValueError):
        int_divisors(0)
    for bad_type in (True, False, 0.0, '12'):
        with pytest.raises(TypeError):
            int_divisors(bad_type)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        prime_factorization(True)
    for bad_rho in (-15, 0, 1):
        with pytest.raises(ValueError):
            pollard_rho(bad_rho)
    for bad_rho_t in (True, False, 4.0):
        with pytest.raises(TypeError):
            pollard_rho(bad_rho_t)  # type: ignore[arg-type]


def test_modular_field_64bit_and_unit_group_helpers() -> None:
    # 64-bit Goldilocks prime instantiates instantaneously via Miller-Rabin
    gf64 = ModularField(GOLDILOCKS_PRIME)
    g64 = gf64.primitive_root()
    assert gf64.multiplicative_order(g64) == GOLDILOCKS_PRIME - 1

    w64 = gf64.nth_root_of_unity(16)
    assert pow(w64, 16, GOLDILOCKS_PRIME) == 1
    assert pow(w64, 8, GOLDILOCKS_PRIME) == GOLDILOCKS_PRIME - 1

    # Small fields & p=2 edge case
    f2 = ModularField(2)
    assert f2.primitive_root() == 1
    assert f2.multiplicative_order(1) == 1
    assert f2.nth_root_of_unity(1) == 1

    f17 = ModularField(17)
    g17 = f17.primitive_root()
    assert f17.multiplicative_order(g17) == 16
    assert f17.multiplicative_order(1) == 1
    assert f17.multiplicative_order(16) == 2

    with pytest.raises(ZeroDivisionError):
        f17.multiplicative_order(0)
    with pytest.raises(ValueError):
        f17.nth_root_of_unity(3)  # 3 does not divide 16
    with pytest.raises(ValueError):
        f17.nth_root_of_unity(0)
    with pytest.raises(TypeError):
        f17.nth_root_of_unity(True)


# =============================================================================
# 2. CommPolynomialAlgebra & PolynomialModulusIdeal
# =============================================================================


def test_comm_polynomial_algebra_and_quotient_soundness() -> None:
    f17 = ModularField(17)
    poly = CommPolynomialAlgebra(f17)

    samples = [{}, {0: 1}, {1: 2, 0: 3}, {2: 5, 1: 1, 0: 7}]
    laws = verify_comm_ring_laws(poly, samples)
    assert all(laws.values()), f'CommRing laws failed: {laws}'

    # Rejects non-CommRing carriers
    with pytest.raises(TypeError):
        CommPolynomialAlgebra(TropicalSemiring())  # type: ignore[arg-type]

    # Compatible with CommQuotientRing via PolynomialModulusIdeal
    ideal = PolynomialModulusIdeal(f17, {4: 1, 0: 16})  # x^4 - 1 mod 17
    assert ideal.coeff_ring is f17
    qring = CommQuotientRing(poly, ideal)
    prod = qring.mul({3: 1}, {2: 1})  # x^5 = x mod (x^4 - 1)
    assert prod == {1: 1}


def test_polynomial_modulus_ideal_monic_and_non_monic_and_guards() -> None:
    # Monic modulus allowed over non-Field CommRing (Z/6Z)
    z6 = CommQuotientRing(StandardField(int), IntegerModuloIdeal(6))
    monic_ideal = PolynomialModulusIdeal(z6, {2: 1, 0: 5})  # x^2 - 1 mod 6
    assert monic_ideal.coeff_ring is z6
    assert monic_ideal.degree == 2
    assert monic_ideal.generator == {2: 1, 0: 5}
    assert monic_ideal.modulus == {2: 1, 0: 5}
    assert monic_ideal.reduce({3: 2, 1: 1}) == {1: 3}  # 2x^3 + x = 3x mod (x^2 - 1)
    assert monic_ideal.contains({2: 2, 0: 4})
    assert {2: 2, 0: 4} in monic_ideal
    assert {1: 1} not in monic_ideal
    assert 'x^{2}' in monic_ideal._repr_latex_()

    # Non-monic modulus rejected over non-Field CommRing
    with pytest.raises(TypeError):
        PolynomialModulusIdeal(z6, {2: 2, 0: 1})

    # Non-CommRing rejected (e.g., TropicalSemiring)
    with pytest.raises(TypeError):
        PolynomialModulusIdeal(TropicalSemiring(), {1: 0.0})  # type: ignore[arg-type]

    # Non-monic modulus accepted over Field (e.g., Chebyshev T_3(x) = 4x^3 - 3x over Q)
    q_field = StandardField(Fraction)
    cheb_ideal = PolynomialModulusIdeal(q_field, {3: Fraction(4), 1: Fraction(-3)})
    assert cheb_ideal.degree == 3
    assert cheb_ideal.reduce({3: Fraction(4)}) == {1: Fraction(3)}
    assert {3: Fraction(4), 1: Fraction(-3)} in cheb_ideal

    # Degree-0 unit ideal
    unit_ideal = PolynomialModulusIdeal(q_field, {0: Fraction(5)})
    assert unit_ideal.degree == 0
    assert unit_ideal.reduce({2: Fraction(3), 0: Fraction(1)}) == {}
    assert {2: Fraction(3)} in unit_ideal

    # Validation guards
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(q_field, {})
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(q_field, {0: Fraction(0)})
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(q_field, {-1: Fraction(1)})
    with pytest.raises(TypeError):
        PolynomialModulusIdeal(q_field, {True: Fraction(1)})
    with pytest.raises(TypeError):
        AlgebraicSignalModel(q_field, {1: Fraction(1)})  # type: ignore[arg-type]


# =============================================================================
# 3. AlgebraicSignalModel & DCT-II / DCT-III
# =============================================================================


def test_algebraic_signal_model_cyclic_negacyclic_chebyshev_and_variety() -> None:
    q_field = StandardField(Fraction)
    poly_q = CommPolynomialAlgebra(q_field)

    # Cyclic shift model x^4 - 1
    cyclic = AlgebraicSignalModel(poly_q, {4: Fraction(1), 0: Fraction(-1)})
    assert cyclic.dimension == 4
    mx = cyclic.shift_matrix()
    assert mx == {
        1: {0: Fraction(1)},
        2: {1: Fraction(1)},
        3: {2: Fraction(1)},
        0: {3: Fraction(1)},
    }
    assert r'\dim = 4' in cyclic._repr_latex_()

    laws_c = verify_algebraic_signal_laws(
        cyclic,
        {0: Fraction(2), 1: Fraction(-1), 2: Fraction(3)},
        {1: Fraction(4), 3: Fraction(1)},
        {0: Fraction(1), 1: Fraction(2), 2: Fraction(-1), 3: Fraction(5)},
    )
    assert all(laws_c.values())

    # Chebyshev T_4(x) = 8x^4 - 8x^2 + 1
    cheb4 = AlgebraicSignalModel(poly_q, {4: Fraction(8), 2: Fraction(-8), 0: Fraction(1)})
    assert cheb4.dimension == 4
    laws_t4 = verify_algebraic_signal_laws(
        cheb4,
        {0: Fraction(1), 2: Fraction(3)},
        {1: Fraction(-2), 3: Fraction(1)},
        {0: Fraction(5), 1: Fraction(-1), 2: Fraction(2), 3: Fraction(4)},
    )
    assert all(laws_t4.values())

    # Bridge into algebrax.variety.AffineVariety
    var = cheb4.to_affine_variety()
    assert isinstance(var, ax.variety.AffineVariety)
    assert var.is_zero_dimensional()
    assert len(var.quotient_basis()) == 4

    # Guards
    with pytest.raises(ValueError):
        AlgebraicSignalModel(poly_q, {0: Fraction(1)})  # degree 0 rejected

    z6 = CommQuotientRing(StandardField(int), IntegerModuloIdeal(6))
    z6_model = AlgebraicSignalModel(CommPolynomialAlgebra(z6), {3: 1, 0: 5})
    with pytest.raises(TypeError):
        z6_model.to_affine_variety()


def test_dct_idct_roundtrip_parseval_and_guards() -> None:
    sig = {0: 1.5, 1: -2.0, 3: 0.75, 5: 3.25, 7: -1.0}
    spec = dct(sig, n=8)
    rec = idct(spec, n=8)

    for i in range(8):
        assert math.isclose(rec.get(i, 0.0), sig.get(i, 0.0), rel_tol=1e-11, abs_tol=1e-11)

    # Orthonormal Parseval energy conservation
    time_energy = sum(v * v for v in sig.values())
    freq_energy = sum(v * v for v in spec.values())
    assert math.isclose(time_energy, freq_energy, rel_tol=1e-11, abs_tol=1e-11)

    # Accepts Fraction inputs & empty signals
    frac_sig = {0: Fraction(1, 2), 2: Fraction(-3, 4)}
    frac_rec = idct(dct(frac_sig, n=4), n=4)
    assert math.isclose(frac_rec[0], 0.5, abs_tol=1e-11)
    assert math.isclose(frac_rec[2], -0.75, abs_tol=1e-11)
    assert dct({}, n=4) == {}
    assert idct({}) == {}

    # Guards
    with pytest.raises(ValueError):
        dct({0: 1.0}, n=0)
    with pytest.raises(ValueError):
        dct({-1: 1.0}, n=4)
    with pytest.raises(ValueError):
        dct({4: 1.0}, n=4)
    with pytest.raises(ValueError):
        dct({0: float('nan')}, n=4)
    with pytest.raises(TypeError):
        dct({0: True}, n=4)  # type: ignore[dict-item]


# =============================================================================
# 4. Exact Cyclic & Negacyclic NTT
# =============================================================================


@pytest.mark.parametrize(
    ('n', 'prime', 'negacyclic'),
    [
        (1, 17, False),
        (4, 17, False),
        (8, 17, False),
        (4, 17, True),
        (8, 17, True),
        (3, 31, False),  # non-power-of-2 cyclic
        (5, 31, False),  # non-power-of-2 cyclic
        (6, 31, False),  # composite non-power-of-2 cyclic
        (3, 31, True),   # non-power-of-2 negacyclic (2*3 = 6 | 30)
        (5, 31, True),   # non-power-of-2 negacyclic (2*5 = 10 | 30)
        (16, 7681, True),  # Ring-LWE parameter set
        (16, GOLDILOCKS_PRIME, False),
        (16, GOLDILOCKS_PRIME, True),
    ],
)
def test_ntt_laws_cyclic_and_negacyclic_all_regimes(n: int, prime: int, negacyclic: bool) -> None:
    a = {i: (i * 13 + 5) % prime for i in range(n) if (i * 13 + 5) % prime != 0} or {0: 1}
    b = {i: (i * 7 + 11) % prime for i in range(n) if (i * 7 + 11) % prime != 0} or {0: 2}
    laws = verify_ntt_laws(a, b, n, prime, negacyclic=negacyclic)
    assert all(laws.values()), f'NTT laws failed for n={n}, p={prime}, negacyclic={negacyclic}: {laws}'


def test_ntt_large_9digit_coefficients_zero_drift() -> None:
    """9-digit modular convolution mod 998244353 is bit-exact where float64 FFT overflows."""
    a = {0: 912345678, 1: 876543210, 2: 555555555, 3: 444444444}
    b = {0: 777777777, 1: 666666666, 2: 333333333, 3: 987654321}

    cyclic_laws = verify_ntt_laws(a, b, 8, NTT_PRIME, negacyclic=False)
    negacyclic_laws = verify_ntt_laws(a, b, 8, NTT_PRIME, negacyclic=True)
    assert all(cyclic_laws.values())
    assert all(negacyclic_laws.values())


def test_ntt_explicit_omega_validation_and_guards() -> None:
    p = 17
    w4 = find_primitive_root_of_unity(p, 4)
    w8 = find_primitive_root_of_unity(p, 8)
    sig = {0: 3, 1: 5, 2: 7, 3: 11}

    assert intt(ntt(sig, 4, p, w4), 4, p, w4) == sig
    assert intt(ntt(sig, 4, p, w8, negacyclic=True), 4, p, w8, negacyclic=True) == sig

    # Non-primitive omega rejected: 1 has order 1 != 4; 16 has order 2 != 4
    with pytest.raises(ValueError, match='not a primitive'):
        ntt(sig, 4, p, omega=1)
    with pytest.raises(ValueError, match='not a primitive'):
        ntt(sig, 4, p, omega=16)
    # Cyclic 4th root w4 has order 4, NOT 8 — rejected when negacyclic=True
    with pytest.raises(ValueError, match='not a primitive'):
        ntt(sig, 4, p, omega=w4, negacyclic=True)
    # Non-root & zero rejected
    with pytest.raises(ValueError):
        ntt(sig, 4, p, omega=3)
    with pytest.raises(ValueError):
        ntt(sig, 4, p, omega=0)
    # Divisibility & type guards
    with pytest.raises(ValueError):
        ntt({0: 1}, 3, 17)
    with pytest.raises(ValueError):
        ntt({0: 1}, 16, 17, negacyclic=True)  # 32 does not divide 16
    with pytest.raises(ValueError):
        ntt({4: 1}, 4, 17)
    with pytest.raises(TypeError):
        ntt({0: True}, 4, 17)  # type: ignore[dict-item]
    with pytest.raises(TypeError):
        ntt_convolve({0: 1}, {0: 1}, 4, 17, negacyclic='yes')  # type: ignore[arg-type]


# =============================================================================
# 5. Fast Boolean-Lattice Zeta / Möbius & FiniteLattice Convolutions
# =============================================================================


def test_fast_boolean_zeta_mobius_and_convolutions() -> None:
    f = {0b000: 2, 0b001: 3, 0b010: -1, 0b101: 4}
    g = {0b001: 5, 0b011: -2, 0b100: 7, 0b110: 1}

    # Python int arithmetic
    assert all(verify_boolean_mobius_laws(f, g, 3).values())

    # Exact Fraction field
    q_field = StandardField(Fraction)
    fq = {k: Fraction(v, 3) for k, v in f.items()}
    gq = {k: Fraction(v, 5) for k, v in g.items()}
    assert all(verify_boolean_mobius_laws(fq, gq, 3, ring=q_field).values())

    # Finite field F_17
    f17 = ModularField(17)
    fm = {k: v % 17 for k, v in f.items()}
    gm = {k: v % 17 for k, v in g.items()}
    assert all(verify_boolean_mobius_laws(fm, gm, 3, ring=f17).values())

    # n_bits = 0 edge case
    assert fast_zeta_transform({0: 7}, 0) == {0: 7}
    assert fast_mobius_transform({0: 7}, 0) == {0: 7}
    assert lattice_join_convolve({0: 3}, {0: 4}, 0) == {0: 12}
    assert lattice_meet_convolve({0: 3}, {0: 4}, 0) == {0: 12}


def test_fast_zeta_subtraction_free_semirings_and_guards() -> None:
    # Tropical min-plus FZT: (Z_down f)(S) = min_{A <= S} f(A)
    trop = TropicalSemiring()
    sig_t = {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 9.0}
    z_down = fast_zeta_transform(sig_t, 2, direction='down', semiring=trop)
    assert z_down == {0b00: 10.0, 0b01: 4.0, 0b10: 7.0, 0b11: 4.0}
    z_up = fast_zeta_transform(sig_t, 2, direction='up', semiring=trop)
    assert z_up == {0b00: 4.0, 0b01: 4.0, 0b10: 7.0, 0b11: 9.0}

    # Boolean semiring FZT
    bool_sr = BooleanSemiring()
    z_bool = fast_zeta_transform({0b01: True}, 2, direction='down', semiring=bool_sr)
    assert z_bool == {0b01: True, 0b11: True}

    # max_bits guardrail & explicit override
    with pytest.raises(ValueError, match='max_bits'):
        fast_zeta_transform({0: 1}, 5, max_bits=4)
    assert fast_zeta_transform({0: 1}, 5, max_bits=5)[0b11111] == 1

    # Invalid arguments
    with pytest.raises(ValueError):
        fast_zeta_transform({0: 1}, 2, direction='sideways')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        fast_zeta_transform({4: 1}, 2)
    with pytest.raises(TypeError):
        fast_mobius_transform({0: 1}, 2, ring=trop)  # type: ignore[arg-type]


def test_finite_lattice_join_and_meet_convolve() -> None:
    # Divisor lattice D_12: join = LCM, meet = GCD
    d12 = divisor_lattice(12)
    f = {1: 2, 2: 3, 3: 5, 4: -1, 6: 4}
    g = {1: 1, 2: -2, 3: 7, 6: 3, 12: 2}

    lcm_conv = d12.join_convolve(f, g)
    direct_lcm: dict[int, int] = {}
    for a, fa in f.items():
        for b, gb in g.items():
            m = math.lcm(a, b)
            direct_lcm[m] = direct_lcm.get(m, 0) + fa * gb
    direct_lcm = {k: v for k, v in direct_lcm.items() if v != 0}
    assert lcm_conv == direct_lcm

    gcd_conv = d12.meet_convolve(f, g)
    direct_gcd: dict[int, int] = {}
    for a, fa in f.items():
        for b, gb in g.items():
            m = math.gcd(a, b)
            direct_gcd[m] = direct_gcd.get(m, 0) + fa * gb
    direct_gcd = {k: v for k, v in direct_gcd.items() if v != 0}
    assert gcd_conv == direct_gcd

    # Partition lattice Pi_3 join/meet convolution over ModularField(17)
    pi3 = partition_lattice(3)
    f17 = ModularField(17)
    elems = list(pi3.elements)
    pf = {elems[0]: 3, elems[1]: 5, elems[2]: 7}
    pg = {elems[1]: 2, elems[3]: 11, elems[-1]: 4}

    pi_join = pi3.join_convolve(pf, pg, ring=f17)
    direct_pi_join: dict[object, int] = {}
    for a, fa in pf.items():
        for b, gb in pg.items():
            j = pi3.join(a, b)
            direct_pi_join[j] = (direct_pi_join.get(j, 0) + fa * gb) % 17
    direct_pi_join = {k: v for k, v in direct_pi_join.items() if v != 0}
    assert pi_join == direct_pi_join

    # Power set lattice matches fast bitmask join/meet convolution
    b3 = power_set_lattice(range(3))
    bf = {frozenset(): 2, frozenset({0}): 3, frozenset({1, 2}): -4}
    bg = {frozenset({1}): 5, frozenset({0, 2}): 7}
    assert b3.join_convolve(bf, bg) == {
        frozenset({1}): 10,
        frozenset({0, 1}): 15,
        frozenset({0, 2}): 14 + 21,
        frozenset({1, 2}): -20,
        frozenset({0, 1, 2}): -28,
    }


# =============================================================================
# 6. Verification Oracle Negative-Control Falsification
# =============================================================================


def test_verification_oracles_negative_controls() -> None:
    # Non-vacuity guards (empty AND semantically zero / ideal-reduced inputs)
    with pytest.raises(ValueError):
        verify_ntt_laws({}, {0: 1}, 4, 17)
    with pytest.raises(ValueError):
        verify_ntt_laws({0: 0}, {0: 1}, 4, 17)
    with pytest.raises(ValueError):
        verify_ntt_laws({0: 17}, {0: 1}, 4, 17)

    with pytest.raises(ValueError):
        verify_boolean_mobius_laws({}, {0: 1}, 2)
    with pytest.raises(ValueError):
        verify_boolean_mobius_laws({0: 0}, {0: 1}, 2)
    with pytest.raises(ValueError):
        verify_boolean_mobius_laws({0: 17}, {0: 1}, 2, ring=ModularField(17))
    with pytest.raises(ValueError):
        verify_boolean_mobius_laws({0: 1}, {0: 2}, 0)  # n_bits=0 vacuous pass blocked

    q_field = StandardField(Fraction)
    model = AlgebraicSignalModel(CommPolynomialAlgebra(q_field), {3: Fraction(1), 0: Fraction(-1)})
    with pytest.raises(ValueError):
        verify_algebraic_signal_laws(model, {}, {0: Fraction(1)}, {0: Fraction(1)})
    with pytest.raises(ValueError):
        verify_algebraic_signal_laws(
            model,
            {3: Fraction(1), 0: Fraction(-1)},  # ideal element reduces to 0
            {0: Fraction(1)},
            {0: Fraction(1)},
        )
    with pytest.raises(ValueError):
        verify_algebraic_signal_laws(model, {0: Fraction(1)}, {0: Fraction(1)}, {-1: Fraction(1)})

    # Corrupted shift_matrix flips shift_matrix_consistency to False while leaving filter axioms True
    with patch.object(AlgebraicSignalModel, 'shift_matrix', return_value={0: {0: Fraction(99)}}):
        res = verify_algebraic_signal_laws(
            model,
            {0: Fraction(1), 1: Fraction(2)},
            {1: Fraction(3)},
            {0: Fraction(1), 1: Fraction(1)},
        )
        assert res['filter_commutativity'] is True
        assert res['filter_associativity'] is True
        assert res['shift_matrix_consistency'] is False

    # Corrupted filter_signal (genuinely non-commutative affine map) flips commutativity & associativity
    def _non_comm_filter(self: AlgebraicSignalModel[Fraction], h: dict[int, Fraction], s: dict[int, Fraction]):
        return {0: h.get(0, Fraction(0)) * s.get(0, Fraction(0)) + h.get(1, Fraction(0))}

    with patch.object(AlgebraicSignalModel, 'filter_signal', _non_comm_filter):
        res_nc = verify_algebraic_signal_laws(
            model,
            {0: Fraction(1), 1: Fraction(2)},
            {0: Fraction(3), 1: Fraction(1)},
            {0: Fraction(2), 1: Fraction(5)},
        )
        assert res_nc['filter_commutativity'] is False
        assert res_nc['filter_associativity'] is False
        assert res_nc['shift_matrix_consistency'] is False

    # Corrupted ntt_convolve flips convolution_homomorphism; corrupted intt flips inversion_a & inversion_b
    with patch('algebrax.verification._harmonic.ntt_convolve', return_value={0: 12}):
        ntt_res = verify_ntt_laws({0: 1, 1: 2}, {0: 3, 1: 4}, 4, 17)
        assert ntt_res['inversion_a'] is True
        assert ntt_res['inversion_b'] is True
        assert ntt_res['convolution_homomorphism'] is False

    with patch('algebrax.verification._harmonic.intt', return_value={0: 99 % 17}):
        ntt_inv_bad = verify_ntt_laws({0: 1, 1: 2}, {0: 3, 1: 4}, 4, 17)
        assert ntt_inv_bad['inversion_a'] is False
        assert ntt_inv_bad['inversion_b'] is False
        assert ntt_inv_bad['convolution_homomorphism'] is True

    # Popper identity-bypass test on single-key input: replacing FZT/FMT with identity must FAIL zeta_exact!
    with (
        patch('algebrax.verification._harmonic.fast_zeta_transform', side_effect=lambda sig, *a, **kw: dict(sig)),
        patch('algebrax.verification._harmonic.fast_mobius_transform', side_effect=lambda sig, *a, **kw: dict(sig)),
    ):
        id_res = verify_boolean_mobius_laws({0: 2}, {0: 3}, 3)
        assert id_res['downward_zeta_exact'] is False
        assert id_res['upward_zeta_exact'] is True  # upward zeta of {0:2} IS {0:2}; tested below with non-0 key
    with (
        patch('algebrax.verification._harmonic.fast_zeta_transform', side_effect=lambda sig, *a, **kw: dict(sig)),
        patch('algebrax.verification._harmonic.fast_mobius_transform', side_effect=lambda sig, *a, **kw: dict(sig)),
    ):
        id_res2 = verify_boolean_mobius_laws({0b111: 2}, {0: 3}, 3)
        assert id_res2['upward_zeta_exact'] is False

    # Corrupted FMT / join / meet convolutions independently flip their flags (and unpruned zero caught)
    with patch('algebrax.verification._harmonic.fast_mobius_transform', return_value={0: 0, 1: 2}):
        bm_bad_fmt = verify_boolean_mobius_laws({1: 2, 2: 3}, {0: 1, 3: 4}, 2)
        assert bm_bad_fmt['downward_zeta_exact'] is True
        assert bm_bad_fmt['downward_inversion_f'] is False
        assert bm_bad_fmt['upward_inversion_f'] is False
        assert bm_bad_fmt['join_convolution_theorem'] is True
        assert bm_bad_fmt['meet_convolution_theorem'] is True

    with patch('algebrax.verification._harmonic.lattice_join_convolve', return_value={0: 999}):
        bm_bad_join = verify_boolean_mobius_laws({1: 2, 2: 3}, {0: 1, 3: 4}, 2)
        assert bm_bad_join['join_convolution_theorem'] is False
        assert bm_bad_join['meet_convolution_theorem'] is True

    with patch('algebrax.verification._harmonic.lattice_meet_convolve', return_value={0: 999}):
        bm_bad_meet = verify_boolean_mobius_laws({1: 2, 2: 3}, {0: 1, 3: 4}, 2)
        assert bm_bad_meet['join_convolution_theorem'] is True
        assert bm_bad_meet['meet_convolution_theorem'] is False


# =============================================================================
# 7. Grand Council Hardening Regressions & Edge Cases
# =============================================================================


def test_council_canonicalization_and_zero_ring_soundness() -> None:
    # 1. ModularField(7) canonicalization in PolynomialModulusIdeal & CommQuotientRing
    f7 = ModularField(7)
    r7 = CommPolynomialAlgebra(f7)
    assert r7.coeff_ring is f7
    ideal = PolynomialModulusIdeal(f7, {0: -1, 2: 1})  # stored canonically as x^2 + 6
    assert ideal.modulus == {0: 6, 2: 1}
    assert ideal.reduce({0: -1}) == ideal.reduce({0: 6}) == {0: 6}

    q7 = CommQuotientRing(r7, ideal)
    assert q7.eq({0: -1}, {0: 6}) is True
    assert q7.add({0: 1}, {1: 8}) == q7.add({1: 8}, {0: 1}) == {0: 1, 1: 1}

    # 2. Z/6Z canonicalization, leading unit -1, and zero-ring Z/1Z
    z6 = CommQuotientRing(StandardField(int), IntegerModuloIdeal(6))
    rz6 = CommPolynomialAlgebra(z6)
    iz6 = PolynomialModulusIdeal(z6, {0: 1, 1: 1, 2: 6})  # 6x^2 + x + 1 == x + 1 (monic!)
    assert iz6.degree == 1
    assert {0: 6} in iz6
    assert rz6.neg({0: 6}) == {}

    neg_monic = PolynomialModulusIdeal(z6, {0: 1, 2: 5})  # -x^2 + 1 mod 6 (leading unit -1)
    assert neg_monic.reduce({2: 1}) == {0: 1}

    z1 = CommQuotientRing(StandardField(int), IntegerModuloIdeal(1))
    rz1 = CommPolynomialAlgebra(z1)
    assert rz1.one == {}
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(z1, {0: 1})

    # Non-Mapping, bool, non-finite float rejection & clean LaTeX
    q_field = StandardField(Fraction)
    clean_ideal = PolynomialModulusIdeal(q_field, {4: Fraction(1), 0: Fraction(-1)})
    assert clean_ideal._repr_latex_() == r'$$\langle x^{4} - 1 \rangle$$'
    with pytest.raises(TypeError):
        PolynomialModulusIdeal(q_field, [(0, Fraction(1))])  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        PolynomialModulusIdeal(q_field, {0: True})  # type: ignore[dict-item]
    f_field = StandardField(float)
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(f_field, {1: float('inf'), 0: 1.0})
    with pytest.raises(ValueError):
        PolynomialModulusIdeal(f_field, {1: float('nan')})


def test_council_extremal_mask_canonicalization_tropical_sparsity_and_bool_guards() -> None:
    f5 = ModularField(5)
    # Extremal mask 0 (down), mask 3 (up), n_bits=0, and FMT must canonicalize mod 5
    assert fast_zeta_transform({0: 7}, 2, direction='down', semiring=f5) == {0: 2, 1: 2, 2: 2, 3: 2}
    assert fast_zeta_transform({3: 7}, 2, direction='up', semiring=f5) == {0: 2, 1: 2, 2: 2, 3: 2}
    assert fast_zeta_transform({0: 7}, 0, direction='down', semiring=f5) == {0: 2}
    assert fast_mobius_transform({0: 7}, 2, direction='down', ring=f5) == {0: 2, 1: 3, 2: 3, 3: 2}
    assert fast_zeta_transform({}, 18) == {}
    assert lattice_join_convolve({}, {0: 1}, 18) == {}

    # TropicalSemiring sparse missing keys (+inf pruned) and explicit 0.0 (multiplicative one, NOT pruned!)
    trop = TropicalSemiring()
    zt = fast_zeta_transform({0b01: 0.0, 0b10: 5.0}, 2, direction='down', semiring=trop)
    assert zt == {0b01: 0.0, 0b10: 5.0, 0b11: 0.0}  # 0b00 stays +inf (pruned); 0.0 preserved!

    # bool value rejected when semiring/ring is None
    with pytest.raises(TypeError):
        fast_zeta_transform({0: True}, 1)
    with pytest.raises(TypeError):
        fast_mobius_transform({0: True}, 1)
    with pytest.raises(TypeError):
        lattice_join_convolve({0: True}, {0: 1}, 1)

    # FinitePoset single-term canonicalization & FiniteLattice meet_convolve custom ring / empty / bool guard
    d12 = divisor_lattice(12)
    assert d12.zeta_transform({12: 7}, ring=f5) == {12: 2}
    assert d12.meet_convolve({}, {1: 3}) == {}
    assert d12.meet_convolve({6: 7, 12: 3}, {4: 2, 12: 6}, ring=f5) == {2: 4, 4: 1, 6: 2, 12: 3}
    with pytest.raises(TypeError):
        d12.meet_convolve({1: True}, {1: 1})
    with pytest.raises(TypeError):
        d12.meet_convolve({1: 1}, {1: 1}, ring=trop)  # type: ignore[arg-type]


def test_council_ntt_dct_and_asp_edge_cases() -> None:
    # ModularField(2): valid n=1 cyclic, invalid n=1 negacyclic
    assert ntt({0: 1}, 1, 2) == {0: 1}
    assert intt({0: 1}, 1, 2) == {0: 1}
    assert ntt_convolve({0: 1}, {0: 1}, 1, 2) == {0: 1}
    assert all(verify_ntt_laws({0: 1}, {0: 1}, 1, 2).values())
    with pytest.raises(ValueError):
        ntt({0: 1}, 1, 2, negacyclic=True)

    # (n=1, prime=17, negacyclic=True), empty signals, unreduced negative / >= prime inputs, max_n & prime type
    assert all(verify_ntt_laws({0: 5}, {0: 9}, 1, 17, negacyclic=True).values())
    assert ntt({}, 8, 17) == {}
    assert intt({}, 8, 17) == {}
    assert ntt_convolve({}, {0: 5}, 8, 17) == {}
    assert ntt_convolve({0: -1, 1: 20}, {0: 18, 1: -2}, 4, 17) == ntt_convolve({0: 16, 1: 3}, {0: 1, 1: 15}, 4, 17)
    with pytest.raises(ValueError, match='max_n'):
        ntt({0: 1}, 16, 17, max_n=8)
    with pytest.raises(TypeError):
        ntt({0: 1}, 4, True)  # type: ignore[arg-type]

    # DCT sparse zero-omission invariance, n=1, n=None, max_n, overflow
    assert dct({0: 1.0, 5: 0.0}) == dct({0: 1.0}) == {0: 1.0}
    assert idct(dct({0: 2.5}, n=1), n=1) == {0: 2.5}
    with pytest.raises(ValueError, match='max_n'):
        dct({0: 1.0}, n=100, max_n=16)
    with pytest.raises(ValueError, match='max_n'):
        dct({20: 1.0}, max_n=16)
    with pytest.raises(ValueError, match='overflows'):
        dct({0: 10**400}, n=2)

    # AlgebraicSignalModel: degree-1, nilpotent x^3, float field, and non-field CommRing Z/6Z
    q_poly = CommPolynomialAlgebra(StandardField(Fraction))
    m_deg1 = AlgebraicSignalModel(q_poly, {1: Fraction(1), 0: Fraction(-3)})
    assert m_deg1.dimension == 1
    assert m_deg1.shift_matrix() == {0: {0: Fraction(3)}}
    assert all(verify_algebraic_signal_laws(m_deg1, {0: Fraction(2)}, {0: Fraction(5)}, {0: Fraction(7)}).values())

    m_nilp = AlgebraicSignalModel(q_poly, {3: Fraction(1)})  # x^3 = 0
    assert m_nilp.filter_signal({1: Fraction(1)}, {2: Fraction(5)}) == {}

    m_flt = AlgebraicSignalModel(CommPolynomialAlgebra(StandardField(float)), {3: 1.0, 0: -1.0})
    assert all(verify_algebraic_signal_laws(m_flt, {0: 1.0, 1: -0.5}, {1: 0.25, 2: 0.75}, {0: 2.0, 2: -1.0}).values())

    z6 = CommQuotientRing(StandardField(int), IntegerModuloIdeal(6))
    m_z6 = AlgebraicSignalModel(CommPolynomialAlgebra(z6), {3: 1, 0: 5})  # x^3 - 1 over Z/6Z
    assert m_z6.shift_matrix() == {1: {0: 1}, 2: {1: 1}, 0: {2: 1}}
    assert m_z6.filter_signal({1: 1}, {2: 4}) == {0: 4}
    assert all(verify_algebraic_signal_laws(m_z6, {0: 1, 1: 2}, {1: 3, 2: 5}, {0: 2, 2: 1}).values())

