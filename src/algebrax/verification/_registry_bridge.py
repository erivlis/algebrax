"""Unidirectional Layer-4 verification bridge over `algebrax.registry`.

Maps reified Layer-2 protocols to their axiom verifiers (`PROTOCOL_VERIFIERS`),
provides canonical `StructureFixture` samples across all registered AlgebraX structures
(`get_structure_fixture`), and executes protocol-aware plus `Law*`-witness verification
(`verify_structure`, `verify_law_witnesses`).
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from types import MappingProxyType
from typing import Any

from algebrax import registry as _registry
from algebrax.algebra._action import ActionAlgebra
from algebrax.algebra._field import Field, StandardField
from algebrax.algebra._group import (
    AddCommGroup,
    CommGroup,
    CommGroupWithZero,
    Group,
    GroupWithZero,
)
from algebrax.algebra._hopf import Bialgebra, Coalgebra, HopfAlgebra, KleeneHopfBialgebra, Semibialgebra
from algebrax.algebra._lattice import (
    BooleanAlgebra,
    BoundedLattice,
    CompleteLattice,
    DistributiveLattice,
    HeytingAlgebra,
    JoinSemilattice,
    Lattice,
    MeetSemilattice,
    ModularLattice,
    MVAlgebra,
    NonAssocQuantale,
    Ortholattice,
    OrthomodularLattice,
    Quantale,
    ResiduatedLattice,
    UnitalNonAssocQuantale,
    UnitalQuantale,
)
from algebrax.algebra._mixins import (
    HasZero,
    LawAddAssociative,
    LawAddCommutative,
    LawAlternative,
    LawAnticommutative,
    LawAssociative,
    LawCocommutative,
    LawCommutative,
    LawComplemented,
    LawComplete,
    LawDistributive,
    LawFlexible,
    LawIdempotent,
    LawJordan,
    LawLie,
    LawMalcev,
    LawModular,
    LawMoufang,
    LawOrthomodular,
    LawTotalInv,
)
from algebrax.algebra._module import Algebra, NonAssocAlgebra
from algebrax.algebra._non_assoc import (
    AlternativeAlgebra,
    AlternativeQuantale,
    FlexibleAlternativeQuantale,
    JordanAlgebra,
    JordanQuantale,
    MalcevAlgebra,
    MoufangQuantale,
)
from algebrax.algebra._normed import InnerProductSpace, NormedSpace
from algebrax.algebra._ring import CommRing, DivisionRing, NonAssocRing, Ring
from algebrax.algebra._semiring import KleeneAlgebra, Semiring, StarSemiring
from algebrax.category.core import Category, Groupoid, Quiver
from algebrax.variety._mixins import GeometricVariety
from algebrax.verification._common import _require_samples, semiring_elements_equal
from algebrax.verification._hopf_normed import (
    verify_bialgebra_laws,
    verify_coalgebra_laws,
    verify_hopf_algebra_laws,
    verify_inner_product_space_laws,
    verify_normed_space_laws,
)
from algebrax.verification._lattice import (
    verify_complete_lattice_laws,
    verify_distributive_laws,
    verify_heyting_laws,
    verify_modular_laws,
    verify_mv_algebra_laws,
    verify_ortholattice_laws,
    verify_orthomodular_laws,
    verify_residuated_lattice_laws,
)
from algebrax.verification._magma_group import (
    verify_add_comm_group_laws,
    verify_boolean_algebra_laws,
    verify_bounded_lattice_laws,
    verify_comm_group_laws,
    verify_comm_group_with_zero_laws,
    verify_group_laws,
    verify_group_with_zero_laws,
    verify_join_semilattice_laws,
    verify_lattice_laws,
    verify_meet_semilattice_laws,
)
from algebrax.verification._quantale import (
    verify_alternative_quantale_laws,
    verify_flexible_alternative_quantale_laws,
    verify_jordan_quantale_laws,
    verify_kleene_hopf_laws,
    verify_moufang_quantale_laws,
    verify_non_assoc_quantale_laws,
    verify_quantale_laws,
    verify_semibialgebra_laws,
    verify_unital_non_assoc_quantale_laws,
    verify_unital_quantale_laws,
)
from algebrax.verification._ring_field import (
    verify_algebra_laws,
    verify_alternative_laws,
    verify_comm_ring_laws,
    verify_division_ring_laws,
    verify_field_laws,
    verify_jordan_laws,
    verify_lie_algebra_laws,
    verify_malcev_laws,
    verify_non_assoc_algebra_laws,
    verify_non_assoc_ring_laws,
    verify_ring_laws,
)
from algebrax.verification._semiring import (
    verify_action_algebra_laws,
    verify_kleene_algebra_laws,
    verify_semiring_laws,
    verify_star_semiring_laws,
)
from algebrax.verification._topology import (
    verify_category_laws,
    verify_path_groupoid_laws,
)
from algebrax.verification._variety import (
    verify_affine_variety_laws,
    verify_coordinate_hopf_laws,
    verify_tropical_hypersurface_laws,
)

__all__ = [
    'PROTOCOL_VERIFIERS',
    'StructureFixture',
    'get_structure_fixture',
    'verifiable_keys',
    'verify_law_witnesses',
    'verify_structure',
]


def _verify_quiver_laws(quiver: Any) -> dict[str, bool]:
    """Verify structural quiver invariants: every arrow has valid source and target vertices."""
    verts = set(getattr(quiver, 'vertices', ()))
    edges = tuple(getattr(quiver, 'edges', ()))
    if not edges:
        raise ValueError('Quiver verification requires at least 1 arrow (edge) to avoid vacuous truth.')
    src_ok = all(quiver.source(e) in verts for e in edges)
    tgt_ok = all(quiver.target(e) in verts for e in edges)
    return {
        'arrow_sources_in_vertices': src_ok,
        'arrow_targets_in_vertices': tgt_ok,
    }


PROTOCOL_VERIFIERS: Mapping[type[Any], Callable[..., dict[str, bool]]] = MappingProxyType(
    {
        Semiring: verify_semiring_laws,
        StarSemiring: verify_star_semiring_laws,
        KleeneAlgebra: verify_kleene_algebra_laws,
        ActionAlgebra: verify_action_algebra_laws,
        NonAssocRing: verify_non_assoc_ring_laws,
        Ring: verify_ring_laws,
        CommRing: verify_comm_ring_laws,
        DivisionRing: verify_division_ring_laws,
        Field: verify_field_laws,
        Algebra: verify_algebra_laws,
        NonAssocAlgebra: verify_non_assoc_algebra_laws,
        JordanAlgebra: verify_jordan_laws,
        AlternativeAlgebra: verify_alternative_laws,
        MalcevAlgebra: verify_malcev_laws,
        AddCommGroup: verify_add_comm_group_laws,
        Group: verify_group_laws,
        CommGroup: verify_comm_group_laws,
        GroupWithZero: verify_group_with_zero_laws,
        CommGroupWithZero: verify_comm_group_with_zero_laws,
        Coalgebra: verify_coalgebra_laws,
        Bialgebra: verify_bialgebra_laws,
        HopfAlgebra: verify_hopf_algebra_laws,
        Semibialgebra: verify_semibialgebra_laws,
        KleeneHopfBialgebra: verify_kleene_hopf_laws,
        NormedSpace: verify_normed_space_laws,
        InnerProductSpace: verify_inner_product_space_laws,
        Category: verify_category_laws,
        Groupoid: verify_path_groupoid_laws,
        Quiver: _verify_quiver_laws,
        GeometricVariety: verify_affine_variety_laws,
        JoinSemilattice: verify_join_semilattice_laws,
        MeetSemilattice: verify_meet_semilattice_laws,
        Lattice: verify_lattice_laws,
        BoundedLattice: verify_bounded_lattice_laws,
        ModularLattice: verify_modular_laws,
        DistributiveLattice: verify_distributive_laws,
        CompleteLattice: verify_complete_lattice_laws,
        BooleanAlgebra: verify_boolean_algebra_laws,
        HeytingAlgebra: verify_heyting_laws,
        MVAlgebra: verify_mv_algebra_laws,
        Ortholattice: verify_ortholattice_laws,
        OrthomodularLattice: verify_orthomodular_laws,
        ResiduatedLattice: verify_residuated_lattice_laws,
        Quantale: verify_quantale_laws,
        UnitalQuantale: verify_unital_quantale_laws,
        NonAssocQuantale: verify_non_assoc_quantale_laws,
        UnitalNonAssocQuantale: verify_unital_non_assoc_quantale_laws,
        JordanQuantale: verify_jordan_quantale_laws,
        AlternativeQuantale: verify_alternative_quantale_laws,
        FlexibleAlternativeQuantale: verify_flexible_alternative_quantale_laws,
        MoufangQuantale: verify_moufang_quantale_laws,
    }
)


@dataclass(frozen=True)
class StructureFixture:
    """Canonical test instance and sample carriers for verifying a registered structure."""

    instance: Any
    samples: tuple[Any, ...]
    scalars: Any | None = None
    scalar_samples: tuple[Any, ...] = ()
    ideal_samples: tuple[Any, ...] = ()
    objects: tuple[Any, ...] = ()


def _eq_with_structure(inst: Any, a: Any, b: Any, tol: float) -> bool:
    """Compare two carrier elements using inst.eq / inst.equiv when available, else semiring_elements_equal."""
    eq_fn = getattr(inst, 'eq', None) or getattr(inst, 'equiv', None)
    if callable(eq_fn):
        return bool(eq_fn(a, b))
    if type(inst).__name__ == 'VectorBundleSemiring':
        from algebrax.topology.k_theory import TopologicalKTheoryRing

        return TopologicalKTheoryRing(inst._edges)._bundles_equiv(a, b)
    return semiring_elements_equal(a, b, tol)


def _verify_eq_semiring_laws(inst: Any, samples: tuple[Any, ...], tol: float) -> dict[str, bool]:
    """Verify semiring axioms using structural `inst.eq` for quotient/isomorphism carriers."""
    elems = _require_samples(samples, min_count=1)
    eq = lambda x, y: _eq_with_structure(inst, x, y, tol)  # noqa: E731
    z, o = inst.zero, inst.one
    add_assoc = all(
        eq(inst.add(inst.add(a, b), c), inst.add(a, inst.add(b, c))) for a, b, c in itertools.product(elems, repeat=3)
    )
    add_comm = all(eq(inst.add(a, b), inst.add(b, a)) for a, b in itertools.product(elems, repeat=2))
    add_id = all(eq(inst.add(a, z), a) and eq(inst.add(z, a), a) for a in elems)
    mul_assoc = all(
        eq(inst.mul(inst.mul(a, b), c), inst.mul(a, inst.mul(b, c))) for a, b, c in itertools.product(elems, repeat=3)
    )
    mul_id = all(eq(inst.mul(a, o), a) and eq(inst.mul(o, a), a) for a in elems)
    left_dist = all(
        eq(inst.mul(a, inst.add(b, c)), inst.add(inst.mul(a, b), inst.mul(a, c)))
        for a, b, c in itertools.product(elems, repeat=3)
    )
    right_dist = all(
        eq(inst.mul(inst.add(a, b), c), inst.add(inst.mul(a, c), inst.mul(b, c)))
        for a, b, c in itertools.product(elems, repeat=3)
    )
    left_annihil = all(eq(inst.mul(z, a), z) for a in elems)
    right_annihil = all(eq(inst.mul(a, z), z) for a in elems)
    return {
        'add_associativity': add_assoc,
        'add_commutativity': add_comm,
        'add_identity': add_id,
        'mul_associativity': mul_assoc,
        'mul_identity': mul_id,
        'left_distributivity': left_dist,
        'right_distributivity': right_dist,
        'left_annihilation': left_annihil,
        'right_annihilation': right_annihil,
    }


def _verify_eq_ring_laws(inst: Any, samples: tuple[Any, ...], tol: float, *, commutative: bool) -> dict[str, bool]:
    """Verify ring / comm-ring axioms using structural `inst.eq` for quotient/isomorphism carriers."""
    elems = _require_samples(samples, min_count=1)
    eq = lambda x, y: _eq_with_structure(inst, x, y, tol)  # noqa: E731
    res = _verify_eq_semiring_laws(inst, tuple(elems), tol)
    res['add_inverse'] = all(
        eq(inst.add(a, inst.neg(a)), inst.zero) and eq(inst.add(inst.neg(a), a), inst.zero) for a in elems
    )
    if commutative:
        res['mul_commutativity'] = all(
            eq(inst.mul(a, b), inst.mul(b, a)) for a, b in itertools.product(elems, repeat=2)
        )
    return res


def _verify_law_lie(
    instance: Any,
    elems: tuple[Any, ...],
    scalars: Any | None,
    scalar_samples: Iterable[Any],
    tol: float,
    eq: Any,
) -> bool:
    scalar_tuple = tuple(scalar_samples)
    if scalars is not None and scalar_tuple:
        lie_res = verify_lie_algebra_laws(
            instance,
            scalars,
            scalar_tuple,
            elems,
            tol=tol,
            min_count=min(3, len(elems)),
        )
        return all(lie_res.values())
    zero = instance.zero
    return all(
        eq(
            instance.add(
                instance.add(
                    instance.bracket(a, instance.bracket(b, c)),
                    instance.bracket(b, instance.bracket(c, a)),
                ),
                instance.bracket(c, instance.bracket(a, b)),
            ),
            zero,
        )
        for a, b, c in itertools.product(elems, repeat=3)
    )


def _verify_law_orthomodular(instance: Any, elems: tuple[Any, ...], eq: Any) -> bool:
    ortho = instance.ortho
    join = instance.join
    meet = instance.meet
    involution_ok = all(eq(ortho(ortho(a)), a) for a in elems)
    antitone_ok = all(
        eq(join(ortho(b), ortho(a)), ortho(a)) for a, b in itertools.product(elems, repeat=2) if eq(join(a, b), b)
    )
    bounds_ok = True
    if hasattr(instance, 'bot') and hasattr(instance, 'top'):
        bot = instance.bot
        top = instance.top
        bounds_ok = all(eq(join(a, ortho(a)), top) and eq(meet(a, ortho(a)), bot) for a in elems)
    oml_ok = all(eq(join(a, meet(ortho(a), b)), b) for a, b in itertools.product(elems, repeat=2) if eq(join(a, b), b))
    return involution_ok and antitone_ok and bounds_ok and oml_ok


def _verify_law_total_inv(instance: Any, elems: tuple[Any, ...], eq: Any) -> bool:
    one = instance.one
    mul = instance.mul
    inv = instance.inv
    probe_elems = (instance.zero, *elems) if isinstance(instance, HasZero) else elems
    for a in probe_elems:
        try:
            a_inv = inv(a)
        except (ZeroDivisionError, ValueError):
            return False
        if not (eq(mul(a_inv, a), one) and eq(mul(a, a_inv), one)):
            return False
    return True


def _verify_single_law_witness(
    instance: Any,
    law: type[Any],
    elems: tuple[Any, ...],
    *,
    scalars: Any | None,
    scalar_samples: Iterable[Any],
    tol: float,
    eq: Any,
) -> tuple[str, bool] | None:
    if law is LawCommutative:
        return (
            'LawCommutative',
            all(eq(instance.mul(a, b), instance.mul(b, a)) for a, b in itertools.product(elems, repeat=2)),
        )
    if law is LawAssociative:
        return (
            'LawAssociative',
            all(
                eq(instance.mul(instance.mul(a, b), c), instance.mul(a, instance.mul(b, c)))
                for a, b, c in itertools.product(elems, repeat=3)
            ),
        )
    if law is LawAddAssociative:
        return (
            'LawAddAssociative',
            all(
                eq(instance.add(instance.add(a, b), c), instance.add(a, instance.add(b, c)))
                for a, b, c in itertools.product(elems, repeat=3)
            ),
        )
    if law is LawAddCommutative:
        return (
            'LawAddCommutative',
            all(eq(instance.add(a, b), instance.add(b, a)) for a, b in itertools.product(elems, repeat=2)),
        )
    if law is LawIdempotent:
        return 'LawIdempotent', all(eq(instance.add(a, a), a) for a in elems)
    if law is LawAnticommutative:
        zero = instance.zero
        ok = all(eq(instance.mul(a, a), zero) for a in elems) and all(
            eq(instance.mul(a, b), instance.neg(instance.mul(b, a))) for a, b in itertools.product(elems, repeat=2)
        )
        return 'LawAnticommutative', ok
    if law is LawJordan:
        return 'LawJordan', all(verify_jordan_laws(instance, elems, tol=tol, min_count=min(3, len(elems))).values())
    if law is LawAlternative:
        alt_res = verify_alternative_laws(instance, elems, tol=tol, min_count=min(2, len(elems)))
        return 'LawAlternative', alt_res['left_alternative'] and alt_res['right_alternative']
    if law is LawFlexible:
        return (
            'LawFlexible',
            all(
                eq(instance.mul(instance.mul(a, b), a), instance.mul(a, instance.mul(b, a)))
                for a, b in itertools.product(elems, repeat=2)
            ),
        )
    if law is LawMoufang:
        mul = instance.mul
        ok = all(
            eq(mul(a, mul(b, mul(a, c))), mul(mul(mul(a, b), a), c))
            and eq(mul(mul(mul(c, a), b), a), mul(c, mul(a, mul(b, a))))
            and eq(mul(mul(a, b), mul(c, a)), mul(mul(a, mul(b, c)), a))
            for a, b, c in itertools.product(elems, repeat=3)
        )
        return 'LawMoufang', ok
    if law is LawCocommutative:
        ok = all(
            eq(
                instance.coproduct(x),
                {(v, u): val for (u, v), val in instance.coproduct(x).items()},
            )
            for x in elems
        )
        return 'LawCocommutative', ok
    if law is LawMalcev:
        return 'LawMalcev', all(verify_malcev_laws(instance, elems, tol=tol, min_count=min(3, len(elems))).values())
    if law is LawLie:
        return 'LawLie', _verify_law_lie(instance, elems, scalars, scalar_samples, tol, eq)
    if law is LawModular:
        return 'LawModular', all(verify_modular_laws(instance, elems, tol=tol, min_count=min(3, len(elems))).values())
    if law is LawDistributive:
        return (
            'LawDistributive',
            all(verify_distributive_laws(instance, elems, tol=tol, min_count=min(3, len(elems))).values()),
        )
    if law is LawOrthomodular:
        return 'LawOrthomodular', _verify_law_orthomodular(instance, elems, eq)
    if law is LawComplete:
        return (
            'LawComplete',
            all(verify_complete_lattice_laws(instance, elems, tol=tol, min_count=min(1, len(elems))).values()),
        )
    if law is LawComplemented:
        bot = instance.bot
        top = instance.top
        join = instance.join
        meet = instance.meet
        comp = instance.complement
        return 'LawComplemented', all(eq(join(a, comp(a)), top) and eq(meet(a, comp(a)), bot) for a in elems)
    if law is LawTotalInv:
        return 'LawTotalInv', _verify_law_total_inv(instance, elems, eq)
    return None


def verify_law_witnesses(
    instance: Any,
    laws: Iterable[type[Any]],
    samples: Iterable[Any],
    *,
    scalars: Any | None = None,
    scalar_samples: Iterable[Any] = (),
    tol: float = 1e-7,
) -> dict[str, bool]:
    """Empirically verify every declared `Law*` witness protocol on `instance` over `samples`.

    Returns a dictionary mapping each law witness name to its boolean verification outcome.
    Raises `ValueError` if non-empty `laws` are requested over empty `samples`, or if any
    requested `Law*` protocol has no registered witness verifier.
    """
    law_list = tuple(laws)
    if not law_list:
        return {}
    elems = tuple(_require_samples(samples, min_count=1))
    scalar_tuple = tuple(scalar_samples)

    eq = lambda x, y: _eq_with_structure(instance, x, y, tol)  # noqa: E731
    results: dict[str, bool] = {}

    for law in law_list:
        outcome = _verify_single_law_witness(
            instance,
            law,
            elems,
            scalars=scalars,
            scalar_samples=scalar_tuple,
            tol=tol,
            eq=eq,
        )
        if outcome is None:
            raise ValueError(f'Unrecognized or unsupported Law* witness protocol: {law!r}')
        name, passed = outcome
        results[name] = passed

    return results


def _lie_fixture(alg: Any) -> StructureFixture:
    """Build a compact canonical fixture for any LieAlgebra instance using integer basis indices."""
    dim = alg.dim
    if dim >= 3:
        samples: tuple[dict[int, float], ...] = (
            {},
            {0: 1.0},
            {1: 1.0},
            {0: 1.0, 2: -0.5},
        )
    elif dim == 2:
        samples = ({}, {0: 1.0}, {1: 1.0}, {0: 1.0, 1: -1.0})
    elif dim == 1:
        samples = ({}, {0: 1.0}, {0: -2.0})
    else:
        samples = ({},)
    return StructureFixture(
        instance=alg,
        samples=samples,
        scalars=StandardField(float),
        scalar_samples=(0.0, 1.0, -2.0, 0.5),
    )


def _group_fixture(grp: Any) -> StructureFixture:
    """Build a bounded fixture from a FiniteGroup's elements (up to 6 elements for fast O(n^3) tests)."""
    elems = tuple(grp.elements[:6])
    return StructureFixture(instance=grp, samples=elems)


def _zero_adjoined_group_fixture(zgrp: Any) -> StructureFixture:
    """Build a bounded fixture containing the adjoined zero and up to 5 base group elements."""
    elems = (zgrp.zero, *zgrp.base_group.elements[:5])
    return StructureFixture(instance=zgrp, samples=elems)


def _variety_fixture(var: Any, points: tuple[tuple[Any, ...], ...] = ()) -> StructureFixture:
    """Build an AffineVariety fixture with explicit points when known."""
    return StructureFixture(instance=var, samples=points)


def _norm_int_pair(p: tuple[int, int]) -> tuple[int, int]:
    a, b = p
    return (a - b, 0) if a >= b else (0, b - a)


def _make_mobius_bundle() -> Any:
    from algebrax.topology.bundle import DiscreteOrthogonalConnection

    mobius = DiscreteOrthogonalConnection(1)
    mobius.set_transport(0, 1, {0: {0: 1.0}})
    mobius.set_transport(1, 2, {0: {0: 1.0}})
    mobius.set_transport(2, 0, {0: {0: -1.0}})
    return mobius


def _vb_fixture() -> StructureFixture:
    from algebrax.topology.k_theory import VectorBundleSemiring

    edges = [(0, 1), (1, 2), (2, 0)]
    vb = VectorBundleSemiring(edges)
    mobius = _make_mobius_bundle()
    return StructureFixture(instance=vb, samples=(vb.zero, vb.one, mobius))


def _kt_fixture() -> StructureFixture:
    from algebrax.topology.k_theory import TopologicalKTheoryRing

    edges = [(0, 1), (1, 2), (2, 0)]
    kt = TopologicalKTheoryRing(edges)
    mobius = _make_mobius_bundle()
    return StructureFixture(instance=kt, samples=(kt.zero, kt.one, (mobius, None)))


def _cochain_fixture() -> StructureFixture:
    from algebrax.topology.cohomology import Cochain, CochainAlgebra
    from algebrax.topology.homology import SimplicialComplex

    sc = SimplicialComplex([(0, 1), (1, 2), (0, 2)])
    ring = StandardField(float)
    ca = CochainAlgebra(sc, ring)
    c0 = Cochain({(0,): 1.0, (1,): 2.0}, degree=0, ring=ring)
    c1 = Cochain({(0, 1): 1.5, (1, 2): -0.5}, degree=1, ring=ring)
    return StructureFixture(
        instance=ca,
        samples=(ca.zero, ca.one, c0, c1),
        scalars=ring,
        scalar_samples=(0.0, 1.0, -2.0, 0.5),
    )


def _matrix_cat_fixture() -> StructureFixture:
    from algebrax.category.matrix import MatrixCategory
    from algebrax.semiring.arithmetic import StandardSemiring

    mc = MatrixCategory(StandardSemiring(float))
    objs = ((0, 1), (0, 1))
    m1 = {0: {0: 1.0, 1: 2.0}, 1: {1: 1.0}}
    m2 = {0: {0: 2.0}, 1: {0: -1.0, 1: 3.0}}
    m3 = {0: {1: 0.5}, 1: {0: 1.0, 1: 2.0}}
    return StructureFixture(instance=mc, samples=(m1, m2, m3), objects=objs)


def _lawvere_fixture() -> StructureFixture:
    from algebrax.category.enriched import LawvereMetricCategory

    lmc = LawvereMetricCategory({0: {1: 2.0}, 1: {0: 3.0}})
    objs = ((0, 1),)
    m1 = {0: {0: 0.0, 1: 2.0}, 1: {1: 0.0}}
    m2 = {0: {0: 0.0, 1: 1.0}, 1: {0: 3.0, 1: 0.0}}
    m3 = {0: {0: 0.0}, 1: {0: 2.0, 1: 0.0}}
    return StructureFixture(instance=lmc, samples=(m1, m2, m3), objects=objs)


def _cell_poset_fixture() -> StructureFixture:
    from algebrax.category.poset import Cell, CellPosetCategory, FaceInclusion

    v0 = Cell(dimension=0, id=(0,))
    v1 = Cell(dimension=0, id=(1,))
    e01 = Cell(dimension=1, id=(0, 1))
    f012 = Cell(dimension=2, id=(0, 1, 2))
    cat = CellPosetCategory(
        cells=(v0, v1, e01, f012),
        faces=((v0, e01), (v1, e01), (e01, f012)),
    )
    m_id = FaceInclusion(v0, v0)
    m1 = FaceInclusion(v0, e01)
    m2 = FaceInclusion(e01, f012)
    m3 = FaceInclusion(f012, f012)
    return StructureFixture(instance=cat, samples=(m_id, m1, m2, m3), objects=(v0, v1, e01, f012))


def _finset_fixture() -> StructureFixture:
    from algebrax.category.ccc import FiniteSetCCC

    ccc = FiniteSetCCC()
    a = frozenset({0, 1})
    b = frozenset({'x', 'y'})
    f = (a, b, {0: 'x', 1: 'y'})
    g = (b, a, {'x': 1, 'y': 0})
    h = (a, a, {0: 1, 1: 0})
    return StructureFixture(instance=ccc, samples=(f, g, h), objects=(a, b))


def _opp_cat_fixture() -> StructureFixture:
    from algebrax.category.core import OppositeCategory
    from algebrax.category.poset import Cell, CellPosetCategory, FaceInclusion

    v0 = Cell(dimension=0, id=(0,))
    e01 = Cell(dimension=1, id=(0, 1))
    f012 = Cell(dimension=2, id=(0, 1, 2))
    base = CellPosetCategory(cells=(v0, e01, f012), faces=((v0, e01), (e01, f012)))
    opp = OppositeCategory(base)
    m1 = FaceInclusion(f012, f012)
    m2 = FaceInclusion(e01, f012)
    m3 = FaceInclusion(v0, e01)
    return StructureFixture(instance=opp, samples=(m1, m2, m3), objects=(v0, e01, f012))


def _path_groupoid_fixture() -> StructureFixture:
    from algebrax.topology.groupoid import SimplicialPathGroupoid

    pg = SimplicialPathGroupoid(
        vertices=(0, 1, 2),
        edges=((0, 1), (1, 2), (0, 2)),
        triangles=((0, 1, 2),),
    )
    return StructureFixture(instance=pg, samples=((0,), (0, 1), (1, 2), (0, 1, 2)), objects=(0, 1, 2))


def _affine_variety_fixture() -> StructureFixture:
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.affine import AffineVariety

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=2)
    x, y = ring.gen(0), ring.gen(1)
    v = AffineVariety(ring, [ring.sub(ring.mul(x, x), y)])
    pts = ((Fraction(0), Fraction(0)), (Fraction(2), Fraction(4)), (Fraction(-1), Fraction(1)))
    return _variety_fixture(v, pts)


def _boolean_variety_fixture() -> StructureFixture:
    from algebrax.algebra._field import ModularField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.finite import boolean_variety

    ring = MultivariatePolynomialAlgebra(ModularField(2), n_vars=2)
    x0, x1 = ring.gen(0), ring.gen(1)
    v = boolean_variety(2, [ring.add(x0, x1)])
    return _variety_fixture(v, ((0, 0), (1, 1)))


def _syzygy_variety_fixture() -> StructureFixture:
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.morphism import syzygy_variety

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=1)
    t = ring.gen(0)
    v = syzygy_variety(ring, [ring.mul(t, t), ring.mul(ring.mul(t, t), t)])
    return _variety_fixture(v, ((Fraction(0), Fraction(0)), (Fraction(1), Fraction(1)), (Fraction(4), Fraction(8))))


def _plucker_fixture() -> StructureFixture:
    from algebrax.variety.morphism import plucker_grassmannian_variety

    v = plucker_grassmannian_variety(StandardField(Fraction), 2, 4)
    pt = (Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0), Fraction(0))
    return _variety_fixture(v, (pt,))


def _coord_hopf_fixture() -> StructureFixture:
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.affine import AffineVariety
    from algebrax.variety.morphism import CoordinateHopfAlgebra

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=4)
    a, b, c, d = (ring.gen(i) for i in range(4))
    det_minus_one = ring.sub(ring.sub(ring.mul(a, d), ring.mul(b, c)), ring.one)
    sl2_var = AffineVariety(ring, [det_minus_one])
    hopf = CoordinateHopfAlgebra(2, sl2_var)
    return StructureFixture(instance=hopf, samples=(ring.one, a, b, ring.add(a, d)))


def _mpoly_fixture() -> StructureFixture:
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra

    f = StandardField(Fraction)
    mp = MultivariatePolynomialAlgebra(f, n_vars=2)
    x, y = mp.gen(0), mp.gen(1)
    return StructureFixture(
        instance=mp,
        samples=(mp.zero, mp.one, x, mp.add(x, y)),
        scalars=f,
        scalar_samples=(Fraction(0), Fraction(1), Fraction(-2), Fraction(1, 3)),
    )


def _path_alg_fixture() -> StructureFixture:
    from algebrax.rep.quiver import PathAlgebra, dynkin_quiver

    f = StandardField(float)
    pa = PathAlgebra(dynkin_quiver('A', 2), f)
    e0 = {(0, ()): 1.0}
    e1 = {(1, ()): 1.0}
    p01 = {(0, ('e0',)): 1.0}
    return StructureFixture(
        instance=pa,
        samples=(pa.zero, pa.one, e0, p01, pa.add(e1, p01)),
        scalars=f,
        scalar_samples=(0.0, 1.0, -2.0, 0.5),
    )


def _hecke_fixture() -> StructureFixture:
    from algebrax.lie.langlands import IwahoriHeckeAlgebra
    from algebrax.lie.roots import RootSystem

    rs = RootSystem.from_dynkin('A', 2)
    hk = IwahoriHeckeAlgebra(rs, q=2.0)
    return StructureFixture(
        instance=hk,
        samples=(hk.zero, hk.one, hk.generator(0), hk.generator(1)),
        scalars=StandardField(float),
        scalar_samples=(0.0, 1.0, -1.5, 2.0),
    )


def _quantum_sl2_fixture() -> StructureFixture:
    from algebrax.rep.quantum import QuantumSL2

    uq = QuantumSL2(1.25)
    return StructureFixture(
        instance=uq,
        samples=(uq.zero, uq.one, uq.E, uq.K, uq.F),
        scalars=StandardField(complex),
        scalar_samples=(0.0 + 0j, 1.0 + 0j, 0.5 - 0.5j),
    )


def _group_hopf_fixture() -> StructureFixture:
    from algebrax.algebra._hopf import GroupHopfAlgebra
    from algebrax.group.canonical import cyclic_group

    gh = GroupHopfAlgebra(cyclic_group(3))
    return StructureFixture(
        instance=gh,
        samples=({}, {0: 1.0}, {1: 1.0}, {0: 0.5, 2: -1.0}),
        scalars=StandardField(float),
        scalar_samples=(0.0, 1.0, -2.0, 0.5),
    )


def _rel_action_fixture() -> StructureFixture:
    from algebrax.algebra._action import RelationActionAlgebra

    ra = RelationActionAlgebra((0, 1))
    return StructureFixture(
        instance=ra,
        samples=(ra.zero, ra.one, frozenset({(0, 1)}), frozenset({(0, 1), (1, 0)})),
    )


def _quot_alg_fixture() -> StructureFixture:
    from algebrax.algebra._ideals import PolynomialTruncationIdeal
    from algebrax.algebra._polynomial import PolynomialAlgebra
    from algebrax.algebra._quotient import QuotientAlgebra

    f = StandardField(float)
    qa = QuotientAlgebra(PolynomialAlgebra(f), PolynomialTruncationIdeal(3))
    return StructureFixture(
        instance=qa,
        samples=({}, {0: 1.0}, {1: 2.0}, {0: 1.0, 1: -1.0, 2: 0.5}),
        scalars=f,
        scalar_samples=(0.0, 1.0, -2.0, 0.5),
    )


def _tropical_poly_fixture() -> StructureFixture:
    from algebrax.variety.tropical import TropicalPolynomialAlgebra

    alg = TropicalPolynomialAlgebra(n_vars=2)
    return StructureFixture(
        instance=alg,
        samples=(
            alg.zero,
            alg.one,
            alg.gen(0),
            alg.add(alg.gen(0), alg.gen(1)),
            {(0, 0): 1.0, (1, 0): 0.0, (0, 1): 2.0},
        ),
    )


def _tropical_hypersurface_fixture() -> StructureFixture:
    from algebrax.variety.tropical import TropicalHypersurface

    conic = {(2, 0): 1.0, (1, 1): 0.0, (0, 2): 1.0, (1, 0): 0.0, (0, 1): 0.0, (0, 0): 1.0}
    hyp = TropicalHypersurface(conic, n_vars=2)
    return StructureFixture(
        instance=hyp,
        samples=((0.0, 0.0), (-1.0, 0.0), (0.0, -1.0), (1.0, 1.0)),
    )


def _lattice_fixture(lat: Any) -> StructureFixture:
    """Build a bounded fixture from a FiniteLattice's elements (up to 6, always retaining bot and top)."""
    all_elems = lat.elements
    if len(all_elems) <= 6:
        return StructureFixture(instance=lat, samples=all_elems)
    bot = lat.bot
    top = lat.top
    mid = [e for e in all_elems if e != bot and e != top][:4]
    return StructureFixture(instance=lat, samples=(bot, *mid, top))


def _finite_unital_quantale_fixture() -> StructureFixture:
    from algebrax.lattice._logic import rl6_n5_plus_1
    from algebrax.lattice._quantale import FiniteUnitalQuantale

    rl = rl6_n5_plus_1()
    mul_table = {(a, b): rl.mul(a, b) for a in rl for b in rl}
    q = FiniteUnitalQuantale(rl.lattice, mul_table, rl.one)
    return StructureFixture(instance=q, samples=q.elements)


def _finite_unital_non_assoc_quantale_fixture() -> StructureFixture:
    from algebrax.lattice._quantale import FiniteUnitalNonAssocQuantale, j4_jordan_quantale

    j4 = j4_jordan_quantale()
    q = FiniteUnitalNonAssocQuantale(j4.lattice, {(a, b): j4.mul(a, b) for a in j4 for b in j4}, j4.one)
    return StructureFixture(instance=q, samples=q.elements)


def _tropical_jordan_quantale_fixture() -> StructureFixture:
    from algebrax.lattice._quantale import TropicalMatrixJordanQuantale

    q = TropicalMatrixJordanQuantale(dim=2)
    return StructureFixture(
        instance=q,
        samples=(
            q.zero,
            q.one,
            {0: {1: 1.0}, 1: {0: 2.0}},
            {0: {0: 1.0, 1: 3.0}, 1: {1: 2.0}},
        ),
    )


def _shuffle_bialgebra_fixture() -> StructureFixture:
    from algebrax.algebra._hopf import ShuffleDeconcatBialgebra

    b = ShuffleDeconcatBialgebra(max_conv_depth=1)
    return StructureFixture(
        instance=b,
        samples=(b.zero, b.one, frozenset({'a'}), frozenset({'ab'}), frozenset({'abc'})),
    )


def _concat_bialgebra_fixture() -> StructureFixture:
    from algebrax.algebra._hopf import ConcatUnshuffleBialgebra

    b = ConcatUnshuffleBialgebra(max_conv_depth=1)
    return StructureFixture(
        instance=b,
        samples=(b.zero, b.one, frozenset({'a'}), frozenset({'ab'}), frozenset({'abc'})),
    )


def _matrix_bialgebra_fixture() -> StructureFixture:
    from algebrax.algebra._hopf import NonCommMatrixBialgebra

    b = NonCommMatrixBialgebra(dim=2, max_conv_depth=3)
    return StructureFixture(
        instance=b,
        samples=(b.zero, b.one, b.basis_edge(0, 1), b.basis_edge(1, 0)),
    )


@cache
def _fixture_builders() -> Mapping[str, Callable[[], StructureFixture]]:
    """Return canonical fixture builders keyed by `algebrax.registry` entry key."""
    from algebrax.algebra._dual import DualNumberAlgebra
    from algebrax.algebra._field import GaloisField, ModularField
    from algebrax.algebra._grothendieck import CommGrothendieckRing, GrothendieckGroup, GrothendieckRing
    from algebrax.algebra._hopf import DividedPowerCoalgebra
    from algebrax.algebra._ideals import IntegerModuloIdeal, PolynomialTruncationIdeal
    from algebrax.algebra._monoid_algebra import (
        CommMonoidAlgebra,
        MonoidAlgebra,
        MonoidAlgebraSemiring,
        QuotientMonoidAlgebra,
        QuotientMonoidAlgebraSemiring,
    )
    from algebrax.algebra._non_assoc import (
        ImaginaryOctonionMalcevAlgebra,
        OctonionAlgebra,
        SymmetricMatrixJordanAlgebra,
    )
    from algebrax.algebra._padic import PAdicField
    from algebrax.algebra._polynomial import CommPolynomialAlgebra, PolynomialAlgebra
    from algebrax.algebra._quotient import CommQuotientRing, QuotientRing, QuotientSemiring
    from algebrax.analysis.normed import EuclideanSpace
    from algebrax.clifford import CliffordAlgebra, GeneralizedCliffordAlgebra, QuantumCliffordAlgebra
    from algebrax.group.canonical import (
        alternating_group,
        cyclic_group,
        dihedral_group,
        direct_product,
        quaternion_group,
        symmetric_group,
    )
    from algebrax.group.pointed import ZeroAdjoinedCommGroup, ZeroAdjoinedGroup
    from algebrax.lattice._families import (
        chain_lattice,
        diamond_m3,
        divisor_lattice,
        partition_lattice,
        pentagon_n5,
        power_set_lattice,
        subgroup_lattice,
        subspace_lattice_fq,
    )
    from algebrax.lattice._logic import (
        LukasiewiczMVAlgebra,
        alexandroff_locale,
        benzene_o6,
        chinese_lantern_mo,
        heyting_chain,
        rl6_n5_plus_1,
    )
    from algebrax.lattice._poset import FinitePoset
    from algebrax.lattice._quantale import (
        a5_alternative_non_flexible,
        d3_non_inner_drift,
        dk4_unital_drift_kleene,
        e5_exceptional_jordan_quantale,
        f5_flexible_non_moufang,
        j4_jordan_quantale,
        m7_moufang_quantale,
    )
    from algebrax.lie.classical import clifford_lie_algebra, se_n, sl_n, so_n, sp_n, su_n, u_n
    from algebrax.lie.exceptional import e6, e7, e8, f4, g2
    from algebrax.lie.roots import chevalley_lie_algebra
    from algebrax.rep.quiver import cycle_quiver, dynkin_quiver, kronecker_quiver
    from algebrax.semiring.algebraic import (
        BinomialConvolutionSemiring,
        KnotSemiring,
        MultivariateBinomialConvolutionSemiring,
        ProvenanceSemiring,
    )
    from algebrax.semiring.arithmetic import ModularSemiring, StandardSemiring
    from algebrax.semiring.logic import BooleanSemiring, DigitalSemiring, LukasiewiczSemiring
    from algebrax.semiring.optimization import (
        ArcticSemiring,
        BottleneckSemiring,
        MinTimesSemiring,
        ReliabilitySemiring,
        TropicalSemiring,
        ViterbiSemiring,
    )
    from algebrax.semiring.statistical import (
        BivariateVarianceSemiring,
        ExpectationSemiring,
        KurtosisSemiring,
        LogSemiring,
        MultivariateMomentSemiring,
        SkewnessSemiring,
        StatisticalMomentSemiring,
        VarianceSemiring,
    )
    from algebrax.semiring.structures import KCollapsedSemiring, StringSemiring
    from algebrax.topology.coalgebra import SimplicialChainCoalgebra

    builders: dict[str, Callable[[], StructureFixture]] = {
        # 1. Canonical 33 Semirings
        'Standard': lambda: StructureFixture(StandardSemiring[float](), (0.0, 1.0, 2.5, -3.0, 0.5)),
        'Modular': lambda: StructureFixture(ModularSemiring(5), (0, 1, 2, 3, 4)),
        'Tropical': lambda: StructureFixture(TropicalSemiring(), (float('inf'), 0.0, 1.5, 4.0, 10.0)),
        'Arctic': lambda: StructureFixture(ArcticSemiring(), (float('-inf'), 0.0, 2.0, 5.5, 12.0)),
        'Viterbi': lambda: StructureFixture(ViterbiSemiring(), (0.0, 1.0, 0.5, 0.8, 0.2)),
        'Reliability': lambda: StructureFixture(ReliabilitySemiring(), (0.0, 1.0, 0.5, 0.8, 0.2)),
        'Bottleneck': lambda: StructureFixture(BottleneckSemiring(), (float('-inf'), float('inf'), 0.0, 3.5, 10.0)),
        'MinTimes': lambda: StructureFixture(MinTimesSemiring(), (float('inf'), 1.0, 0.5, 2.0, 3.0)),
        'Boolean': lambda: StructureFixture(BooleanSemiring(), (False, True)),
        'Lukasiewicz': lambda: StructureFixture(LukasiewiczSemiring(), (0.0, 1.0, 0.3, 0.7, 0.5)),
        'Log': lambda: StructureFixture(LogSemiring(), (float('-inf'), 0.0, -1.2, -0.5, -3.0)),
        'Expectation': lambda: StructureFixture(
            ExpectationSemiring(),
            ((0.0, 0.0), (1.0, 0.0), (0.5, 1.5), (0.8, 2.0)),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'Variance': lambda: StructureFixture(
            VarianceSemiring(),
            ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.5, 1.0, 2.0), (0.8, 0.5, 1.5)),
        ),
        'BivariateVariance': lambda: StructureFixture(
            BivariateVarianceSemiring(),
            ((0.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (0.5, 1.0, 1.0, 2.0)),
        ),
        'Skewness': lambda: StructureFixture(
            SkewnessSemiring(),
            ((0.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (0.5, 1.0, 2.0, 3.0), (0.8, 0.5, 1.5, 2.5)),
        ),
        'Kurtosis': lambda: StructureFixture(
            KurtosisSemiring(),
            ((0.0, 0.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0, 0.0), (0.5, 1.0, 2.0, 3.0, 4.0)),
        ),
        'StatisticalMoment': lambda: StructureFixture(
            StatisticalMomentSemiring(order=2),
            ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.5, 1.0, 2.0), (0.8, 0.5, 1.5)),
        ),
        'BinomialConvolution': lambda: StructureFixture(
            BinomialConvolutionSemiring(order=2),
            ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.5, 1.0, 2.0), (0.8, 0.5, 1.5)),
        ),
        'MultivariateBinomialConvolution': lambda: StructureFixture(
            MultivariateBinomialConvolutionSemiring(num_vars=2, order=2),
            ({}, {(0, 0): 1.0}, {(1, 0): 0.5, (0, 1): 1.0}, {(0, 0): 0.5, (1, 1): 0.2}),
        ),
        'MultivariateMoment': lambda: StructureFixture(
            MultivariateMomentSemiring(num_vars=2, order=2),
            ({}, {(0, 0): 1.0}, {(1, 0): 0.5, (0, 1): 1.0}, {(0, 0): 0.5, (1, 1): 0.2}),
        ),
        'DualNumber': lambda: StructureFixture(
            DualNumberAlgebra(),
            ((0.0, 0.0), (0.5, 1.0), (1.0, 0.0), (2.0, 1.0), (3.5, 0.5)),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'String': lambda: StructureFixture(StringSemiring(), (set(), {''}, {'a'}, {'b'}, {'a', 'b'})),
        'KCollapsed': lambda: StructureFixture(KCollapsedSemiring(k=5), (0, 1, 2, 5)),
        'Digital': lambda: StructureFixture(DigitalSemiring(), (0, float('inf'), 12, 34, 105)),
        'MonoidAlgebraSemiring': lambda: StructureFixture(
            MonoidAlgebraSemiring(StandardSemiring[int]()), ({}, {0: 1}, {0: 2, 1: 3}, {1: 4})
        ),
        'Knot': lambda: StructureFixture(KnotSemiring(), ({}, {'U': 1}, {'3_1': 2}, {'U': 1, '3_1': 1})),
        'Polynomial': lambda: StructureFixture(
            PolynomialAlgebra(StandardField(int)),
            ({}, {0: 1}, {0: 2, 1: 3, 2: 1}),
            scalars=StandardField(int),
            scalar_samples=(0, 1, -2, 3),
        ),
        'Provenance': lambda: StructureFixture(ProvenanceSemiring(), ({}, {(): 1}, {('x',): 2}, {('x', 'y'): 1})),
        'QuotientMonoidAlgebraSemiring': lambda: StructureFixture(
            QuotientMonoidAlgebraSemiring(StandardSemiring[int]()), ({}, {0: 1}, {1: 2})
        ),
        'Clifford': lambda: StructureFixture(
            CliffordAlgebra(3, 0, 0),
            ({}, {(): 1.0}, {(1,): 2.0}, {(1, 2): 3.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'GaloisField': lambda: StructureFixture(
            GaloisField(2),
            ({}, {0: 1}, {0: 1, 1: 1}),
            scalars=ModularField(2),
            scalar_samples=(0, 1),
        ),
        'GeneralizedClifford': lambda: StructureFixture(
            GeneralizedCliffordAlgebra(n_order=3, num_generators=2),
            ({}, {(0, 0): 1.0 + 0j}, {(1, 0): 1.0 + 0j}, {(0, 1): 2.0 + 0j}, {(1, 1): 1.0 + 0.5j}),
            scalars=StandardField(complex),
            scalar_samples=(0.0 + 0j, 1.0 + 0j, 0.5 - 0.5j),
        ),
        'QuantumClifford': lambda: StructureFixture(
            QuantumCliffordAlgebra(q=0.5, num_generators=2, signatures=(0.0, 0.0)),
            ({}, {(0, 0): 1.0 + 0j}, {(1, 0): 1.0 + 0j}, {(0, 1): 2.0 + 0j}, {(1, 1): 1.0 + 0.5j}),
            scalars=StandardField(complex),
            scalar_samples=(0.0 + 0j, 1.0 + 0j, 0.5 - 0.5j),
        ),
        # 2. Additional Semirings & Action Algebras
        'QuotientSemiring': lambda: StructureFixture(
            QuotientSemiring(StandardSemiring(int), IntegerModuloIdeal(6)), (0, 1, 2, 3, 5)
        ),
        'RelationActionAlgebra': _rel_action_fixture,
        'VectorBundleSemiring': _vb_fixture,
        # 3. Rings & Associative Algebras
        'MonoidAlgebra': lambda: StructureFixture(
            MonoidAlgebra(StandardField(float)),
            ({}, {0: 1.0}, {1: 2.0}, {0: 1.0, 1: -1.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'CommMonoidAlgebra': lambda: StructureFixture(
            CommMonoidAlgebra(StandardField(float)),
            ({}, {0: 1.0}, {1: 2.0}, {0: 1.0, 1: -1.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'CommPolynomialAlgebra': lambda: StructureFixture(
            CommPolynomialAlgebra(StandardField(Fraction)),
            ({}, {0: Fraction(1)}, {1: Fraction(2)}, {0: Fraction(1), 1: Fraction(-1), 2: Fraction(3, 2)}),
            scalars=StandardField(Fraction),
            scalar_samples=(Fraction(0), Fraction(1), Fraction(-2), Fraction(1, 2)),
        ),
        'QuotientMonoidAlgebra': lambda: StructureFixture(
            QuotientMonoidAlgebra(StandardField(float), ideal=PolynomialTruncationIdeal(3)),
            ({}, {0: 1.0}, {1: 2.0}, {0: 1.0, 2: -0.5}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'MultivariatePolynomialAlgebra': _mpoly_fixture,
        'QuotientRing': lambda: StructureFixture(
            QuotientRing(StandardField(int), IntegerModuloIdeal(6)), (0, 1, 2, 3, 5)
        ),
        'CommQuotientRing': lambda: StructureFixture(
            CommQuotientRing(StandardField(int), IntegerModuloIdeal(6)), (0, 1, 2, 3, 5)
        ),
        'QuotientAlgebra': _quot_alg_fixture,
        'GrothendieckRing': lambda: StructureFixture(
            GrothendieckRing(StandardSemiring(int), normalize_fn=_norm_int_pair),
            ((0, 0), (1, 0), (2, 0), (0, 3)),
        ),
        'CommGrothendieckRing': lambda: StructureFixture(
            CommGrothendieckRing(StandardSemiring(int), normalize_fn=_norm_int_pair),
            ((0, 0), (1, 0), (2, 0), (0, 3)),
        ),
        'PathAlgebra': _path_alg_fixture,
        'IwahoriHeckeAlgebra': _hecke_fixture,
        'CochainAlgebra': _cochain_fixture,
        'TopologicalKTheoryRing': _kt_fixture,
        # 4. Fields
        'StandardField': lambda: StructureFixture(
            StandardField(Fraction), (Fraction(0), Fraction(1), Fraction(2, 3), Fraction(-3, 5))
        ),
        'ModularField': lambda: StructureFixture(ModularField(7), (0, 1, 2, 3, 5)),
        'PAdicField': lambda: StructureFixture(
            PAdicField(5, precision=8),
            (
                PAdicField(5, precision=8).from_int(0),
                PAdicField(5, precision=8).from_int(1),
                PAdicField(5, precision=8).from_int(3),
                PAdicField(5, precision=8).from_int(7),
            ),
        ),
        # 5. Groups
        'FiniteGroup': lambda: _group_fixture(dihedral_group(3)),
        'FiniteCommGroup': lambda: _group_fixture(cyclic_group(4)),
        'ZeroAdjoinedGroup': lambda: _zero_adjoined_group_fixture(ZeroAdjoinedGroup(dihedral_group(3))),
        'ZeroAdjoinedCommGroup': lambda: _zero_adjoined_group_fixture(ZeroAdjoinedCommGroup(cyclic_group(4))),
        'GrothendieckGroup': lambda: StructureFixture(
            GrothendieckGroup(StandardSemiring(int), normalize_fn=_norm_int_pair),
            ((0, 0), (1, 0), (3, 0), (0, 2)),
        ),
        'cyclic_group': lambda: _group_fixture(cyclic_group(4)),
        'dihedral_group': lambda: _group_fixture(dihedral_group(3)),
        'quaternion_group': lambda: _group_fixture(quaternion_group()),
        'symmetric_group': lambda: _group_fixture(symmetric_group(3)),
        'alternating_group': lambda: _group_fixture(alternating_group(4)),
        'direct_product': lambda: _group_fixture(direct_product(cyclic_group(2), cyclic_group(3))),
        # 6. Lie Algebras
        'LieAlgebra': lambda: _lie_fixture(so_n(3)),
        'so_n': lambda: _lie_fixture(so_n(3)),
        'su_n': lambda: _lie_fixture(su_n(2)),
        'u_n': lambda: _lie_fixture(u_n(2)),
        'sp_n': lambda: _lie_fixture(sp_n(1)),
        'sl_n': lambda: _lie_fixture(sl_n(2)),
        'se_n': lambda: _lie_fixture(se_n(2)),
        'clifford_lie_algebra': lambda: _lie_fixture(clifford_lie_algebra(3)),
        'g2': lambda: _lie_fixture(g2()),
        'f4': lambda: _lie_fixture(f4()),
        'e6': lambda: _lie_fixture(e6()),
        'e7': lambda: _lie_fixture(e7()),
        'e8': lambda: _lie_fixture(e8()),
        'chevalley_lie_algebra': lambda: _lie_fixture(chevalley_lie_algebra('A', 2)),
        # 7. Non-Associative Algebras
        'SymmetricMatrixJordanAlgebra': lambda: StructureFixture(
            SymmetricMatrixJordanAlgebra(),
            (
                {},
                {0: {0: 1.0}, 1: {1: 1.0}},
                {0: {0: 2.0, 1: 1.0}, 1: {0: 1.0, 1: -1.0}},
                {0: {0: -0.5, 1: 2.0}, 1: {0: 2.0, 1: 3.0}},
            ),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'OctonionAlgebra': lambda: StructureFixture(
            OctonionAlgebra(),
            ({}, {0: 1.0}, {1: 1.0, 2: -0.5}, {3: 1.0, 5: 2.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'ImaginaryOctonionMalcevAlgebra': lambda: StructureFixture(
            ImaginaryOctonionMalcevAlgebra(),
            ({}, {1: 1.0}, {2: 1.0, 4: -0.5}, {3: 1.0, 6: 2.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        # 8. Coalgebras & Hopf Algebras
        'DividedPowerCoalgebra': lambda: StructureFixture(
            DividedPowerCoalgebra(),
            ({}, {0: 1.0}, {1: 2.0}, {2: 1.5, 0: -0.5}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'SimplicialChainCoalgebra': lambda: StructureFixture(
            SimplicialChainCoalgebra(),
            ({}, {(0,): 1.0}, {(0, 1): 1.5}, {(0, 1, 2): 2.0}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        'GroupHopfAlgebra': _group_hopf_fixture,
        'QuantumSL2': _quantum_sl2_fixture,
        'CoordinateHopfAlgebra': _coord_hopf_fixture,
        # 9. Normed / Inner Product Spaces
        'EuclideanSpace': lambda: StructureFixture(
            EuclideanSpace(),
            ({}, {0: 1.0, 1: 2.0}, {0: -1.0, 2: 3.0}, {1: 0.5, 2: -1.5}),
            scalars=StandardField(float),
            scalar_samples=(0.0, 1.0, -2.0, 0.5),
        ),
        # 10. Categories, Groupoids & Quivers
        'MatrixCategory': _matrix_cat_fixture,
        'LawvereMetricCategory': _lawvere_fixture,
        'CellPosetCategory': _cell_poset_fixture,
        'FiniteSetCCC': _finset_fixture,
        'OppositeCategory': _opp_cat_fixture,
        'SimplicialPathGroupoid': _path_groupoid_fixture,
        'FiniteQuiver': lambda: StructureFixture(dynkin_quiver('A', 3), ()),
        'dynkin_quiver': lambda: StructureFixture(dynkin_quiver('A', 3), ()),
        'kronecker_quiver': lambda: StructureFixture(kronecker_quiver(2), ()),
        'cycle_quiver': lambda: StructureFixture(cycle_quiver(3), ()),
        # 11. Algebraic & Tropical Varieties
        'AffineVariety': _affine_variety_fixture,
        'boolean_variety': _boolean_variety_fixture,
        'syzygy_variety': _syzygy_variety_fixture,
        'plucker_grassmannian_variety': _plucker_fixture,
        'TropicalPolynomialAlgebra': _tropical_poly_fixture,
        'TropicalHypersurface': _tropical_hypersurface_fixture,
        # 12. Lattices & Order Theory
        'FiniteLattice': lambda: _lattice_fixture(diamond_m3()),
        'diamond_m3': lambda: _lattice_fixture(diamond_m3()),
        'pentagon_n5': lambda: _lattice_fixture(pentagon_n5()),
        'chain_lattice': lambda: _lattice_fixture(chain_lattice(4)),
        'divisor_lattice': lambda: _lattice_fixture(divisor_lattice(12)),
        'power_set_lattice': lambda: _lattice_fixture(power_set_lattice((0, 1))),
        'partition_lattice': lambda: _lattice_fixture(partition_lattice(3)),
        'subgroup_lattice': lambda: _lattice_fixture(subgroup_lattice(symmetric_group(3))),
        'subspace_lattice_fq': lambda: _lattice_fixture(subspace_lattice_fq(2, 2)),
        # 13. Non-Classical, Substructural & Quantum Logics
        'FiniteHeytingAlgebra': lambda: _lattice_fixture(heyting_chain(3)),
        'alexandroff_locale': lambda: _lattice_fixture(alexandroff_locale(FinitePoset.from_covers((0, 1), ((0, 1),)))),
        'heyting_chain': lambda: _lattice_fixture(heyting_chain(3)),
        'LukasiewiczMVAlgebra': lambda: StructureFixture(LukasiewiczMVAlgebra(), (0.0, 0.25, 0.5, 0.75, 1.0)),
        'FiniteOrtholattice': lambda: _lattice_fixture(benzene_o6()),
        'FiniteOrthomodularLattice': lambda: _lattice_fixture(chinese_lantern_mo(2)),
        'benzene_o6': lambda: _lattice_fixture(benzene_o6()),
        'chinese_lantern_mo': lambda: _lattice_fixture(chinese_lantern_mo(2)),
        'FiniteResiduatedLattice': lambda: _lattice_fixture(rl6_n5_plus_1()),
        'rl6_n5_plus_1': lambda: _lattice_fixture(rl6_n5_plus_1()),
        # 14. Quantales, Non-Associative Quantales, Differential Kleene & Kleene-Hopf Bialgebras
        'FiniteUnitalQuantale': _finite_unital_quantale_fixture,
        'FiniteUnitalNonAssocQuantale': _finite_unital_non_assoc_quantale_fixture,
        'TropicalMatrixJordanQuantale': _tropical_jordan_quantale_fixture,
        'FiniteJordanQuantale': lambda: StructureFixture(j4_jordan_quantale(), j4_jordan_quantale().elements),
        'j4_jordan_quantale': lambda: StructureFixture(j4_jordan_quantale(), j4_jordan_quantale().elements),
        'e5_exceptional_jordan_quantale': lambda: StructureFixture(
            e5_exceptional_jordan_quantale(), e5_exceptional_jordan_quantale().elements
        ),
        'FiniteAlternativeQuantale': lambda: StructureFixture(
            a5_alternative_non_flexible(), a5_alternative_non_flexible().elements
        ),
        'a5_alternative_non_flexible': lambda: StructureFixture(
            a5_alternative_non_flexible(), a5_alternative_non_flexible().elements
        ),
        'FiniteFlexibleAlternativeQuantale': lambda: StructureFixture(
            f5_flexible_non_moufang(), f5_flexible_non_moufang().elements
        ),
        'f5_flexible_non_moufang': lambda: StructureFixture(
            f5_flexible_non_moufang(), f5_flexible_non_moufang().elements
        ),
        'FiniteMoufangQuantale': lambda: StructureFixture(m7_moufang_quantale(), m7_moufang_quantale().elements),
        'm7_moufang_quantale': lambda: StructureFixture(m7_moufang_quantale(), m7_moufang_quantale().elements),
        'FiniteDifferentialKleene': lambda: StructureFixture(
            dk4_unital_drift_kleene(), dk4_unital_drift_kleene().elements
        ),
        'd3_non_inner_drift': lambda: StructureFixture(d3_non_inner_drift(), d3_non_inner_drift().elements),
        'dk4_unital_drift_kleene': lambda: StructureFixture(
            dk4_unital_drift_kleene(), dk4_unital_drift_kleene().elements
        ),
        'ShuffleDeconcatBialgebra': _shuffle_bialgebra_fixture,
        'ConcatUnshuffleBialgebra': _concat_bialgebra_fixture,
        'NonCommMatrixBialgebra': _matrix_bialgebra_fixture,
    }
    return MappingProxyType(builders)


def verifiable_keys() -> tuple[str, ...]:
    """Return all canonical registry keys that have verification fixtures configured."""
    return tuple(_fixture_builders().keys())


def get_structure_fixture(key: str) -> StructureFixture:
    """Return a canonical `StructureFixture` for any registered structure key, alias, or class name.

    Raises:
        KeyError: If `key` cannot be resolved in `algebrax.registry` or has no fixture.
    """
    entry = _registry.get(key)
    builders = _fixture_builders()
    if entry.key not in builders:
        raise KeyError(f"No verification fixture registered for structure '{entry.key}'.")
    return builders[entry.key]()


_LATTICE_PROTOCOLS: tuple[type[Any], ...] = (
    JoinSemilattice,
    MeetSemilattice,
    Lattice,
    BoundedLattice,
    ModularLattice,
    DistributiveLattice,
    CompleteLattice,
    BooleanAlgebra,
    HeytingAlgebra,
    MVAlgebra,
    Ortholattice,
    OrthomodularLattice,
    ResiduatedLattice,
    Quantale,
    UnitalQuantale,
    NonAssocQuantale,
    UnitalNonAssocQuantale,
    JordanQuantale,
    AlternativeQuantale,
    FlexibleAlternativeQuantale,
    MoufangQuantale,
)

_LATTICE_MIN_COUNTS: dict[type[Any], int] = {
    CompleteLattice: 1,
    BooleanAlgebra: 2,
    HeytingAlgebra: 2,
    MVAlgebra: 2,
    Ortholattice: 2,
    OrthomodularLattice: 2,
    ResiduatedLattice: 2,
    Quantale: 2,
    UnitalQuantale: 2,
    NonAssocQuantale: 2,
    UnitalNonAssocQuantale: 2,
    JordanQuantale: 2,
    AlternativeQuantale: 2,
    FlexibleAlternativeQuantale: 2,
    MoufangQuantale: 2,
}


def _dispatch_protocol(
    proto: type[Any],
    fixture: StructureFixture,
    tol: float,
) -> dict[str, bool] | None:
    """Invoke the canonical verifier for a single protocol against a StructureFixture."""
    from algebrax.topology.k_theory import TopologicalKTheoryRing, VectorBundleSemiring
    from algebrax.variety.morphism import CoordinateHopfAlgebra
    from algebrax.variety.tropical import TropicalHypersurface

    inst = fixture.instance
    samples = fixture.samples

    if proto is Quiver:
        return _verify_quiver_laws(inst)
    if proto is GeometricVariety:
        if isinstance(inst, TropicalHypersurface):
            return verify_tropical_hypersurface_laws(inst)
        return verify_affine_variety_laws(inst, points=samples)
    if proto is Groupoid:
        return verify_path_groupoid_laws(inst, samples)
    if proto is Category:
        if isinstance(inst, _registry.get('SimplicialPathGroupoid').product_type):
            return None  # Verified via Groupoid homotopy laws
        return verify_category_laws(inst, fixture.objects, samples, tol=tol)
    if isinstance(inst, CoordinateHopfAlgebra):
        if proto is HopfAlgebra:
            return verify_coordinate_hopf_laws(inst, samples)
        return None
    if isinstance(inst, (VectorBundleSemiring, TopologicalKTheoryRing)):
        if proto is CommRing:
            return _verify_eq_ring_laws(inst, samples, tol, commutative=True)
        if proto is Ring:
            return _verify_eq_ring_laws(inst, samples, tol, commutative=False)
        if proto is Semiring:
            return _verify_eq_semiring_laws(inst, samples, tol)
        return None
    if proto in (HopfAlgebra, Bialgebra, Coalgebra, InnerProductSpace, NormedSpace):
        if not fixture.scalar_samples:
            raise ValueError(
                f"StructureFixture for {type(inst).__name__} is missing required 'scalar_samples' "
                f'for {proto.__name__} verification.'
            )
        verifier = PROTOCOL_VERIFIERS[proto]
        min_c = min(3, len(samples), len(fixture.scalar_samples))
        return verifier(inst, fixture.scalar_samples, samples, tol=tol, min_count=min_c)
    if proto in (Algebra, NonAssocAlgebra):
        if fixture.scalars is None or not fixture.scalar_samples:
            raise ValueError(
                f"StructureFixture for {type(inst).__name__} is missing required 'scalars'/'scalar_samples' "
                f'for {proto.__name__} verification.'
            )
        verifier = PROTOCOL_VERIFIERS[proto]
        min_c = min(3, len(samples), len(fixture.scalar_samples))
        return verifier(
            inst,
            fixture.scalars,
            fixture.scalar_samples,
            samples,
            tol=tol,
            min_count=min_c,
        )
    if proto in (
        Ring,
        CommRing,
        NonAssocRing,
        DivisionRing,
        Field,
        Group,
        CommGroup,
        GroupWithZero,
        CommGroupWithZero,
        AddCommGroup,
        JordanAlgebra,
        AlternativeAlgebra,
        MalcevAlgebra,
        Semibialgebra,
        KleeneHopfBialgebra,
    ):
        verifier = PROTOCOL_VERIFIERS[proto]
        two_sample_protos = (
            DivisionRing,
            Field,
            GroupWithZero,
            CommGroupWithZero,
            Semibialgebra,
            KleeneHopfBialgebra,
        )
        min_c = min(2 if proto in two_sample_protos else 3, len(samples))
        return verifier(inst, samples, tol=tol, min_count=min_c)
    if proto in (Semiring, StarSemiring, KleeneAlgebra, ActionAlgebra):
        verifier = PROTOCOL_VERIFIERS[proto]
        return verifier(inst, samples, tol=tol)
    if proto in _LATTICE_PROTOCOLS:
        verifier = PROTOCOL_VERIFIERS[proto]
        min_c = min(_LATTICE_MIN_COUNTS.get(proto, 3), len(samples))
        return verifier(inst, samples, tol=tol, min_count=min_c)
    return None


def verify_structure(key: str, *, tol: float = 1e-7) -> dict[str, dict[str, bool]]:
    """Verify all mapped Layer-2 protocols and Layer-1 `Law*` witnesses for a registered structure.

    Args:
        key: Canonical registry key, alias, or class name (case-insensitive).
        tol: Numerical tolerance for floating-point/complex comparisons.

    Returns:
        Nested mapping `{protocol_or_laws_name: {axiom_name: passed_bool}}`.
    """
    entry = _registry.get(key)
    fixture = get_structure_fixture(entry.key)
    report: dict[str, dict[str, bool]] = {}

    # Run verifiers for all mapped protocols present on the entry (most specific first for readability)
    for proto in entry.protocols:
        if proto not in PROTOCOL_VERIFIERS:
            continue
        # Avoid redundant weaker category check when Groupoid already covers homotopy laws
        if proto is Quiver and any(p in (Category, Groupoid) for p in entry.protocols):
            continue
        res = _dispatch_protocol(proto, fixture, tol)
        if res is not None:
            report[proto.__name__] = res

    # Verify all declared Law* witnesses empirically
    if entry.laws and fixture.samples:
        law_res = verify_law_witnesses(
            fixture.instance,
            entry.laws,
            fixture.samples,
            scalars=fixture.scalars,
            scalar_samples=fixture.scalar_samples,
            tol=tol,
        )
        if law_res:
            report['Laws'] = law_res

    return report
