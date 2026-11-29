"""
Tests for Galois Finite Fields GF(p^m).
"""

import pytest

from algebrax.algebra import Field, GaloisField
from algebrax.galois import gf_matrix_mul
from algebrax.verification import verify_field_laws


def test_galois_field_gf28_multiplication():
    """
    Test GF(2^8) AES field multiplication modulo P(x) = x^8 + x^4 + x^3 + x + 1.
    Multiply x^4 * x^4 = x^8 mod P(x) = x^4 + x^3 + x + 1.
    """
    gf = GaloisField(p=2, irreduc_poly=(1, 1, 0, 1, 1, 0, 0, 0, 1))
    assert isinstance(gf, Field)

    # x^4 = {4: 1}
    a = {4: 1}
    b = {4: 1}

    res = gf.mul(a, b)
    # Expected: x^4 + x^3 + x + 1 => {0: 1, 1: 1, 3: 1, 4: 1}
    assert res == {0: 1, 1: 1, 3: 1, 4: 1}

    # Exact multiplicative inverse in GF(2^8): a * a^{-1} == 1
    inv_res = gf.inv(res)
    assert gf.mul(res, inv_res) == gf.one
    assert gf.div(res, res) == gf.one


def test_galois_field_matrix_multiplication():
    """
    Test matrix multiplication over GF(2^8).
    """
    m1 = {0: {0: {1: 1}, 1: {0: 1}}}
    m2 = {0: {0: {2: 1}}, 1: {0: {3: 1}}}

    # M1 * M2
    res = gf_matrix_mul(m1, m2, p=2)
    # Row 0, Col 0: (x * x^2) + (1 * x^3) = x^3 + x^3 = 0 in GF(2)
    assert res == {}


def test_galois_field_non_monic_normalization_and_reducible_rejection() -> None:
    """Verify non-monic irreducible moduli normalize cleanly and reducible moduli raise ValueError."""
    # Over F_3, 2x^2 + 2 = 2(x^2 + 1) is irreducible and normalizes to monic (1, 0, 1)
    gf_non_monic = GaloisField(p=3, irreduc_poly=(2, 0, 2))
    gf_monic = GaloisField(p=3, irreduc_poly=(1, 0, 1))
    assert gf_non_monic.irreduc_poly == (1, 0, 1)

    samples = [{}, {0: 1}, {0: 2}, {1: 1}, {0: 1, 1: 2}]
    for a in samples:
        for b in samples:
            assert gf_non_monic.mul(a, b) == gf_monic.mul(a, b)
        if not gf_non_monic.is_zero(a):
            assert gf_non_monic.inv(a) == gf_monic.inv(a)
    assert all(verify_field_laws(gf_non_monic, samples).values())

    # Over F_5, 3x^2 + 3x + 3 = 3(x^2 + x + 1) where x^2 + x + 1 is irreducible over F_5
    gf_5 = GaloisField(p=5, irreduc_poly=(3, 3, 3))
    assert gf_5.irreduc_poly == (1, 1, 1)
    assert gf_5.mul({1: 1}, gf_5.inv({1: 1})) == gf_5.one

    # Reducible moduli must raise ValueError
    with pytest.raises(ValueError, match='reducible'):
        GaloisField(p=2, irreduc_poly=(1, 0, 1))  # x^2 + 1 = (x + 1)^2 over F_2

    with pytest.raises(ValueError, match='reducible'):
        GaloisField(p=3, irreduc_poly=(2, 0, 1))  # x^2 + 2 = (x - 1)(x + 1) over F_3

    with pytest.raises(ValueError, match='reducible'):
        GaloisField(p=5, irreduc_poly=(1, 0, 1))  # x^2 + 1 = (x - 2)(x + 2) over F_5
