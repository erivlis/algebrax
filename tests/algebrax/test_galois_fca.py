"""
Comprehensive tests for Galois connections, Moore closure & interior operators,
Knaster-Tarski fixed-point lattices, Formal Concept Analysis (bitmask NextClosure
and canonical Duquenne-Guigues implication bases), and verification oracles.
"""

from __future__ import annotations

import pickle

import pytest

import algebrax.registry as reg
from algebrax.display import RichDisplayable
from algebrax.lattice import (
    ClosureOperator,
    FinitePoset,
    FormalConcept,
    FormalContext,
    GaloisConnection,
    Implication,
    InteriorOperator,
    chain_lattice,
    dedekind_macneille,
    diamond_m3,
    divisor_lattice,
    greatest_fixpoint,
    least_fixpoint,
    power_set_lattice,
    tarski_fixpoints,
)
from algebrax.verification import (
    verify_closure_operator,
    verify_complete_lattice_laws,
    verify_duquenne_guigues_basis,
    verify_galois_connection,
    verify_interior_operator,
    verify_tarski_fixpoints,
)

# =============================================================================
# 1. Galois Connections (Monotone, Antitone, Dual, Insertion & Falsification)
# =============================================================================


def test_monotone_galois_connection_ceiling_double_insertion() -> None:
    """Verify f(n) = ceil(n / 2) -| g(m) = 2m on C_7 <-> C_4 is a valid Galois insertion."""
    c7 = chain_lattice(7)  # 0..6
    c4 = chain_lattice(4)  # 0..3

    conn = GaloisConnection(
        c7,
        c4,
        lower=lambda n: (n + 1) // 2,
        upper=lambda m: 2 * m,
    )
    assert conn.is_valid()
    assert conn.find_adjunction_witness() is None
    assert conn.is_galois_insertion()
    assert conn.lower(5) == 3
    assert conn.upper(2) == 4

    report = verify_galois_connection(conn)
    assert all(report.values()), report

    # Exact dual involution: dual().dual() == conn
    dual_conn = conn.dual()
    assert dual_conn.is_valid()
    assert all(verify_galois_connection(dual_conn).values())
    assert dual_conn.dual() == conn

    # Induced closure c = g o f rounds odd integers up to the next even integer
    c_op = conn.closure_operator()
    assert c_op(3) == 4
    assert c_op(4) == 4
    assert c_op.closed_elements() == (0, 2, 4, 6)
    assert all(verify_closure_operator(c_op).values())
    assert len(c_op.closed_lattice()) == 4

    # Induced interior k = f o g is identity (Galois insertion)
    k_op = conn.interior_operator()
    assert k_op.open_elements() == (0, 1, 2, 3)
    assert all(verify_interior_operator(k_op).values())
    assert len(k_op.open_lattice()) == 4

    # Pickle & RichDisplayable support
    assert pickle.loads(pickle.dumps(conn)) == conn
    assert isinstance(conn, RichDisplayable)
    assert 'Galois Insertion' in conn._repr_html_()
    assert r'\dashv' in conn._repr_latex_()


def test_antitone_galois_connection_and_falsification() -> None:
    """Verify antitone polarity and constructive counterexample witness on invalid pairs."""
    b2 = power_set_lattice(('a', 'b'))
    top = b2.top

    # Boolean complement is an antitone self-polarity: A <= ~B <=> B <= ~A
    antitone = GaloisConnection.antitone(
        b2,
        b2,
        left=lambda s: top - s,
        right=lambda s: top - s,
    )
    assert antitone.is_valid()
    assert antitone.is_galois_insertion()
    assert all(verify_galois_connection(antitone).values())

    # Popper negative control: non-adjoint maps on C_3
    c3 = chain_lattice(3)
    with pytest.raises(ValueError, match='adjunction fails'):
        GaloisConnection(c3, c3, lower=lambda x: min(x + 1, 2), upper=lambda y: y)

    bad = GaloisConnection(c3, c3, lower=lambda x: min(x + 1, 2), upper=lambda y: y, validate=False)
    assert not bad.is_valid()
    assert not bad.is_galois_insertion()
    witness = bad.find_adjunction_witness()
    assert witness is not None
    a, b = witness
    assert c3.leq(bad.lower(a), b) != c3.leq(a, bad.upper(b))

    bad_report = verify_galois_connection(bad)
    assert bad_report['adjunction_equivalence'] is False

    with pytest.raises(ValueError, match='invalid GaloisConnection'):
        bad.closure_operator()
    with pytest.raises(ValueError, match='invalid GaloisConnection'):
        bad.interior_operator()

    # Out-of-domain map fails eagerly
    with pytest.raises(ValueError, match='not an element'):
        GaloisConnection(c3, c3, lower=lambda x: x + 10, upper=lambda y: y)


# =============================================================================
# 2. ClosureOperator & InteriorOperator (Moore Lattice, Duality & Controls)
# =============================================================================


def test_closure_and_interior_operators_duality_and_controls() -> None:
    """Verify Moore closure lattice matches Dedekind-MacNeille and duality c <-> k."""
    # Crown poset P = {a, b, c, d} with a < c, a < d, b < c, b < d (not a lattice)
    crown = FinitePoset.from_covers(('a', 'b', 'c', 'd'), (('a', 'c'), ('a', 'd'), ('b', 'c'), ('b', 'd')))
    pow_p = power_set_lattice(crown.elements)

    def dm_close(subset: frozenset[str]) -> frozenset[str]:
        ubs = frozenset(x for x in crown.elements if all(crown.leq(s, x) for s in subset))
        return frozenset(y for y in crown.elements if all(crown.leq(y, u) for u in ubs))

    c_op = ClosureOperator(pow_p, dm_close)
    assert c_op.is_valid()
    assert all(verify_closure_operator(c_op).values())

    moore_lat = c_op.closed_lattice()
    dm_lat = dedekind_macneille(crown)
    assert set(moore_lat.elements) == set(dm_lat.elements)
    assert len(moore_lat) == len(dm_lat)

    # Exact dual symmetry: closure on P <-> interior on P^op
    k_dual = c_op.dual()
    assert isinstance(k_dual, InteriorOperator)
    assert k_dual.is_valid()
    assert all(verify_interior_operator(k_dual).values())
    assert k_dual.dual() == c_op

    # Direct InteriorOperator on D_12: snap odd divisors down to 1, even divisors keep 2-factor
    d12 = divisor_lattice(12)
    k_op = InteriorOperator(d12, lambda d: d if d % 2 == 0 else 1)
    assert k_op.is_valid()
    assert k_op.open_elements() == (1, 2, 4, 6, 12)
    assert all(verify_interior_operator(k_op).values())
    assert len(k_op.open_lattice()) == 5
    assert pickle.loads(pickle.dumps(c_op)) == c_op
    assert pickle.loads(pickle.dumps(k_op)) == k_op
    assert isinstance(c_op, RichDisplayable)
    assert isinstance(k_op, RichDisplayable)
    assert 'ClosureOperator' in c_op._repr_html_()
    assert 'InteriorOperator' in k_op._repr_html_()

    # Popper negative controls for ClosureOperator
    c4 = chain_lattice(4)
    with pytest.raises(ValueError, match='extensivity'):
        ClosureOperator(c4, lambda x: max(x - 1, 0))
    with pytest.raises(ValueError, match='idempotence'):
        ClosureOperator(c4, lambda x: min(x + 1, 3))
    with pytest.raises(ValueError, match='monotonicity'):
        ClosureOperator(c4, lambda x: 3 if x == 1 else x)

    bad_c = ClosureOperator(c4, lambda x: min(x + 1, 3), validate=False)
    assert not bad_c.is_valid()
    assert verify_closure_operator(bad_c)['idempotent'] is False

    # Popper negative controls for InteriorOperator
    with pytest.raises(ValueError, match='contractivity'):
        InteriorOperator(c4, lambda x: min(x + 1, 3))
    with pytest.raises(ValueError, match='idempotence'):
        InteriorOperator(c4, lambda x: max(x - 1, 0))
    with pytest.raises(ValueError, match='monotonicity'):
        InteriorOperator(c4, lambda x: 0 if x == 2 else x)

    bad_k = InteriorOperator(c4, lambda x: max(x - 1, 0), validate=False)
    assert not bad_k.is_valid()
    assert verify_interior_operator(bad_k)['idempotent'] is False


# =============================================================================
# 3. Knaster-Tarski Fixed-Point Lattices
# =============================================================================


def test_knaster_tarski_fixpoints_and_boolean_skeleton() -> None:
    """Verify Tarski fixed-point lattice, Kleene lfp/gfp, and non-monotone rejection."""
    # Heyting double-negation on C_3 = {0 < 1 < 2}: ~~0 = 0, ~~1 = 2, ~~2 = 2 -> Boolean skeleton {0, 2}
    c3 = chain_lattice(3)

    def double_neg(x: int) -> int:
        return 0 if x == 0 else 2

    skeleton = tarski_fixpoints(c3, double_neg)
    assert skeleton.elements == (0, 2)
    assert least_fixpoint(c3, double_neg) == 0
    assert greatest_fixpoint(c3, double_neg) == 2
    assert all(verify_tarski_fixpoints(c3, double_neg).values())

    # Multi-step Kleene ascent/descent on C_6: f(x) = 4 if x < 4 else x
    c6 = chain_lattice(6)

    def step_up(x: int) -> int:
        return min(x + 1, 4) if x < 4 else x

    fp6 = tarski_fixpoints(c6, step_up)
    assert fp6.elements == (4, 5)
    assert least_fixpoint(c6, step_up) == 4
    assert greatest_fixpoint(c6, step_up) == 5
    assert all(verify_tarski_fixpoints(c6, step_up).values())

    # Non-trivial diamond sublattice inside D_12 via f(d) = lcm(d, 2)
    d12 = divisor_lattice(12)
    fp_d12 = tarski_fixpoints(d12, lambda d: d12.join(d, 2))
    assert set(fp_d12.elements) == {2, 4, 6, 12}
    assert fp_d12.is_distributive()
    assert all(verify_tarski_fixpoints(d12, lambda d: d12.join(d, 2)).values())

    # Monotone endomorphism on non-distributive M_3
    m3 = diamond_m3()
    m3_map = {'0': 'a', 'a': 'a', 'b': '1', 'c': '1', '1': '1'}
    fp_m3 = tarski_fixpoints(m3, lambda x: m3_map[x])
    assert set(fp_m3.elements) == {'a', '1'}
    assert all(verify_tarski_fixpoints(m3, lambda x: m3_map[x]).values())

    # Popper negative control: antitone (non-monotone) map fails
    with pytest.raises(ValueError, match='not monotone'):
        tarski_fixpoints(c3, lambda x: 2 - x)
    with pytest.raises(ValueError, match='not monotone'):
        least_fixpoint(c3, lambda x: 2 - x)
    with pytest.raises(ValueError, match='not monotone'):
        greatest_fixpoint(c3, lambda x: 2 - x)
    assert verify_tarski_fixpoints(c3, lambda x: 2 - x)['monotone'] is False


# =============================================================================
# 4. Formal Concept Analysis (NextClosure & Duquenne-Guigues Basis)
# =============================================================================


def _algebraic_traits_context() -> FormalContext[str, str]:
    """Canonical algebraic structure trait table from EXP-0013."""
    objects = ('Monoid', 'Group', 'AbelianGroup', 'Semiring', 'Ring', 'CommRing', 'Field', 'BooleanAlg')
    attributes = ('assoc', 'comm', 'one', 'inv', 'zero', 'neg', 'idem')
    incidence = {
        'Monoid': {'assoc', 'one'},
        'Group': {'assoc', 'one', 'inv'},
        'AbelianGroup': {'assoc', 'comm', 'one', 'inv'},
        'Semiring': {'assoc', 'comm', 'one', 'zero'},
        'Ring': {'assoc', 'one', 'zero', 'neg'},
        'CommRing': {'assoc', 'comm', 'one', 'zero', 'neg'},
        'Field': {'assoc', 'comm', 'one', 'inv', 'zero', 'neg'},
        'BooleanAlg': {'assoc', 'comm', 'one', 'zero', 'idem'},
    }
    return FormalContext(objects, attributes, incidence)


def test_formal_context_nextclosure_concept_lattice_and_dg_basis() -> None:
    """Verify bitmask NextClosure concept lattice, Galois polarity, and Duquenne-Guigues basis."""
    ctx = _algebraic_traits_context()

    # Equivalent pair-iterable construction
    pairs = [(g, m) for g in ctx.objects for m in ctx.intent([g])]
    ctx_pairs = FormalContext.from_incidence(ctx.objects, ctx.attributes, pairs)
    assert ctx_pairs == ctx
    assert hash(ctx_pairs) == hash(ctx)

    # Galois derivation identities
    assert ctx.intent(['Field', 'CommRing']) == frozenset({'assoc', 'comm', 'one', 'zero', 'neg'})
    assert ctx.extent(['inv', 'zero']) == frozenset({'Field'})
    assert ctx.closure(['idem']) == frozenset({'assoc', 'comm', 'one', 'zero', 'idem'})
    assert ctx.closure([]) == frozenset({'assoc', 'one'})

    # Concept lattice via NextClosure
    concepts = ctx.concepts()
    lat = ctx.concept_lattice()
    assert len(concepts) == len(lat)
    assert set(concepts) == set(lat.elements)
    assert all(verify_complete_lattice_laws(lat).values())
    for c in concepts:
        assert isinstance(c, FormalConcept)
        assert ctx.intent(c.extent) == c.intent
        assert ctx.extent(c.intent) == c.extent

    # Antitone Galois polarity agrees with concept count
    conn = ctx.galois_connection()
    assert conn.is_valid()
    assert all(verify_galois_connection(conn).values())
    assert len(conn.closure_operator().closed_elements()) == len(concepts)

    # Canonical Duquenne-Guigues implication basis
    pseudo = ctx.pseudo_intents()
    basis = ctx.duquenne_guigues_basis()
    assert len(pseudo) == len(basis)
    assert basis
    assert all(verify_duquenne_guigues_basis(ctx, basis).values())
    # Every object has 'assoc' and 'one', so {} => {'assoc', 'one'} must appear
    assert Implication(frozenset(), frozenset({'assoc', 'one'})) in basis
    assert '=>' in str(basis[0])

    # Pickle & HTML-escaped RichDisplayable
    assert pickle.loads(pickle.dumps(ctx)) == ctx
    assert isinstance(ctx, RichDisplayable)
    assert 'FormalContext' in ctx._repr_html_()
    assert r'\mathbb{K}' in ctx._repr_latex_()


def test_duquenne_guigues_verifier_popper_falsification() -> None:
    """Verify soundness, completeness, minimality, and non-triviality negative controls."""
    ctx = _algebraic_traits_context()
    basis = ctx.duquenne_guigues_basis()
    assert len(basis) >= 2

    # 1. Drop a rule -> still sound, no longer complete
    incomplete = verify_duquenne_guigues_basis(ctx, basis[:-1])
    assert incomplete['sound'] is True
    assert incomplete['complete'] is False

    # 2. Add a redundant derivable rule -> sound & complete, no longer minimal
    redundant_rule = Implication(frozenset({'inv'}), frozenset({'assoc'}))
    redundant = verify_duquenne_guigues_basis(ctx, (*basis, redundant_rule))
    assert redundant['sound'] is True
    assert redundant['complete'] is True
    assert redundant['minimal'] is False

    # 3. Duplicate rule -> fails minimality
    duplicated = verify_duquenne_guigues_basis(ctx, (*basis, basis[0]))
    assert duplicated['minimal'] is False

    # 4. False rule (violated by Monoid) -> fails soundness
    false_rule = Implication(frozenset({'assoc'}), frozenset({'inv'}))
    unsound = verify_duquenne_guigues_basis(ctx, (*basis, false_rule))
    assert unsound['sound'] is False

    # 5. Trivial / overlapping conclusion -> fails non_trivial_disjoint
    overlapping = Implication(frozenset({'assoc'}), frozenset({'assoc', 'one'}))
    assert verify_duquenne_guigues_basis(ctx, (*basis, overlapping))['non_trivial_disjoint'] is False


def test_formal_context_edge_cases_guardrails_and_html_escaping() -> None:
    """Verify empty domains, input validation, cutoffs, and XSS-safe HTML rendering."""
    # Empty objects, non-empty attributes -> 1 concept (empty, M), 1 implication {} => M
    empty_obj_ctx = FormalContext((), ('a', 'b'), ())
    assert len(empty_obj_ctx.concepts()) == 1
    assert empty_obj_ctx.duquenne_guigues_basis() == (Implication(frozenset(), frozenset({'a', 'b'})),)
    assert all(verify_duquenne_guigues_basis(empty_obj_ctx).values())

    # Non-empty objects, empty attributes -> 1 concept (G, empty), 0 implications
    empty_attr_ctx = FormalContext(('g1', 'g2'), (), ())
    assert len(empty_attr_ctx.concepts()) == 1
    assert empty_attr_ctx.duquenne_guigues_basis() == ()
    assert all(verify_duquenne_guigues_basis(empty_attr_ctx).values())

    # Input validation
    with pytest.raises(ValueError, match='Duplicate object'):
        FormalContext(('a', 'a'), ('x',), {})
    with pytest.raises(ValueError, match='Duplicate attribute'):
        FormalContext(('a',), ('x', 'x'), {})
    with pytest.raises(ValueError, match='unknown object'):
        FormalContext(('a',), ('x',), {'missing': {'x'}})
    with pytest.raises(ValueError, match='unknown attribute'):
        FormalContext(('a',), ('x',), {'a': {'missing'}})
    with pytest.raises(ValueError, match='unknown object'):
        FormalContext(('a',), ('x',), [('missing', 'x')])

    ctx = _algebraic_traits_context()
    with pytest.raises(ValueError, match='Unknown object'):
        ctx.intent(['NotAStructure'])
    with pytest.raises(ValueError, match='Unknown attribute'):
        ctx.extent(['not_an_attr'])
    with pytest.raises(ValueError, match='max_concepts'):
        ctx.concepts(max_concepts=2)
    with pytest.raises(ValueError, match='max_concepts'):
        ctx.concept_lattice(max_concepts=2)
    with pytest.raises(ValueError, match='max_implications'):
        ctx.duquenne_guigues_basis(max_implications=1)
    with pytest.raises(ValueError, match='max_elements'):
        ctx.galois_connection(max_elements=16)

    # HTML escaping of untrusted object/attribute labels
    xss_ctx = FormalContext(('<script>g</script>',), ('<b>m</b>',), {'<script>g</script>': {'<b>m</b>'}})
    rendered = xss_ctx._repr_html_()
    assert '<script>' not in rendered
    assert '&lt;script&gt;g&lt;/script&gt;' in rendered
    assert '&lt;b&gt;m&lt;/b&gt;' in rendered


def test_formal_context_from_registry_self_introspection() -> None:
    """Mine real algebraic implication laws from AlgebraX's live structure registry."""
    combined = {**reg.catalog(domain='arithmetic'), **reg.catalog(domain='algebraic')}
    ctx = FormalContext.from_registry(combined, include_protocols=True, include_laws=True)

    assert 'StandardField' in ctx.objects
    assert 'ModularField' in ctx.objects
    assert 'Field' in ctx.attributes
    assert 'CommRing' in ctx.attributes

    # Field implies CommRing, DivisionRing, LawAssociative, LawCommutative
    field_closure = ctx.closure(['Field'])
    assert {'CommRing', 'DivisionRing', 'LawAssociative', 'LawCommutative'} <= field_closure

    # Concept lattice and Duquenne-Guigues basis verify cleanly
    lat = ctx.concept_lattice()
    assert len(lat) >= 6
    assert all(verify_complete_lattice_laws(lat).values())

    basis = ctx.duquenne_guigues_basis()
    assert basis
    assert all(verify_duquenne_guigues_basis(ctx, basis).values())

    # Default entries=None lazy catalog path across all registered structures (laws only)
    law_ctx = FormalContext.from_registry(include_protocols=False, include_laws=True)
    assert len(law_ctx.objects) >= 100
    assert all(verify_duquenne_guigues_basis(law_ctx).values())


# =============================================================================
# 5. Council Hardening Regressions (Equality, Canonicality, Symmetry & Oracles)
# =============================================================================


def test_council_hardening_equality_canonicality_composition_and_fast_witnesses() -> None:
    """Verify all Council hardening invariants across _galois, _fca, and verification._lattice."""
    # 1. Order-independent semantic __eq__ / __hash__ (zero false positives or false negatives)
    p1 = FinitePoset(('a', 'b'), (('a', 'b'),))
    p2 = FinitePoset(('b', 'a'), (('a', 'b'),))
    assert p1 == p2

    # ClosureOperator: same map x -> 'b' on permuted equal posets must compare equal
    c_b1 = ClosureOperator(p1, lambda _: 'b')
    c_b2 = ClosureOperator(p2, lambda _: 'b')
    assert c_b1 == c_b2
    assert hash(c_b1) == hash(c_b2)
    # Different maps with identical raw index tuples (0, 0) must NOT compare equal
    c_false_pos_1 = ClosureOperator(p1, lambda _: 'a', validate=False)
    c_false_pos_2 = ClosureOperator(p2, lambda _: 'b', validate=False)
    assert c_false_pos_1 != c_false_pos_2

    # InteriorOperator: same map x -> 'a' equal; different maps with same raw indices unequal
    k_a1 = InteriorOperator(p1, lambda _: 'a')
    k_a2 = InteriorOperator(p2, lambda _: 'a')
    assert k_a1 == k_a2
    assert hash(k_a1) == hash(k_a2)
    k_false_pos_1 = InteriorOperator(p1, lambda _: 'b', validate=False)
    k_false_pos_2 = InteriorOperator(p2, lambda _: 'a', validate=False)
    assert k_false_pos_1 != k_false_pos_2

    # GaloisConnection: same adjunction on permuted posets equal; distinct raw-equal maps unequal
    gc1 = GaloisConnection(p1, p1, lower=lambda x: x, upper=lambda y: y)
    gc2 = GaloisConnection(p2, p2, lower=lambda x: x, upper=lambda y: y)
    assert gc1 == gc2
    assert hash(gc1) == hash(gc2)
    gc_fp1 = GaloisConnection(p1, p1, lower=lambda _: 'a', upper=lambda _: 'a', validate=False)
    gc_fp2 = GaloisConnection(p2, p2, lower=lambda _: 'b', upper=lambda _: 'b', validate=False)
    assert gc_fp1 != gc_fp2

    # FormalContext: permuted object & attribute orders compare equal with identical hash
    ctx1 = FormalContext(('g1', 'g2'), ('m1', 'm2'), {'g1': {'m1'}, 'g2': {'m1', 'm2'}})
    ctx2 = FormalContext(('g2', 'g1'), ('m2', 'm1'), {'g1': {'m1'}, 'g2': {'m1', 'm2'}})
    assert ctx1 == ctx2
    assert hash(ctx1) == hash(ctx2)

    # 2. Duquenne-Guigues canonicality catches suboptimal split & non-pseudo-intent bases
    empty_obj_ctx = FormalContext((), ('a', 'b'), ())
    split_basis = (
        Implication(frozenset(), frozenset({'a'})),
        Implication(frozenset(), frozenset({'b'})),
    )
    split_report = verify_duquenne_guigues_basis(empty_obj_ctx, split_basis)
    assert split_report['sound'] is True
    assert split_report['complete'] is True
    assert split_report['minimal'] is True
    assert split_report['pseudo_intent_premises'] is False
    assert split_report['full_conclusions'] is False

    # Context where canonical DG has {a} => {b}, {d} => {a, b, c}, {a, b, c} => {d};
    # non-pseudo-intent rule {a, c} => {d} is sound, complete & minimal yet non-canonical.
    non_stem_ctx = FormalContext(
        ('o1', 'o2', 'o3', 'o4', 'o5', 'o6'),
        ('a', 'b', 'c', 'd'),
        {'o1': set(), 'o2': {'b'}, 'o3': {'c'}, 'o4': {'a', 'b'}, 'o5': {'a', 'b', 'c', 'd'}, 'o6': {'b', 'c'}},
    )
    non_stem_basis = (
        Implication(frozenset({'a'}), frozenset({'b'})),
        Implication(frozenset({'d'}), frozenset({'a', 'b', 'c'})),
        Implication(frozenset({'a', 'c'}), frozenset({'d'})),
    )
    non_stem_report = verify_duquenne_guigues_basis(non_stem_ctx, non_stem_basis)
    assert non_stem_report['sound'] is True
    assert non_stem_report['complete'] is True
    assert non_stem_report['minimal'] is True
    assert non_stem_report['pseudo_intent_premises'] is False
    assert non_stem_report['full_conclusions'] is False
    assert all(verify_duquenne_guigues_basis(non_stem_ctx, max_checks=None).values())
    with pytest.raises(ValueError, match='max_checks'):
        verify_duquenne_guigues_basis(non_stem_ctx, max_checks=0)

    # 3. Verifier independence (corrupted cache) & Tarski codomain error propagation
    c3 = chain_lattice(3)
    bad_gc = GaloisConnection(c3, c3, lower=lambda x: min(x + 1, 2), upper=lambda y: y, validate=False)
    bad_gc._witness_computed = True
    bad_gc._witness_cache = None
    assert verify_galois_connection(bad_gc)['adjunction_equivalence'] is False

    with pytest.raises(ValueError, match='not an element'):
        verify_tarski_fixpoints(c3, lambda _: 999)

    # 4. Guardrail None opt-out in FormalContext
    assert ctx1.concepts(max_concepts=None) == ctx1.concepts()
    assert len(ctx1.concept_lattice(max_concepts=None)) == len(ctx1.concepts())
    assert ctx1.pseudo_intents(max_implications=None) == ctx1.pseudo_intents()
    assert ctx1.duquenne_guigues_basis(max_implications=None) == ctx1.duquenne_guigues_basis()

    # 5. Coinsertion symmetry, GaloisConnection.compose (with permuted middle poset), & invalid operator guards
    c7 = chain_lattice(7)
    c4 = chain_lattice(4)
    c4_perm = FinitePoset((3, 1, 2, 0), ((0, 1), (1, 2), (2, 3)))
    c2 = chain_lattice(2)
    conn1 = GaloisConnection(c7, c4, lower=lambda n: (n + 1) // 2, upper=lambda m: 2 * m)
    conn2 = GaloisConnection(c4_perm, c2, lower=lambda m: 0 if m == 0 else 1, upper=lambda k: 0 if k == 0 else 3)

    assert conn1.is_galois_insertion()
    assert not conn1.is_galois_coinsertion()
    assert conn1.dual().is_galois_coinsertion()
    assert 'Galois Coinsertion' in conn1.dual()._repr_html_()

    composed = conn2.compose(conn1)
    assert composed.is_valid()
    assert all(verify_galois_connection(composed).values())
    assert composed.dual() == conn1.dual().compose(conn2.dual())
    with pytest.raises(ValueError, match=r'other\.target must equal self\.source'):
        conn1.compose(conn2)

    with pytest.raises(ValueError, match='invalid ClosureOperator'):
        c_false_pos_1.closed_lattice()
    with pytest.raises(ValueError, match='invalid InteriorOperator'):
        k_false_pos_1.open_lattice()

    # 6. Fast-path find_adjunction_witness across all 4 failure branches (unit, counit, f-mono, g-mono)
    # Branch 1 (unit violation): f(x) = 0, g(y) = 0 on C_3 -> 1 </= g(f(1)) = 0
    unit_bad = GaloisConnection(c3, c3, lower=lambda _: 0, upper=lambda _: 0, validate=False)
    w_u = unit_bad.find_adjunction_witness()
    assert w_u is not None
    assert c3.leq(unit_bad.lower(w_u[0]), w_u[1]) != c3.leq(w_u[0], unit_bad.upper(w_u[1]))

    # Branch 2 (unit holds, counit violation): f(x) = 2, g(y) = 2 on C_3 -> f(g(0)) = 2 </= 0
    counit_bad = GaloisConnection(c3, c3, lower=lambda _: 2, upper=lambda _: 2, validate=False)
    w_c = counit_bad.find_adjunction_witness()
    assert w_c is not None
    assert c3.leq(counit_bad.lower(w_c[0]), w_c[1]) != c3.leq(w_c[0], counit_bad.upper(w_c[1]))

    # Branch 3 (unit & counit hold, f non-monotone): swap 0 <-> 1 on C_3
    f_mono_bad = GaloisConnection(c3, c3, lower=lambda x: (1, 0, 2)[x], upper=lambda y: (1, 0, 2)[y], validate=False)
    w_f = f_mono_bad.find_adjunction_witness()
    assert w_f is not None
    assert c3.leq(f_mono_bad.lower(w_f[0]), w_f[1]) != c3.leq(w_f[0], f_mono_bad.upper(w_f[1]))

    # Branch 4 (unit, counit & f-mono hold, g non-monotone): f = 0 constant, g = (2, 1, 2, 2)
    g_mono_bad = GaloisConnection(c3, c4, lower=lambda _: 0, upper=lambda y: (2, 1, 2, 2)[y], validate=False)
    w_g = g_mono_bad.find_adjunction_witness()
    assert w_g is not None
    assert c4.leq(g_mono_bad.lower(w_g[0]), w_g[1]) != c3.leq(w_g[0], g_mono_bad.upper(w_g[1]))
