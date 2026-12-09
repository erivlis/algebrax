import cmath
import math

import pytest

from algebrax.clifford import (
    CliffordAlgebra,
    GeneralizedCliffordAlgebra,
    QuantumCliffordAlgebra,
    gca_product,
    geometric_product,
    lorentz_boost,
    quantum_clifford_product,
    rotor_rotation,
)


def test_clifford_blade_multiplication_cl30():
    """
    Test Cl(3, 0) blade multiplication:
    - e1 * e1 = 1, e2 * e2 = 1
    - e1 * e2 = e12, e2 * e1 = -e12
    - (e1 + e2)^2 = e1^2 + e1 e2 + e2 e1 + e2^2 = 2.0
    """
    cs = CliffordAlgebra(p=3, q=0, r=0)

    # v = e1 + e2 => {(1,): 1.0, (2,): 1.0}
    v = {(1,): 1.0, (2,): 1.0}
    v_sq = cs.mul(v, v)
    assert v_sq == {(): 2.0}


def test_clifford_3d_rotor_rotation():
    """
    Rotate vector e1 along e12 bivector plane by 90 degrees (pi/2).
    Expected result: e2 (0, 1.0, 0).
    """
    v = {(1,): 1.0}  # e1 vector
    v_rot = rotor_rotation(v, bivector=(1, 2), angle_rad=math.pi / 2.0, p=3, q=0, r=0)

    # Expected: e2 => {(2,): 1.0}
    assert abs(v_rot.get((2,), 0.0) - 1.0) < 1e-6
    assert abs(v_rot.get((1,), 0.0)) < 1e-6


def test_generalized_clifford_clock_and_shift():
    """
    Test Generalized Clifford Algebra C_3^(2) with omega = exp(2*pi*i / 3):
    - e1 * e2 = omega * e2 * e1
    - e1^3 = 1, e2^3 = 1
    - Multiplicative identity one = {(0, 0): 1.0}
    """
    gca = GeneralizedCliffordAlgebra(n_order=3, num_generators=2)
    e1 = {(1, 0): 1.0 + 0j}
    e2 = {(0, 1): 1.0 + 0j}

    # e1 * e2 vs e2 * e1
    e1_e2 = gca.mul(e1, e2)
    e2_e1 = gca.mul(e2, e1)

    omega = cmath.exp(2j * cmath.pi / 3)
    assert (1, 1) in e1_e2
    assert (1, 1) in e2_e1
    assert cmath.isclose(e1_e2[(1, 1)] / e2_e1[(1, 1)], omega, abs_tol=1e-7)

    # e1^3 = 1
    e1_sq = gca.mul(e1, e1)
    e1_cube = gca.mul(e1_sq, e1)
    assert (0, 0) in e1_cube
    assert cmath.isclose(e1_cube[(0, 0)], 1.0 + 0j, abs_tol=1e-7)

    # Helper function gca_product
    prod = gca_product(e1, e2, n_order=3, num_generators=2)
    assert prod == e1_e2


def test_quantum_clifford_q_deformation():
    """
    Test q-Deformed Quantum Clifford Algebra Cl_q(2):
    - e2 * e1 = -q * e1 * e2
    - When q = 1, recovers standard anticommutation e2 * e1 = -e1 * e2
    """
    qc = QuantumCliffordAlgebra(q=0.5, num_generators=2)
    e1 = {(1, 0): 1.0 + 0j}
    e2 = {(0, 1): 1.0 + 0j}

    e1_e2 = qc.mul(e1, e2)
    e2_e1 = qc.mul(e2, e1)

    assert e1_e2 == {(1, 1): 1.0 + 0j}
    assert e2_e1 == {(1, 1): -0.5 + 0j}

    # Helper function
    prod = quantum_clifford_product(e2, e1, q=0.5, num_generators=2)
    assert prod == e2_e1


def test_clifford_mixed_signatures_and_geometric_product() -> None:
    """Verify mixed-signature Cl(0,1,0), Cl(0,0,1), Cl(1,1,0) and direct geometric_product calls."""
    # Cl(0, 1, 0) ~= C: e_1^2 = -1
    cl_c = CliffordAlgebra(p=0, q=1, r=0)
    e1 = {(1,): 1.0}
    assert cl_c.mul(e1, e1) == {(): -1.0}
    assert geometric_product(e1, e1, p=0, q=1, r=0) == {(): -1.0}

    # Cl(0, 0, 1) ~= Dual numbers R[eps]/(eps^2): e_1^2 = 0
    cl_dual = CliffordAlgebra(p=0, q=0, r=1)
    assert cl_dual.mul(e1, e1) == {}
    assert geometric_product({(): 2.0, (1,): 3.0}, {(): 4.0, (1,): 5.0}, p=0, q=0, r=1) == {
        (): 8.0,
        (1,): 22.0,
    }

    # Cl(1, 1, 0): e_1^2 = +1, e_2^2 = -1, e_1 e_2 = -e_2 e_1, (e_1 e_2)^2 = +1
    cl_11 = CliffordAlgebra(p=1, q=1, r=0)
    e2 = {(2,): 1.0}
    assert cl_11.mul(e1, e1) == {(): 1.0}
    assert cl_11.mul(e2, e2) == {(): -1.0}
    e12 = geometric_product(e1, e2, p=1, q=1, r=0)
    e21 = geometric_product(e2, e1, p=1, q=1, r=0)
    assert e12 == {(1, 2): 1.0}
    assert e21 == {(1, 2): -1.0}
    assert cl_11.mul(e12, e12) == {(): 1.0}


def test_lorentz_boost():
    vec = {0: 1.0, 1: 0.0}
    boosted = lorentz_boost(vec, beta=0.6)
    assert boosted[0] == pytest.approx(1.25)
    assert boosted[1] == pytest.approx(-0.75)


def test_lorentz_invalid_beta():
    for bad_beta in (1.0, -1.0, 1.5, float('nan'), float('inf'), float('-inf'), True, False):
        with pytest.raises(ValueError):
            lorentz_boost({}, beta=bad_beta)


def test_lorentz_sparse_removal_and_cancellation():
    assert lorentz_boost({0: 0.0, 1: 0.0}, beta=0.5) == {}
    assert lorentz_boost({}, beta=0.5) == {}

    boosted1 = lorentz_boost({0: 1.0, 1: 2.0}, beta=0.5)
    assert 0 not in boosted1
    assert 1 in boosted1

    boosted2 = lorentz_boost({0: 2.0, 1: 1.0}, beta=0.5)
    assert 1 not in boosted2
    assert 0 in boosted2


def test_lorentz_boost_axis_validation_and_higher_dim():
    """Verify lorentz_boost rejects axis <= 0 / bool / non-int and supports higher-dimensional spatial axes."""
    for bad_axis in (0, -1, True, False, 1.5):
        with pytest.raises(ValueError):
            lorentz_boost({0: 1.0, 1: 0.5}, beta=0.5, axis=bad_axis)  # type: ignore[arg-type]

    vec = {0: 2.0, 2: 3.0, 4: 1.0}
    boosted = lorentz_boost(vec, beta=0.6, axis=4)
    assert boosted[2] == pytest.approx(3.0)
    interval_before = vec[0] ** 2 - vec[4] ** 2
    interval_after = boosted[0] ** 2 - boosted[4] ** 2
    assert interval_after == pytest.approx(interval_before)


def test_rotor_rotation_elliptic_anti_euclidean_and_reversed_plane():
    """Verify B^2 = -1 elliptic rotors on both (+, +) and (-, -) planes and orientation reversal."""
    # Anti-Euclidean plane in Cl(0, 2, 0): e1^2 = e2^2 = -1 => B^2 = -1
    cl_02 = CliffordAlgebra(p=0, q=2, r=0)
    v = {(1,): 3.0, (2,): 4.0}
    v_rot = rotor_rotation(v, bivector=(1, 2), angle_rad=0.7, p=0, q=2, r=0)
    # Quadratic form v^2 = -(3^2 + 4^2) = -25 is preserved
    assert cl_02.mul(v_rot, v_rot).get((), 0.0) == pytest.approx(cl_02.mul(v, v).get((), 0.0), abs=1e-12)
    # Inverse rotation recovers v
    v_back = rotor_rotation(v_rot, bivector=(1, 2), angle_rad=-0.7, p=0, q=2, r=0)
    assert v_back.get((1,), 0.0) == pytest.approx(3.0, abs=1e-12)
    assert v_back.get((2,), 0.0) == pytest.approx(4.0, abs=1e-12)

    # Reversing bivector (2, 1) flips orientation relative to (1, 2)
    v_fwd = rotor_rotation({(1,): 1.0}, bivector=(1, 2), angle_rad=math.pi / 2.0, p=3, q=0, r=0)
    v_rev = rotor_rotation({(1,): 1.0}, bivector=(2, 1), angle_rad=math.pi / 2.0, p=3, q=0, r=0)
    assert v_fwd.get((2,), 0.0) == pytest.approx(1.0, abs=1e-12)
    assert v_rev.get((2,), 0.0) == pytest.approx(-1.0, abs=1e-12)


def test_rotor_rotation_hyperbolic_minkowski_boost_matches_lorentz_boost():
    """Verify B^2 = +1 hyperbolic rotor in Cl(1, 3, 0) matches lorentz_boost and preserves s^2."""
    cl_13 = CliffordAlgebra(p=1, q=3, r=0)
    beta = 0.6
    rapidity = math.atanh(beta)

    # 4-vector (t=5, x=3, y=1, z=-2) mapped to 1-based blades (1,)..(4,)
    v = {(1,): 5.0, (2,): 3.0, (3,): 1.0, (4,): -2.0}
    # Passive frame boost by +beta corresponds to active rapidity -atanh(beta)
    boosted_rotor = rotor_rotation(v, bivector=(1, 2), angle_rad=-rapidity, p=1, q=3, r=0)
    boosted_coord = lorentz_boost({0: 5.0, 1: 3.0, 2: 1.0, 3: -2.0}, beta=beta, axis=1)

    for coord_idx in range(4):
        assert boosted_rotor.get((coord_idx + 1,), 0.0) == pytest.approx(boosted_coord.get(coord_idx, 0.0), abs=1e-11)

    # Quadratic form t^2 - x^2 - y^2 - z^2 preserved identically
    assert cl_13.mul(boosted_rotor, boosted_rotor).get((), 0.0) == pytest.approx(
        cl_13.mul(v, v).get((), 0.0), abs=1e-11
    )

    # 1-parameter group composition: R(phi2) R(phi1) = R(phi1 + phi2)
    phi1, phi2 = 0.35, -0.8
    composed = rotor_rotation(
        rotor_rotation(v, bivector=(1, 2), angle_rad=phi1, p=1, q=3, r=0),
        bivector=(1, 2),
        angle_rad=phi2,
        p=1,
        q=3,
        r=0,
    )
    direct = rotor_rotation(v, bivector=(1, 2), angle_rad=phi1 + phi2, p=1, q=3, r=0)
    for idx in range(1, 5):
        assert composed.get((idx,), 0.0) == pytest.approx(direct.get((idx,), 0.0), abs=1e-11)


def test_rotor_rotation_parabolic_pga_and_galilean_degenerate_plane():
    """Verify B^2 = 0 parabolic rotor in Cl(3, 0, 1) performs exact Galilean shear / PGA translation."""
    cl_pga = CliffordAlgebra(p=3, q=0, r=1)  # e1^2=e2^2=e3^2=+1, e4^2=0
    v = {(1,): 2.0, (2,): -1.0, (4,): 3.0}
    shift = 1.5

    # B = e1 e4 has B^2 = 0; R = 1 - (shift/2) e1 e4 maps e1 -> e1 + shift*e4, fixes e2 and e4
    v_shifted = rotor_rotation(v, bivector=(1, 4), angle_rad=shift, p=3, q=0, r=1)
    assert v_shifted.get((1,), 0.0) == pytest.approx(2.0, abs=1e-12)
    assert v_shifted.get((2,), 0.0) == pytest.approx(-1.0, abs=1e-12)
    assert v_shifted.get((4,), 0.0) == pytest.approx(3.0 + shift * 2.0, abs=1e-12)

    # Quadratic form preserved: v^2 = 2^2 + (-1)^2 = 5
    assert cl_pga.mul(v_shifted, v_shifted).get((), 0.0) == pytest.approx(
        cl_pga.mul(v, v).get((), 0.0), abs=1e-12
    )

    # Additive group composition and exact inverse
    v_double = rotor_rotation(v_shifted, bivector=(1, 4), angle_rad=2.5, p=3, q=0, r=1)
    v_direct = rotor_rotation(v, bivector=(1, 4), angle_rad=4.0, p=3, q=0, r=1)
    for idx in (1, 2, 4):
        assert v_double.get((idx,), 0.0) == pytest.approx(v_direct.get((idx,), 0.0), abs=1e-12)

    v_inv = rotor_rotation(v_shifted, bivector=(1, 4), angle_rad=-shift, p=3, q=0, r=1)
    for idx in (1, 2, 4):
        assert v_inv.get((idx,), 0.0) == pytest.approx(v.get((idx,), 0.0), abs=1e-12)


def test_rotor_rotation_validation_guards():
    """Verify rotor_rotation rejects invalid signatures, degenerate/out-of-range bivectors, and bad angles."""
    with pytest.raises(ValueError, match='distinct'):
        rotor_rotation({(1,): 1.0}, bivector=(1, 1), angle_rad=0.5, p=3)
    with pytest.raises(ValueError, match='out of range'):
        rotor_rotation({(1,): 1.0}, bivector=(1, 4), angle_rad=0.5, p=3)
    with pytest.raises(ValueError, match='bivector'):
        rotor_rotation({(1,): 1.0}, bivector=(True, 2), angle_rad=0.5, p=3)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='angle_rad'):
        rotor_rotation({(1,): 1.0}, bivector=(1, 2), angle_rad=float('nan'), p=3)
    with pytest.raises(ValueError, match='angle_rad'):
        rotor_rotation({(1,): 1.0}, bivector=(1, 2), angle_rad=True, p=3)
    with pytest.raises(ValueError, match='Signature'):
        rotor_rotation({(1,): 1.0}, bivector=(1, 2), angle_rad=0.5, p=-1)

