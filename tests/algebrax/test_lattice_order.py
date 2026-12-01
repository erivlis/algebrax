"""
Comprehensive tests for order theory, protocol soundness, finite posets & lattices,
Birkhoff M3/N5 witnesses & duality, Dedekind-MacNeille completion, canonical lattice
families, Rota Zeta/Möbius transforms, verification engine, and registry integration.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

import algebrax as ax
import algebrax.registry as reg
from algebrax.algebra import (
    BooleanAlgebra,
    BoundedLattice,
    CompleteLattice,
    DistributiveLattice,
    HasImplication,
    HasOrthocomplement,
    JoinSemilattice,
    Lattice,
    LawComplete,
    LawDistributive,
    LawModular,
    LawOrthomodular,
    MeetSemilattice,
    ModularField,
    ModularLattice,
    StandardField,
)
from algebrax.display import RichDisplayable, structure_card
from algebrax.group import alternating_group, cyclic_group, dihedral_group, symmetric_group
from algebrax.lattice import (
    FiniteLattice,
    FinitePoset,
    chain_lattice,
    dedekind_macneille,
    diamond_m3,
    divisor_lattice,
    partition_lattice,
    pentagon_n5,
    power_set_lattice,
    subgroup_lattice,
    subspace_lattice_fq,
)
from algebrax.verification import (
    verify_birkhoff_duality,
    verify_complete_lattice_laws,
    verify_distributive_laws,
    verify_lattice_laws,
    verify_law_witnesses,
    verify_modular_laws,
    verify_poset_laws,
    verify_rota_mobius_inversion,
    verify_structure,
)

# =============================================================================
# 1. Layer-1 Mixins, Law Witnesses & Protocol Isomer Elimination
# =============================================================================


def test_order_mixins_and_law_witness_elimination_of_isomer_bug() -> None:
    """N_5 must fail ModularLattice and DistributiveLattice runtime protocol checks."""
    n5 = pentagon_n5()
    m3 = diamond_m3()

    assert isinstance(n5, JoinSemilattice)
    assert isinstance(n5, MeetSemilattice)
    assert isinstance(n5, Lattice)
    assert isinstance(n5, BoundedLattice)
    assert isinstance(n5, CompleteLattice)
    assert isinstance(n5, LawComplete)
    assert n5.is_complete_law is True

    # Eliminated protocol isomer bug: N_5 and M_3 must NOT match Modular/Distributive/Boolean
    assert not isinstance(n5, ModularLattice)
    assert not isinstance(n5, DistributiveLattice)
    assert not isinstance(n5, BooleanAlgebra)
    assert not isinstance(m3, ModularLattice)
    assert not isinstance(m3, DistributiveLattice)
    assert not isinstance(m3, BooleanAlgebra)

    # Certified classes declaring law witnesses pass cleanly
    class CertifiedHeyting(LawModular, LawDistributive):
        def join(self, a: int, b: int) -> int:
            return max(a, b)

        def meet(self, a: int, b: int) -> int:
            return min(a, b)

        def implies(self, a: int, b: int) -> int:
            return 2 if a <= b else b

    class CertifiedOrtho(LawOrthomodular):
        def join(self, a: int, b: int) -> int:
            return a | b

        def meet(self, a: int, b: int) -> int:
            return a & b

        def ortho(self, a: int) -> int:
            return 1 - a

    h = CertifiedHeyting()
    assert isinstance(h, HasImplication)
    assert isinstance(h, ModularLattice)
    assert isinstance(h, DistributiveLattice)
    assert h.is_modular_law is True
    assert h.is_distributive_law is True

    o = CertifiedOrtho()
    assert isinstance(o, HasOrthocomplement)
    assert isinstance(o, LawOrthomodular)
    assert o.is_orthomodular_law is True


# =============================================================================
# 2. FinitePoset: Construction, Validation, Duality, Hasse, Ideals & Rota Mobius
# =============================================================================


def test_finite_poset_constructors_and_validation() -> None:
    """Validate constructors, cycle/duplicate/empty rejection, and order queries."""
    p = FinitePoset.from_covers(('a', 'b', 'c', 'd'), (('a', 'b'), ('a', 'c'), ('b', 'd'), ('c', 'd')))
    assert len(p) == 4
    assert 'a' in p
    assert 'z' not in p
    assert list(p) == ['a', 'b', 'c', 'd']
    assert p.leq('a', 'd')
    assert p.lt('a', 'd')
    assert not p.lt('a', 'a')
    assert not p.leq('b', 'c')
    assert not p.leq('c', 'b')
    assert p.minimal_elements() == ('a',)
    assert p.maximal_elements() == ('d',)
    assert p.upper_set('b') == frozenset({'b', 'd'})
    assert p.lower_set('d') == frozenset({'a', 'b', 'c', 'd'})
    assert set(p.covers()) == {('a', 'b'), ('a', 'c'), ('b', 'd'), ('c', 'd')}
    assert p.hasse_diagram()['a'] == ('b', 'c')
    assert p.hasse_diagram()['d'] == ()

    # from_relations takes reflexive-transitive closure and yields identical poset
    p_rel = FinitePoset.from_relations(
        ('a', 'b', 'c', 'd'), (('a', 'a'), ('a', 'b'), ('b', 'd'), ('a', 'c'), ('c', 'd'))
    )
    assert p_rel == p
    assert hash(p_rel) == hash(p)

    # Topological order respects <=
    topo = p.topological_order()
    pos = {x: idx for idx, x in enumerate(topo)}
    assert all(pos[u] < pos[v] for u, v in p.covers())

    # Dual is an exact involution
    p_op = p.dual()
    assert p_op.leq('d', 'a')
    assert not p_op.leq('a', 'd')
    assert p_op.minimal_elements() == ('d',)
    assert p_op.maximal_elements() == ('a',)
    assert p_op.dual() == p

    # Error handling
    with pytest.raises(ValueError, match='at least one'):
        FinitePoset.from_relations((), ())
    with pytest.raises(ValueError, match='distinct'):
        FinitePoset.from_relations(('a', 'a'), ())
    with pytest.raises(ValueError, match='unknown element'):
        FinitePoset.from_relations(('a', 'b'), (('a', 'z'),))
    with pytest.raises(ValueError, match='antisymmetry'):
        FinitePoset.from_relations(('a', 'b', 'c'), (('a', 'b'), ('b', 'c'), ('c', 'a')))
    with pytest.raises(ValueError, match='self-loop'):
        FinitePoset.from_covers(('a', 'b'), (('a', 'a'),))
    with pytest.raises(ValueError, match='reflexivity'):
        FinitePoset.from_leq((1, 2), lambda x, y: x < y)
    with pytest.raises(ValueError, match='antisymmetry'):
        FinitePoset.from_leq((1, 2), lambda _x, _y: True)
    with pytest.raises(ValueError, match='transitivity'):
        FinitePoset.from_leq((0, 1, 2), lambda x, y: x == y or (x == 0 and y == 1) or (x == 1 and y == 2))
    with pytest.raises(ValueError, match='does not belong'):
        p.leq('a', 'missing')


def test_poset_order_ideals_and_rota_mobius_transforms() -> None:
    """Verify O(P) lattice, exact zeta*mu=I via algebrax.matrix.dot, and ring-polymorphic transforms."""
    # 3-element V-poset: r < x, r < y -> 5 order ideals: {}, {r}, {r, x}, {r, y}, {r, x, y}
    v_poset = FinitePoset.from_covers(('r', 'x', 'y'), (('r', 'x'), ('r', 'y')))
    ideals = v_poset.order_ideals()
    assert len(ideals) == 5
    ideal_lat = v_poset.order_ideal_lattice()
    assert isinstance(ideal_lat, FiniteLattice)
    assert ideal_lat.is_distributive()
    assert len(ideal_lat) == 5

    # Classical number-theoretic Mobius function on divisor poset D_30 (squarefree 2*3*5)
    d30 = divisor_lattice(30)
    assert d30.mobius(1, 1) == 1
    assert d30.mobius(1, 2) == -1
    assert d30.mobius(1, 6) == 1
    assert d30.mobius(1, 30) == -1
    assert d30.mobius(2, 3) == 0  # incomparable

    # On D_12: mu(1, 4) == 0 because 4 = 2^2 is not squarefree; mu(1, 12) == 0
    d12 = divisor_lattice(12)
    assert d12.mobius(1, 4) == 0
    assert d12.mobius(1, 12) == 0
    assert d12.mobius(1, 6) == 1

    # Matrix inverse against algebrax.matrix.dot
    zeta = d12.zeta_matrix()
    mu = d12.mobius_matrix()
    identity = {x: {x: 1} for x in d12.elements}
    assert ax.matrix.dot(zeta, mu) == identity
    assert ax.matrix.dot(mu, zeta) == identity

    # Integer round-trip
    sig_int = {1: 3, 2: -5, 4: 7, 12: 11}
    z_int = d12.zeta_transform(sig_int)
    assert d12.mobius_transform(z_int) == sig_int

    # Exact Fraction round-trip over StandardField(Fraction)
    q_field = StandardField(Fraction)
    sig_q = {1: Fraction(1, 3), 3: Fraction(-2, 5), 6: Fraction(7, 2)}
    assert d12.mobius_transform(d12.zeta_transform(sig_q, ring=q_field), ring=q_field) == sig_q

    # Exact ModularField(7) round-trip
    f7 = ModularField(7)
    sig_f7 = {1: 2, 2: 5, 3: 6, 12: 4}
    assert d12.mobius_transform(d12.zeta_transform(sig_f7, ring=f7), ring=f7) == sig_f7

    # Unknown signal key rejected
    with pytest.raises(ValueError, match='does not belong'):
        d12.zeta_transform({999: 1})
    with pytest.raises(ValueError, match='does not belong'):
        d12.mobius_transform({999: 1})


# =============================================================================
# 3. FiniteLattice: Witnesses, Duality, Dedekind-MacNeille & RichDisplayable
# =============================================================================


def _assert_valid_n5(lat: FiniteLattice[object], witness: tuple[object, object, object, object, object]) -> None:
    """Verify a 5-tuple (o, a, b, c, i) satisfies every N_5 pentagon sublattice equation."""
    o, a, b, c, i = witness
    assert len({o, a, b, c, i}) == 5
    assert lat.lt(o, a)
    assert lat.lt(a, c)
    assert lat.lt(c, i)
    assert lat.lt(o, b)
    assert lat.lt(b, i)
    assert lat.join(a, b) == i
    assert lat.join(c, b) == i
    assert lat.meet(a, b) == o
    assert lat.meet(c, b) == o
    assert lat.join(a, lat.meet(b, c)) == a
    assert lat.meet(lat.join(a, b), c) == c
    assert a != c


def _assert_valid_m3(lat: FiniteLattice[object], witness: tuple[object, object, object, object, object]) -> None:
    """Verify a 5-tuple (o, a, b, c, i) satisfies every M_3 diamond sublattice equation."""
    o, a, b, c, i = witness
    assert len({o, a, b, c, i}) == 5
    assert lat.join(a, b) == i
    assert lat.join(b, c) == i
    assert lat.join(a, c) == i
    assert lat.meet(a, b) == o
    assert lat.meet(b, c) == o
    assert lat.meet(a, c) == o
    assert lat.meet(a, lat.join(b, c)) == a
    assert lat.join(lat.meet(a, b), lat.meet(a, c)) == o
    assert a != o


def test_finite_lattice_birkhoff_witnesses_duality_and_macneille() -> None:
    """Verify M_3/N_5 witnesses, order-reversal duality, Birkhoff duality, and Dedekind-MacNeille."""
    # Non-lattice 4-crown poset must be rejected by FiniteLattice
    crown = FinitePoset.from_covers(
        ('a1', 'a2', 'b1', 'b2'),
        (('a1', 'b1'), ('a1', 'b2'), ('a2', 'b1'), ('a2', 'b2')),
    )
    with pytest.raises(ValueError, match='not a lattice'):
        FiniteLattice.from_poset(crown)

    # Dedekind-MacNeille completion of 4-crown embeds it into a 7-element complete lattice
    dm_crown = dedekind_macneille(crown)
    assert isinstance(dm_crown, FiniteLattice)
    assert len(dm_crown) == 7
    assert dm_crown.is_modular()
    # Every original element embeds via principal down-set
    for x in crown.elements:
        assert crown.lower_set(x) in dm_crown

    # Dedekind-MacNeille of an existing lattice is isomorphic (same cardinality)
    d12 = divisor_lattice(12)
    dm_d12 = dedekind_macneille(d12.poset)
    assert len(dm_d12) == len(d12)
    assert dm_d12.is_distributive()

    # N_5 constructive pentagon witness
    n5 = pentagon_n5()
    assert not n5.is_modular()
    assert not n5.is_distributive()
    n5_wit = n5.find_n5_witness()
    assert n5_wit is not None
    _assert_valid_n5(n5, n5_wit)
    assert n5.find_m3_witness() is None

    # M_3 constructive diamond witness
    m3 = diamond_m3()
    assert m3.is_modular()
    assert not m3.is_distributive()
    assert m3.find_n5_witness() is None
    m3_wit = m3.find_m3_witness()
    assert m3_wit is not None
    _assert_valid_m3(m3, m3_wit)
    assert m3.is_complemented()
    assert m3.is_atomistic()
    assert m3.is_geometric()

    # Duality swaps bot/top, join/meet, atoms/coatoms, J(L)/M(L)
    d12_op = d12.dual()
    assert d12_op.bot == d12.top == 12
    assert d12_op.top == d12.bot == 1
    assert d12_op.join(4, 6) == d12.meet(4, 6) == 2
    assert set(d12_op.atoms()) == set(d12.coatoms())
    assert set(d12_op.join_irreducibles()) == set(d12.meet_irreducibles())
    assert d12_op.dual() == d12

    # Birkhoff duality L ~= O(J(L)) on D_12
    j_poset = d12.birkhoff_dual()
    assert set(j_poset.elements) == {2, 3, 4}
    ideal_lat = j_poset.order_ideal_lattice()
    assert len(ideal_lat) == len(d12) == 6
    assert all(verify_birkhoff_duality(d12).values())

    # Non-distributive and trivial lattices reject birkhoff_dual
    with pytest.raises(ValueError, match='distributive'):
        m3.birkhoff_dual()
    with pytest.raises(ValueError, match='distributive'):
        n5.birkhoff_dual()
    with pytest.raises(ValueError, match='Trivial 1-element'):
        chain_lattice(1).birkhoff_dual()


def test_rich_display_html_escaping_for_poset_and_lattice() -> None:
    """Verify FinitePoset and FiniteLattice implement RichDisplayable and escape HTML safely."""
    xss_poset = FinitePoset.from_covers(('<script>0</script>', '<b>1</b>'), (('<script>0</script>', '<b>1</b>'),))
    xss_lat = FiniteLattice.from_poset(xss_poset)

    for obj in (xss_poset, xss_lat):
        assert isinstance(obj, RichDisplayable)
        rendered_html = obj._repr_html_()
        rendered_latex = obj._repr_latex_()
        assert '<script>' not in rendered_html
        assert '&lt;script&gt;0&lt;/script&gt;' in rendered_html
        assert rendered_latex.startswith('$$')
        assert rendered_latex.endswith('$$')

    card = structure_card(xss_lat)
    assert '<script>' not in card
    assert '&lt;script&gt;0&lt;/script&gt;' in card


# =============================================================================
# 4. Canonical Cross-Continent Lattice Families & Guardrails
# =============================================================================


def test_canonical_lattice_families() -> None:
    """Verify mathematical invariants of all 8 canonical lattice families."""
    # Chain C_5
    c5 = chain_lattice(5)
    assert len(c5) == 5
    assert c5.bot == 0
    assert c5.top == 4
    assert c5.is_distributive()
    assert not c5.is_complemented()
    assert c5.join_all(()) == 0
    assert c5.meet_all(()) == 4

    # Power set P({a, b, c})
    ps = power_set_lattice(('a', 'b', 'c'))
    assert len(ps) == 8
    assert ps.is_distributive()
    assert ps.is_complemented()
    assert ps.is_geometric()
    assert all(len(ps.complements(x)) == 1 for x in ps.elements)
    assert all(verify_birkhoff_duality(ps).values())

    # Empty ground power set -> 1-element lattice
    ps0 = power_set_lattice(())
    assert len(ps0) == 1
    assert ps0.bot == ps0.top == frozenset()

    # Divisor lattices
    d30 = divisor_lattice(30)
    assert len(d30) == 8
    assert d30.is_distributive()
    assert d30.is_complemented()  # 30 is squarefree -> Boolean
    d12 = divisor_lattice(12)
    assert d12.is_distributive()
    assert not d12.is_complemented()  # 12 has squared prime factor 2^2

    # Partition lattices Pi_3 (B_3=5) and Pi_4 (B_4=15)
    pi3 = partition_lattice(3)
    assert len(pi3) == 5
    assert pi3.is_geometric()
    assert pi3.is_modular()
    assert not pi3.is_distributive()
    assert isinstance(pi3.bot, tuple)
    assert all(isinstance(block, frozenset) for block in pi3.bot)

    pi4 = partition_lattice(4)
    assert len(pi4) == 15
    assert pi4.is_geometric()
    assert not pi4.is_modular()
    pi4_n5 = pi4.find_n5_witness()
    assert pi4_n5 is not None
    _assert_valid_n5(pi4, pi4_n5)

    # Subgroup lattices Sub(C_12), Sub(S_3), Sub(D_4), Sub(A_4)
    sub_c12 = subgroup_lattice(cyclic_group(12))
    assert len(sub_c12) == 6
    assert sub_c12.is_distributive()

    sub_s3 = subgroup_lattice(symmetric_group(3))
    assert len(sub_s3) == 6
    assert sub_s3.is_modular()
    assert not sub_s3.is_distributive()
    s3_m3 = sub_s3.find_m3_witness()
    assert s3_m3 is not None
    _assert_valid_m3(sub_s3, s3_m3)

    sub_d4 = subgroup_lattice(dihedral_group(4))
    assert len(sub_d4) == 10
    assert not sub_d4.is_modular()
    d4_n5 = sub_d4.find_n5_witness()
    assert d4_n5 is not None
    _assert_valid_n5(sub_d4, d4_n5)

    sub_a4 = subgroup_lattice(alternating_group(4))
    assert len(sub_a4) == 10
    assert not sub_a4.is_modular()

    # Subspace lattice Fano PG(2, 2) = Subspace(F_2^3): 1 + 7 + 7 + 1 = 16 subspaces
    fano = subspace_lattice_fq(3, 2)
    assert len(fano) == 16
    assert fano.is_modular()
    assert fano.is_geometric()
    assert fano.is_complemented()
    assert not fano.is_distributive()
    fano_m3 = fano.find_m3_witness()
    assert fano_m3 is not None
    _assert_valid_m3(fano, fano_m3)

    # Zero-dimensional subspace lattice F_5^0
    sub0 = subspace_lattice_fq(0, 5)
    assert len(sub0) == 1


def test_family_guardrails_and_input_validation() -> None:
    """Verify max_elements guardrails and parameter bounds raise ValueError."""
    with pytest.raises(ValueError, match='positive integer'):
        chain_lattice(0)
    with pytest.raises(ValueError, match='positive integer'):
        chain_lattice(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='positive integer'):
        divisor_lattice(-6)
    with pytest.raises(ValueError, match='distinct'):
        power_set_lattice((1, 1))
    with pytest.raises(ValueError, match='max_elements'):
        power_set_lattice(range(5), max_elements=10)
    with pytest.raises(ValueError, match='max_elements'):
        partition_lattice(8)
    with pytest.raises(ValueError, match='max_elements'):
        subgroup_lattice(dihedral_group(4), max_elements=5)
    with pytest.raises(ValueError, match='max_elements'):
        subspace_lattice_fq(4, 3, max_elements=20)
    with pytest.raises(ValueError, match='prime'):
        subspace_lattice_fq(2, 4)


# =============================================================================
# 5. Verification Engine & Registry Integration
# =============================================================================


def test_lattice_verification_engine_and_falsification() -> None:
    """Verify positive and negative-control Popper falsification across lattice verifiers."""
    d12 = divisor_lattice(12)
    m3 = diamond_m3()
    n5 = pentagon_n5()

    assert all(verify_poset_laws(d12.poset).values())
    assert all(verify_lattice_laws(n5, n5.elements).values())
    assert all(verify_complete_lattice_laws(n5).values())

    # Modularity: passes on D_12 and M_3, fails on N_5
    assert all(verify_modular_laws(d12).values())
    assert all(verify_modular_laws(m3).values())
    n5_mod = verify_modular_laws(n5)
    assert n5_mod['modularity'] is False

    # Distributivity: passes on D_12, fails on M_3 and N_5
    assert all(verify_distributive_laws(d12).values())
    m3_dist = verify_distributive_laws(m3)
    assert m3_dist['distributivity_meet_join'] is False
    n5_dist = verify_distributive_laws(n5)
    assert n5_dist['distributivity_meet_join'] is False

    # Birkhoff duality: passes on D_12 and C_1, fails on M_3 and N_5
    assert all(verify_birkhoff_duality(d12).values())
    assert all(verify_birkhoff_duality(chain_lattice(1)).values())
    assert verify_birkhoff_duality(m3)['is_distributive'] is False
    assert verify_birkhoff_duality(n5)['is_distributive'] is False

    # Rota Mobius inversion: passes on D_12 over int and ModularField(7)
    assert all(verify_rota_mobius_inversion(d12).values())
    assert all(verify_rota_mobius_inversion(d12.poset, ring=ModularField(7)).values())

    # Law witness Popper negative controls
    assert verify_law_witnesses(n5, (LawModular,), n5.elements) == {'LawModular': False}
    assert verify_law_witnesses(m3, (LawDistributive,), m3.elements) == {'LawDistributive': False}
    assert verify_law_witnesses(m3, (LawModular,), m3.elements) == {'LawModular': True}
    assert verify_law_witnesses(d12, (LawComplete,), d12.elements) == {'LawComplete': True}


def test_registry_lattice_entries_and_verification() -> None:
    """Verify canonical lattice entries in algebrax.registry and verify_structure()."""
    lat_cat = reg.catalog(domain='lattice')
    expected_keys = {
        'FiniteLattice',
        'diamond_m3',
        'pentagon_n5',
        'chain_lattice',
        'divisor_lattice',
        'power_set_lattice',
        'partition_lattice',
        'subgroup_lattice',
        'subspace_lattice_fq',
    }
    assert expected_keys <= set(lat_cat.keys())
    assert reg.get('M3').key == 'diamond_m3'
    assert reg.get('N5').key == 'pentagon_n5'
    assert reg.get('D12').key == 'divisor_lattice'
    assert 'ModularLattice' in reg.protocols()
    assert 'CompleteLattice' in reg.protocols()
    assert {'LawModular', 'LawDistributive', 'LawOrthomodular', 'LawComplete'} <= set(reg.laws().keys())

    for key in sorted(expected_keys):
        report = verify_structure(key)
        assert report
        for section, checks in report.items():
            assert all(checks.values()), f'{key} failed {section}: {checks}'


# =============================================================================
# 6. Hardening: Orthomodular Falsification, Guardrails, Laziness & Sparsity
# =============================================================================


def test_law_orthomodular_positive_and_negative_controls() -> None:
    """LawOrthomodular verifies involution, antitonicity, complementation, and orthomodular law."""

    class _OrthoWrapper:
        def __init__(self, lattice: FiniteLattice[str], ortho_map: dict[str, str]) -> None:
            self._lat = lattice
            self._ortho = ortho_map

        @property
        def bot(self) -> str:
            return self._lat.bot

        @property
        def top(self) -> str:
            return self._lat.top

        def join(self, a: str, b: str) -> str:
            return self._lat.join(a, b)

        def meet(self, a: str, b: str) -> str:
            return self._lat.meet(a, b)

        def ortho(self, a: str) -> str:
            return self._ortho[a]

    # Positive control 1: MO_2 (non-distributive modular orthomodular lattice, 6 elements)
    mo2_lat = FiniteLattice.from_covers(
        ('0', 'a', "a'", 'b', "b'", '1'),
        (
            ('0', 'a'),
            ('0', "a'"),
            ('0', 'b'),
            ('0', "b'"),
            ('a', '1'),
            ("a'", '1'),
            ('b', '1'),
            ("b'", '1'),
        ),
    )
    mo2 = _OrthoWrapper(mo2_lat, {'0': '1', '1': '0', 'a': "a'", "a'": 'a', 'b': "b'", "b'": 'b'})
    assert verify_law_witnesses(mo2, (LawOrthomodular,), mo2_lat.elements) == {'LawOrthomodular': True}

    # Negative control 1: Broken constant orthocomplement (ortho(x) = top)
    broken = _OrthoWrapper(mo2_lat, dict.fromkeys(mo2_lat.elements, '1'))
    assert verify_law_witnesses(broken, (LawOrthomodular,), mo2_lat.elements) == {'LawOrthomodular': False}

    # Negative control 2: Benzene ring O_6 (valid ortholattice, fails orthomodular law)
    o6_lat = FiniteLattice.from_covers(
        ('0', 'a', 'b', "b'", "a'", '1'),
        (('0', 'a'), ('a', 'b'), ('b', '1'), ('0', "b'"), ("b'", "a'"), ("a'", '1')),
    )
    o6 = _OrthoWrapper(o6_lat, {'0': '1', '1': '0', 'a': "a'", "a'": 'a', 'b': "b'", "b'": 'b'})
    assert verify_law_witnesses(o6, (LawOrthomodular,), o6_lat.elements) == {'LawOrthomodular': False}


def test_rota_mobius_rejects_vacuous_signals_and_preserves_sparsity() -> None:
    """verify_rota_mobius_inversion rejects empty/all-zero signals; transforms stay sparse."""
    d12 = divisor_lattice(12)

    with pytest.raises(ValueError, match='non-zero'):
        verify_rota_mobius_inversion(d12, signal={})
    with pytest.raises(ValueError, match='non-zero'):
        verify_rota_mobius_inversion(d12, signal={1: 0, 2: 0})
    with pytest.raises(ValueError, match='non-zero'):
        verify_rota_mobius_inversion(d12, ring=ModularField(7), signal={1: 0})

    assert d12.zeta_transform({}) == {}
    assert d12.mobius_transform({}) == {}

    sparse_sig = {1: 0, 2: 3, 6: -1}
    assert d12.mobius_transform(d12.zeta_transform(sparse_sig)) == {2: 3, 6: -1}

    gf7 = ModularField(7)
    mod_sig = {1: 0, 3: 5, 6: 2}
    assert d12.mobius_transform(d12.zeta_transform(mod_sig, ring=gf7), ring=gf7) == {3: 5, 6: 2}


def test_order_ideals_dedekind_macneille_and_subspace_guardrails() -> None:
    """Verify max_elements / max_vectors guardrails and optimized projective subspace lattices."""
    d12 = divisor_lattice(12)
    with pytest.raises(ValueError, match='max_elements'):
        d12.poset.order_ideals(max_elements=3)
    with pytest.raises(ValueError, match='max_elements'):
        d12.order_ideals(max_elements=3)
    with pytest.raises(ValueError, match='max_elements'):
        d12.poset.order_ideal_lattice(max_elements=3)
    with pytest.raises(ValueError, match='positive integer'):
        d12.order_ideals(max_elements=0)

    antichain4 = FinitePoset.from_relations(('a', 'b', 'c', 'd'), ())
    with pytest.raises(ValueError, match='max_elements'):
        dedekind_macneille(antichain4, max_elements=3)
    with pytest.raises(ValueError, match='positive integer'):
        dedekind_macneille(antichain4, max_elements=0)

    with pytest.raises(ValueError, match='max_vectors'):
        subspace_lattice_fq(2, 13, max_vectors=100)
    with pytest.raises(ValueError, match='positive integer'):
        subspace_lattice_fq(2, 3, max_vectors=0)

    # Projective line PG(1, 13): 1 + 14 + 1 = 16 subspaces
    pg1_13 = subspace_lattice_fq(2, 13)
    assert len(pg1_13) == 16
    assert pg1_13.is_modular()
    assert pg1_13.is_geometric()
    assert pg1_13.is_complemented()
    assert not pg1_13.is_distributive()

    # 1D vector space F_5^1: {0} and F_5
    sub1 = subspace_lattice_fq(1, 5)
    assert len(sub1) == 2
    assert sub1.is_distributive()


def test_large_lattice_repr_html_does_not_trigger_m3_search() -> None:
    """Rendering _repr_html_ on a >64-element modular lattice must not trigger find_m3_witness."""
    c70 = chain_lattice(70)
    assert c70.is_modular()
    assert c70._n5_computed is True
    assert c70._m3_computed is False

    html_out = c70._repr_html_()
    assert 'Modular' in html_out
    assert 'Distributive' not in html_out
    assert c70._m3_computed is False
