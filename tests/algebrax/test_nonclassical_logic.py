r"""Comprehensive tests for EP-0262 non-classical, substructural, and quantum logics.

Covers:
- Flat Layer-2 protocols (`HeytingAlgebra`, `Ortholattice`, `OrthomodularLattice`,
  `ResiduatedLattice`, `MVAlgebra`) and strict positive/negative `isinstance` separation.
- `FiniteHeytingAlgebra`, `heyting_chain`, and `alexandroff_locale` (Goedel-Dummett $H_3$,
  non-distributive rejection, Glivenko Boolean skeleton via Knaster-Tarski fixpoints).
- `LukasiewiczMVAlgebra` (float, exact `Fraction`, discrete $\text{Ł}_n$, `from_semiring`/`to_semiring`,
  Wajsberg axiom, residuation, bounds/NaN/grid validation).
- `FiniteOrtholattice` & `FiniteOrthomodularLattice`, `benzene_o6`, and `chinese_lantern_mo`
  (constructive $O_6$ witness, `as_orthomodular` certification/rejection, spin-1/2 $MO_2$/$MO_3$
  quantum compatibility asymmetry vs. symmetry, Sasaki projection/hook adjunction).
- `FiniteResiduatedLattice` & `rl6_n5_plus_1` (minimal non-distributive integral commutative
  residuated lattice, auto-derived residuals, non-commutative residuated example, invalid
  monoid/non-join-preserving rejection).
- All 5 verification oracles (`verify_heyting_laws`, `verify_mv_algebra_laws`,
  `verify_ortholattice_laws`, `verify_orthomodular_laws`, `verify_residuated_lattice_laws`)
  with Popper negative controls, plus semantic equality/hash, pickle, HTML escaping, and
  registry integration.
"""

from __future__ import annotations

import pickle
from fractions import Fraction
from typing import Any

import pytest

import algebrax.registry as reg
from algebrax.algebra import (
    BooleanAlgebra,
    BoundedLattice,
    CompleteLattice,
    DistributiveLattice,
    HasComplement,
    HeytingAlgebra,
    LawAssociative,
    LawCommutative,
    LawComplemented,
    LawComplete,
    LawDistributive,
    LawModular,
    LawOrthomodular,
    MVAlgebra,
    Ortholattice,
    OrthomodularLattice,
    ResiduatedLattice,
)
from algebrax.lattice import (
    ClosureOperator,
    FiniteHeytingAlgebra,
    FiniteLattice,
    FiniteOrtholattice,
    FiniteOrthomodularLattice,
    FinitePoset,
    FiniteResiduatedLattice,
    GaloisConnection,
    LukasiewiczMVAlgebra,
    alexandroff_locale,
    benzene_o6,
    chain_lattice,
    chinese_lantern_mo,
    diamond_m3,
    divisor_lattice,
    heyting_chain,
    pentagon_n5,
    power_set_lattice,
    rl6_n5_plus_1,
)
from algebrax.semiring import BooleanSemiring, LukasiewiczSemiring
from algebrax.verification import (
    PROTOCOL_VERIFIERS,
    verify_closure_operator,
    verify_galois_connection,
    verify_heyting_laws,
    verify_law_witnesses,
    verify_mv_algebra_laws,
    verify_ortholattice_laws,
    verify_orthomodular_laws,
    verify_residuated_lattice_laws,
    verify_structure,
)

# =============================================================================
# 1. Flat Layer-2 Protocol Soundness & Structural Separation
# =============================================================================


def test_logic_protocols_are_flat_and_runtime_checkable() -> None:
    """All 5 EP-0262 protocols inherit exclusively from Layer-1 mixins in _mixins.py."""
    protos = (
        HeytingAlgebra,
        Ortholattice,
        OrthomodularLattice,
        ResiduatedLattice,
        MVAlgebra,
    )
    for proto in protos:
        assert getattr(proto, '_is_protocol', False) is True
        assert getattr(proto, '_is_runtime_protocol', False) is True
        assert proto in PROTOCOL_VERIFIERS
        for base in proto.__bases__:
            if base.__module__.startswith('algebrax.'):
                assert base.__module__ == 'algebrax.algebra._mixins'


def test_runtime_isinstance_positive_and_negative_separation() -> None:
    """Verify exact runtime protocol membership across all 5 concrete logic families."""
    h3 = heyting_chain(3)
    mv = LukasiewiczMVAlgebra()
    o6 = benzene_o6()
    mo2 = chinese_lantern_mo(2)
    rl6 = rl6_n5_plus_1()

    # Heyting algebra
    assert isinstance(h3, HeytingAlgebra)
    assert isinstance(h3, CompleteLattice)
    assert isinstance(h3, DistributiveLattice)
    assert isinstance(h3, LawDistributive)
    assert isinstance(h3, LawComplete)
    assert not isinstance(h3, Ortholattice)
    assert not isinstance(h3, MVAlgebra)
    assert not isinstance(h3, ResiduatedLattice)

    # MV-algebra (exposes HasComplement, but NOT LawComplemented / BooleanAlgebra)
    assert isinstance(mv, MVAlgebra)
    assert isinstance(mv, HasComplement)
    assert isinstance(mv, DistributiveLattice)
    assert isinstance(mv, BoundedLattice)
    assert isinstance(mv, LawAssociative)
    assert isinstance(mv, LawCommutative)
    assert not isinstance(mv, BooleanAlgebra)
    assert not isinstance(mv, LawComplemented)
    assert not isinstance(mv, HeytingAlgebra)
    assert not isinstance(mv, Ortholattice)
    assert not isinstance(mv, ResiduatedLattice)

    mv_3 = LukasiewiczMVAlgebra(steps=3)
    assert not isinstance(mv_3, BooleanAlgebra)
    assert verify_law_witnesses(mv_3, (LawComplemented,), mv_3.elements, tol=0.0) == {'LawComplemented': False}

    # Benzene O6 is an Ortholattice, NOT an OrthomodularLattice
    assert isinstance(o6, Ortholattice)
    assert isinstance(o6, CompleteLattice)
    assert not isinstance(o6, OrthomodularLattice)
    assert not isinstance(o6, LawOrthomodular)

    # Chinese lantern MO2 IS a certified OrthomodularLattice
    assert isinstance(mo2, Ortholattice)
    assert isinstance(mo2, OrthomodularLattice)
    assert isinstance(mo2, LawOrthomodular)
    assert isinstance(mo2, CompleteLattice)

    # RL6 is a ResiduatedLattice, NOT Distributive or Heyting
    assert isinstance(rl6, ResiduatedLattice)
    assert isinstance(rl6, CompleteLattice)
    assert isinstance(rl6, LawAssociative)
    assert not isinstance(rl6, DistributiveLattice)
    assert not isinstance(rl6, HeytingAlgebra)


# =============================================================================
# 2. Intuitionistic Logic: FiniteHeytingAlgebra, H_n, & Alexandroff Locales
# =============================================================================


def test_heyting_chain_h3_intuitionistic_semantics_and_glivenko_skeleton() -> None:
    """H_3 is the minimal non-Boolean Heyting algebra with 2-element Boolean skeleton."""
    h1 = heyting_chain(1)
    assert len(h1) == 1
    assert h1.is_boolean() is True

    h2 = heyting_chain(2)
    assert len(h2) == 2
    assert h2.is_boolean() is True
    assert h2.pseudo_complement(0) == 1
    assert h2.pseudo_complement(1) == 0

    h3 = heyting_chain(3)
    assert len(h3) == 3
    assert h3.bot == 0
    assert h3.top == 2
    assert h3.is_boolean() is False

    # Implication table on H_3 = {0 < 1 < 2}
    assert h3.implies(0, 0) == 2
    assert h3.implies(1, 0) == 0
    assert h3.implies(1, 1) == 2
    assert h3.implies(2, 1) == 1
    assert h3.implies(2, 0) == 0

    # Excluded middle fails on middle element 1: 1 v ~1 = 1 v 0 = 1 != 2
    assert h3.pseudo_complement(1) == 0
    assert h3.join(1, h3.pseudo_complement(1)) == 1
    assert h3.double_negation(0) == 0
    assert h3.double_negation(1) == 2
    assert h3.double_negation(2) == 2

    # Glivenko Boolean skeleton via Tarski fixpoints of double_negation
    skel = h3.boolean_skeleton()
    assert isinstance(skel, FiniteLattice)
    assert set(skel.elements) == {0, 2}
    assert skel.is_distributive() is True
    assert skel.is_complemented() is True
    assert FiniteHeytingAlgebra(skel).is_boolean() is True

    # Galois & ClosureOperator bridges
    dn_cl = h3.double_negation_closure()
    assert isinstance(dn_cl, ClosureOperator)
    assert dn_cl.closed_elements() == (0, 2)
    assert all(verify_closure_operator(dn_cl).values())

    for a in h3.elements:
        conn = h3.residuation_connection(a)
        assert isinstance(conn, GaloisConnection)
        assert all(verify_galois_connection(conn).values())

    res = verify_heyting_laws(h3)
    assert all(res.values()), f'Heyting laws failed on H_3: {res}'


def test_finite_heyting_rejects_non_distributive_and_invalid_inputs() -> None:
    """FiniteHeytingAlgebra rejects M_3, N_5, and non-FiniteLattice arguments."""
    with pytest.raises(TypeError, match='Expected FiniteLattice'):
        FiniteHeytingAlgebra('not_a_lattice')  # type: ignore[arg-type]

    with pytest.raises(ValueError, match='N5 witness'):
        FiniteHeytingAlgebra(pentagon_n5())

    with pytest.raises(ValueError, match='M3 witness'):
        FiniteHeytingAlgebra(diamond_m3())

    with pytest.raises(ValueError, match='n >= 1'):
        heyting_chain(0)

    with pytest.raises(ValueError, match='n >= 1'):
        heyting_chain(True)


def test_alexandroff_locale_topology_and_boolean_power_set() -> None:
    """Alexandroff locale O(P) of 2-chain is isomorphic to H_3; discrete poset gives Boolean locale."""
    p2 = FinitePoset.from_covers(('x', 'y'), (('x', 'y'),))
    loc = alexandroff_locale(p2)
    assert len(loc) == 3
    assert loc.bot == frozenset()
    assert loc.top == frozenset({'x', 'y'})
    assert loc.is_boolean() is False

    # Dense open set {'x'} has pseudo-complement empty set and double-negation top
    u_x = frozenset({'x'})
    assert loc.pseudo_complement(u_x) == frozenset()
    assert loc.double_negation(u_x) == frozenset({'x', 'y'})
    assert all(verify_closure_operator(loc.double_negation_closure()).values())
    assert all(verify_galois_connection(loc.residuation_connection(u_x)).values())
    assert all(verify_heyting_laws(loc).values())

    # Discrete antichain -> Boolean power set locale
    antichain = FinitePoset.from_covers(('a', 'b'), ())
    bool_loc = alexandroff_locale(antichain)
    assert len(bool_loc) == 4
    assert bool_loc.is_boolean() is True
    assert len(bool_loc.boolean_skeleton()) == 4
    assert all(verify_heyting_laws(bool_loc).values())

    # Divisor lattice D_12 is distributive non-Boolean Heyting algebra
    d12_h = FiniteHeytingAlgebra(divisor_lattice(12))
    assert d12_h.is_boolean() is False
    d12_skel = d12_h.boolean_skeleton()
    assert d12_skel.is_distributive() is True
    assert d12_skel.is_complemented() is True
    assert all(verify_heyting_laws(d12_h).values())

    # Power set lattice B_3 is Boolean Heyting algebra
    b3_h = FiniteHeytingAlgebra(power_set_lattice((0, 1, 2)))
    assert b3_h.is_boolean() is True
    assert all(verify_heyting_laws(b3_h).values())

    with pytest.raises(TypeError, match='Expected FinitePoset'):
        alexandroff_locale(chain_lattice(2))  # type: ignore[arg-type]


# =============================================================================
# 3. Many-Valued Logic: LukasiewiczMVAlgebra
# =============================================================================


def test_lukasiewicz_mv_float_exact_and_discrete_modes() -> None:
    """Verify continuous float, exact Fraction, and discrete L_n Lukasiewicz MV-algebras."""
    # Continuous float mode
    mv_f = LukasiewiczMVAlgebra()
    assert mv_f.exact is False
    assert mv_f.steps is None
    assert mv_f.bot == 0.0
    assert mv_f.top == 1.0
    assert mv_f.one == 1.0
    assert mv_f.mul(0.7, 0.6) == pytest.approx(0.3)
    assert mv_f.oplus(0.7, 0.6) == pytest.approx(1.0)
    assert mv_f.implies(0.7, 0.4) == pytest.approx(0.7)
    assert mv_f.complement(0.3) == pytest.approx(0.7)
    assert not hasattr(mv_f, 'elements')
    assert bool(mv_f) is True
    assert 0.5 in mv_f
    assert 1 in mv_f
    assert True not in mv_f
    assert float('nan') not in mv_f
    assert -0.1 not in mv_f
    assert Fraction(1, 2) not in mv_f
    with pytest.raises(TypeError, match='infinitely many'):
        len(mv_f)
    with pytest.raises(TypeError, match='infinite'):
        iter(mv_f)

    res_f = verify_mv_algebra_laws(mv_f, (0.0, 0.2, 0.5, 0.7, 1.0))
    assert all(res_f.values()), f'MV float laws failed: {res_f}'

    # Exact rational mode (zero float drift)
    mv_q = LukasiewiczMVAlgebra(exact=True)
    assert mv_q.exact is True
    assert mv_q.steps is None
    assert mv_q.bot == Fraction(0)
    assert mv_q.top == Fraction(1)
    assert mv_q.mul(Fraction(2, 3), Fraction(2, 3)) == Fraction(1, 3)
    assert mv_q.implies(Fraction(2, 3), Fraction(1, 3)) == Fraction(2, 3)
    assert mv_q.oplus(Fraction(1, 3), Fraction(1, 2)) == Fraction(5, 6)
    assert Fraction(1, 2) in mv_q
    assert 0.5 not in mv_q
    with pytest.raises(TypeError, match='infinitely many'):
        len(mv_q)
    q_samples = (Fraction(0), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3), Fraction(1))
    res_q = verify_mv_algebra_laws(mv_q, q_samples, tol=0.0)
    assert all(res_q.values()), f'MV exact rational laws failed: {res_q}'

    # Discrete chain L_3 = {0, 1/3, 2/3, 1}
    mv_3 = LukasiewiczMVAlgebra(steps=3)
    assert mv_3.exact is True
    assert mv_3.steps == 3
    assert mv_3.elements == (Fraction(0), Fraction(1, 3), Fraction(2, 3), Fraction(1))
    assert len(mv_3) == 4
    assert tuple(mv_3) == mv_3.elements
    assert Fraction(1, 3) in mv_3
    assert Fraction(1, 2) not in mv_3
    # Auto-resolves .elements when samples=None
    res_3 = verify_mv_algebra_laws(mv_3, tol=0.0)
    assert all(res_3.values()), f'MV L_3 laws failed: {res_3}'


def test_lukasiewicz_mv_semiring_bridge_and_validation() -> None:
    """Verify from_semiring/to_semiring bridge and strict carrier/bounds validation."""
    semi = LukasiewiczSemiring()
    mv = LukasiewiczMVAlgebra.from_semiring(semi)
    assert mv == LukasiewiczMVAlgebra()
    assert isinstance(mv.to_semiring(), LukasiewiczSemiring)
    assert mv.mul(0.6, 0.7) == pytest.approx(semi.mul(0.6, 0.7))
    assert mv.join(0.6, 0.7) == pytest.approx(semi.add(0.6, 0.7))

    mv_exact = LukasiewiczMVAlgebra.from_semiring(exact=True)
    assert mv_exact.exact is True

    with pytest.raises(TypeError, match='Expected LukasiewiczSemiring'):
        LukasiewiczMVAlgebra.from_semiring(BooleanSemiring())  # type: ignore[arg-type]

    # Validation errors
    with pytest.raises(ValueError, match='must lie in'):
        mv.mul(-0.1, 0.5)
    with pytest.raises(ValueError, match='must lie in'):
        mv.implies(0.5, 1.2)
    with pytest.raises(ValueError, match='must be finite'):
        mv.complement(float('nan'))
    with pytest.raises(ValueError, match='must be finite'):
        mv.join(float('inf'), 0.5)
    with pytest.raises(TypeError, match='Boolean'):
        mv.complement(True)  # type: ignore[arg-type]

    # Exact mode rejects float; discrete mode rejects off-grid fractions
    with pytest.raises(TypeError, match='Fraction or int'):
        mv_exact.implies(0.5, Fraction(1, 2))  # type: ignore[arg-type]

    mv_4 = LukasiewiczMVAlgebra(steps=4)
    with pytest.raises(ValueError, match='discrete chain L_4'):
        mv_4.complement(Fraction(1, 3))

    with pytest.raises(ValueError, match='steps must be >= 1'):
        LukasiewiczMVAlgebra(steps=0)
    with pytest.raises(TypeError, match='positive integer'):
        LukasiewiczMVAlgebra(steps=True)


# =============================================================================
# 4. Quantum Logic: FiniteOrtholattice, Benzene O_6, & Spin-1/2 MO_k
# =============================================================================


def test_benzene_o6_falsifies_orthomodularity_with_constructive_witness() -> None:
    """Benzene O_6 is a valid Ortholattice that fails orthomodularity with witness ('a', 'b', 'a')."""
    o6 = benzene_o6()
    assert len(o6) == 6
    assert o6.is_orthomodular() is False
    witness = o6.find_o6_witness()
    assert witness == ('a', 'b', 'a')

    # Verify witness directly: a < b and a v (a^perp ^ b) != b
    a, b, rhs = witness
    assert o6.leq(a, b) is True
    assert a != b
    assert o6.join(a, o6.meet(o6.ortho(a), b)) == rhs
    assert rhs != b

    # Passes Ortholattice laws, fails Orthomodular laws
    ol_res = verify_ortholattice_laws(o6)
    assert all(ol_res.values()), f'O_6 failed ortholattice laws: {ol_res}'

    oml_res = verify_orthomodular_laws(o6)  # type: ignore[arg-type]
    assert oml_res['orthomodular_law'] is False
    assert oml_res['sasaki_adjunction'] is False
    assert oml_res['compatibility_symmetry'] is False

    # Asymmetric compatibility on O_6: a C b is True (a = (a^b) v (a^c) = a v 0 = a),
    # while b C a is False ((b^a) v (b^d) = a v 0 = a != b)
    assert o6.commutes('a', 'b') is True
    assert o6.commutes('b', 'a') is False

    with pytest.raises(ValueError, match='not orthomodular'):
        o6.as_orthomodular()


def test_chinese_lantern_mo_quantum_compatibility_and_sasaki_adjunction() -> None:
    """MO_2 and MO_3 satisfy orthomodularity, non-distributivity, symmetric C, and Sasaki adjunction."""
    mo2 = chinese_lantern_mo(2, axis_names=('x', 'z'))
    assert isinstance(mo2, FiniteOrthomodularLattice)
    assert len(mo2) == 6
    assert mo2.is_orthomodular() is True
    assert mo2.find_o6_witness() is None
    assert mo2.lattice.is_modular() is True
    assert mo2.lattice.is_distributive() is False

    # Same-axis propositions commute; cross-axis spin observables do NOT commute
    assert mo2.commutes('x+', 'x-') is True
    assert mo2.commutes('x+', 'x+') is True
    assert mo2.commutes('x+', 'z+') is False
    assert mo2.commutes('z+', 'x+') is False
    assert mo2.commutes('0', 'x+') is True
    assert mo2.commutes('1', 'z-') is True

    # Sasaki projection & hook on spin-1/2 observables + GaloisConnection bridge
    assert mo2.sasaki_projection('x+', 'z+') == 'x+'
    assert mo2.sasaki_projection('x+', 'x-') == '0'
    assert mo2.sasaki_hook('x+', 'z+') == 'x-'
    assert mo2.sasaki_hook('x+', 'x+') == '1'
    for elem in mo2.elements:
        s_conn = mo2.sasaki_connection(elem)
        assert isinstance(s_conn, GaloisConnection)
        assert all(verify_galois_connection(s_conn).values())

    res_mo2 = verify_orthomodular_laws(mo2)
    assert all(res_mo2.values()), f'MO_2 failed orthomodular laws: {res_mo2}'

    mo3 = chinese_lantern_mo(3)
    assert len(mo3) == 8
    assert mo3.as_orthomodular() is mo3
    assert all(verify_orthomodular_laws(mo3).values())

    # Boolean power set promoted via FiniteOrtholattice.as_orthomodular()
    b2 = power_set_lattice((0, 1))
    universe = frozenset({0, 1})
    b2_ol = FiniteOrtholattice(b2, {s: universe - s for s in b2.elements})
    assert b2_ol.is_orthomodular() is True
    b2_oml = b2_ol.as_orthomodular()
    assert isinstance(b2_oml, FiniteOrthomodularLattice)
    assert b2_oml == b2_ol
    assert hash(b2_oml) == hash(b2_ol)
    assert all(verify_orthomodular_laws(b2_oml).values())


def test_finite_ortholattice_validation_rejects_broken_maps() -> None:
    """FiniteOrtholattice rejects incomplete, non-involutive, non-complementing, or non-antitone maps."""
    b2 = power_set_lattice((0, 1))
    u = frozenset({0, 1})
    e = frozenset()
    a = frozenset({0})
    b = frozenset({1})

    with pytest.raises(TypeError, match='Expected FiniteLattice'):
        FiniteOrtholattice('bad', {})  # type: ignore[arg-type]

    with pytest.raises(TypeError, match='must be a Mapping'):
        FiniteOrtholattice(b2, [('a', 'b')])  # type: ignore[arg-type]

    # Missing key
    with pytest.raises(ValueError, match='must exactly match'):
        FiniteOrtholattice(b2, {e: u, u: e, a: b})

    # Violates involution
    with pytest.raises(ValueError, match='involution'):
        FiniteOrtholattice(b2, {e: u, u: e, a: b, b: u})

    # Violates complementation (identity map is involutive, not complementing)
    with pytest.raises(ValueError, match='complementation'):
        FiniteOrtholattice(b2, {e: e, u: u, a: a, b: b})

    # Violates antitonicity on O_6 if we swap a<->c and b<->d (a < b, c < d, so b' = d not <= c = a')
    o6_lat = benzene_o6().lattice
    with pytest.raises(ValueError, match='antitonicity'):
        FiniteOrtholattice(o6_lat, {'0': '1', '1': '0', 'a': 'c', 'c': 'a', 'b': 'd', 'd': 'b'})

    with pytest.raises(ValueError, match='k >= 2'):
        chinese_lantern_mo(1)
    with pytest.raises(ValueError, match='length k=2'):
        chinese_lantern_mo(2, axis_names=('x',))
    with pytest.raises(ValueError, match='distinct'):
        chinese_lantern_mo(2, axis_names=('x', 'x'))


# =============================================================================
# 5. Substructural Logic: FiniteResiduatedLattice & RL_6 = N_5 + 1
# =============================================================================


def test_rl6_n5_plus_1_minimal_non_distributive_residuated_lattice() -> None:
    """RL_6 = N_5 + 1 is integral, commutative, associative, residuated, and strictly non-modular."""
    rl6 = rl6_n5_plus_1()
    assert len(rl6) == 6
    assert rl6.one == '1'
    assert rl6.top == '1'
    assert rl6.bot == '0'
    assert rl6.is_integral() is True
    assert rl6.is_commutative_monoid() is True
    assert rl6.lattice.is_modular() is False
    assert rl6.lattice.is_distributive() is False

    # Commutative residuals satisfy a \ b == b / a
    for x in rl6.elements:
        for y in rl6.elements:
            assert rl6.ldiv(x, y) == rl6.rdiv(y, x)

    # Exact residual spot checks on N_5 + 1
    assert rl6.ldiv('a', 'b') == '1'
    assert rl6.ldiv('b', 'a') == 'm'
    assert rl6.ldiv('1', 'c') == 'c'
    assert rl6.ldiv('0', '0') == '1'

    res = verify_residuated_lattice_laws(rl6)
    assert all(res.values()), f'RL_6 failed residuated lattice laws: {res}'

    for elem in rl6.elements:
        l_conn = rl6.left_residuation_connection(elem)
        r_conn = rl6.right_residuation_connection(elem)
        assert isinstance(l_conn, GaloisConnection)
        assert isinstance(r_conn, GaloisConnection)
        assert all(verify_galois_connection(l_conn).values())
        assert all(verify_galois_connection(r_conn).values())


def test_non_commutative_and_non_integral_residuated_lattice() -> None:
    """Verify FiniteResiduatedLattice handles non-integral and non-commutative monoids cleanly."""
    lat = chain_lattice(4)  # 0 < 1 < 2 < 3, unit = 1 (non-integral!)
    mul_table: dict[tuple[int, int], int] = {}
    for x in lat.elements:
        for y in lat.elements:
            if x == 0 or y == 0:
                mul_table[(x, y)] = 0
            elif x == 1:
                mul_table[(x, y)] = y
            elif y == 1:
                mul_table[(x, y)] = x
            else:
                mul_table[(x, y)] = 3
    rl = FiniteResiduatedLattice(lat, mul_table, one=1)
    assert rl.is_integral() is False
    assert rl.is_commutative_monoid() is True
    assert rl.ldiv(2, 2) == 1
    assert rl.ldiv(2, 3) == 3
    assert all(verify_residuated_lattice_laws(rl).values())

    # 8-element non-commutative, non-integral residuated lattice: 2x2 upper-triangular Boolean matrices
    # (p, q, r) represents [[p, q], [0, r]] under entrywise OR and Boolean matrix multiplication
    triples = tuple((p, q, r) for p in (0, 1) for q in (0, 1) for r in (0, 1))
    ut_lat = FiniteLattice.from_leq(
        triples,
        lambda u, v: u[0] <= v[0] and u[1] <= v[1] and u[2] <= v[2],
    )
    ut_mul = {(u, v): (u[0] & v[0], (u[0] & v[1]) | (u[1] & v[2]), u[2] & v[2]) for u in triples for v in triples}
    ut_rl = FiniteResiduatedLattice(ut_lat, ut_mul, one=(1, 0, 1))
    assert ut_rl.is_integral() is False
    assert ut_rl.is_commutative_monoid() is False
    # Non-commutativity witnesses distinct left and right residuals
    e11 = (1, 0, 0)
    e12 = (0, 1, 0)
    assert ut_rl.mul(e11, e12) == e12
    assert ut_rl.mul(e12, e11) == (0, 0, 0)
    assert ut_rl.ldiv(e11, (0, 0, 0)) != ut_rl.rdiv((0, 0, 0), e11)
    assert all(verify_galois_connection(ut_rl.left_residuation_connection(e11)).values())
    assert all(verify_galois_connection(ut_rl.right_residuation_connection(e11)).values())
    assert all(verify_residuated_lattice_laws(ut_rl).values())


def test_finite_residuated_lattice_rejects_invalid_monoids() -> None:
    """FiniteResiduatedLattice rejects non-associative, non-unital, or non-join-preserving products."""
    n5 = pentagon_n5()

    with pytest.raises(TypeError, match='Expected FiniteLattice'):
        FiniteResiduatedLattice('bad', {}, '1')  # type: ignore[arg-type]

    c2 = chain_lattice(2)
    with pytest.raises(TypeError, match='must be a Mapping'):
        FiniteResiduatedLattice(c2, [(0, 0, 0)], 1)  # type: ignore[arg-type]

    # On unlifted N_5, nilpotent product with unit '1' fails join preservation because a v c = 1
    # yet b * (a v c) = b * 1 = b != 0 = (b * a) v (b * c)!
    bad_n5_mul = {(x, y): (y if x == '1' else (x if y == '1' else '0')) for x in n5.elements for y in n5.elements}
    with pytest.raises(ValueError, match='does not preserve joins'):
        FiniteResiduatedLattice(n5, bad_n5_mul, one='1')

    # Missing bottom annihilation
    with pytest.raises(ValueError, match='annihilate bot'):
        FiniteResiduatedLattice(c2, {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1}, one=0)

    # Non-unital table on C_3
    c3 = chain_lattice(3)
    with pytest.raises(ValueError, match='not a two-sided identity'):
        FiniteResiduatedLattice(c3, {(x, y): 0 for x in c3 for y in c3}, one=2)

    # Join-preserving, unital, bottom-annihilating, yet non-associative product on C_4:
    # (2 * 2) * 2 = 1 * 2 = 1 != 0 = 2 * 1 = 2 * (2 * 2)
    c4 = chain_lattice(4)
    c4_rows = (
        (0, 0, 0, 0),
        (0, 0, 1, 1),
        (0, 0, 1, 2),
        (0, 1, 2, 3),
    )
    c4_non_assoc = {(a, b): c4_rows[a][b] for a in c4.elements for b in c4.elements}
    with pytest.raises(ValueError, match='violates associativity'):
        FiniteResiduatedLattice(c4, c4_non_assoc, one=3)

    with pytest.raises(ValueError, match='is not in lattice'):
        FiniteResiduatedLattice(c2, {(0, 0): 0, (0, 1): 0, (1, 0): 0, (1, 1): 1}, one=99)


# =============================================================================
# 6. Popper Negative Controls for All 5 Verification Oracles
# =============================================================================


def test_heyting_and_mv_oracles_catch_broken_implementations() -> None:
    """Heyting and MV verification oracles must return False on deliberately mutated axioms."""

    # 1. Broken Heyting implication + broken double_negation helper
    class BrokenHeyting(LawModular, LawDistributive):
        bot = 0
        top = 2

        def join(self, a: int, b: int) -> int:
            return max(a, b)

        def meet(self, a: int, b: int) -> int:
            return min(a, b)

        def implies(self, a: int, b: int) -> int:
            return b  # Wrong: 0 -> 0 should be 2, not 0

        def pseudo_complement(self, a: int) -> int:
            return 2 if a == 0 else 0

        def double_negation(self, a: int) -> int:
            return a  # Inconsistent with ~(~1) == 2

    h_res = verify_heyting_laws(BrokenHeyting(), (0, 1, 2))
    assert h_res['implication_adjunction'] is False
    assert h_res['pseudo_complement_definition'] is False
    assert h_res['double_negation_consistency'] is False

    # 2. Broken MV-algebra (non-involutive complement, plus involutive complement inconsistent with implies)
    class BrokenMV(LawAssociative, LawCommutative, LawModular, LawDistributive):
        bot = 0.0
        top = 1.0
        one = 1.0

        def join(self, a: float, b: float) -> float:
            return max(a, b)

        def meet(self, a: float, b: float) -> float:
            return min(a, b)

        def mul(self, a: float, b: float) -> float:
            return max(0.0, a + b - 1.0)

        def implies(self, a: float, b: float) -> float:
            return min(1.0, 1.0 - a + b)

        def complement(self, a: float) -> float:
            return 1.0 if a == 0.0 else 0.0  # Not involutive at 0.5

    mv_res = verify_mv_algebra_laws(BrokenMV(), (0.0, 0.5, 1.0))
    assert mv_res['negation_involution'] is False

    base_mv = LukasiewiczMVAlgebra(steps=3)

    class FakeMV(LawAssociative, LawCommutative, LawModular, LawDistributive):
        bot = base_mv.bot
        top = base_mv.top
        one = base_mv.one
        join = base_mv.join
        meet = base_mv.meet
        mul = base_mv.mul
        implies = base_mv.implies

        def complement(self, a: Fraction) -> Fraction:
            if a == 0:
                return Fraction(1)
            if a == 1:
                return Fraction(0)
            return a  # Involutive on 1/3, 2/3, yet disagrees with implies(a, 0)

    fake_res = verify_mv_algebra_laws(FakeMV(), base_mv.elements, tol=0.0)
    assert fake_res['negation_involution'] is True
    assert fake_res['negation_implication_consistency'] is False


def test_ortho_and_residuated_oracles_catch_broken_implementations() -> None:
    """Ortholattice, OML, and residuated verification oracles must catch mutated axioms."""

    # 3. Broken Ortholattice (non-involutive ortho) + OML broken commutes() consistency
    class BrokenOrtho:
        bot = 0
        top = 1

        def join(self, a: int, b: int) -> int:
            return max(a, b)

        def meet(self, a: int, b: int) -> int:
            return min(a, b)

        def ortho(self, a: int) -> int:
            return 1  # Always top

    ol_res = verify_ortholattice_laws(BrokenOrtho(), (0, 1))
    assert ol_res['ortho_involution'] is False
    assert ol_res['ortho_complementation'] is False

    mo2 = chinese_lantern_mo(2, axis_names=('x', 'z'))

    class BrokenOML(LawOrthomodular):
        bot = mo2.bot
        top = mo2.top
        join = mo2.join
        meet = mo2.meet
        ortho = mo2.ortho
        sasaki_projection = mo2.sasaki_projection
        sasaki_hook = mo2.sasaki_hook

        def commutes(self, a: str, b: str) -> bool:
            return True  # Falsifies x+ C z+

    oml_res = verify_orthomodular_laws(BrokenOML(), mo2.elements)
    assert oml_res['orthomodular_law'] is True
    assert oml_res['compatibility_consistency'] is False

    # 4. Broken ResiduatedLattice (wrong ldiv, plus broken bottom annihilation)
    rl6 = rl6_n5_plus_1()

    class BrokenResiduated(LawAssociative):
        bot = rl6.bot
        top = rl6.top
        one = rl6.one
        join = rl6.join
        meet = rl6.meet
        mul = rl6.mul
        rdiv = rl6.rdiv

        def ldiv(self, a: str, b: str) -> str:
            return '0'  # Wrong left residual

    rl_res = verify_residuated_lattice_laws(BrokenResiduated(), rl6.elements)
    assert rl_res['left_residuation'] is False

    class BrokenBotResiduated(LawAssociative):
        bot = 0
        top = 1
        one = 0

        def join(self, a: int, b: int) -> int:
            return max(a, b)

        def meet(self, a: int, b: int) -> int:
            return min(a, b)

        def mul(self, a: int, b: int) -> int:
            return max(a, b)  # Unital at one=0, but fails bot * 1 == bot

        def ldiv(self, a: int, b: int) -> int:
            return 1 if a <= b else 0

        def rdiv(self, a: int, b: int) -> int:
            return 1 if b <= a else 0

    bot_res = verify_residuated_lattice_laws(BrokenBotResiduated(), (0, 1))
    assert bot_res['bottom_annihilation'] is False


# =============================================================================
# 7. Order-Independent Equality/Hash, Pickling, Display, & Registry Integration
# =============================================================================


def test_semantic_order_independent_eq_hash_pickle_and_display() -> None:
    """All EP-0262 finite structures have order-independent eq/hash, pickle cleanly, and escape HTML."""
    # Reversed-element-order identical Heyting algebra
    lat_a = FiniteLattice.from_covers(('0', '<x>', '1'), (('0', '<x>'), ('<x>', '1')))
    lat_b = FiniteLattice.from_covers(('1', '<x>', '0'), (('0', '<x>'), ('<x>', '1')))
    ha = FiniteHeytingAlgebra(lat_a)
    hb = FiniteHeytingAlgebra(lat_b)
    assert ha == hb
    assert hash(ha) == hash(hb)
    assert pickle.loads(pickle.dumps(ha)) == ha
    assert '&lt;x&gt;' in ha._repr_html_() or '<x>' not in ha._repr_html_()
    assert r'\to' in ha._repr_latex_()

    # Order-independent Ortholattice & OrthomodularLattice
    mo_a = chinese_lantern_mo(2, axis_names=('x', 'z'))
    rev_lat = FiniteLattice.from_covers(tuple(reversed(mo_a.elements)), mo_a.lattice.covers())
    mo_b = FiniteOrthomodularLattice(rev_lat, {e: mo_a.ortho(e) for e in mo_a.elements})
    assert mo_a == mo_b
    assert hash(mo_a) == hash(mo_b)
    assert pickle.loads(pickle.dumps(mo_a)) == mo_a
    assert 'FiniteOrthomodularLattice' in mo_a._repr_html_()
    assert r'^\perp' in mo_a._repr_latex_()

    # Order-independent ResiduatedLattice
    rl_a = rl6_n5_plus_1()
    rl_rev_lat = FiniteLattice.from_covers(tuple(reversed(rl_a.elements)), rl_a.lattice.covers())
    rl_b = FiniteResiduatedLattice(
        rl_rev_lat,
        {(x, y): rl_a.mul(x, y) for x in rl_a.elements for y in rl_a.elements},
        one=rl_a.one,
    )
    assert rl_a == rl_b
    assert hash(rl_a) == hash(rl_b)
    assert pickle.loads(pickle.dumps(rl_a)) == rl_a
    assert 'FiniteResiduatedLattice' in rl_a._repr_html_()
    assert r'\backslash' in rl_a._repr_latex_()

    # LukasiewiczMVAlgebra equality, hash, pickle, and display across all 3 modes
    for mv in (LukasiewiczMVAlgebra(), LukasiewiczMVAlgebra(exact=True), LukasiewiczMVAlgebra(steps=5)):
        roundtrip: Any = pickle.loads(pickle.dumps(mv))
        assert roundtrip == mv
        assert hash(roundtrip) == hash(mv)
        assert 'LukasiewiczMVAlgebra' in mv._repr_html_()
        assert r'\odot' in mv._repr_latex_()


def test_registry_integration_and_verification_of_all_ep0262_entries() -> None:
    """All 10 registered EP-0262 entries resolve by key/alias and pass full verify_structure()."""
    keys = (
        'FiniteHeytingAlgebra',
        'alexandroff_locale',
        'heyting_chain',
        'LukasiewiczMVAlgebra',
        'FiniteOrtholattice',
        'FiniteOrthomodularLattice',
        'benzene_o6',
        'chinese_lantern_mo',
        'FiniteResiduatedLattice',
        'rl6_n5_plus_1',
    )
    for key in keys:
        entry = reg.get(key)
        assert entry.domain == 'lattice'
        report = verify_structure(key)
        assert report, f'{key} produced empty verification report'
        for section, checks in report.items():
            assert all(checks.values()), f'{key} failed {section}: {checks}'

    # Alias lookups
    assert reg.get('H3').key == 'heyting_chain'
    assert reg.get('O6').key == 'benzene_o6'
    assert reg.get('MO2').key == 'chinese_lantern_mo'
    assert reg.get('RL6').key == 'rl6_n5_plus_1'
    assert reg.get('mv').key == 'LukasiewiczMVAlgebra'
    assert reg.get('locale').key == 'alexandroff_locale'

    # Registry honesty: benzene_o6 does NOT claim OrthomodularLattice; chinese_lantern_mo DOES
    assert OrthomodularLattice not in reg.get('benzene_o6').protocols
    assert OrthomodularLattice in reg.get('chinese_lantern_mo').protocols
    assert LawOrthomodular not in reg.get('benzene_o6').laws
    assert LawOrthomodular in reg.get('chinese_lantern_mo').laws
