"""
Comprehensive tests for quantales, Scott domains, and subtraction-free non-associative,
differential-Kleene, and Kleene-Hopf bialgebra structures.
"""

from __future__ import annotations

import pickle

import pytest

import algebrax.registry as reg
from algebrax.algebra import (
    ActionAlgebra,
    AlternativeQuantale,
    ConcatUnshuffleBialgebra,
    FlexibleAlternativeQuantale,
    HasBounds,
    HasConvStar,
    HasDerivation,
    HasJoin,
    HasMeet,
    JordanQuantale,
    KleeneAlgebra,
    KleeneHopfBialgebra,
    LawAlternative,
    LawAssociative,
    LawCocommutative,
    LawCommutative,
    LawComplete,
    LawFlexible,
    LawIdempotent,
    LawJordan,
    LawMoufang,
    MoufangQuantale,
    NonAssocQuantale,
    NonCommMatrixBialgebra,
    Quantale,
    RelationActionAlgebra,
    Semibialgebra,
    ShuffleDeconcatBialgebra,
    UnitalNonAssocQuantale,
    UnitalQuantale,
)
from algebrax.lattice import (
    FiniteAlternativeQuantale,
    FiniteDifferentialKleene,
    FiniteFlexibleAlternativeQuantale,
    FiniteJordanQuantale,
    FiniteMoufangQuantale,
    FinitePoset,
    FiniteUnitalNonAssocQuantale,
    FiniteUnitalQuantale,
    ScottDomain,
    TropicalMatrixJordanQuantale,
    a5_alternative_non_flexible,
    chain_lattice,
    d3_non_inner_drift,
    dk4_unital_drift_kleene,
    e5_exceptional_jordan_quantale,
    f5_flexible_non_moufang,
    j4_jordan_quantale,
    m7_moufang_quantale,
    pentagon_n5,
    power_set_lattice,
    rl6_n5_plus_1,
)
from algebrax.semiring import ArcticSemiring, BooleanSemiring, TropicalSemiring
from algebrax.verification import (
    classify_kleene_hopf_phase,
    verify_action_algebra_laws,
    verify_alternative_quantale_laws,
    verify_artin_moufang_tier,
    verify_flexible_alternative_quantale_laws,
    verify_galois_connection,
    verify_jordan_quantale_laws,
    verify_jordan_specialness_criterion,
    verify_kleene_hopf_laws,
    verify_law_witnesses,
    verify_moufang_quantale_laws,
    verify_non_assoc_quantale_laws,
    verify_quantale_laws,
    verify_semibialgebra_laws,
    verify_structure,
    verify_unital_drift_star_law,
    verify_unital_non_assoc_quantale_laws,
    verify_unital_quantale_laws,
)

# ---------------------------------------------------------------------------
# 1. Layer-1 Mixins & ActionAlgebra Associativity Soundness
# ---------------------------------------------------------------------------


def test_action_algebra_associativity_soundness() -> None:
    """ActionAlgebra carries LawAssociative; associative models satisfy it, non-associative quantales do not."""
    rel = RelationActionAlgebra((0, 1))
    bsr = BooleanSemiring()
    assert isinstance(rel, ActionAlgebra)
    assert isinstance(rel, LawAssociative)
    assert rel.is_associative is True
    assert isinstance(bsr, ActionAlgebra)
    assert isinstance(bsr, LawAssociative)

    e5 = e5_exceptional_jordan_quantale()
    j4 = j4_jordan_quantale()
    a5 = a5_alternative_non_flexible()
    m7 = m7_moufang_quantale()
    for non_assoc in (e5, j4, a5, m7):
        assert not isinstance(non_assoc, ActionAlgebra)
        assert not isinstance(non_assoc, Quantale)
        assert not isinstance(non_assoc, LawAssociative)


def test_new_layer1_mixins_and_protocols_are_runtime_checkable() -> None:
    """New Layer-1 mixins and Layer-2 protocols support runtime_checkable isinstance checks."""
    b_shuf = ShuffleDeconcatBialgebra()
    b_conc = ConcatUnshuffleBialgebra()
    b_mat = NonCommMatrixBialgebra()

    for b in (b_shuf, b_conc, b_mat):
        assert isinstance(b, HasConvStar)
        assert isinstance(b, Semibialgebra)
        assert isinstance(b, KleeneHopfBialgebra)
        assert isinstance(b, LawIdempotent)
        assert isinstance(b, LawAssociative)

    assert isinstance(b_shuf, LawCommutative)
    assert not isinstance(b_shuf, LawCocommutative)

    assert isinstance(b_conc, LawCocommutative)
    assert not isinstance(b_conc, LawCommutative)

    assert not isinstance(b_mat, LawCommutative)
    assert not isinstance(b_mat, LawCocommutative)


# ---------------------------------------------------------------------------
# 2. The Quantale Family: FiniteUnitalQuantale & FiniteUnitalNonAssocQuantale
# ---------------------------------------------------------------------------


def test_finite_unital_quantale_from_rl6_laws_galois_and_pickle() -> None:
    """FiniteUnitalQuantale over RL_6 satisfies the quantale protocols, ActionAlgebra, residuation, and star."""
    rl = rl6_n5_plus_1()
    mul_table = {(a, b): rl.mul(a, b) for a in rl for b in rl}
    q = FiniteUnitalQuantale(rl.lattice, mul_table, rl.one)

    assert isinstance(q, UnitalQuantale)
    assert isinstance(q, Quantale)  # the original (non-unital) notion is a supertype
    assert isinstance(q, UnitalNonAssocQuantale)
    assert isinstance(q, NonAssocQuantale)
    assert isinstance(q, ActionAlgebra)
    assert isinstance(q, KleeneAlgebra)
    assert q.is_associative_mul() is True
    assert q.is_special_jordan_compatible() is True
    assert len(q) == 6
    assert q.zero == q.bot

    for verifier in (
        verify_quantale_laws,
        verify_unital_quantale_laws,
        verify_non_assoc_quantale_laws,
        verify_unital_non_assoc_quantale_laws,
    ):
        q_res = verifier(q)
        assert all(q_res.values()), f'{verifier.__name__} failed: {q_res}'
    assert verify_unital_quantale_laws(q)['mul_associativity'] is True

    act_res = verify_action_algebra_laws(q, q.elements)
    assert all(act_res.values()), f'ActionAlgebra axioms failed: {act_res}'

    for a in q.elements:
        assert all(verify_galois_connection(q.left_residuation_connection(a)).values())
        assert all(verify_galois_connection(q.right_residuation_connection(a)).values())
        assert q.plus(a) == q.mul(a, q.star(a))

    # Hash, equality, pickle, and rich representations
    q2 = pickle.loads(pickle.dumps(q))
    assert q == q2
    assert hash(q) == hash(q2)
    assert 'FiniteUnitalQuantale' in repr(q)
    assert 'FiniteUnitalQuantale' in q._repr_html_()
    assert r'\bigvee' in q._repr_latex_()


def test_finite_unital_quantale_rejects_non_associative_and_non_join_preserving_tables() -> None:
    """FiniteUnitalQuantale always requires associativity; there is no flag to relax it (EP-0264 R2)."""
    j4 = j4_jordan_quantale()
    j4_table = {(a, b): j4.mul(a, b) for a in j4 for b in j4}
    with pytest.raises(ValueError, match='associativity'):
        FiniteUnitalQuantale(j4.lattice, j4_table, j4.one)
    with pytest.raises(TypeError):
        FiniteUnitalQuantale(j4.lattice, j4_table, j4.one, require_associative=False)  # type: ignore[call-arg]

    # Non-join-preserving / non-bottom-annihilating table on chain(3)
    c3 = chain_lattice(3)
    bad_mul = {(a, b): min(a, b) for a in c3 for b in c3}
    bad_mul[(0, 1)] = 1  # violates bottom annihilation (0 * 1 != 0)
    with pytest.raises(ValueError):
        FiniteUnitalQuantale(c3, bad_mul, 2)


def test_finite_unital_non_assoc_quantale_never_claims_associativity() -> None:
    """Regression (EP-0264 R2): a non-associative table must not satisfy LawAssociative, ActionAlgebra or Quantale."""
    # Arrange: the J_4 product is a valid join-preserving unital product that is not associative.
    j4 = j4_jordan_quantale()
    table = {(a, b): j4.mul(a, b) for a in j4 for b in j4}

    # Act
    q = FiniteUnitalNonAssocQuantale(j4.lattice, table, j4.one)

    # Assert
    assert q.is_associative_mul() is False
    assert isinstance(q, UnitalNonAssocQuantale)
    assert isinstance(q, NonAssocQuantale)
    assert not isinstance(q, LawAssociative)
    assert not isinstance(q, UnitalQuantale)
    assert not isinstance(q, Quantale)
    assert not isinstance(q, ActionAlgebra)
    for verifier in (verify_non_assoc_quantale_laws, verify_unital_non_assoc_quantale_laws):
        result = verifier(q)
        assert all(result.values()), f'{verifier.__name__} failed: {result}'
    assert 'mul_associativity' not in verify_unital_non_assoc_quantale_laws(q)
    assert pickle.loads(pickle.dumps(q)) == q
    assert 'FiniteUnitalNonAssocQuantale' in repr(q)
    assert 'Non-Associative' in q._repr_html_()


def test_finite_unital_non_assoc_quantale_accepts_but_does_not_promote_associative_tables() -> None:
    """An associative table is valid input, but the instance still carries no associativity witness."""
    rl = rl6_n5_plus_1()
    table = {(a, b): rl.mul(a, b) for a in rl for b in rl}

    q = FiniteUnitalNonAssocQuantale(rl.lattice, table, rl.one)

    assert q.is_associative_mul() is True
    assert not isinstance(q, LawAssociative)
    assert not isinstance(q, ActionAlgebra)
    assert 'Associative table' in q._repr_html_()


def test_non_associative_quantale_protocols_include_complete_lattice_bases() -> None:
    """Regression (EP-0264 R8): Jordan/Alternative/Flexible/Moufang quantales are UnitalNonAssocQuantales."""
    fixtures = (
        j4_jordan_quantale(),
        e5_exceptional_jordan_quantale(),
        a5_alternative_non_flexible(),
        f5_flexible_non_moufang(),
        m7_moufang_quantale(),
        TropicalMatrixJordanQuantale(dim=2),
    )
    for q in fixtures:
        assert isinstance(q, UnitalNonAssocQuantale), type(q).__name__
        assert isinstance(q, NonAssocQuantale), type(q).__name__
        assert isinstance(q, LawComplete), type(q).__name__
        assert not isinstance(q, LawAssociative), type(q).__name__
        assert not isinstance(q, UnitalQuantale), type(q).__name__
        assert not isinstance(q, Quantale), type(q).__name__

    for proto in (JordanQuantale, AlternativeQuantale, FlexibleAlternativeQuantale, MoufangQuantale):
        for base in (HasJoin, HasMeet, HasBounds, LawComplete):
            assert base in proto.__mro__, f'{proto.__name__} must carry {base.__name__}'
        assert LawAssociative not in proto.__mro__


def test_kleene_star_on_non_associative_quantales_is_the_left_nested_least_fixpoint() -> None:
    """EP-0264 R9: star(a) = lfp(y -> 1 v a*y); the right-nested fixpoint can differ without associativity."""
    for q in (a5_alternative_non_flexible(), f5_flexible_non_moufang(), m7_moufang_quantale(), j4_jordan_quantale()):
        elems = q.elements
        for a in elems:
            s = q.star(a)
            # Unfold: s = 1 v a*s, and s is the least pre-fixed point of y -> 1 v a*y.
            assert q.join(q.one, q.mul(a, s)) == s
            for y in elems:
                if q.leq(q.join(q.one, q.mul(a, y)), y):
                    assert q.leq(s, y)
            assert q.plus(a) == q.mul(a, s)

    # Commutative products (Jordan) make left- and right-nested fixpoints coincide.
    j4 = j4_jordan_quantale()
    for a in j4.elements:
        right = j4.one
        while (nxt := j4.join(j4.one, j4.mul(right, a))) != right:
            right = nxt
        assert right == j4.star(a)


# ---------------------------------------------------------------------------
# 3. ScottDomain (Bounded-Complete Algebraic DCPO)
# ---------------------------------------------------------------------------


def test_scott_domain_flat_domain_without_top_and_kleene_fixpoint() -> None:
    """Flat domain {bot < 0, bot < 1, bot < 2} is a valid ScottDomain without top and supports Kleene lfp."""
    flat_poset = FinitePoset.from_covers(('bot', 0, 1, 2), (('bot', 0), ('bot', 1), ('bot', 2)))
    dom = ScottDomain(flat_poset)

    assert dom.bot == 'bot'
    assert len(dom) == 4
    assert dom.compact_elements() == dom.elements
    assert dom.way_below('bot', 1) is True
    assert dom.way_below(0, 1) is False

    # Consistency and bounded joins
    assert dom.is_consistent(('bot', 0)) is True
    assert dom.is_consistent((0, 1)) is False
    assert dom.join_if_bounded('bot', 2) == 2
    assert dom.join_if_bounded(0, 1) is None

    # Directed sets
    assert dom.is_directed(('bot', 1)) is True
    assert dom.directed_sup(('bot', 1)) == 1
    assert dom.is_directed((0, 1)) is False
    with pytest.raises(ValueError, match='not directed'):
        dom.directed_sup((0, 1))

    # Scott continuity and Kleene fixpoint
    def step(_x: object) -> object:
        # Constant map: trivially monotone (bot <= 0 implies 1 <= 1) with least fixed point 1.
        return 1

    assert dom.is_scott_continuous(step) is True
    assert dom.kleene_fixpoint(step) == 1

    # Non-monotone function fails Scott continuity
    def bad(x: object) -> object:
        return 0 if x == 'bot' else 'bot'

    assert dom.is_scott_continuous(bad) is False
    with pytest.raises(ValueError, match='Scott-continuous'):
        dom.kleene_fixpoint(bad)

    # Pickle / hash / equality / repr
    dom2 = pickle.loads(pickle.dumps(dom))
    assert dom == dom2
    assert hash(dom) == hash(dom2)
    assert 'ScottDomain' in repr(dom)
    assert 'ScottDomain' in dom._repr_html_()


def test_scott_domain_from_lattice_and_validation_errors() -> None:
    """ScottDomain.from_lattice succeeds on lattices and rejects posets lacking bottom or bounded completeness."""
    lat = power_set_lattice((0, 1))
    dom = ScottDomain.from_lattice(lat)
    assert dom.bot == frozenset()
    assert dom.kleene_fixpoint(lambda s: s | frozenset({0})) == frozenset({0})

    # No bottom element
    antichain = FinitePoset.from_covers(('a', 'b'), ())
    with pytest.raises(ValueError, match='bottom'):
        ScottDomain(antichain)

    # Bounded pair {a, b} with two incomparable minimal upper bounds {c, d} (not bounded-complete)
    bowtie = FinitePoset.from_covers(
        ('bot', 'a', 'b', 'c', 'd'),
        (('bot', 'a'), ('bot', 'b'), ('a', 'c'), ('a', 'd'), ('b', 'c'), ('b', 'd')),
    )
    with pytest.raises(ValueError, match='bounded-complete'):
        ScottDomain(bowtie)


# ---------------------------------------------------------------------------
# 4. Special & Exceptional Jordan Quantales (Tropical Matrices, J_4, E_5)
# ---------------------------------------------------------------------------


def test_tropical_matrix_jordan_quantale_laws_and_specialness() -> None:
    """M_2(Tropical)^+, M_2(Arctic)^+, and M_2(Boolean)^+ are special non-associative Jordan quantales."""
    qt = TropicalMatrixJordanQuantale(dim=2, semiring=TropicalSemiring())
    assert isinstance(qt, JordanQuantale)
    assert isinstance(qt, LawJordan)
    assert isinstance(qt, LawCommutative)
    assert not isinstance(qt, LawAssociative)

    a = {0: {1: 1.0}}
    b = {1: {0: 2.0}}
    c = {0: {0: 1.0, 1: 3.0}, 1: {1: 2.0}}
    samples = (qt.zero, qt.one, a, b, c)

    # Non-associative witness for 2x2 Jordan anticommutator
    assert qt.mul(qt.mul(a, b), c) != qt.mul(a, qt.mul(b, c))

    # Jordan quantale laws + specialness criterion pass
    j_res = verify_jordan_quantale_laws(qt, samples)
    assert all(j_res.values()), f'Tropical Jordan quantale failed: {j_res}'
    assert verify_jordan_specialness_criterion(qt, samples) == {'endomorphism_square_closed': True}

    # Floyd-Warshall star unfold: I + A o A* == A*
    for mat in samples:
        st = qt.star(mat)
        assert qt.add(qt.one, qt.mul(mat, st)) == st

    # Also test Arctic and Boolean scalar semirings
    qa = TropicalMatrixJordanQuantale(dim=2, semiring=ArcticSemiring())
    a_samples = (qa.zero, qa.one, {0: {1: -1.0}}, {1: {0: -2.0}})
    assert all(verify_jordan_quantale_laws(qa, a_samples).values())
    assert verify_jordan_specialness_criterion(qa, a_samples) == {'endomorphism_square_closed': True}

    qb = TropicalMatrixJordanQuantale(dim=2, semiring=BooleanSemiring())
    b_samples = (qb.zero, qb.one, {0: {1: True}}, {1: {0: True}})
    assert all(verify_jordan_quantale_laws(qb, b_samples).values())
    assert verify_jordan_specialness_criterion(qb, b_samples) == {'endomorphism_square_closed': True}


def test_tropical_matrix_leq_ignores_explicit_zero_entries() -> None:
    """Regression (EP-0264 R5): `leq` compares normalised matrices, so stored +inf zeros do not matter."""
    # Arrange
    qt = TropicalMatrixJordanQuantale(dim=2, semiring=TropicalSemiring())
    plain = {0: {1: 1.0}}
    padded = {0: {1: 1.0, 0: float('inf')}}  # +inf is the tropical zero

    # Act / Assert
    assert qt.leq(plain, padded) is True
    assert qt.leq(padded, plain) is True


@pytest.mark.parametrize(
    'bad',
    [{5: {0: 1.0}}, {0: {7: 1.0}}, {-1: {0: 1.0}}],
    ids=['row-out-of-range', 'column-out-of-range', 'negative-row'],
)
def test_tropical_matrix_operations_reject_out_of_range_indices(bad: dict[int, dict[int, float]]) -> None:
    """Regression (EP-0264 R6): every operation validates both row and column indices consistently."""
    qt = TropicalMatrixJordanQuantale(dim=2, semiring=TropicalSemiring())
    good = {0: {1: 1.0}}

    with pytest.raises(ValueError, match='out of range'):
        qt.add(bad, good)
    with pytest.raises(ValueError, match='out of range'):
        qt.add(good, bad)
    with pytest.raises(ValueError, match='out of range'):
        qt.assoc_mul(bad, good)
    with pytest.raises(ValueError, match='out of range'):
        qt.assoc_mul(good, bad)
    with pytest.raises(ValueError, match='out of range'):
        qt.mul(good, bad)
    with pytest.raises(ValueError, match='out of range'):
        qt.star(bad)
    with pytest.raises(ValueError, match='out of range'):
        qt.leq(good, bad)
    with pytest.raises(ValueError, match='out of range'):
        qt.jdiv(good, bad)


def test_from_tables_rejects_inconsistent_join_tables() -> None:
    """Regression (EP-0264 R7): a join table must equal the join of the order it induces."""
    mul = [[0, 0, 0], [0, 1, 2], [0, 2, 2]]
    good_add = [[0, 1, 2], [1, 1, 2], [2, 2, 2]]  # chain 0 < 1 < 2
    assert len(FiniteJordanQuantale.from_tables(good_add, mul, one=1)) == 3

    # Mistyped idempotence cell: add[1][1] = 2, but x v x = x in every lattice. The induced order is still the
    # chain, whose join disagrees with the table, so the table must be rejected rather than silently replaced.
    with pytest.raises(ValueError, match='induced'):
        FiniteJordanQuantale.from_tables([[0, 1, 2], [1, 2, 2], [2, 2, 2]], mul, one=1)
    # Asymmetric table: no lattice has such a join; rejected (by lattice construction) as a ValueError.
    with pytest.raises(ValueError, match=r'lattice|induced'):
        FiniteJordanQuantale.from_tables([[0, 2, 2], [1, 1, 2], [2, 2, 2]], mul, one=1)
    # Short row.
    with pytest.raises(ValueError, match='row 1 has length'):
        FiniteJordanQuantale.from_tables([[0, 1, 2], [1, 1], [2, 2, 2]], mul, one=1)
    # Entry outside the element range.
    with pytest.raises(ValueError, match='not an element index'):
        FiniteJordanQuantale.from_tables([[0, 1, 9], [1, 1, 2], [2, 2, 2]], mul, one=1)


def test_j4_special_vs_e5_exceptional_jordan_quantales() -> None:
    """J_4 passes Pratt's specialness criterion; E_5 on N_5 falsifies it at (a=2, e=4, e^2=3)."""
    j4 = j4_jordan_quantale()
    e5 = e5_exceptional_jordan_quantale()

    assert isinstance(j4, FiniteJordanQuantale)
    assert isinstance(e5, FiniteJordanQuantale)
    assert isinstance(j4, JordanQuantale)
    assert isinstance(e5, JordanQuantale)
    assert len(j4) == 4
    assert len(e5) == 5
    assert j4.is_associative_mul() is False
    assert e5.is_associative_mul() is False

    # Both satisfy all JordanQuantale axioms
    assert all(verify_jordan_quantale_laws(j4).values())
    assert all(verify_jordan_quantale_laws(e5).values())

    # Specialness separator: J_4 passes, E_5 fails with exact witness (2, 4, 3)
    assert j4.is_special_jordan_compatible() is True
    assert j4.endomorphism_square_violations() == ()
    assert verify_jordan_specialness_criterion(j4) == {'endomorphism_square_closed': True}

    assert e5.is_special_jordan_compatible() is False
    assert e5.jdiv(2, 2) == 4
    assert e5.mul(4, 4) == 3
    assert e5.leq(3, 4) is False
    assert (2, 4, 3) in e5.endomorphism_square_violations()
    assert verify_jordan_specialness_criterion(e5) == {'endomorphism_square_closed': False}

    # Underlying lattice of E_5 is non-modular (pentagon N_5)
    assert e5.lattice.is_modular() is False
    assert len(pentagon_n5()) == len(e5.lattice)

    # Pickle round-trip
    assert pickle.loads(pickle.dumps(e5)) == e5


# ---------------------------------------------------------------------------
# 5. Three-Tier Artin-Moufang Split (A_5, F_5, M_7)
# ---------------------------------------------------------------------------


def test_artin_moufang_three_tier_strict_separation() -> None:
    """A_5 (Alternative), F_5 (Flexible), and M_7 (Moufang) strictly separate all three tiers."""
    a5 = a5_alternative_non_flexible()
    f5 = f5_flexible_non_moufang()
    m7 = m7_moufang_quantale()

    # Exact isinstance separation across Layer-2 protocols and Layer-1 Law* witnesses
    assert isinstance(a5, FiniteAlternativeQuantale)
    assert isinstance(a5, AlternativeQuantale)
    assert isinstance(a5, LawAlternative)
    assert not isinstance(a5, FlexibleAlternativeQuantale)
    assert not isinstance(a5, LawFlexible)
    assert not isinstance(a5, MoufangQuantale)
    assert not isinstance(a5, LawMoufang)

    assert isinstance(f5, FiniteFlexibleAlternativeQuantale)
    assert isinstance(f5, AlternativeQuantale)
    assert isinstance(f5, FlexibleAlternativeQuantale)
    assert isinstance(f5, LawFlexible)
    assert not isinstance(f5, MoufangQuantale)
    assert not isinstance(f5, LawMoufang)

    assert isinstance(m7, FiniteMoufangQuantale)
    assert isinstance(m7, AlternativeQuantale)
    assert isinstance(m7, FlexibleAlternativeQuantale)
    assert isinstance(m7, MoufangQuantale)
    assert isinstance(m7, LawMoufang)
    assert not isinstance(m7, LawAssociative)

    # Protocol verifiers pass for each tier
    assert all(verify_alternative_quantale_laws(a5).values())
    assert all(verify_flexible_alternative_quantale_laws(f5).values())
    assert all(verify_moufang_quantale_laws(m7).values())

    # Exact Artin-Moufang tier diagnostics
    t_a5 = verify_artin_moufang_tier(a5)
    assert t_a5['tier'] == 'Alternative'
    assert t_a5['alternative'] is True
    assert t_a5['flexible'] is False
    assert t_a5['moufang'] is False
    assert t_a5['associative'] is False

    t_f5 = verify_artin_moufang_tier(f5)
    assert t_f5['tier'] == 'Flexible'
    assert t_f5['alternative'] is True
    assert t_f5['flexible'] is True
    assert t_f5['moufang'] is False
    assert t_f5['associative'] is False

    t_m7 = verify_artin_moufang_tier(m7)
    assert t_m7['tier'] == 'Moufang'
    assert t_m7['alternative'] is True
    assert t_m7['flexible'] is True
    assert t_m7['moufang'] is True
    assert t_m7['associative'] is False
    assert m7.mul(m7.mul(5, 4), 2) == 0
    assert m7.mul(5, m7.mul(4, 2)) == 1

    # Popper negative controls: attaching higher-tier Law* witnesses fails empirically
    assert verify_law_witnesses(a5, (LawAlternative, LawFlexible), a5.elements) == {
        'LawAlternative': True,
        'LawFlexible': False,
    }
    assert verify_law_witnesses(f5, (LawFlexible, LawMoufang), f5.elements) == {
        'LawFlexible': True,
        'LawMoufang': False,
    }
    assert verify_law_witnesses(m7, (LawMoufang, LawAssociative), m7.elements) == {
        'LawMoufang': True,
        'LawAssociative': False,
    }

    # Constructors reject weaker-tier tables
    a5_table = {(x, y): a5.mul(x, y) for x in a5 for y in a5}
    with pytest.raises(ValueError, match='flexibility'):
        FiniteFlexibleAlternativeQuantale(a5.lattice, a5_table, a5.one)

    f5_table = {(x, y): f5.mul(x, y) for x in f5 for y in f5}
    with pytest.raises(ValueError, match='Moufang'):
        FiniteMoufangQuantale(f5.lattice, f5_table, f5.one)


# ---------------------------------------------------------------------------
# 6. Kleene-Hopf Bialgebras & 2x2 Phase Diagram
# ---------------------------------------------------------------------------


def test_kleene_hopf_bialgebras_phase_diagram() -> None:
    """Shuffle-deconcatenation, concat-unshuffle, and O_nc(M_2) occupy three distinct quadrants."""
    shuf = ShuffleDeconcatBialgebra(max_conv_depth=5)
    conc = ConcatUnshuffleBialgebra(max_conv_depth=5)
    mat = NonCommMatrixBialgebra(dim=2, max_conv_depth=3)

    word_samples = (shuf.zero, shuf.one, frozenset({'a'}), frozenset({'b'}), frozenset({'ab'}))
    mat_samples = (mat.zero, mat.one, mat.basis_edge(0, 1), mat.basis_edge(1, 0))

    # All three satisfy Semibialgebra and KleeneHopfBialgebra axioms
    for b, smps in ((shuf, word_samples), (conc, word_samples), (mat, mat_samples)):
        assert all(verify_semibialgebra_laws(b, smps).values())
        assert all(verify_kleene_hopf_laws(b, smps).values())

    # Quadrant 1: Commutative, Non-Cocommutative (exact idempotent homomorphism)
    p_shuf = classify_kleene_hopf_phase(shuf, word_samples)
    assert p_shuf['quadrant'] == 'commutative_non_cocommutative'
    assert p_shuf['commutative'] is True
    assert p_shuf['cocommutative'] is False
    assert p_shuf['conv_star_idempotent'] is True
    assert p_shuf['conv_star_exact_homomorphism'] is True
    assert shuf.conv_star(frozenset({'ab'})) == frozenset({'ab', 'ba'})

    # Quadrant 2: Non-Commutative, Cocommutative (idempotent, strictly lax homomorphism)
    p_conc = classify_kleene_hopf_phase(conc, word_samples)
    assert p_conc['quadrant'] == 'non_commutative_cocommutative'
    assert p_conc['commutative'] is False
    assert p_conc['cocommutative'] is True
    assert p_conc['conv_star_idempotent'] is True
    assert p_conc['conv_star_lax_homomorphism'] is True
    assert p_conc['conv_star_exact_homomorphism'] is False

    # Quadrant 3: Non-Commutative, Non-Cocommutative (braided walks break idempotence & homomorphism)
    p_mat = classify_kleene_hopf_phase(mat, mat_samples)
    assert p_mat['quadrant'] == 'non_commutative_non_cocommutative'
    assert p_mat['commutative'] is False
    assert p_mat['cocommutative'] is False
    assert p_mat['conv_star_idempotent'] is False
    assert p_mat['conv_star_exact_homomorphism'] is False

    # Braided walk witness: conv_star(conv_star(e_01)) strictly exceeds conv_star(e_01)
    e01 = mat.basis_edge(0, 1)
    star1 = mat.conv_star(e01)
    star2 = mat.conv_star(star1)
    assert star1 < star2

    # Popper negative controls for LawCommutative and LawCocommutative
    assert verify_law_witnesses(shuf, (LawCommutative, LawCocommutative), word_samples) == {
        'LawCommutative': True,
        'LawCocommutative': False,
    }
    assert verify_law_witnesses(conc, (LawCommutative, LawCocommutative), word_samples) == {
        'LawCommutative': False,
        'LawCocommutative': True,
    }
    assert verify_law_witnesses(mat, (LawCommutative, LawCocommutative), mat_samples) == {
        'LawCommutative': False,
        'LawCocommutative': False,
    }


@pytest.mark.parametrize('bialgebra_cls', [ShuffleDeconcatBialgebra, ConcatUnshuffleBialgebra])
def test_conv_star_completes_on_six_letter_words(bialgebra_cls: type) -> None:
    """Regression (EP-0264 R4): iterated convolution is memoised per basis word, not exponential in length.

    Before memoisation, `conv_star` of a 6-letter word did not finish within 200 s.
    """
    # Arrange: depth equals the word length, so the Adams-power sum is exact for distinct letters.
    word = frozenset({'abcdef'})
    bialgebra = bialgebra_cls(max_conv_depth=6)

    # Act
    star = bialgebra.conv_star(word)
    star_of_star = bialgebra.conv_star(star)

    # Assert: the star contains the identity term (psi_1) and is idempotent on this sample.
    assert word <= star
    assert star == star_of_star
    assert len(star) == 720  # all permutations of six distinct letters (both algebras reach every ordering)


@pytest.mark.parametrize('bialgebra_cls', [ShuffleDeconcatBialgebra, ConcatUnshuffleBialgebra])
def test_conv_star_is_exact_for_words_longer_than_the_default_depth(bialgebra_cls: type) -> None:
    """Regression (EP-0264 R11): word bialgebras raise the depth to the word length, so the star is idempotent."""
    # Arrange: the default depth (5) is shorter than the word.
    word = frozenset({'abcdef'})
    shallow = bialgebra_cls(max_conv_depth=1)
    default = bialgebra_cls()

    # Act
    star = default.conv_star(word)

    # Assert: the cap no longer truncates, and the result does not depend on it.
    assert star == shallow.conv_star(word)
    assert default.conv_star(star) == star
    assert len(star) == 720


# ---------------------------------------------------------------------------
# 7. Unital-Drift Differential Kleene Algebras (D_3, DK_4)
# ---------------------------------------------------------------------------


def test_differential_kleene_unital_drift_d3_and_dk4() -> None:
    """D_3 and DK_4 satisfy HasDerivation, exhibit unital drift d(1) != 0, and obey the exact drift star law."""
    d3 = d3_non_inner_drift()
    dk4 = dk4_unital_drift_kleene()

    for alg in (d3, dk4):
        assert isinstance(alg, FiniteDifferentialKleene)
        assert isinstance(alg, KleeneAlgebra)
        assert isinstance(alg, HasDerivation)
        assert isinstance(alg, LawAssociative)
        assert alg.has_unital_drift() is True
        assert alg.satisfies_unital_drift_star_law() is True
        assert all(verify_unital_drift_star_law(alg).values())

    # D_3: d(1) = 2 != 0, nilpotent 2*2 = 0
    assert d3.diff(1) == 2
    assert d3.mul(2, 2) == 0

    # DK_4: falsifies naive commutation d*(0*) = 3 != 1 = (d*(0))*, obeys exact unital-drift law
    assert dk4.diff(1) == 3
    assert dk4.diff_star(dk4.star(0)) == 3
    assert dk4.star(dk4.diff_star(0)) == 1
    assert dk4.satisfies_naive_star_commutation() is False
    assert dk4.satisfies_unital_drift_star_law() is True

    with pytest.raises(IndexError):
        dk4.diff(1, var_index=1)

    assert pickle.loads(pickle.dumps(dk4)) == dk4


# ---------------------------------------------------------------------------
# 8. Registry & Verification Bridge Integration
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    'key',
    [
        'FiniteUnitalQuantale',
        'FiniteUnitalNonAssocQuantale',
        'TropicalMatrixJordanQuantale',
        'FiniteJordanQuantale',
        'j4_jordan_quantale',
        'e5_exceptional_jordan_quantale',
        'FiniteAlternativeQuantale',
        'a5_alternative_non_flexible',
        'FiniteFlexibleAlternativeQuantale',
        'f5_flexible_non_moufang',
        'FiniteMoufangQuantale',
        'm7_moufang_quantale',
        'FiniteDifferentialKleene',
        'd3_non_inner_drift',
        'dk4_unital_drift_kleene',
        'ShuffleDeconcatBialgebra',
        'ConcatUnshuffleBialgebra',
        'NonCommMatrixBialgebra',
    ],
)
def test_registry_and_verify_structure_for_all_quantale_entries(key: str) -> None:
    """Every newly registered quantale, differential-Kleene, and Kleene-Hopf entry passes verify_structure."""
    entry = reg.get(key)
    report = verify_structure(entry.key)
    assert report
    failing = [(sec, ax) for sec, checks in report.items() for ax, ok in checks.items() if not ok]
    assert not failing, f'{key} failed verification on {failing}'
