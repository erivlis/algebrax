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
