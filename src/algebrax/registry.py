"""Unified, read-only algebraic structure registry for AlgebraX.

Provides a single pure-data source of truth (`StructureEntry` records inside an immutable
`MappingProxyType`) for all built-in concrete 0-cell algebraic, categorical, and
geometric-variety structure classes and canonical factory families—without introducing a
nominal `Structure` base class or global mutable state.

Layering Contract:
    - Zero top-level imports of Layer-3 domain modules.
    - Zero imports of `algebrax.verification` anywhere in this module.
    - Lazy, cached AMDS docstring metadata extraction via `algebrax.display`.
"""

from __future__ import annotations

import difflib
import inspect
import typing
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cache
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from algebrax.display import AlgebraicMeta

__all__ = [
    'StructureEntry',
    'catalog',
    'describe',
    'domains',
    'extend_catalog',
    'get',
    'kinds',
    'laws',
    'protocols',
]


@cache
def _cached_metadata(target: Any, product_type: type[Any]) -> AlgebraicMeta:
    """Lazily extract and cache AMDS metadata for a registered class or factory."""
    from algebrax.display import AlgebraicMeta as _AlgebraicMeta
    from algebrax.display import extract_algebraic_signature, get_algebraic_metadata

    meta = get_algebraic_metadata(target)
    if meta.signature == r'\text{N/A}' and product_type is not target:
        fallback_sig = extract_algebraic_signature(product_type)
        if fallback_sig:
            return _AlgebraicMeta(
                name=meta.name,
                target_class=meta.target_class,
                signature=fallback_sig,
                summary=meta.summary,
                docstring=meta.docstring,
            )
    return meta


def _extract_required_params(target: Any) -> tuple[str, ...]:
    """Derive mandatory positional/keyword-only parameter names from inspect.signature."""
    try:
        sig = inspect.signature(target)
    except (TypeError, ValueError):
        return ()
    required: list[str] = []
    for param in sig.parameters.values():
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if param.default is inspect.Parameter.empty:
            required.append(param.name)
    return tuple(required)


@dataclass(frozen=True, slots=True)
class StructureEntry:
    """Immutable metadata record for a concrete AlgebraX structure class or factory."""

    key: str
    target: type[Any] | Callable[..., Any]
    product_type: type[Any]
    kind: str
    domain: str
    protocols: tuple[type[Any], ...]
    laws: tuple[type[Any], ...]
    required_params: tuple[str, ...] = ()
    tags: frozenset[str] = frozenset()
    aliases: tuple[str, ...] = ()
    example: Callable[[], Any] | None = None

    @property
    def is_factory(self) -> bool:
        """Return True if target is a factory function/preset rather than a class."""
        return not isinstance(self.target, type)

    @property
    def zero_arg(self) -> bool:
        """Return True iff target can be invoked with zero arguments."""
        return len(self.required_params) == 0

    def sample_instance(self) -> Any:
        """Return a canonical instance using example() if provided, else target()."""
        if self.example is not None:
            return self.example()
        if not self.zero_arg:
            params = ', '.join(self.required_params)
            raise TypeError(
                f"Structure '{self.key}' ({getattr(self.target, '__name__', self.target)}) "
                f'requires arguments ({params}) and has no sample factory configured.'
            )
        return self.target()

    def metadata(self) -> AlgebraicMeta:
        """Lazily extract and cache AMDS metadata via algebrax.display.get_algebraic_metadata."""
        return _cached_metadata(self.target, self.product_type)

    @property
    def signature(self) -> str:
        """Return the AMDS LaTeX signature string for this structure."""
        return self.metadata().signature

    @property
    def summary(self) -> str:
        """Return the one-line AMDS summary for this structure."""
        return self.metadata().summary

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable snapshot (for CLI --format json and Web Explorer manifests)."""
        return {
            'key': self.key,
            'name': getattr(self.target, '__name__', str(self.target)),
            'module': getattr(self.target, '__module__', ''),
            'product_type': self.product_type.__name__,
            'kind': self.kind,
            'domain': self.domain,
            'is_factory': self.is_factory,
            'zero_arg': self.zero_arg,
            'required_params': list(self.required_params),
            'protocols': [p.__name__ for p in self.protocols],
            'laws': [law.__name__ for law in self.laws],
            'tags': sorted(self.tags),
            'aliases': list(self.aliases),
            'signature': self.signature,
            'summary': self.summary,
        }

    def _repr_html_(self) -> str:
        """Render a Jupyter structure card lazily via algebrax.display.structure_card(self)."""
        from algebrax.display import structure_card

        return structure_card(self)

    def _repr_latex_(self) -> str:
        """Render the AMDS LaTeX signature for Jupyter rich display."""
        sig = self.signature
        return f'$${sig}$$' if sig and sig != r'\text{N/A}' else ''


@cache
def _build_laws() -> Mapping[str, type[Any]]:
    """Build immutable view of all canonical Layer-1 Law* witness protocols."""
    from algebrax.algebra._mixins import (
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

    law_types: tuple[type[Any], ...] = (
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
    return MappingProxyType({law.__name__: law for law in law_types})


@cache
def _build_protocols() -> Mapping[str, type[Any]]:
    """Build immutable view of all canonical Layer-2 @runtime_checkable structure protocols."""
    from algebrax.algebra._action import ActionAlgebra
    from algebrax.algebra._field import Field
    from algebrax.algebra._group import (
        AddCommGroup,
        AddGroup,
        CommGroup,
        CommGroupWithZero,
        Group,
        GroupAction,
        GroupWithZero,
    )
    from algebrax.algebra._hopf import (
        Bialgebra,
        Coalgebra,
        HopfAlgebra,
        KleeneHopfBialgebra,
        Semibialgebra,
    )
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
    from algebrax.algebra._magma import (
        AddMagma,
        AddSemigroup,
        Band,
        Magma,
        OpMagma,
        OpSemigroup,
        Quasigroup,
        Semigroup,
    )
    from algebrax.algebra._module import Algebra, Module, NonAssocAlgebra, Semimodule, VectorSpace
    from algebrax.algebra._monoid import (
        AddCommMonoid,
        AddMonoid,
        CommMonoid,
        Monoid,
        OpCommMonoid,
        OpMonoid,
    )
    from algebrax.algebra._non_assoc import (
        AlternativeAlgebra,
        AlternativeQuantale,
        FlexibleAlternativeQuantale,
        JordanAlgebra,
        JordanQuantale,
        MalcevAlgebra,
        MoufangQuantale,
        PoissonAlgebra,
    )
    from algebrax.algebra._normed import InnerProductSpace, NormedSpace
    from algebrax.algebra._ring import CommRing, DivisionRing, NonAssocRing, Ring
    from algebrax.algebra._semiring import CommSemiring, KleeneAlgebra, Semiring, StarSemiring
    from algebrax.category.ccc import CartesianCategory, CartesianClosedCategory
    from algebrax.category.core import Category, Groupoid, Quiver
    from algebrax.variety._mixins import GeometricVariety, SmoothableVariety

    proto_types: tuple[type[Any], ...] = (
        ActionAlgebra,
        AddCommGroup,
        AddCommMonoid,
        AddGroup,
        AddMagma,
        AddMonoid,
        AddSemigroup,
        Algebra,
        AlternativeAlgebra,
        AlternativeQuantale,
        Band,
        Bialgebra,
        BooleanAlgebra,
        BoundedLattice,
        CartesianCategory,
        CartesianClosedCategory,
        Category,
        Coalgebra,
        CommGroup,
        CommGroupWithZero,
        CommMonoid,
        CommRing,
        CommSemiring,
        CompleteLattice,
        DistributiveLattice,
        DivisionRing,
        Field,
        FlexibleAlternativeQuantale,
        GeometricVariety,
        Group,
        GroupAction,
        GroupWithZero,
        Groupoid,
        HeytingAlgebra,
        HopfAlgebra,
        InnerProductSpace,
        JoinSemilattice,
        JordanAlgebra,
        JordanQuantale,
        KleeneAlgebra,
        KleeneHopfBialgebra,
        Lattice,
        MVAlgebra,
        Magma,
        MalcevAlgebra,
        MeetSemilattice,
        ModularLattice,
        Module,
        Monoid,
        MoufangQuantale,
        NonAssocAlgebra,
        NonAssocQuantale,
        NonAssocRing,
        NormedSpace,
        OpCommMonoid,
        OpMagma,
        OpMonoid,
        OpSemigroup,
        Ortholattice,
        OrthomodularLattice,
        PoissonAlgebra,
        Quantale,
        Quasigroup,
        Quiver,
        ResiduatedLattice,
        Ring,
        Semibialgebra,
        Semigroup,
        Semimodule,
        Semiring,
        SmoothableVariety,
        StarSemiring,
        UnitalNonAssocQuantale,
        UnitalQuantale,
        VectorSpace,
    )
    return MappingProxyType({p.__name__: p for p in proto_types})


def _protocol_mixin_spec(proto: type[Any]) -> frozenset[type[Any]]:
    """Return the flat Layer-1 Has*/Law* mixin basis Spec(P) of a Layer-2 protocol."""
    return frozenset(
        base
        for base in proto.__mro__
        if base is not proto and getattr(base, '_is_protocol', False) and base.__name__.startswith(('Has', 'Law'))
    )


def _protocol_attrs(proto: type[Any]) -> frozenset[str]:
    """Return structural protocol attribute names across Python 3.11+."""
    own_attrs = proto.__dict__.get('__protocol_attrs__')
    if own_attrs is not None:
        return frozenset(own_attrs)
    get_proto_attrs = getattr(typing, '_get_protocol_attrs', None)
    if callable(get_proto_attrs):
        return frozenset(get_proto_attrs(proto))
    attrs: set[str] = set()
    for base in proto.__mro__[:-1]:
        if base in (typing.Protocol, typing.Generic):
            continue
        for name in base.__dict__:
            if not name.startswith('_'):
                attrs.add(name)
        for name in getattr(base, '__annotations__', ()):
            if not name.startswith('_'):
                attrs.add(name)
    return frozenset(attrs)


def _protocol_extra_attrs(proto: type[Any]) -> frozenset[str]:
    """Return protocol attributes defined directly on proto beyond its Has*/Law* mixins."""
    pattrs = _protocol_attrs(proto)
    mattrs: set[str] = set()
    for base in proto.__mro__:
        if base is not proto and getattr(base, '_is_protocol', False) and base.__name__.startswith(('Has', 'Law')):
            mattrs.update(_protocol_attrs(base))
    return frozenset(pattrs - mattrs)


@cache
def _non_inferable_protocols() -> frozenset[type[Any]]:
    """Return lawless isomer protocols and non-structurally-inferable protocols."""
    protos = _build_protocols()
    excluded_names = (
        # Lawless isomer protocols (DistributiveLattice now carries LawModular + LawDistributive)
        'Semigroup',
        'Band',
        'CommMonoid',
        'AddCommMonoid',
        'OpCommMonoid',
        'VectorSpace',
        # Additional lawless / semantically distinct protocols
        'AddSemigroup',
        'OpSemigroup',
        'Quasigroup',
    )
    return frozenset(protos[name] for name in excluded_names if name in protos)


def _has_attr_in_mro(cls: type[Any], attr: str) -> bool:
    """Return True if attr is defined anywhere in cls.__mro__ (class dict or annotations)."""
    return any(attr in base.__dict__ or attr in getattr(base, '__annotations__', {}) for base in cls.__mro__)


def _derive_protocols_and_laws(
    product_type: type[Any],
) -> tuple[tuple[type[Any], ...], tuple[type[Any], ...]]:
    """Derive reified Layer-2 protocols and Layer-1 Law* witnesses soundly from MRO + mixin closure.

    Never calls `issubclass(cls, Proto)` on property-bearing protocols and excludes
    lawless isomer protocols from structural inference.
    """
    canonical_protos = _build_protocols()
    canonical_laws = _build_laws()
    non_inferable = _non_inferable_protocols()

    non_assoc_laws = frozenset(
        canonical_laws[name]
        for name in ('LawJordan', 'LawAlternative', 'LawFlexible', 'LawMoufang', 'LawMalcev', 'LawLie')
        if name in canonical_laws
    )
    assoc_only_inferred = frozenset(
        canonical_protos[name]
        for name in ('Monoid', 'Semiring', 'CommSemiring', 'StarSemiring', 'KleeneAlgebra')
        if name in canonical_protos
    )

    # Protocols that explicitly declare "associativity is not assumed": a carrier nominally built on them is
    # non-associative even when it carries no finer identity witness (Jordan, alternative, ...).
    non_assoc_protos = frozenset(
        canonical_protos[name] for name in ('NonAssocQuantale', 'UnitalNonAssocQuantale') if name in canonical_protos
    )

    mro_set = set(product_type.__mro__)
    mro_mixins = frozenset(
        base for base in mro_set if getattr(base, '_is_protocol', False) and base.__name__.startswith(('Has', 'Law'))
    )
    is_non_assoc_carrier = bool((mro_mixins & non_assoc_laws) or (mro_set & non_assoc_protos)) and (
        canonical_laws['LawAssociative'] not in mro_mixins
    )

    derived_laws = tuple(law for law in canonical_laws.values() if law in mro_mixins)

    matched_protos: list[type[Any]] = []
    seen: set[type[Any]] = set()

    for proto in canonical_protos.values():
        if proto in mro_set:
            matched_protos.append(proto)
            seen.add(proto)
            continue
        if proto in non_inferable:
            continue
        if is_non_assoc_carrier and proto in assoc_only_inferred:
            continue
        spec = _protocol_mixin_spec(proto)
        if not spec or not spec.issubset(mro_mixins):
            continue
        extra_attrs = _protocol_extra_attrs(proto)
        if extra_attrs and not all(_has_attr_in_mro(product_type, attr) for attr in extra_attrs):
            continue
        matched_protos.append(proto)
        seen.add(proto)

    # Method-only structural protocol check: category.Quiver (source, target)
    quiver_proto = canonical_protos['Quiver']
    if (
        quiver_proto not in seen
        and callable(getattr(product_type, 'source', None))
        and callable(getattr(product_type, 'target', None))
    ):
        matched_protos.append(quiver_proto)
        seen.add(quiver_proto)

    matched_protos.sort(key=lambda p: p.__name__)
    return tuple(matched_protos), derived_laws


def _make_entry(
    key: str,
    target: type[Any] | Callable[..., Any],
    *,
    kind: str,
    domain: str,
    product_type: type[Any] | None = None,
    tags: frozenset[str] | set[str] | tuple[str, ...] = (),
    aliases: tuple[str, ...] = (),
    example: Callable[[], Any] | None = None,
) -> StructureEntry:
    """Construct a StructureEntry with derived protocols, laws, and required_params."""
    resolved_product: type[Any] = product_type if product_type is not None else target  # type: ignore[assignment]
    derived_protocols, derived_laws = _derive_protocols_and_laws(resolved_product)
    req_params = _extract_required_params(target)
    tag_set = set(tags)
    if req_params:
        tag_set.add('parameterized')
    return StructureEntry(
        key=key,
        target=target,
        product_type=resolved_product,
        kind=kind,
        domain=domain,
        protocols=derived_protocols,
        laws=derived_laws,
        required_params=req_params,
        tags=frozenset(tag_set),
        aliases=aliases,
        example=example,
    )


def _infer_kind_and_domain(cls: type[Any], derived_protocols: tuple[type[Any], ...]) -> tuple[str, str]:
    """Infer a best-effort (kind, domain) pair for unregistered user-defined structures."""
    proto_names = {p.__name__ for p in derived_protocols}
    if 'Field' in proto_names or 'DivisionRing' in proto_names:
        return 'field', 'arithmetic'
    if 'HopfAlgebra' in proto_names or 'KleeneHopfBialgebra' in proto_names or 'Semibialgebra' in proto_names:
        return 'hopf', 'hopf'
    if 'Coalgebra' in proto_names:
        return 'coalgebra', 'hopf'
    if 'Group' in proto_names or 'CommGroup' in proto_names:
        return 'group', 'group'
    if 'GeometricVariety' in proto_names or 'SmoothableVariety' in proto_names:
        return 'variety', 'variety'
    if 'Category' in proto_names or 'Groupoid' in proto_names or 'Quiver' in proto_names:
        return 'category', 'category'
    if 'NormedSpace' in proto_names or 'InnerProductSpace' in proto_names:
        return 'normed', 'normed'
    if (
        'Quantale' in proto_names
        or 'UnitalQuantale' in proto_names
        or 'NonAssocQuantale' in proto_names
        or 'UnitalNonAssocQuantale' in proto_names
        or 'JordanQuantale' in proto_names
        or 'AlternativeQuantale' in proto_names
        or 'FlexibleAlternativeQuantale' in proto_names
        or 'MoufangQuantale' in proto_names
    ):
        return 'lattice', 'lattice'
    if 'JordanAlgebra' in proto_names or 'AlternativeAlgebra' in proto_names or 'MalcevAlgebra' in proto_names:
        return 'algebra', 'algebraic'
    if 'Algebra' in proto_names or 'NonAssocAlgebra' in proto_names:
        return 'algebra', 'algebraic'
    if 'Ring' in proto_names or 'CommRing' in proto_names:
        return 'ring', 'algebraic'
    if 'GroupWithZero' in proto_names or 'CommGroupWithZero' in proto_names:
        return 'group', 'group'
    if 'Lattice' in proto_names or 'BoundedLattice' in proto_names or 'CompleteLattice' in proto_names:
        return 'lattice', 'lattice'
    if 'Semiring' in proto_names:
        return 'semiring', 'custom'
    mod = getattr(cls, '__module__', '')
    return 'custom', mod.split('.')[0] if mod else 'custom'


def _ex_poly_algebra() -> Any:
    from algebrax.algebra._polynomial import PolynomialAlgebra
    from algebrax.semiring.arithmetic import StandardSemiring

    return PolynomialAlgebra(StandardSemiring(float))


def _ex_monoid_semiring() -> Any:
    from algebrax.algebra._monoid_algebra import MonoidAlgebraSemiring
    from algebrax.semiring.arithmetic import StandardSemiring

    return MonoidAlgebraSemiring(StandardSemiring(float))


def _ex_quot_monoid_semiring() -> Any:
    from algebrax.algebra._ideals import PolynomialTruncationIdeal
    from algebrax.algebra._monoid_algebra import QuotientMonoidAlgebraSemiring
    from algebrax.semiring.arithmetic import StandardSemiring

    return QuotientMonoidAlgebraSemiring(StandardSemiring(float), ideal=PolynomialTruncationIdeal(3))


def _ex_monoid_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._monoid_algebra import MonoidAlgebra

    return MonoidAlgebra(StandardField(float))


def _ex_comm_monoid_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._monoid_algebra import CommMonoidAlgebra

    return CommMonoidAlgebra(StandardField(float))


def _ex_comm_poly_algebra() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.algebra._polynomial import CommPolynomialAlgebra

    return CommPolynomialAlgebra(StandardField(Fraction))


def _ex_quot_monoid_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._ideals import PolynomialTruncationIdeal
    from algebrax.algebra._monoid_algebra import QuotientMonoidAlgebra

    return QuotientMonoidAlgebra(StandardField(float), ideal=PolynomialTruncationIdeal(3))


def _ex_mpoly() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra

    return MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=2)


def _ex_quot_semiring() -> Any:
    from algebrax.algebra._ideals import IntegerModuloIdeal
    from algebrax.algebra._quotient import QuotientSemiring
    from algebrax.semiring.arithmetic import StandardSemiring

    return QuotientSemiring(StandardSemiring(int), IntegerModuloIdeal(6))


def _ex_quot_ring() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._ideals import IntegerModuloIdeal
    from algebrax.algebra._quotient import QuotientRing

    return QuotientRing(StandardField(int), IntegerModuloIdeal(6))


def _ex_comm_quot_ring() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._ideals import IntegerModuloIdeal
    from algebrax.algebra._quotient import CommQuotientRing

    return CommQuotientRing(StandardField(int), IntegerModuloIdeal(6))


def _ex_quot_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.algebra._ideals import PolynomialTruncationIdeal
    from algebrax.algebra._polynomial import PolynomialAlgebra
    from algebrax.algebra._quotient import QuotientAlgebra

    return QuotientAlgebra(PolynomialAlgebra(StandardField(float)), PolynomialTruncationIdeal(3))


def _ex_grothendieck_group() -> Any:
    from algebrax.algebra._grothendieck import GrothendieckGroup
    from algebrax.semiring.arithmetic import StandardSemiring

    return GrothendieckGroup(StandardSemiring(int))


def _ex_grothendieck_ring() -> Any:
    from algebrax.algebra._grothendieck import GrothendieckRing
    from algebrax.semiring.arithmetic import StandardSemiring

    return GrothendieckRing(StandardSemiring(int))


def _ex_comm_grothendieck_ring() -> Any:
    from algebrax.algebra._grothendieck import CommGrothendieckRing
    from algebrax.semiring.arithmetic import StandardSemiring

    return CommGrothendieckRing(StandardSemiring(int))


def _ex_path_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.rep.quiver import PathAlgebra, dynkin_quiver

    return PathAlgebra(dynkin_quiver('A', 2), StandardField(float))


def _ex_hecke() -> Any:
    from algebrax.lie.langlands import IwahoriHeckeAlgebra
    from algebrax.lie.roots import RootSystem

    return IwahoriHeckeAlgebra(RootSystem.from_dynkin('A', 2), q=2.0)


def _ex_cochain_algebra() -> Any:
    from algebrax.algebra._field import StandardField
    from algebrax.topology.cohomology import CochainAlgebra
    from algebrax.topology.homology import SimplicialComplex

    return CochainAlgebra(SimplicialComplex([(0, 1), (1, 2), (0, 2)]), StandardField(float))


def _ex_k_theory_ring() -> Any:
    from algebrax.topology.k_theory import TopologicalKTheoryRing

    return TopologicalKTheoryRing([(0, 1), (1, 2), (2, 0)])


def _ex_vector_bundle_semiring() -> Any:
    from algebrax.topology.k_theory import VectorBundleSemiring

    return VectorBundleSemiring([(0, 1), (1, 2), (2, 0)])


def _ex_finite_group() -> Any:
    from algebrax.group.canonical import dihedral_group

    return dihedral_group(3)


def _ex_finite_comm_group() -> Any:
    from algebrax.group.canonical import cyclic_group

    return cyclic_group(4)


def _ex_zero_adjoined_group() -> Any:
    from algebrax.group.canonical import dihedral_group
    from algebrax.group.pointed import ZeroAdjoinedGroup

    return ZeroAdjoinedGroup(dihedral_group(3))


def _ex_zero_adjoined_comm_group() -> Any:
    from algebrax.group.canonical import cyclic_group
    from algebrax.group.pointed import ZeroAdjoinedCommGroup

    return ZeroAdjoinedCommGroup(cyclic_group(4))


def _ex_lie_algebra() -> Any:
    from algebrax.lie.classical import so_n

    return so_n(3)


def _ex_cell_poset() -> Any:
    from algebrax.category.poset import Cell, CellPosetCategory

    v0 = Cell(dimension=0, id=(0,))
    v1 = Cell(dimension=0, id=(1,))
    e01 = Cell(dimension=1, id=(0, 1))
    return CellPosetCategory(cells=(v0, v1, e01), faces=((v0, e01), (v1, e01)))


def _ex_path_groupoid() -> Any:
    from algebrax.topology.groupoid import SimplicialPathGroupoid

    return SimplicialPathGroupoid(vertices=(0, 1, 2), edges=((0, 1), (1, 2), (0, 2)), triangles=((0, 1, 2),))


def _ex_opposite_category() -> Any:
    from algebrax.category.core import OppositeCategory
    from algebrax.category.matrix import MatrixCategory
    from algebrax.semiring.arithmetic import StandardSemiring

    return OppositeCategory(MatrixCategory(StandardSemiring(float)))


def _ex_finite_quiver() -> Any:
    from algebrax.rep.quiver import dynkin_quiver

    return dynkin_quiver('A', 3)


def _ex_affine_variety() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.affine import AffineVariety

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=2)
    x, y = ring.gen(0), ring.gen(1)
    return AffineVariety(ring, [ring.sub(ring.mul(x, x), y)])


def _ex_boolean_variety() -> Any:
    from algebrax.algebra._field import ModularField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.finite import boolean_variety

    ring = MultivariatePolynomialAlgebra(ModularField(2), n_vars=2)
    x0, x1 = ring.gen(0), ring.gen(1)
    return boolean_variety(2, [ring.add(x0, x1)])


def _ex_syzygy_variety() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.morphism import syzygy_variety

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=1)
    t = ring.gen(0)
    return syzygy_variety(ring, [ring.mul(t, t), ring.mul(ring.mul(t, t), t)])


def _ex_plucker_variety() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.variety.morphism import plucker_grassmannian_variety

    return plucker_grassmannian_variety(StandardField(Fraction), 2, 4)


def _ex_coord_hopf() -> Any:
    from fractions import Fraction

    from algebrax.algebra._field import StandardField
    from algebrax.algebra._polynomial import MultivariatePolynomialAlgebra
    from algebrax.variety.affine import AffineVariety
    from algebrax.variety.morphism import CoordinateHopfAlgebra

    ring = MultivariatePolynomialAlgebra(StandardField(Fraction), n_vars=4)
    a, b, c, d = (ring.gen(i) for i in range(4))
    det_minus_one = ring.sub(ring.sub(ring.mul(a, d), ring.mul(b, c)), ring.one)
    sl2_var = AffineVariety(ring, [det_minus_one])
    return CoordinateHopfAlgebra(2, sl2_var)


def _ex_tropical_poly_algebra() -> Any:
    from algebrax.variety.tropical import TropicalPolynomialAlgebra

    return TropicalPolynomialAlgebra(n_vars=2)


def _ex_tropical_hypersurface() -> Any:
    from algebrax.variety.tropical import TropicalHypersurface

    conic = {(2, 0): 1.0, (1, 1): 0.0, (0, 2): 1.0, (1, 0): 0.0, (0, 1): 0.0, (0, 0): 1.0}
    return TropicalHypersurface(conic, n_vars=2)


def _ex_finite_lattice() -> Any:
    from algebrax.lattice._families import diamond_m3

    return diamond_m3()


def _ex_subgroup_lattice() -> Any:
    from algebrax.group.canonical import symmetric_group
    from algebrax.lattice._families import subgroup_lattice

    return subgroup_lattice(symmetric_group(3))


def _ex_finite_heyting() -> Any:
    from algebrax.lattice._logic import heyting_chain

    return heyting_chain(3)


def _ex_alexandroff_locale() -> Any:
    from algebrax.lattice._logic import alexandroff_locale
    from algebrax.lattice._poset import FinitePoset

    return alexandroff_locale(FinitePoset.from_covers((0, 1), ((0, 1),)))


def _ex_finite_ortholattice() -> Any:
    from algebrax.lattice._logic import benzene_o6

    return benzene_o6()


def _ex_finite_orthomodular() -> Any:
    from algebrax.lattice._logic import chinese_lantern_mo

    return chinese_lantern_mo(2)


def _ex_finite_residuated() -> Any:
    from algebrax.lattice._logic import rl6_n5_plus_1

    return rl6_n5_plus_1()


def _ex_finite_unital_quantale() -> Any:
    from algebrax.lattice._logic import rl6_n5_plus_1
    from algebrax.lattice._quantale import FiniteUnitalQuantale

    rl = rl6_n5_plus_1()
    return FiniteUnitalQuantale(rl.lattice, {(a, b): rl.mul(a, b) for a in rl for b in rl}, rl.one)


def _ex_finite_unital_non_assoc_quantale() -> Any:
    from algebrax.lattice._quantale import FiniteUnitalNonAssocQuantale, j4_jordan_quantale

    j4 = j4_jordan_quantale()
    return FiniteUnitalNonAssocQuantale(j4.lattice, {(a, b): j4.mul(a, b) for a in j4 for b in j4}, j4.one)


def _ex_finite_jordan_quantale() -> Any:
    from algebrax.lattice._quantale import j4_jordan_quantale

    return j4_jordan_quantale()


def _ex_finite_alternative_quantale() -> Any:
    from algebrax.lattice._quantale import a5_alternative_non_flexible

    return a5_alternative_non_flexible()


def _ex_finite_flexible_quantale() -> Any:
    from algebrax.lattice._quantale import f5_flexible_non_moufang

    return f5_flexible_non_moufang()


def _ex_finite_moufang_quantale() -> Any:
    from algebrax.lattice._quantale import m7_moufang_quantale

    return m7_moufang_quantale()


def _ex_finite_differential_kleene() -> Any:
    from algebrax.lattice._quantale import dk4_unital_drift_kleene

    return dk4_unital_drift_kleene()


@cache
def _build_catalog() -> Mapping[str, StructureEntry]:
    """Build the immutable master catalog of all built-in 0-cell AlgebraX structures."""
    from algebrax.algebra._action import RelationActionAlgebra
    from algebrax.algebra._dual import DualNumberAlgebra
    from algebrax.algebra._field import GaloisField, ModularField, StandardField
    from algebrax.algebra._grothendieck import CommGrothendieckRing, GrothendieckGroup, GrothendieckRing
    from algebrax.algebra._hopf import (
        ConcatUnshuffleBialgebra,
        DividedPowerCoalgebra,
        GroupHopfAlgebra,
        NonCommMatrixBialgebra,
        ShuffleDeconcatBialgebra,
    )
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
    from algebrax.algebra._polynomial import (
        CommPolynomialAlgebra,
        MultivariatePolynomialAlgebra,
        PolynomialAlgebra,
    )
    from algebrax.algebra._quotient import (
        CommQuotientRing,
        QuotientAlgebra,
        QuotientRing,
        QuotientSemiring,
    )
    from algebrax.analysis.normed import EuclideanSpace
    from algebrax.category.ccc import FiniteSetCCC
    from algebrax.category.core import OppositeCategory
    from algebrax.category.enriched import LawvereMetricCategory
    from algebrax.category.matrix import MatrixCategory
    from algebrax.category.poset import CellPosetCategory
    from algebrax.category.quiver import FiniteQuiver
    from algebrax.clifford import CliffordAlgebra, GeneralizedCliffordAlgebra, QuantumCliffordAlgebra
    from algebrax.group.canonical import (
        alternating_group,
        cyclic_group,
        dihedral_group,
        direct_product,
        quaternion_group,
        symmetric_group,
    )
    from algebrax.group.finite import (
        FiniteCommGroup,
        FiniteGroup,
    )
    from algebrax.group.pointed import (
        ZeroAdjoinedCommGroup,
        ZeroAdjoinedGroup,
    )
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
    from algebrax.lattice._finite import FiniteLattice
    from algebrax.lattice._logic import (
        FiniteHeytingAlgebra,
        FiniteOrtholattice,
        FiniteOrthomodularLattice,
        FiniteResiduatedLattice,
        LukasiewiczMVAlgebra,
        alexandroff_locale,
        benzene_o6,
        chinese_lantern_mo,
        heyting_chain,
        rl6_n5_plus_1,
    )
    from algebrax.lattice._quantale import (
        FiniteAlternativeQuantale,
        FiniteDifferentialKleene,
        FiniteFlexibleAlternativeQuantale,
        FiniteJordanQuantale,
        FiniteMoufangQuantale,
        FiniteUnitalNonAssocQuantale,
        FiniteUnitalQuantale,
        TropicalMatrixJordanQuantale,
        a5_alternative_non_flexible,
        d3_non_inner_drift,
        dk4_unital_drift_kleene,
        e5_exceptional_jordan_quantale,
        f5_flexible_non_moufang,
        j4_jordan_quantale,
        m7_moufang_quantale,
    )
    from algebrax.lie.classical import clifford_lie_algebra, se_n, sl_n, so_n, sp_n, su_n, u_n
    from algebrax.lie.core import LieAlgebra
    from algebrax.lie.exceptional import e6, e7, e8, f4, g2
    from algebrax.lie.langlands import IwahoriHeckeAlgebra
    from algebrax.lie.roots import chevalley_lie_algebra
    from algebrax.rep.quantum import QuantumSL2
    from algebrax.rep.quiver import PathAlgebra, cycle_quiver, dynkin_quiver, kronecker_quiver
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
    from algebrax.topology.cohomology import CochainAlgebra
    from algebrax.topology.groupoid import SimplicialPathGroupoid
    from algebrax.topology.k_theory import TopologicalKTheoryRing, VectorBundleSemiring
    from algebrax.variety.affine import AffineVariety
    from algebrax.variety.finite import boolean_variety
    from algebrax.variety.morphism import (
        CoordinateHopfAlgebra,
        plucker_grassmannian_variety,
        syzygy_variety,
    )
    from algebrax.variety.tropical import TropicalHypersurface, TropicalPolynomialAlgebra

    entries: list[StructureEntry] = [
        # ------------------------------------------------------------------
        # 1. Canonical 33 Semiring Catalog Entries (tagged 'semiring-catalog')
        # ------------------------------------------------------------------
        _make_entry(
            'Standard',
            StandardSemiring,
            kind='semiring',
            domain='arithmetic',
            tags={'semiring-catalog', 'web-explorer'},
            aliases=('StandardSemiring', 'Arithmetic'),
        ),
        _make_entry(
            'Modular',
            ModularSemiring,
            kind='semiring',
            domain='arithmetic',
            tags={'semiring-catalog', 'finite', 'exact', 'web-explorer'},
            aliases=('ModularSemiring', 'ZMod'),
        ),
        _make_entry(
            'Tropical',
            TropicalSemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('TropicalSemiring', 'MinPlus'),
        ),
        _make_entry(
            'Arctic',
            ArcticSemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('ArcticSemiring', 'MaxPlus'),
        ),
        _make_entry(
            'Viterbi',
            ViterbiSemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('ViterbiSemiring', 'MaxProduct'),
        ),
        _make_entry(
            'Reliability',
            ReliabilitySemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene'},
            aliases=('ReliabilitySemiring',),
        ),
        _make_entry(
            'Bottleneck',
            BottleneckSemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('BottleneckSemiring', 'MaxMin'),
        ),
        _make_entry(
            'MinTimes',
            MinTimesSemiring,
            kind='semiring',
            domain='optimization',
            tags={'semiring-catalog', 'idempotent', 'kleene'},
            aliases=('MinTimesSemiring',),
        ),
        _make_entry(
            'Boolean',
            BooleanSemiring,
            kind='semiring',
            domain='logic',
            tags={'semiring-catalog', 'finite', 'exact', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('BooleanSemiring', 'Bool'),
        ),
        _make_entry(
            'Lukasiewicz',
            LukasiewiczSemiring,
            kind='semiring',
            domain='logic',
            tags={'semiring-catalog', 'idempotent', 'kleene', 'web-explorer'},
            aliases=('LukasiewiczSemiring',),
        ),
        _make_entry(
            'Log',
            LogSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog', 'web-explorer'},
            aliases=('LogSemiring', 'LogSumExp'),
        ),
        _make_entry(
            'Expectation',
            ExpectationSemiring,
            kind='ring',
            domain='statistical',
            tags={'semiring-catalog', 'web-explorer'},
            aliases=('ExpectationSemiring',),
        ),
        _make_entry(
            'Variance',
            VarianceSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('VarianceSemiring',),
        ),
        _make_entry(
            'BivariateVariance',
            BivariateVarianceSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('BivariateVarianceSemiring',),
        ),
        _make_entry(
            'Skewness',
            SkewnessSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('SkewnessSemiring',),
        ),
        _make_entry(
            'Kurtosis',
            KurtosisSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('KurtosisSemiring',),
        ),
        _make_entry(
            'StatisticalMoment',
            StatisticalMomentSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('StatisticalMomentSemiring',),
        ),
        _make_entry(
            'BinomialConvolution',
            BinomialConvolutionSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            aliases=('BinomialConvolutionSemiring',),
        ),
        _make_entry(
            'MultivariateBinomialConvolution',
            MultivariateBinomialConvolutionSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            aliases=('MultivariateBinomialConvolutionSemiring',),
        ),
        _make_entry(
            'MultivariateMoment',
            MultivariateMomentSemiring,
            kind='semiring',
            domain='statistical',
            tags={'semiring-catalog'},
            aliases=('MultivariateMomentSemiring',),
        ),
        _make_entry(
            'DualNumber',
            DualNumberAlgebra,
            kind='ring',
            domain='algebraic',
            tags={'semiring-catalog', 'web-explorer'},
            aliases=('DualNumberAlgebra', 'Dual'),
        ),
        _make_entry(
            'String',
            StringSemiring,
            kind='semiring',
            domain='structures',
            tags={'semiring-catalog', 'non-commutative'},
            aliases=('StringSemiring', 'FormalLanguage'),
        ),
        _make_entry(
            'KCollapsed',
            KCollapsedSemiring,
            kind='semiring',
            domain='structures',
            tags={'semiring-catalog', 'finite'},
            aliases=('KCollapsedSemiring',),
        ),
        _make_entry(
            'Digital',
            DigitalSemiring,
            kind='semiring',
            domain='logic',
            tags={'semiring-catalog', 'idempotent'},
            aliases=('DigitalSemiring',),
        ),
        _make_entry(
            'MonoidAlgebraSemiring',
            MonoidAlgebraSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            example=_ex_monoid_semiring,
        ),
        _make_entry(
            'Knot',
            KnotSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            aliases=('KnotSemiring',),
        ),
        _make_entry(
            'Polynomial',
            PolynomialAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'semiring-catalog'},
            aliases=('PolynomialAlgebra',),
            example=_ex_poly_algebra,
        ),
        _make_entry(
            'Provenance',
            ProvenanceSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            aliases=('ProvenanceSemiring',),
        ),
        _make_entry(
            'QuotientMonoidAlgebraSemiring',
            QuotientMonoidAlgebraSemiring,
            kind='semiring',
            domain='algebraic',
            tags={'semiring-catalog'},
            example=_ex_quot_monoid_semiring,
        ),
        _make_entry(
            'Clifford',
            CliffordAlgebra,
            kind='algebra',
            domain='clifford',
            tags={'semiring-catalog', 'non-commutative', 'web-explorer'},
            aliases=('CliffordAlgebra', 'GeometricAlgebra'),
        ),
        _make_entry(
            'GaloisField',
            GaloisField,
            kind='field',
            domain='algebraic',
            tags={'semiring-catalog', 'finite', 'exact', 'web-explorer'},
            aliases=('GF',),
        ),
        _make_entry(
            'GeneralizedClifford',
            GeneralizedCliffordAlgebra,
            kind='algebra',
            domain='clifford',
            tags={'semiring-catalog', 'non-commutative'},
            aliases=('GeneralizedCliffordAlgebra',),
        ),
        _make_entry(
            'QuantumClifford',
            QuantumCliffordAlgebra,
            kind='algebra',
            domain='clifford',
            tags={'semiring-catalog', 'non-commutative'},
            aliases=('QuantumCliffordAlgebra',),
        ),
        # ------------------------------------------------------------------
        # 2. Additional Semirings & Action Algebras
        # ------------------------------------------------------------------
        _make_entry(
            'QuotientSemiring',
            QuotientSemiring,
            kind='semiring',
            domain='algebraic',
            example=_ex_quot_semiring,
        ),
        _make_entry(
            'RelationActionAlgebra',
            RelationActionAlgebra,
            kind='semiring',
            domain='logic',
            tags={'finite', 'idempotent', 'kleene', 'non-commutative'},
            example=lambda: RelationActionAlgebra((0, 1, 2)),
        ),
        _make_entry(
            'VectorBundleSemiring',
            VectorBundleSemiring,
            kind='semiring',
            domain='topology',
            tags={'exact'},
            example=_ex_vector_bundle_semiring,
        ),
        # ------------------------------------------------------------------
        # 3. Rings & Associative Algebras
        # ------------------------------------------------------------------
        _make_entry(
            'MonoidAlgebra',
            MonoidAlgebra,
            kind='algebra',
            domain='algebraic',
            example=_ex_monoid_algebra,
        ),
        _make_entry(
            'CommMonoidAlgebra',
            CommMonoidAlgebra,
            kind='algebra',
            domain='algebraic',
            example=_ex_comm_monoid_algebra,
        ),
        _make_entry(
            'CommPolynomialAlgebra',
            CommPolynomialAlgebra,
            kind='algebra',
            domain='algebraic',
            example=_ex_comm_poly_algebra,
        ),
        _make_entry(
            'QuotientMonoidAlgebra',
            QuotientMonoidAlgebra,
            kind='algebra',
            domain='algebraic',
            example=_ex_quot_monoid_algebra,
        ),
        _make_entry(
            'MultivariatePolynomialAlgebra',
            MultivariatePolynomialAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'exact'},
            aliases=('MPoly', 'MultivariatePolynomial'),
            example=_ex_mpoly,
        ),
        _make_entry(
            'QuotientRing',
            QuotientRing,
            kind='ring',
            domain='algebraic',
            example=_ex_quot_ring,
        ),
        _make_entry(
            'CommQuotientRing',
            CommQuotientRing,
            kind='ring',
            domain='algebraic',
            example=_ex_comm_quot_ring,
        ),
        _make_entry(
            'QuotientAlgebra',
            QuotientAlgebra,
            kind='algebra',
            domain='algebraic',
            example=_ex_quot_algebra,
        ),
        _make_entry(
            'GrothendieckRing',
            GrothendieckRing,
            kind='ring',
            domain='algebraic',
            example=_ex_grothendieck_ring,
        ),
        _make_entry(
            'CommGrothendieckRing',
            CommGrothendieckRing,
            kind='ring',
            domain='algebraic',
            example=_ex_comm_grothendieck_ring,
        ),
        _make_entry(
            'PathAlgebra',
            PathAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'non-commutative'},
            example=_ex_path_algebra,
        ),
        _make_entry(
            'IwahoriHeckeAlgebra',
            IwahoriHeckeAlgebra,
            kind='algebra',
            domain='lie',
            tags={'non-commutative'},
            aliases=('HeckeAlgebra',),
            example=_ex_hecke,
        ),
        _make_entry(
            'CochainAlgebra',
            CochainAlgebra,
            kind='algebra',
            domain='topology',
            tags={'non-commutative'},
            example=_ex_cochain_algebra,
        ),
        _make_entry(
            'TopologicalKTheoryRing',
            TopologicalKTheoryRing,
            kind='ring',
            domain='topology',
            tags={'exact'},
            aliases=('KTheoryRing',),
            example=_ex_k_theory_ring,
        ),
        # ------------------------------------------------------------------
        # 4. Fields
        # ------------------------------------------------------------------
        _make_entry(
            'StandardField',
            StandardField,
            kind='field',
            domain='arithmetic',
            tags={'web-explorer'},
        ),
        _make_entry(
            'ModularField',
            ModularField,
            kind='field',
            domain='arithmetic',
            tags={'finite', 'exact', 'web-explorer'},
            aliases=('Fp',),
            example=lambda: ModularField(7),
        ),
        _make_entry(
            'PAdicField',
            PAdicField,
            kind='field',
            domain='arithmetic',
            tags={'exact'},
            aliases=('Qp',),
            example=lambda: PAdicField(5, precision=8),
        ),
        # ------------------------------------------------------------------
        # 5. Groups (Classes & Canonical Factories)
        # ------------------------------------------------------------------
        _make_entry(
            'FiniteGroup',
            FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite'},
            example=_ex_finite_group,
        ),
        _make_entry(
            'FiniteCommGroup',
            FiniteCommGroup,
            kind='group',
            domain='group',
            tags={'finite'},
            example=_ex_finite_comm_group,
        ),
        _make_entry(
            'ZeroAdjoinedGroup',
            ZeroAdjoinedGroup,
            kind='group',
            domain='group',
            tags={'pointed'},
            aliases=('G_0',),
            example=_ex_zero_adjoined_group,
        ),
        _make_entry(
            'ZeroAdjoinedCommGroup',
            ZeroAdjoinedCommGroup,
            kind='group',
            domain='group',
            tags={'pointed'},
            aliases=('CommG_0',),
            example=_ex_zero_adjoined_comm_group,
        ),
        _make_entry(
            'GrothendieckGroup',
            GrothendieckGroup,
            kind='group',
            domain='algebraic',
            example=_ex_grothendieck_group,
        ),
        _make_entry(
            'cyclic_group',
            cyclic_group,
            product_type=FiniteCommGroup,
            kind='group',
            domain='group',
            tags={'finite', 'web-explorer'},
            aliases=('C_n',),
            example=lambda: cyclic_group(4),
        ),
        _make_entry(
            'dihedral_group',
            dihedral_group,
            product_type=FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite', 'web-explorer'},
            aliases=('D_2n',),
            example=lambda: dihedral_group(3),
        ),
        _make_entry(
            'quaternion_group',
            quaternion_group,
            product_type=FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite', 'non-commutative', 'web-explorer'},
            aliases=('Q_8', 'Q8'),
        ),
        _make_entry(
            'symmetric_group',
            symmetric_group,
            product_type=FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite', 'web-explorer'},
            aliases=('S_n',),
            example=lambda: symmetric_group(3),
        ),
        _make_entry(
            'alternating_group',
            alternating_group,
            product_type=FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite'},
            aliases=('A_n',),
            example=lambda: alternating_group(4),
        ),
        _make_entry(
            'direct_product',
            direct_product,
            product_type=FiniteGroup,
            kind='group',
            domain='group',
            tags={'finite'},
            example=lambda: direct_product(cyclic_group(2), cyclic_group(3)),
        ),
        # ------------------------------------------------------------------
        # 6. Lie Algebras (Class & Canonical Factories)
        # ------------------------------------------------------------------
        _make_entry(
            'LieAlgebra',
            LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'non-associative', 'web-explorer'},
            example=_ex_lie_algebra,
        ),
        _make_entry(
            'so_n',
            so_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical', 'web-explorer'},
            aliases=('so3',),
            example=lambda: so_n(3),
        ),
        _make_entry(
            'su_n',
            su_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical', 'web-explorer'},
            aliases=('su2',),
            example=lambda: su_n(2),
        ),
        _make_entry(
            'u_n',
            u_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical'},
            example=lambda: u_n(2),
        ),
        _make_entry(
            'sp_n',
            sp_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical'},
            example=lambda: sp_n(1),
        ),
        _make_entry(
            'sl_n',
            sl_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical', 'web-explorer'},
            aliases=('sl2',),
            example=lambda: sl_n(2),
        ),
        _make_entry(
            'se_n',
            se_n,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical'},
            aliases=('se3',),
            example=lambda: se_n(2),
        ),
        _make_entry(
            'clifford_lie_algebra',
            clifford_lie_algebra,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical'},
            example=lambda: clifford_lie_algebra(3),
        ),
        _make_entry(
            'g2',
            g2,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'exceptional', 'web-explorer'},
        ),
        _make_entry(
            'f4',
            f4,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'exceptional'},
        ),
        _make_entry(
            'e6',
            e6,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'exceptional'},
        ),
        _make_entry(
            'e7',
            e7,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'exceptional'},
        ),
        _make_entry(
            'e8',
            e8,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'exceptional'},
        ),
        _make_entry(
            'chevalley_lie_algebra',
            chevalley_lie_algebra,
            product_type=LieAlgebra,
            kind='lie',
            domain='lie',
            tags={'classical', 'exceptional'},
            example=lambda: chevalley_lie_algebra('A', 2),
        ),
        # ------------------------------------------------------------------
        # 7. Non-Associative Algebras
        # ------------------------------------------------------------------
        _make_entry(
            'SymmetricMatrixJordanAlgebra',
            SymmetricMatrixJordanAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'non-associative'},
            aliases=('JordanAlgebra',),
        ),
        _make_entry(
            'OctonionAlgebra',
            OctonionAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'non-associative', 'web-explorer'},
            aliases=('Octonions',),
        ),
        _make_entry(
            'ImaginaryOctonionMalcevAlgebra',
            ImaginaryOctonionMalcevAlgebra,
            kind='algebra',
            domain='algebraic',
            tags={'non-associative'},
            aliases=('MalcevAlgebra',),
        ),
        # ------------------------------------------------------------------
        # 8. Coalgebras & Hopf Algebras
        # ------------------------------------------------------------------
        _make_entry(
            'DividedPowerCoalgebra',
            DividedPowerCoalgebra,
            kind='coalgebra',
            domain='hopf',
        ),
        _make_entry(
            'SimplicialChainCoalgebra',
            SimplicialChainCoalgebra,
            kind='coalgebra',
            domain='topology',
        ),
        _make_entry(
            'GroupHopfAlgebra',
            GroupHopfAlgebra,
            kind='hopf',
            domain='hopf',
            example=lambda: GroupHopfAlgebra(cyclic_group(3)),
        ),
        _make_entry(
            'QuantumSL2',
            QuantumSL2,
            kind='hopf',
            domain='hopf',
            tags={'non-commutative', 'web-explorer'},
            aliases=('U_q_sl2',),
            example=lambda: QuantumSL2(1.25),
        ),
        _make_entry(
            'CoordinateHopfAlgebra',
            CoordinateHopfAlgebra,
            kind='hopf',
            domain='variety',
            tags={'exact'},
            example=_ex_coord_hopf,
        ),
        # ------------------------------------------------------------------
        # 9. Normed & Inner Product Spaces
        # ------------------------------------------------------------------
        _make_entry(
            'EuclideanSpace',
            EuclideanSpace,
            kind='normed',
            domain='normed',
            tags={'web-explorer'},
        ),
        # ------------------------------------------------------------------
        # 10. Categories, Groupoids & Quivers
        # ------------------------------------------------------------------
        _make_entry(
            'MatrixCategory',
            MatrixCategory,
            kind='category',
            domain='category',
            tags={'web-explorer'},
        ),
        _make_entry(
            'LawvereMetricCategory',
            LawvereMetricCategory,
            kind='category',
            domain='category',
        ),
        _make_entry(
            'CellPosetCategory',
            CellPosetCategory,
            kind='category',
            domain='category',
            example=_ex_cell_poset,
        ),
        _make_entry(
            'FiniteSetCCC',
            FiniteSetCCC,
            kind='category',
            domain='category',
            aliases=('FinSet',),
        ),
        _make_entry(
            'OppositeCategory',
            OppositeCategory,
            kind='category',
            domain='category',
            example=_ex_opposite_category,
        ),
        _make_entry(
            'SimplicialPathGroupoid',
            SimplicialPathGroupoid,
            kind='category',
            domain='topology',
            example=_ex_path_groupoid,
        ),
        _make_entry(
            'FiniteQuiver',
            FiniteQuiver,
            kind='category',
            domain='category',
            example=_ex_finite_quiver,
        ),
        _make_entry(
            'dynkin_quiver',
            dynkin_quiver,
            product_type=FiniteQuiver,
            kind='category',
            domain='category',
            example=lambda: dynkin_quiver('A', 3),
        ),
        _make_entry(
            'kronecker_quiver',
            kronecker_quiver,
            product_type=FiniteQuiver,
            kind='category',
            domain='category',
        ),
        _make_entry(
            'cycle_quiver',
            cycle_quiver,
            product_type=FiniteQuiver,
            kind='category',
            domain='category',
            example=lambda: cycle_quiver(3),
        ),
        # ------------------------------------------------------------------
        # 11. Algebraic Varieties
        # ------------------------------------------------------------------
        _make_entry(
            'AffineVariety',
            AffineVariety,
            kind='variety',
            domain='variety',
            tags={'exact', 'web-explorer'},
            example=_ex_affine_variety,
        ),
        _make_entry(
            'boolean_variety',
            boolean_variety,
            product_type=AffineVariety,
            kind='variety',
            domain='variety',
            tags={'finite', 'exact'},
            example=_ex_boolean_variety,
        ),
        _make_entry(
            'syzygy_variety',
            syzygy_variety,
            product_type=AffineVariety,
            kind='variety',
            domain='variety',
            tags={'exact'},
            example=_ex_syzygy_variety,
        ),
        _make_entry(
            'plucker_grassmannian_variety',
            plucker_grassmannian_variety,
            product_type=AffineVariety,
            kind='variety',
            domain='variety',
            tags={'exact'},
            example=_ex_plucker_variety,
        ),
        _make_entry(
            'TropicalPolynomialAlgebra',
            TropicalPolynomialAlgebra,
            kind='semiring',
            domain='variety',
            tags={'tropical', 'idempotent'},
            example=_ex_tropical_poly_algebra,
        ),
        _make_entry(
            'TropicalHypersurface',
            TropicalHypersurface,
            kind='variety',
            domain='variety',
            tags={'tropical', 'web-explorer'},
            example=_ex_tropical_hypersurface,
        ),
        # ------------------------------------------------------------------
        # 12. Lattices & Order Theory
        # ------------------------------------------------------------------
        _make_entry(
            'FiniteLattice',
            FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'order'},
            example=_ex_finite_lattice,
        ),
        _make_entry(
            'diamond_m3',
            diamond_m3,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'modular', 'order'},
            aliases=('M3', 'M_3'),
        ),
        _make_entry(
            'pentagon_n5',
            pentagon_n5,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'non-modular', 'order'},
            aliases=('N5', 'N_5'),
        ),
        _make_entry(
            'chain_lattice',
            chain_lattice,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'order'},
            example=lambda: chain_lattice(4),
        ),
        _make_entry(
            'divisor_lattice',
            divisor_lattice,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'order'},
            aliases=('D12',),
            example=lambda: divisor_lattice(12),
        ),
        _make_entry(
            'power_set_lattice',
            power_set_lattice,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'boolean', 'order'},
            example=lambda: power_set_lattice((0, 1)),
        ),
        _make_entry(
            'partition_lattice',
            partition_lattice,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'geometric', 'order'},
            example=lambda: partition_lattice(3),
        ),
        _make_entry(
            'subgroup_lattice',
            subgroup_lattice,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'group', 'order'},
            example=_ex_subgroup_lattice,
        ),
        _make_entry(
            'subspace_lattice_fq',
            subspace_lattice_fq,
            product_type=FiniteLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'modular', 'geometric', 'order'},
            example=lambda: subspace_lattice_fq(2, 2),
        ),
        # 13. Non-Classical, Substructural & Quantum Logics
        _make_entry(
            'FiniteHeytingAlgebra',
            FiniteHeytingAlgebra,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'heyting', 'intuitionistic', 'locale', 'logic', 'order'},
            aliases=('heyting',),
            example=_ex_finite_heyting,
        ),
        _make_entry(
            'alexandroff_locale',
            alexandroff_locale,
            product_type=FiniteHeytingAlgebra,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'heyting', 'locale', 'topology', 'logic', 'order'},
            aliases=('locale',),
            example=_ex_alexandroff_locale,
        ),
        _make_entry(
            'heyting_chain',
            heyting_chain,
            product_type=FiniteHeytingAlgebra,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'distributive', 'heyting', 'intuitionistic', 'logic', 'order'},
            aliases=('H3',),
            example=lambda: heyting_chain(3),
        ),
        _make_entry(
            'LukasiewiczMVAlgebra',
            LukasiewiczMVAlgebra,
            kind='lattice',
            domain='lattice',
            tags={'continuous', 'exact', 'distributive', 'mv', 'many-valued', 'logic', 'order'},
            aliases=('mv', 'lukasiewicz_mv'),
        ),
        _make_entry(
            'FiniteOrtholattice',
            FiniteOrtholattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'ortho', 'logic', 'order'},
            aliases=('ortholattice',),
            example=_ex_finite_ortholattice,
        ),
        _make_entry(
            'FiniteOrthomodularLattice',
            FiniteOrthomodularLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'ortho', 'orthomodular', 'quantum', 'logic', 'order'},
            aliases=('orthomodular',),
            example=_ex_finite_orthomodular,
        ),
        _make_entry(
            'benzene_o6',
            benzene_o6,
            product_type=FiniteOrtholattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'ortho', 'logic', 'order'},
            aliases=('O6', 'benzene'),
        ),
        _make_entry(
            'chinese_lantern_mo',
            chinese_lantern_mo,
            product_type=FiniteOrthomodularLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'modular', 'ortho', 'orthomodular', 'quantum', 'logic', 'order'},
            aliases=('MO2', 'chinese_lantern'),
            example=lambda: chinese_lantern_mo(2),
        ),
        _make_entry(
            'FiniteResiduatedLattice',
            FiniteResiduatedLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'residuated', 'substructural', 'logic', 'order'},
            aliases=('residuated',),
            example=_ex_finite_residuated,
        ),
        _make_entry(
            'rl6_n5_plus_1',
            rl6_n5_plus_1,
            product_type=FiniteResiduatedLattice,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'residuated', 'substructural', 'logic', 'order'},
            aliases=('RL6',),
        ),
        # 14. Quantales, Non-Associative Quantales, Differential Kleene & Kleene-Hopf Bialgebras
        _make_entry(
            'FiniteUnitalQuantale',
            FiniteUnitalQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'quantale', 'unital', 'residuated', 'kleene', 'action', 'order'},
            aliases=('unital_quantale',),
            example=_ex_finite_unital_quantale,
        ),
        _make_entry(
            'FiniteUnitalNonAssocQuantale',
            FiniteUnitalNonAssocQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'quantale', 'unital', 'non-associative', 'residuated', 'order'},
            aliases=('unital_non_assoc_quantale',),
            example=_ex_finite_unital_non_assoc_quantale,
        ),
        _make_entry(
            'TropicalMatrixJordanQuantale',
            TropicalMatrixJordanQuantale,
            kind='lattice',
            domain='lattice',
            tags={'tropical', 'jordan', 'quantale', 'non-associative', 'idempotent', 'residuated'},
            aliases=('tropical_jordan_quantale',),
        ),
        _make_entry(
            'FiniteJordanQuantale',
            FiniteJordanQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'jordan', 'quantale', 'non-associative', 'idempotent', 'residuated'},
            aliases=('jordan_quantale',),
            example=_ex_finite_jordan_quantale,
        ),
        _make_entry(
            'j4_jordan_quantale',
            j4_jordan_quantale,
            product_type=FiniteJordanQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'jordan', 'quantale', 'non-associative', 'idempotent', 'special'},
            aliases=('J4',),
        ),
        _make_entry(
            'e5_exceptional_jordan_quantale',
            e5_exceptional_jordan_quantale,
            product_type=FiniteJordanQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'jordan', 'quantale', 'non-associative', 'idempotent', 'exceptional'},
            aliases=('E5',),
        ),
        _make_entry(
            'FiniteAlternativeQuantale',
            FiniteAlternativeQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'quantale', 'non-associative', 'idempotent'},
            aliases=('alternative_quantale',),
            example=_ex_finite_alternative_quantale,
        ),
        _make_entry(
            'a5_alternative_non_flexible',
            a5_alternative_non_flexible,
            product_type=FiniteAlternativeQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'quantale', 'non-associative', 'idempotent'},
            aliases=('A5',),
        ),
        _make_entry(
            'FiniteFlexibleAlternativeQuantale',
            FiniteFlexibleAlternativeQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'flexible', 'quantale', 'non-associative', 'idempotent'},
            aliases=('flexible_alternative_quantale',),
            example=_ex_finite_flexible_quantale,
        ),
        _make_entry(
            'f5_flexible_non_moufang',
            f5_flexible_non_moufang,
            product_type=FiniteFlexibleAlternativeQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'flexible', 'quantale', 'non-associative', 'idempotent'},
            aliases=('F5',),
        ),
        _make_entry(
            'FiniteMoufangQuantale',
            FiniteMoufangQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'flexible', 'moufang', 'quantale', 'non-associative', 'idempotent'},
            aliases=('moufang_quantale',),
            example=_ex_finite_moufang_quantale,
        ),
        _make_entry(
            'm7_moufang_quantale',
            m7_moufang_quantale,
            product_type=FiniteMoufangQuantale,
            kind='lattice',
            domain='lattice',
            tags={'finite', 'exact', 'alternative', 'flexible', 'moufang', 'quantale', 'non-associative', 'idempotent'},
            aliases=('M7',),
        ),
        _make_entry(
            'FiniteDifferentialKleene',
            FiniteDifferentialKleene,
            kind='semiring',
            domain='lattice',
            tags={'finite', 'exact', 'kleene', 'differential', 'idempotent', 'unital-drift'},
            aliases=('differential_kleene',),
            example=_ex_finite_differential_kleene,
        ),
        _make_entry(
            'd3_non_inner_drift',
            d3_non_inner_drift,
            product_type=FiniteDifferentialKleene,
            kind='semiring',
            domain='lattice',
            tags={'finite', 'exact', 'kleene', 'differential', 'idempotent', 'unital-drift'},
            aliases=('D3',),
        ),
        _make_entry(
            'dk4_unital_drift_kleene',
            dk4_unital_drift_kleene,
            product_type=FiniteDifferentialKleene,
            kind='semiring',
            domain='lattice',
            tags={'finite', 'exact', 'kleene', 'differential', 'idempotent', 'unital-drift'},
            aliases=('DK4',),
        ),
        _make_entry(
            'ShuffleDeconcatBialgebra',
            ShuffleDeconcatBialgebra,
            kind='hopf',
            domain='hopf',
            tags={'exact', 'hopf', 'bialgebra', 'kleene-hopf', 'idempotent', 'commutative', 'shuffle'},
            aliases=('shuffle_deconcat',),
        ),
        _make_entry(
            'ConcatUnshuffleBialgebra',
            ConcatUnshuffleBialgebra,
            kind='hopf',
            domain='hopf',
            tags={'exact', 'hopf', 'bialgebra', 'kleene-hopf', 'idempotent', 'cocommutative', 'unshuffle'},
            aliases=('concat_unshuffle',),
        ),
        _make_entry(
            'NonCommMatrixBialgebra',
            NonCommMatrixBialgebra,
            kind='hopf',
            domain='hopf',
            tags={'exact', 'hopf', 'bialgebra', 'kleene-hopf', 'idempotent', 'non-commutative', 'matrix'},
            aliases=('noncomm_matrix_bialgebra', 'O_nc'),
        ),
    ]

    return MappingProxyType({entry.key: entry for entry in entries})


@cache
def _lookup_index() -> Mapping[str, StructureEntry]:
    """Build case-insensitive lookup index across keys, aliases, target names, and unambiguous product names."""
    cat = _build_catalog()
    index: dict[str, StructureEntry] = {}

    # 1. Canonical keys (highest precedence)
    for key, entry in cat.items():
        index[key.lower()] = entry

    # 2. Explicit aliases
    for entry in cat.values():
        for alias in entry.aliases:
            index.setdefault(alias.lower(), entry)

    # 3. target.__name__
    for entry in cat.values():
        tname = getattr(entry.target, '__name__', '')
        if tname:
            index.setdefault(tname.lower(), entry)

    # 4. Suffix-stripped semiring names (e.g. 'tropicalsemiring' -> 'tropical')
    for entry in cat.values():
        tname = getattr(entry.target, '__name__', '')
        if tname.lower().endswith('semiring'):
            stripped = tname.lower().removesuffix('semiring')
            if stripped:
                index.setdefault(stripped, entry)

    # 5. Unambiguous product_type.__name__
    prod_counts: dict[str, int] = {}
    for entry in cat.values():
        pname = entry.product_type.__name__.lower()
        prod_counts[pname] = prod_counts.get(pname, 0) + 1
    for entry in cat.values():
        pname = entry.product_type.__name__.lower()
        if prod_counts[pname] == 1:
            index.setdefault(pname, entry)

    return MappingProxyType(index)


def catalog(
    *,
    domain: str | None = None,
    kind: str | None = None,
    protocol: type[Any] | None = None,
    law: type[Any] | None = None,
    tag: str | None = None,
    zero_arg: bool | None = None,
) -> Mapping[str, StructureEntry]:
    """Return a read-only `MappingProxyType[str, StructureEntry]` matching the optional filters.

    With no arguments, returns the full cached catalog directly with zero allocation.
    """
    full = _build_catalog()
    if domain is None and kind is None and protocol is None and law is None and tag is None and zero_arg is None:
        return full

    dom_l = domain.lower() if domain is not None else None
    kind_l = kind.lower() if kind is not None else None
    tag_l = tag.lower() if tag is not None else None

    filtered: dict[str, StructureEntry] = {}
    for key, entry in full.items():
        if dom_l is not None and entry.domain.lower() != dom_l:
            continue
        if kind_l is not None and entry.kind.lower() != kind_l:
            continue
        if protocol is not None and protocol not in entry.protocols:
            continue
        if law is not None and law not in entry.laws:
            continue
        if tag_l is not None and tag_l not in {t.lower() for t in entry.tags}:
            continue
        if zero_arg is not None and entry.zero_arg is not zero_arg:
            continue
        filtered[key] = entry
    return MappingProxyType(filtered)


def get(name: str) -> StructureEntry:
    """Resolve a structure name, alias, or class name (case-insensitive) to its StructureEntry.

    Raises:
        KeyError: If no matching structure exists, including close suggestions when available.
    """
    if not isinstance(name, str) or not name.strip():
        raise KeyError(f'Unknown structure {name!r}.')

    idx = _lookup_index()
    needle = name.strip().lower()
    if needle in idx:
        return idx[needle]

    stripped = needle.removesuffix('semiring')
    if stripped and stripped in idx:
        return idx[stripped]

    cat = _build_catalog()
    suggestions = difflib.get_close_matches(name.strip(), list(cat.keys()), n=5, cutoff=0.45)
    if not suggestions:
        lower_to_key = {k.lower(): k for k in cat}
        lower_hits = difflib.get_close_matches(needle, list(lower_to_key.keys()), n=5, cutoff=0.45)
        suggestions = [lower_to_key[h] for h in lower_hits]
    hint = f' Did you mean: {", ".join(suggestions)}?' if suggestions else ''
    raise KeyError(f"Unknown structure '{name}'.{hint}")


def describe(target: str | type[Any] | Any) -> StructureEntry:
    """Resolve a registry key, class, factory, or live instance to a `StructureEntry`.

    Falls back cleanly to on-the-fly AMDS and MRO introspection for unregistered
    user-defined structure classes or instances.
    """
    if isinstance(target, StructureEntry):
        return target
    if isinstance(target, str):
        return get(target)

    cat = _build_catalog()
    if isinstance(target, type) or inspect.isroutine(target):
        for entry in cat.values():
            if entry.target is target:
                return entry
        if isinstance(target, type):
            derived_protos, derived_laws = _derive_protocols_and_laws(target)
            kind, domain = _infer_kind_and_domain(target, derived_protos)
            return StructureEntry(
                key=target.__name__,
                target=target,
                product_type=target,
                kind=kind,
                domain=domain,
                protocols=derived_protos,
                laws=derived_laws,
                required_params=_extract_required_params(target),
                tags=frozenset({'unregistered'}),
            )
        fname = getattr(target, '__name__', type(target).__name__)
        return StructureEntry(
            key=fname,
            target=target,
            product_type=object,
            kind='custom',
            domain='custom',
            protocols=(),
            laws=(),
            required_params=_extract_required_params(target),
            tags=frozenset({'unregistered'}),
        )

    inst_cls = type(target)
    for entry in cat.values():
        if entry.target is inst_cls:
            return entry

    derived_protos, derived_laws = _derive_protocols_and_laws(inst_cls)
    kind, domain = _infer_kind_and_domain(inst_cls, derived_protos)
    return StructureEntry(
        key=inst_cls.__name__,
        target=inst_cls,
        product_type=inst_cls,
        kind=kind,
        domain=domain,
        protocols=derived_protos,
        laws=derived_laws,
        required_params=_extract_required_params(inst_cls),
        tags=frozenset({'unregistered'}),
    )


@cache
def domains() -> tuple[str, ...]:
    """Return a sorted, immutable tuple of all registered structure domains."""
    return tuple(sorted({entry.domain for entry in _build_catalog().values()}))


@cache
def kinds() -> tuple[str, ...]:
    """Return a sorted, immutable tuple of all registered algebraic kinds."""
    return tuple(sorted({entry.kind for entry in _build_catalog().values()}))


def protocols() -> Mapping[str, type[Any]]:
    """Return a read-only mapping of all canonical Layer-2 @runtime_checkable protocols."""
    return _build_protocols()


def laws() -> Mapping[str, type[Any]]:
    """Return a read-only mapping of all canonical Layer-1 Law* witness protocols."""
    return _build_laws()


def extend_catalog(
    entries: Mapping[str, StructureEntry],
    *,
    base: Mapping[str, StructureEntry] | None = None,
    override: bool = False,
) -> Mapping[str, StructureEntry]:
    """Return a new immutable `MappingProxyType` combining `base` with `entries`.

    Pure functional combiner: never mutates the built-in catalog or `base`.

    Args:
        entries: Additional `key -> StructureEntry` entries to merge.
        base: Optional base catalog mapping (defaults to `catalog()`).
        override: If False (default), raises `ValueError` on duplicate keys.

    Returns:
        A fresh read-only `MappingProxyType[str, StructureEntry]`.
    """
    source = _build_catalog() if base is None else base
    merged: dict[str, StructureEntry] = dict(source)
    for key, entry in entries.items():
        if not isinstance(entry, StructureEntry):
            raise TypeError(f"Expected StructureEntry for key '{key}', got {type(entry).__name__}.")
        if not override and key in merged:
            raise ValueError(f"Duplicate catalog key '{key}'. Pass override=True to replace an existing entry.")
        merged[key] = entry
    return MappingProxyType(merged)
