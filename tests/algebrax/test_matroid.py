"""
Comprehensive tests for EP-0263: FiniteMatroid, canonical matroid constructors,
Whitney-Rota geometric flat lattice cryptomorphism, Rota Mobius characteristic
polynomials, memoized deletion-contraction Tutte polynomials, and verification oracles.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

from algebrax.algebra import GaloisField, ModularField, StandardField
from algebrax.display import extract_algebraic_signature
from algebrax.lattice import (
    FiniteLattice,
    FiniteMatroid,
    chain_lattice,
    fano_matroid,
    graphic_matroid,
    linear_matroid,
    matroid_from_geometric_lattice,
    non_fano_matroid,
    partition_lattice,
    pentagon_n5,
    subspace_lattice_fq,
    uniform_matroid,
)
from algebrax.verification import (
    verify_matroid_cryptomorphism,
    verify_matroid_rank_axioms,
    verify_tutte_identities,
)

# =============================================================================
# 1. Construction, Axiom Validation & Cryptomorphic Constructors
# =============================================================================


def test_finite_matroid_validation_accepts_valid_and_rejects_invalid_ranks() -> None:
    """FiniteMatroid(validate=True) enforces r(empty)=0, 0<=r(A)<=|A|, monotonicity, and submodularity."""
    # Valid rank function for U_{2, 3}
    u23 = FiniteMatroid(['a', 'b', 'c'], lambda s: min(len(s), 2))
    assert u23.ground == ('a', 'b', 'c')
    assert len(u23) == 3
    assert 'a' in u23
    assert 'z' not in u23
    assert list(u23) == ['a', 'b', 'c']
    assert u23.rank() == 2
    assert u23.rank(['a', 'b']) == 2
    assert u23.is_independent(['a', 'b'])
    assert not u23.is_independent(['a', 'b', 'c'])
    assert all(verify_matroid_rank_axioms(u23).values())

    # Duplicate ground elements
    with pytest.raises(ValueError, match='distinct'):
        FiniteMatroid(['a', 'a'], lambda s: len(s))

    # Non-callable rank_fn
    with pytest.raises(TypeError, match='callable'):
        FiniteMatroid(['a'], 42)  # type: ignore[arg-type]

    # Violates r(emptyset) = 0
    with pytest.raises(ValueError, match='emptyset'):
        FiniteMatroid([0, 1], lambda s: 1)

    # Violates r(A) <= |A|
    with pytest.raises(ValueError, match=r'r\(A\) <= \|A\|'):
        FiniteMatroid([0, 1], lambda s: 2 * len(s))

    # Violates monotonicity
    with pytest.raises(ValueError, match='monotonicity'):
        FiniteMatroid([0, 1], lambda s: 1 if len(s) == 1 else 0)

    # Violates submodularity: r({0})=1, r({1})=1, r({2})=0, r({0,1})=1, r({0,2})=1, r({1,2})=1, r({0,1,2})=2
    # Wait: simple submodularity violation: r(A)=0 for |A|<=1, r(A)=1 for |A|==2 (wait: unit-increase holds,
    # r({0})=0, r({1})=0, r({0,1})=1 violates r(0 u {0,1}) + r(0) <= r({0}) + r({1}) -> 1 + 0 > 0 + 0!)
    with pytest.raises(ValueError, match='submodularity'):
        FiniteMatroid([0, 1], lambda s: 1 if len(s) == 2 else 0)

    # Non-integer / bool rank return
    with pytest.raises(TypeError, match='int'):
        FiniteMatroid([0], lambda s: bool(s))  # type: ignore[arg-type, return-value]

    # Large ground set with validate=True fails cleanly instead of hanging
    with pytest.raises(ValueError, match='validate=False'):
        FiniteMatroid(range(13), lambda s: min(len(s), 2), validate=True)

    # Large ground set with validate=False succeeds lazily
    big = FiniteMatroid(range(25), lambda s: min(len(s), 5), validate=False)
    assert big.rank() == 5
    assert big.rank([0, 1, 2]) == 3


def test_from_bases_and_from_circuits_cryptomorphic_equivalence() -> None:
    """Constructing M(K_4) and U_{2, 4} via rank, bases, and circuits yields identical matroids."""
    k4_edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    m_graph = graphic_matroid(k4_edges)
    m_bases = FiniteMatroid.from_bases(m_graph.ground, m_graph.bases())
    m_circuits = FiniteMatroid.from_circuits(m_graph.ground, m_graph.circuits())

    assert len(m_graph.bases()) == 16
    assert m_bases.bases() == m_graph.bases()
    assert m_circuits.bases() == m_graph.bases()
    assert m_bases.circuits() == m_graph.circuits()
    assert m_circuits.circuits() == m_graph.circuits()
    assert m_bases.flats() == m_graph.flats()
    assert m_circuits.flats() == m_graph.flats()
    assert m_bases.hyperplanes() == m_graph.hyperplanes()
    assert m_circuits.tutte_polynomial() == m_graph.tutte_polynomial()
    assert m_bases.characteristic_polynomial() == m_graph.characteristic_polynomial()


def test_from_bases_and_from_circuits_reject_invalid_axioms() -> None:
    """from_bases and from_circuits must reject axiom-violating inputs loudly."""
    with pytest.raises(ValueError, match='non-empty'):
        FiniteMatroid.from_bases([0, 1], [])

    with pytest.raises(ValueError, match='equal cardinality'):
        FiniteMatroid.from_bases([0, 1, 2], [{0}, {0, 1}])

    with pytest.raises(ValueError, match='unknown'):
        FiniteMatroid.from_bases([0, 1], [{0, 99}])

    # {{0, 1}, {2, 3}} violates basis exchange (removing 0 from {0,1} cannot pair with 2 or 3)
    with pytest.raises(ValueError, match='basis exchange'):
        FiniteMatroid.from_bases([0, 1, 2, 3], [{0, 1}, {2, 3}])

    # Circuits validation
    with pytest.raises(ValueError, match='empty'):
        FiniteMatroid.from_circuits([0, 1], [set()])

    with pytest.raises(ValueError, match='unknown'):
        FiniteMatroid.from_circuits([0, 1], [{0, 99}])

    with pytest.raises(ValueError, match='incomparability'):
        FiniteMatroid.from_circuits([0, 1, 2], [{0, 1}, {0, 1, 2}])

    # {{0, 1}, {1, 2}} without {0, 2} violates circuit elimination on shared element 1
    with pytest.raises(ValueError, match='circuit elimination'):
        FiniteMatroid.from_circuits([0, 1, 2], [{0, 1}, {1, 2}])

    # Valid circuit collection including a loop {0} and parallel pair {1, 2}
    m = FiniteMatroid.from_circuits([0, 1, 2], [{0}, {1, 2}])
    assert m.is_loop(0)
    assert not m.is_loop(1)
    assert m.rank() == 1
    assert set(m.bases()) == {frozenset({1}), frozenset({2})}


# =============================================================================
# 2. Uniform Matroids, Edge Cases, Non-Simple Matroids, Duality & Minors
# =============================================================================


def test_edge_case_matroids_empty_loop_coloop_and_large_lazy() -> None:
    """Verify empty matroid U_{0,0}, all-loop U_{0,3}, free U_{3,3}, and large U_{5,25}."""
    empty = uniform_matroid(0, 0)
    assert len(empty) == 0
    assert empty.rank() == 0
    assert empty.is_simple()
    assert empty.bases() == (frozenset(),)
    assert empty.circuits() == ()
    assert empty.flats() == (frozenset(),)
    assert empty.hyperplanes() == ()
    assert empty.characteristic_polynomial() == {0: 1}
    assert empty.tutte_polynomial() == {(0, 0): 1}
    assert empty.evaluate_tutte(5, 7) == 1
    assert all(verify_matroid_rank_axioms(empty).values())
    assert all(verify_matroid_cryptomorphism(empty).values())
    assert all(verify_tutte_identities(empty).values())

    all_loops = uniform_matroid(0, 3)
    assert all(all_loops.is_loop(e) for e in all_loops)
    assert not any(all_loops.is_coloop(e) for e in all_loops)
    assert not all_loops.is_simple()
    assert all_loops.bases() == (frozenset(),)
    assert set(all_loops.circuits()) == {frozenset({0}), frozenset({1}), frozenset({2})}
    assert all_loops.flats() == (frozenset({0, 1, 2}),)
    assert all_loops.hyperplanes() == ()
    assert all_loops.characteristic_polynomial() == {}
    assert all_loops.tutte_polynomial() == {(0, 3): 1}
    assert all(verify_tutte_identities(all_loops).values())

    free = uniform_matroid(3, 3)
    assert all(free.is_coloop(e) for e in free)
    assert free.is_simple()
    assert free.circuits() == ()
    assert free.tutte_polynomial() == {(3, 0): 1}
    assert free.characteristic_polynomial() == {3: 1, 2: -3, 1: 3, 0: -1}
    assert all(verify_tutte_identities(free).values())

    # Large matroid: lazy rank caching must handle |E| = 25 instantaneously
    u5_25 = uniform_matroid(5, 25)
    assert u5_25.rank() == 5
    assert u5_25.rank([0, 3, 7]) == 3
    assert u5_25.closure([0, 1, 2, 3, 4]) == frozenset(range(25))
    assert u5_25.is_flat([0, 1, 2])
    assert not u5_25.is_flat([0, 1, 2, 3, 4])

    with pytest.raises(ValueError, match='0 <= r <= n'):
        uniform_matroid(4, 3)
    with pytest.raises(ValueError, match='integer >= 0'):
        uniform_matroid(-1, 3)


def test_duality_and_minor_identities() -> None:
    """Verify (M*)* = M, (M \\ e)* = M* / e, (M / e)* = M* \\ e, and loop <-> coloop duality."""
    u24 = uniform_matroid(2, 4)
    u24_dual = u24.dual()
    assert u24_dual.rank() == 2
    assert u24_dual.bases() == u24.bases()  # U_{2, 4} is self-dual

    # Non-self-dual matroid: M with loop, coloop, and parallel edges
    # Graph: self-loop (0,0), bridge (0,1), parallel edges (1,2), (1,2)
    m = graphic_matroid([(0, 0), (0, 1), (1, 2), (1, 2)])
    assert m.is_loop(0)
    assert not m.is_coloop(0)
    assert m.is_coloop(1)
    assert not m.is_loop(1)
    assert not m.is_loop(2)
    assert not m.is_coloop(2)
    assert not m.is_simple()
    # Tutte polynomial: y * x * (x + y) = x^2 y + x y^2
    assert m.tutte_polynomial() == {(1, 2): 1, (2, 1): 1}
    # Loop present -> characteristic polynomial vanishes identically
    assert m.characteristic_polynomial() == {}
    assert all(verify_matroid_rank_axioms(m).values())
    assert all(verify_matroid_cryptomorphism(m).values())
    assert all(verify_tutte_identities(m).values())

    m_star = m.dual()
    assert m_star.is_coloop(0)  # loop <-> coloop
    assert m_star.is_loop(1)  # coloop <-> loop
    assert m_star.dual().bases() == m.bases()

    for elem in m.ground:
        del_then_dual = m.delete(elem).dual()
        dual_then_con = m_star.contract(elem)
        assert del_then_dual.bases() == dual_then_con.bases()

        con_then_dual = m.contract(elem).dual()
        dual_then_del = m_star.delete(elem)
        assert con_then_dual.bases() == dual_then_del.bases()

    # Unknown element errors
    with pytest.raises(ValueError, match='not in the matroid'):
        m.delete(99)
    with pytest.raises(ValueError, match='not in the matroid'):
        m.contract(99)
    with pytest.raises(ValueError, match='not in the matroid'):
        m.is_loop(99)


# =============================================================================
# 3. Graphic Matroid M(K_4), Sparse Adjacency Bridge & Tutte Evaluation
# =============================================================================


def test_graphic_matroid_k4_chromatic_tutte_and_adjacency_bridge() -> None:
    """Verify M(K_4) flat lattice (15 flats), chi_K4(t) = (t-1)(t-2)(t-3), T_K4(1,1)=16, and SparseMatrix input."""
    k4_edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    m_k4 = graphic_matroid(k4_edges)
    assert len(m_k4) == 6
    assert m_k4.rank() == 3
    assert m_k4.is_simple()

    lat = m_k4.flat_lattice()
    assert isinstance(lat, FiniteLattice)
    assert len(lat) == 15  # Bell number B_4 = 15
    assert lat.is_geometric()
    assert not lat.is_modular()

    # Characteristic polynomial chi_{K_4}(t) = (t - 1)(t - 2)(t - 3) = t^3 - 6t^2 + 11t - 6
    # (Chromatic polynomial of K_4 is P_{K_4}(t) = t * chi_{K_4}(t) = t(t-1)(t-2)(t-3))
    assert m_k4.characteristic_polynomial() == {3: 1, 2: -6, 1: 11, 0: -6}

    # Tutte polynomial of K_4 (self-dual planar graph!)
    t_k4 = m_k4.tutte_polynomial()
    assert t_k4 == {
        (0, 1): 2,
        (0, 2): 3,
        (0, 3): 1,
        (1, 0): 2,
        (1, 1): 4,
        (2, 0): 3,
        (3, 0): 1,
    }
    assert m_k4.evaluate_tutte(1, 1) == 16  # Cayley 4^(4-2) = 16 spanning trees
    assert m_k4.evaluate_tutte(2, 1) == 38  # Number of spanning forests of K_4 (1+6+15+16)
    assert m_k4.evaluate_tutte(1, 2) == 38  # Number of connected spanning subgraphs (self-dual!)
    assert m_k4.evaluate_tutte(Fraction(1, 2), Fraction(1, 2)) == Fraction(19, 4)

    assert all(verify_matroid_rank_axioms(m_k4).values())
    assert all(verify_matroid_cryptomorphism(m_k4).values())
    assert all(verify_tutte_identities(m_k4).values())

    # SparseMatrix adjacency input produces an isomorphic M(K_4)
    k4_adj = {u: {v: (1.0 if u != v else 0.0) for v in range(4)} for u in range(4)}
    m_k4_adj = graphic_matroid(k4_adj)
    assert len(m_k4_adj) == 6
    assert m_k4_adj.rank() == 3
    assert m_k4_adj.tutte_polynomial() == t_k4
    assert m_k4_adj.characteristic_polynomial() == m_k4.characteristic_polynomial()

    # SparseMatrix with self-loop preserved
    loop_adj = {'a': {'a': 1, 'b': 2}, 'b': {'a': 2}}
    m_loop_adj = graphic_matroid(loop_adj)
    assert len(m_loop_adj) == 2
    assert m_loop_adj.tutte_polynomial() == {(1, 1): 1}

    with pytest.raises(ValueError, match='2-tuple'):
        graphic_matroid([(0, 1, 2)])  # type: ignore[list-item]


def test_loopless_parallel_matroid_characteristic_matches_tutte() -> None:
    """Loopless matroid with parallel edges U_{1, 2} satisfies chi(t) = t - 1 = (-1)^1 T(1-t, 0)."""
    u12 = graphic_matroid([(0, 1), (0, 1)])
    assert not u12.is_simple()
    assert not any(u12.is_loop(e) for e in u12)
    assert u12.characteristic_polynomial() == {1: 1, 0: -1}
    assert u12.tutte_polynomial() == {(0, 1): 1, (1, 0): 1}
    assert all(verify_tutte_identities(u12).values())
    assert all(verify_matroid_cryptomorphism(u12).values())


# =============================================================================
# 4. Linear Matroids, Fano F_7 vs Non-Fano F_7^- Characteristic-2 Split
# =============================================================================


def test_fano_vs_non_fano_characteristic_2_split_across_exact_fields() -> None:
    """The same 7 binary columns yield F_7 over char 2 (F_2, F_4) and F_7^- over char != 2 (F_3, Q)."""
    f7 = fano_matroid()
    f7_minus = non_fano_matroid()

    assert len(f7) == 7
    assert f7.rank() == 3
    assert f7.is_simple()
    assert len(f7_minus) == 7
    assert f7_minus.rank() == 3
    assert f7_minus.is_simple()

    # F_7: 28 bases, 16 flats (geometric & modular), {3, 4, 5} is a circuit
    assert len(f7.bases()) == 28
    assert not f7.is_independent([3, 4, 5])
    assert frozenset({3, 4, 5}) in set(f7.circuits())
    lat_f7 = f7.flat_lattice()
    assert len(lat_f7) == 16
    assert lat_f7.is_geometric()
    assert lat_f7.is_modular()
    assert f7.characteristic_polynomial() == {3: 1, 2: -7, 1: 14, 0: -8}

    # F_7^-: 29 bases, 18 flats (geometric, NON-modular), {3, 4, 5} is independent (basis!)
    assert len(f7_minus.bases()) == 29
    assert f7_minus.is_independent([3, 4, 5])
    assert frozenset({3, 4, 5}) in set(f7_minus.bases())
    lat_f7m = f7_minus.flat_lattice()
    assert len(lat_f7m) == 18
    assert lat_f7m.is_geometric()
    assert not lat_f7m.is_modular()
    assert lat_f7m.find_n5_witness() is not None
    assert f7_minus.characteristic_polynomial() == {3: 1, 2: -7, 1: 15, 0: -9}

    # Full oracle verification on both F_7 and F_7^-
    for m in (f7, f7_minus):
        assert all(verify_matroid_rank_axioms(m).values())
        assert all(verify_matroid_cryptomorphism(m).values())
        assert all(verify_tutte_identities(m).values())

    # Cross-field check: GF(4) (char 2) gives F_7; Q (StandardField(Fraction), char 0) gives F_7^-
    cols_q = [
        {0: Fraction(1)},
        {1: Fraction(1)},
        {2: Fraction(1)},
        {0: Fraction(1), 1: Fraction(1)},
        {0: Fraction(1), 2: Fraction(1)},
        {1: Fraction(1), 2: Fraction(1)},
        {0: Fraction(1), 1: Fraction(1), 2: Fraction(1)},
    ]
    m_q = linear_matroid(cols_q, StandardField(Fraction))
    assert m_q.bases() == f7_minus.bases()
    assert m_q.tutte_polynomial() == f7_minus.tutte_polynomial()

    gf4 = GaloisField(2, (1, 1, 1))  # F_4 = F_2[x] / (x^2 + x + 1) (characteristic 2)
    one = gf4.one
    cols_gf4 = [
        {0: one},
        {1: one},
        {2: one},
        {0: one, 1: one},
        {0: one, 2: one},
        {1: one, 2: one},
        {0: one, 1: one, 2: one},
    ]
    m_gf4 = linear_matroid(cols_gf4, gf4)
    assert m_gf4.bases() == f7.bases()
    assert m_gf4.tutte_polynomial() == f7.tutte_polynomial()

    # Zero columns become loops in linear_matroid
    m_with_zero = linear_matroid([{}, {0: 1}, {0: 2}], ModularField(5))
    assert m_with_zero.is_loop(0)
    assert not m_with_zero.is_loop(1)
    assert m_with_zero.rank([1, 2]) == 1  # parallel vectors over F_5

    with pytest.raises(TypeError, match='Field'):
        linear_matroid([{0: 1}], object())  # type: ignore[arg-type]


# =============================================================================
# 5. Whitney-Rota Inverse Cryptomorphism (Geometric Lattices -> Matroids)
# =============================================================================


def test_matroid_from_geometric_lattice_canonical_families() -> None:
    """matroid_from_geometric_lattice recovers M(K_4) from Pi_4 and F_7 from Sub(F_2^3)."""
    # Partition lattice Pi_4 <-> graphic matroid M(K_4)
    pi4 = partition_lattice(4)
    m_pi4 = matroid_from_geometric_lattice(pi4)
    assert len(m_pi4) == 6
    assert m_pi4.rank() == 3
    assert m_pi4.is_simple()
    assert len(m_pi4.flat_lattice()) == 15
    assert m_pi4.characteristic_polynomial() == {3: 1, 2: -6, 1: 11, 0: -6}
    assert m_pi4.evaluate_tutte(1, 1) == 16
    assert all(verify_matroid_cryptomorphism(m_pi4).values())

    # Projective subspace lattice Sub(F_2^3) <-> Fano matroid F_7
    sub_f2_3 = subspace_lattice_fq(3, 2)
    m_proj = matroid_from_geometric_lattice(sub_f2_3)
    f7 = fano_matroid()
    assert len(m_proj) == 7
    assert m_proj.rank() == 3
    assert len(m_proj.bases()) == 28
    assert m_proj.characteristic_polynomial() == f7.characteristic_polynomial()
    assert m_proj.tutte_polynomial() == f7.tutte_polynomial()
    assert all(verify_matroid_cryptomorphism(m_proj).values())

    # 1-element trivial lattice -> empty matroid U_{0, 0}
    trivial = chain_lattice(1)
    m_empty = matroid_from_geometric_lattice(trivial)
    assert len(m_empty) == 0
    assert m_empty.rank() == 0

    # Non-geometric lattices must be rejected
    with pytest.raises(ValueError, match='not geometric'):
        matroid_from_geometric_lattice(pentagon_n5())
    with pytest.raises(ValueError, match='not geometric'):
        matroid_from_geometric_lattice(chain_lattice(4))
    with pytest.raises(TypeError, match='FiniteLattice'):
        matroid_from_geometric_lattice(object())  # type: ignore[arg-type]


# =============================================================================
# 6. Guardrails, Type Errors, Popper Falsification & Rich Display
# =============================================================================


def test_tutte_guardrails_and_evaluation_validation() -> None:
    """tutte_polynomial guards |E| > max_ground_size unless allow_large=True, and evaluate_tutte rejects bad types."""
    u0_20 = uniform_matroid(0, 20)
    with pytest.raises(ValueError, match='allow_large=True'):
        u0_20.tutte_polynomial()

    # With allow_large=True, loop stripping resolves U_{0, 20} instantaneously
    assert u0_20.tutte_polynomial(allow_large=True) == {(0, 20): 1}
    assert u0_20.evaluate_tutte(1, 2, allow_large=True) == 2**20

    u23 = uniform_matroid(2, 3)
    with pytest.raises(TypeError, match='int or Fraction'):
        u23.evaluate_tutte(1.5, 1)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match='int or Fraction'):
        u23.evaluate_tutte(True, 1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='max_flats'):
        u23.flats(max_flats=2)
    with pytest.raises(ValueError, match='max_bases'):
        u23.bases(max_bases=1)
    with pytest.raises(ValueError, match='max_circuits'):
        uniform_matroid(2, 5).circuits(max_circuits=2)


def test_popper_negative_controls_on_verification_oracles() -> None:
    """verify_matroid_rank_axioms detects every individual rank axiom violation on validate=False impostors."""
    bad_empty = FiniteMatroid([0, 1], lambda s: 1, validate=False)
    res_empty = verify_matroid_rank_axioms(bad_empty)
    assert res_empty['empty_rank_zero'] is False

    bad_card = FiniteMatroid([0, 1], lambda s: 2 * len(s), validate=False)
    res_card = verify_matroid_rank_axioms(bad_card)
    assert res_card['cardinality_bound'] is False

    bad_mono = FiniteMatroid([0, 1], lambda s: 1 if len(s) == 1 else 0, validate=False)
    res_mono = verify_matroid_rank_axioms(bad_mono)
    assert res_mono['monotonicity'] is False

    bad_submod = FiniteMatroid([0, 1], lambda s: 1 if len(s) == 2 else 0, validate=False)
    res_submod = verify_matroid_rank_axioms(bad_submod)
    assert res_submod['empty_rank_zero'] is True
    assert res_submod['cardinality_bound'] is True
    assert res_submod['monotonicity'] is True
    assert res_submod['submodularity'] is False

    with pytest.raises(TypeError, match='FiniteMatroid'):
        verify_matroid_rank_axioms(object())  # type: ignore[arg-type]
    with pytest.raises(TypeError, match='FiniteMatroid'):
        verify_matroid_cryptomorphism(object())  # type: ignore[arg-type]
    with pytest.raises(TypeError, match='FiniteMatroid'):
        verify_tutte_identities(object())  # type: ignore[arg-type]


def test_matroid_rich_display_and_amds_signature() -> None:
    """FiniteMatroid exposes AMDS docstring signature and safe _repr_latex_ / _repr_html_."""
    sig = extract_algebraic_signature(FiniteMatroid)
    assert sig is not None
    assert '2^E' in sig

    m = uniform_matroid(2, 4)
    assert repr(m) == 'FiniteMatroid(|E|=4, rank=2)'
    latex = m._repr_latex_()
    assert latex.startswith('$$')
    assert latex.endswith('$$')
    assert '|E| = 4' in latex
    card = m._repr_html_()
    assert 'FiniteMatroid' in card
    assert 'Simple' in card


def test_council_hardening_regressions() -> None:
    """Regression suite for Grand Council hardening fixes (Golem, Popper, Shannon, Noether, Russell)."""
    # 1. Golem: linear_matroid rejects inexact floating-point and complex fields
    with pytest.raises(TypeError, match='exact Field'):
        linear_matroid([{0: 1.0}], StandardField(float))
    with pytest.raises(TypeError, match='exact Field'):
        linear_matroid([{0: 1.0 + 0.0j}], StandardField(complex))

    # 2. Golem: flat_lattice validates max_flats even when cache is warm (no bool/small-bound bypass)
    u00 = uniform_matroid(0, 0)
    u00.flat_lattice()
    with pytest.raises(ValueError, match='max_flats'):
        u00.flat_lattice(max_flats=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='max_flats'):
        u00.hyperplanes(max_flats=True)  # type: ignore[arg-type]

    u23 = uniform_matroid(2, 3)
    lat_u23 = u23.flat_lattice()
    assert len(lat_u23) == 5
    with pytest.raises(ValueError, match='max_flats'):
        u23.flat_lattice(max_flats=2)
    with pytest.raises(ValueError, match='max_flats'):
        u23.flats(max_flats=2)

    # 3. Golem: graphic_matroid adjacency validation (non-Mapping row & NaN weight)
    with pytest.raises(TypeError, match='Mapping'):
        graphic_matroid({0: 1})  # type: ignore[dict-item]
    with pytest.raises(ValueError, match='NaN'):
        graphic_matroid({0: {1: float('nan')}})
    with pytest.raises(ValueError, match='NaN'):
        graphic_matroid({0: {1: complex(float('nan'), 1.0)}})

    # 4. Popper: verify_matroid_rank_axioms handles negative-rank impostors without crashing
    bad_neg = FiniteMatroid([0, 1], lambda s: -1, validate=False)
    res_neg = verify_matroid_rank_axioms(bad_neg)
    assert res_neg['empty_rank_zero'] is False
    assert res_neg['cardinality_bound'] is False
    with pytest.raises(ValueError, match='max_ground_size'):
        verify_matroid_rank_axioms(u23, max_ground_size=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='max_ground_size'):
        verify_matroid_rank_axioms(u23, max_ground_size=-1)

    # 5. Noether: from_bases and from_circuits support validate=False symmetrically (while guarding empty bases)
    m_b = FiniteMatroid.from_bases([0, 1, 2], [{0, 1}, {0, 2}, {1, 2}], validate=False)
    assert m_b.rank() == 2
    with pytest.raises(ValueError, match='non-empty'):
        FiniteMatroid.from_bases([0, 1], [], validate=False)
    m_c = FiniteMatroid.from_circuits([0, 1, 2], [{0, 1, 2}], validate=False)
    assert m_c.rank() == 2

    # 6. Shannon & Russell: O(1) pure-loop / pure-coloop Tutte short-circuits + exact narrowed evaluate_tutte types
    u05 = uniform_matroid(0, 5)
    u55 = uniform_matroid(5, 5)
    assert u05.tutte_polynomial() == {(0, 5): 1}
    assert u55.tutte_polynomial() == {(5, 0): 1}
    int_val: int = u23.evaluate_tutte(1, 1)
    frac_val: Fraction = u23.evaluate_tutte(Fraction(1, 2), 1)
    frac_val2: Fraction = u23.evaluate_tutte(1, Fraction(1, 2))
    assert int_val == 3
    assert isinstance(frac_val, Fraction)
    assert isinstance(frac_val2, Fraction)
