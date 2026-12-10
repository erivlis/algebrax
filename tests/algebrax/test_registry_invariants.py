"""
Falsifiable Registry Invariants & Architectural Isolation Tests (`algebrax.registry`).

Enforces all five Popper/Bacon invariants plus structural isolation guarantees:
- Immutability (`MappingProxyType`) across all registry and semiring catalog views.
- Unidirectional import isolation (fresh-process check + AST audit of `algebra/` and `display.py`).
- I-1: Reified runtime-checkable protocol and law types; no lawless isomer leakage.
- I-2: Protocol/law honesty (`isinstance` + `verify_structure`), star/Kleene anti-vacuity,
  and Popper negative-control falsifiability (`LawCommutative` on `CliffordAlgebra` fails).
- I-3: 100% AMDS docstring coverage across all registered classes and factory families.
- I-4: Completeness audit against `__all__` of all 10 audited domain packages.
- I-5: Bidirectional `zero_arg` contract and descriptive `Semiring.normalize()` errors.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import pathlib
import subprocess
import sys
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Literal, Protocol

import pytest

import algebrax.registry as reg
from algebrax.algebra import (
    AddCommMonoid,
    Band,
    CommGroup,
    CommGroupWithZero,
    CommMonoid,
    Group,
    GroupWithZero,
    LawCommutative,
    LawTotalInv,
    OpCommMonoid,
    Semigroup,
    Semiring,
    StandardField,
    StarSemiring,
    VectorSpace,
)
from algebrax.clifford import CliffordAlgebra
from algebrax.display import extract_algebraic_signature, get_algebraic_metadata
from algebrax.semiring import StandardSemiring, TropicalSemiring
from algebrax.semiring._registry import DOMAIN_TAGS, semiring_catalog
from algebrax.verification import (
    PROTOCOL_VERIFIERS,
    get_structure_fixture,
    verifiable_keys,
    verify_kleene_algebra_laws,
    verify_law_witnesses,
    verify_star_semiring_laws,
    verify_structure,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / 'src' / 'algebrax'

AUDITED_DOMAIN_MODULES: tuple[str, ...] = (
    'algebrax.algebra',
    'algebrax.semiring',
    'algebrax.clifford',
    'algebrax.group',
    'algebrax.lie',
    'algebrax.topology',
    'algebrax.category',
    'algebrax.variety',
    'algebrax.analysis',
    'algebrax.rep',
    'algebrax.lattice',
)

# Strictly documented non-0-cell classes exported in domain packages:
# Data containers/carriers, 1-cells (morphisms/functors/reps/sheaves), subobjects (ideals), solvers, warnings.
EXPLICIT_EXCLUSIONS: frozenset[str] = frozenset(
    {
        # Subobjects (Ideals)
        'GroebnerIdeal',
        'IntegerModuloIdeal',
        'KernelIdeal',
        'NilpotentIdeal',
        'PolynomialModulusIdeal',
        'PolynomialTruncationIdeal',
        'SubspaceLieIdeal',
        # 1-Cells (Morphisms, Functors, Representations, Sheaves, Adjunctions & Operators)
        'CallableHomomorphism',
        'CellularSheaf',
        'ClosureOperator',
        'ConstantSheaf',
        'ExplicitGroupRep',
        'ExplicitLieRep',
        'GaloisConnection',
        'InteriorOperator',
        'PolynomialMap',
        'QuiverRepresentation',
        'SemiringChangeOfBaseFunctor',
        'TransposeFunctor',
        # Data Containers, Carriers & Diagnostics
        'Cell',
        'Character',
        'CharacterTable',
        'Cochain',
        'CoeffectContext',
        'ConvergenceWarning',
        'DiscreteOrthogonalConnection',
        'FaceInclusion',
        'FilteredSimplicialComplex',
        'FiniteMatroid',
        'FinitePoset',
        'FormalConcept',
        'FormalContext',
        'HodgeDecomposition',
        'Implication',
        'MolienSeries',
        'PersistenceInterval',
        'RootSystem',
        'ScottDomain',
        'SemiringCoeffectTracker',
        'SimplicialComplex',
        'SparseChainComplex',
        'StructureConstants',
        'TropicalCellComplex',
        # Solvers / Functional-Analysis Verifiers
        'BanachContractionVerifier',
        'ReproducingKernelHilbertSpace',
    }
)


# ---------------------------------------------------------------------------
# 1. Immutability & Single Source of Truth
# ---------------------------------------------------------------------------


def test_registry_and_semiring_views_are_immutable_mapping_proxies() -> None:
    """All registry and semiring catalog views must return read-only MappingProxyType."""
    views: list[Any] = [
        reg.catalog(),
        reg.protocols(),
        reg.laws(),
        Semiring.catalog(),
        Semiring.registry(),
        semiring_catalog(),
        DOMAIN_TAGS,
        PROTOCOL_VERIFIERS,
    ]
    for view in views:
        assert isinstance(view, MappingProxyType)
        with pytest.raises(TypeError):
            view['__injected__'] = object()
        assert not hasattr(view, 'clear')


def test_semiring_catalog_and_domain_tags_project_from_registry() -> None:
    """Semiring.catalog(), semiring_catalog(), and DOMAIN_TAGS must stay synchronized with registry."""
    from algebrax.semiring._registry import _LEGACY_TO_REGISTRY_KEYS

    cat = Semiring.catalog()
    assert len(cat) == 33
    assert dict(cat) == dict(semiring_catalog())
    assert set(DOMAIN_TAGS.keys()) == set(cat.keys())
    for key, cls in cat.items():
        entry = reg.get(_LEGACY_TO_REGISTRY_KEYS.get(key, key))
        assert entry.target is cls
        assert DOMAIN_TAGS[key] == entry.domain


# ---------------------------------------------------------------------------
# 2. Unidirectional Import Isolation (Fresh Process + AST Audit)
# ---------------------------------------------------------------------------


def test_fresh_process_registry_import_loads_zero_verification_modules() -> None:
    """Importing algebrax.registry and building catalog() must load zero algebrax.verification modules."""
    code = (
        'import sys, algebrax.registry as r; '
        'cat = r.catalog(); '
        'assert len(cat) >= 90; '
        "leaked = [m for m in sys.modules if m == 'algebrax.verification' or m.startswith('algebrax.verification.')]; "
        'assert not leaked, f"Leaked verification modules: {leaked}"'
    )
    proc = subprocess.run(
        [sys.executable, '-c', code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f'Fresh-process isolation failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}'


def _collect_imports(py_path: pathlib.Path, *, top_level_only: bool) -> list[str]:
    """Parse Python AST and collect imported module paths."""
    tree = ast.parse(py_path.read_text(encoding='utf-8'), filename=str(py_path))
    nodes = tree.body if top_level_only else list(ast.walk(tree))
    imported: list[str] = []
    for node in nodes:
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    return imported


def test_ast_isolation_algebra_and_display_never_import_registry() -> None:
    """AST audit: src/algebrax/algebra/ has zero top-level registry imports; display.py has zero anywhere."""
    algebra_dir = SRC_ROOT / 'algebra'
    for py_file in sorted(algebra_dir.glob('*.py')):
        top_imports = _collect_imports(py_file, top_level_only=True)
        bad = [m for m in top_imports if m == 'algebrax.registry' or m.startswith('algebrax.registry.')]
        assert not bad, f'{py_file.name} has forbidden top-level registry import(s): {bad}'

    display_file = SRC_ROOT / 'display.py'
    all_display_imports = _collect_imports(display_file, top_level_only=False)
    bad_display = [m for m in all_display_imports if m == 'algebrax.registry' or m.startswith('algebrax.registry.')]
    assert not bad_display, f'display.py has forbidden registry import(s): {bad_display}'


# ---------------------------------------------------------------------------
# 3. Invariant I-1: Reified Runtime-Checkable Protocol & Law Types
# ---------------------------------------------------------------------------


def test_invariant_i1_reified_protocol_and_law_types() -> None:
    """Every protocol and law entry must be a runtime-checkable Protocol type without lawless isomer noise."""
    lawless_isomers = {
        Semigroup,
        Band,
        CommMonoid,
        AddCommMonoid,
        OpCommMonoid,
        VectorSpace,
    }

    for key, entry in reg.catalog().items():
        assert len(entry.protocols) >= 1, f'{key} has no declared protocols'
        for proto in entry.protocols:
            assert isinstance(proto, type), f'{key}: protocol {proto!r} is not a type'
            assert getattr(proto, '_is_protocol', False) is True, f'{key}: {proto.__name__} is not a Protocol'
            assert getattr(proto, '_is_runtime_protocol', False) is True, (
                f'{key}: {proto.__name__} is not @runtime_checkable'
            )
            if proto in lawless_isomers:
                assert proto in entry.product_type.__mro__, (
                    f'{key}: lawless isomer {proto.__name__} was spuriously inferred outside MRO'
                )
        for law in entry.laws:
            assert isinstance(law, type), f'{key}: law {law!r} is not a type'
            assert getattr(law, '_is_protocol', False) is True, f'{key}: {law.__name__} is not a Protocol'
            assert getattr(law, '_is_runtime_protocol', False) is True, (
                f'{key}: {law.__name__} is not @runtime_checkable'
            )

    # StandardSemiring must NOT claim StarSemiring (raises NotImplementedError on star)
    assert StarSemiring not in reg.get('Standard').protocols


# ---------------------------------------------------------------------------
# 4. Invariant I-2: Protocol & Law Honesty + Anti-Vacuity + Negative Control
# ---------------------------------------------------------------------------


def test_invariant_i2_protocol_and_law_honesty_across_all_entries() -> None:
    """Every entry's sample_instance() must satisfy isinstance for all protocols/laws and pass verify_structure()."""
    cat = reg.catalog()
    assert set(verifiable_keys()) == set(cat.keys())

    for key, entry in cat.items():
        inst = entry.sample_instance()
        for proto in entry.protocols:
            assert isinstance(inst, proto), f'{key}: sample_instance() failed isinstance(..., {proto.__name__})'
        for law in entry.laws:
            assert isinstance(inst, law), f'{key}: sample_instance() failed isinstance(..., {law.__name__})'

        report = verify_structure(key)
        assert report, f'{key}: verify_structure returned an empty report'
        failing = [(sec, ax_name) for sec, checks in report.items() for ax_name, ok in checks.items() if not ok]
        assert not failing, f'{key}: axiom verification failed on {failing}'


def test_invariant_i2_star_and_kleene_anti_vacuity() -> None:
    """verify_star_semiring_laws and verify_kleene_algebra_laws must fail (False) when 0 samples evaluate."""

    class AlwaysRaisingStar(TropicalSemiring):
        def star(self, a: float) -> float:
            raise ValueError('divergent everywhere')

    class AlwaysDivergentStar(TropicalSemiring):
        def star(self, a: float) -> float:
            return float('-inf')

    for broken in (AlwaysRaisingStar(), AlwaysDivergentStar()):
        star_res = verify_star_semiring_laws(broken, [1.0, 2.0, 3.0])
        assert star_res['left_conway'] is False
        assert star_res['right_conway'] is False

        kleene_res = verify_kleene_algebra_laws(broken, [1.0, 2.0, 3.0])
        assert kleene_res['left_conway'] is False
        assert kleene_res['right_conway'] is False


def test_invariant_i2_popper_negative_control_false_law_fails() -> None:
    """Attaching a false LawCommutative witness to non-commutative CliffordAlgebra must fail verification."""
    fixture = get_structure_fixture('Clifford')
    assert isinstance(fixture.instance, CliffordAlgebra)
    res = verify_law_witnesses(fixture.instance, (LawCommutative,), fixture.samples)
    assert res == {'LawCommutative': False}


def test_invariant_i2_group_vs_group_with_zero_honesty() -> None:
    """Registry separates Group/CommGroup (LawTotalInv) from Field/ZeroAdjoinedGroup (GroupWithZero)."""
    assert LawTotalInv in reg.laws().values()
    assert GroupWithZero in reg.protocols().values()
    assert CommGroupWithZero in reg.protocols().values()
    non_inf = reg._non_inferable_protocols()
    assert Group not in non_inf
    assert CommGroup not in non_inf

    sf_entry = reg.get('StandardField')
    assert CommGroupWithZero in sf_entry.protocols
    assert GroupWithZero in sf_entry.protocols
    assert Group not in sf_entry.protocols
    assert CommGroup not in sf_entry.protocols
    assert verify_law_witnesses(StandardField(float), (LawTotalInv,), (0.0, 1.0, 2.0)) == {'LawTotalInv': False}
    assert verify_law_witnesses(StandardField(float), (LawTotalInv,), (1.0, 2.0)) == {'LawTotalInv': False}

    zg_entry = reg.get('ZeroAdjoinedGroup')
    assert zg_entry.kind == 'group'
    assert zg_entry.domain == 'group'
    assert GroupWithZero in zg_entry.protocols
    assert Group not in zg_entry.protocols
    assert LawTotalInv not in zg_entry.laws

    zcg_entry = reg.get('ZeroAdjoinedCommGroup')
    assert CommGroupWithZero in zcg_entry.protocols
    assert GroupWithZero in zcg_entry.protocols
    assert CommGroup not in zcg_entry.protocols
    assert Group not in zcg_entry.protocols


# ---------------------------------------------------------------------------
# 5. Invariant I-3: 100% AMDS Coverage
# ---------------------------------------------------------------------------


def test_invariant_i3_full_amds_signature_coverage() -> None:
    """Every registered entry (classes + factories, including StandardField) must yield non-N/A AMDS metadata."""
    for key, entry in reg.catalog().items():
        sig = extract_algebraic_signature(entry)
        meta = get_algebraic_metadata(entry)
        assert sig is not None, f'{key} is missing an AMDS Algebraic Signature'
        assert sig.strip() != '', f'{key} has an empty AMDS Algebraic Signature'
        assert meta.signature != r'\text{N/A}', f'{key} resolved to N/A AMDS signature'
        assert meta.summary.strip() != '', f'{key} is missing a summary line'
        assert entry.signature == meta.signature
        assert entry.summary == meta.summary

    assert extract_algebraic_signature(reg.get('StandardField').target) is not None


# ---------------------------------------------------------------------------
# 6. Invariant I-4: Completeness Audit Across All Audited Domain Modules
# ---------------------------------------------------------------------------


def test_invariant_i4_completeness_audit_against_domain_exports() -> None:
    """Zero unregistered concrete Semiring subclasses or 0-cell algebraic structures outside EXPLICIT_EXCLUSIONS."""
    registered_targets = {entry.target for entry in reg.catalog().values()}

    # 1. Every concrete Semiring subclass in algebrax.semiring must be registered
    semiring_mod = importlib.import_module('algebrax.semiring')
    for name in getattr(semiring_mod, '__all__', ()):
        obj = getattr(semiring_mod, name)
        if inspect.isclass(obj) and not getattr(obj, '_is_protocol', False):
            assert obj in registered_targets, f'Unregistered concrete semiring class in algebrax.semiring: {name}'

    # 2. Every concrete non-protocol class across all audited domain modules must be registered or excluded
    unclassified: list[tuple[str, str]] = []
    seen_non_protocol_classes: set[str] = set()
    for mod_name in AUDITED_DOMAIN_MODULES:
        mod = importlib.import_module(mod_name)
        for name in getattr(mod, '__all__', ()):
            obj = getattr(mod, name)
            if inspect.isclass(obj) and not getattr(obj, '_is_protocol', False):
                seen_non_protocol_classes.add(name)
                if obj not in registered_targets and name not in EXPLICIT_EXCLUSIONS:
                    unclassified.append((mod_name, name))

    assert not unclassified, (
        f'Unregistered concrete classes found outside EXPLICIT_EXCLUSIONS: {unclassified}. '
        'Register them in algebrax.registry or classify them explicitly in EXPLICIT_EXCLUSIONS.'
    )

    # 3. Reverse check: EXPLICIT_EXCLUSIONS must not contain stale or nonexistent class names
    stale = sorted(EXPLICIT_EXCLUSIONS - seen_non_protocol_classes)
    assert not stale, f'Stale entries found in EXPLICIT_EXCLUSIONS (no longer exported): {stale}'


# ---------------------------------------------------------------------------
# 7. Invariant I-5: Bidirectional zero_arg Contract & Semiring.normalize()
# ---------------------------------------------------------------------------


def test_invariant_i5_bidirectional_zero_arg_contract() -> None:
    """zero_arg=True implies target() succeeds; zero_arg=False implies target() raises TypeError & sample succeeds."""
    for key, entry in reg.catalog().items():
        if entry.zero_arg:
            inst = entry.target()
            assert isinstance(inst, entry.product_type), f'{key}: zero-arg target() returned unexpected type'
        else:
            assert len(entry.required_params) > 0, f'{key}: zero_arg=False must list required_params'
            with pytest.raises(TypeError):
                entry.target()
            sample = entry.sample_instance()
            assert isinstance(sample, entry.product_type), f'{key}: sample_instance() returned unexpected type'


def test_invariant_i5_semiring_normalize_descriptive_type_error() -> None:
    """Semiring.normalize() must raise a descriptive TypeError naming required parameters for parameterized keys."""
    for key in ('Polynomial', 'MonoidAlgebra', 'QuotientMonoidAlgebra'):
        with pytest.raises(TypeError, match='coeff_semiring'):
            Semiring.normalize(key)

    # Zero-arg semiring keys still normalize cleanly
    assert isinstance(Semiring.normalize('Tropical'), TropicalSemiring)
    assert isinstance(Semiring.normalize(None), StandardSemiring)


# ---------------------------------------------------------------------------
# 8. Functional Registry API (`get`, `describe`, `extend_catalog`, filters)
# ---------------------------------------------------------------------------


def test_registry_functional_api_and_extend_catalog_purity() -> None:
    """Verify get(), describe(), domains(), kinds(), and pure functional extend_catalog()."""
    # Case-insensitive & alias lookup
    assert reg.get('tropical').key == 'Tropical'
    assert reg.get('TropicalSemiring').key == 'Tropical'
    assert reg.get('GF').key == 'GaloisField'

    # Unknown lookup suggests close matches
    with pytest.raises(KeyError, match='Tropical'):
        reg.get('Tropicl')

    # domains() / kinds() non-empty & sorted
    doms = reg.domains()
    knds = reg.kinds()
    assert doms == tuple(sorted(doms))
    assert len(doms) >= 10
    assert knds == tuple(sorted(knds))
    assert len(knds) >= 8

    # describe() works for key, class, instance, and unregistered custom class
    assert reg.describe('Tropical').key == 'Tropical'
    assert reg.describe(TropicalSemiring).key == 'Tropical'
    assert reg.describe(TropicalSemiring()).key == 'Tropical'

    class UnregisteredCustom:
        r"""User-defined custom algebra.

        Algebraic Signature:
            $\langle U, \oplus \rangle$
        """

    custom_desc = reg.describe(UnregisteredCustom)
    assert isinstance(custom_desc, reg.StructureEntry)
    assert custom_desc.key == 'UnregisteredCustom'
    assert 'unregistered' in custom_desc.tags
    assert r'\langle U, \oplus \rangle' in custom_desc.signature

    # extend_catalog() purity: does not mutate built-in catalog()
    base_len = len(reg.catalog())
    custom_entry = reg.StructureEntry(
        key='CustomExample',
        target=UnregisteredCustom,
        product_type=UnregisteredCustom,
        kind='algebra',
        domain='custom',
        protocols=(Semiring,),
        laws=(),
    )
    extended = reg.extend_catalog({'CustomExample': custom_entry})
    assert isinstance(extended, MappingProxyType)
    assert len(extended) == base_len + 1
    assert 'CustomExample' in extended
    assert 'CustomExample' not in reg.catalog()

    # Duplicate key rejected unless override=True
    with pytest.raises(ValueError, match='Duplicate catalog key'):
        reg.extend_catalog({'Tropical': reg.get('Tropical')})

    overridden = reg.extend_catalog({'Tropical': reg.get('Tropical')}, override=True)
    assert len(overridden) == base_len


def test_registry_catalog_filters_and_immutability() -> None:
    """Verify catalog() supports all orthogonal filters and returns immutable MappingProxyType views."""
    from algebrax.algebra import Field

    # Combined filters: protocol=Field, law=LawCommutative, tag='exact'
    exact_fields = reg.catalog(protocol=Field, law=LawCommutative, tag='exact')
    assert isinstance(exact_fields, MappingProxyType)
    assert {'GaloisField', 'ModularField', 'PAdicField'} <= set(exact_fields.keys())
    with pytest.raises(TypeError):
        exact_fields['__bad__'] = reg.get('Tropical')  # type: ignore[index]

    # Domain + kind + zero_arg filters
    opt_zero = reg.catalog(domain='optimization', kind='semiring', zero_arg=True)
    assert isinstance(opt_zero, MappingProxyType)
    assert 'Tropical' in opt_zero
    assert all(e.domain == 'optimization' and e.kind == 'semiring' and e.zero_arg for e in opt_zero.values())

    param_only = reg.catalog(zero_arg=False)
    assert 'Polynomial' in param_only
    assert 'Tropical' not in param_only
    assert all(not e.zero_arg for e in param_only.values())


def test_registry_bridge_popper_vacuity_guards() -> None:
    """Verify bridge helpers fail loudly instead of returning vacuous truth on empty/incomplete fixtures."""
    from algebrax.algebra import Algebra
    from algebrax.category import FiniteQuiver
    from algebrax.verification._registry_bridge import StructureFixture, _dispatch_protocol, _verify_quiver_laws

    # 1. Empty samples with non-empty laws must raise ValueError (not return {})
    with pytest.raises(ValueError, match='at least 1'):
        verify_law_witnesses(TropicalSemiring(), (LawCommutative,), ())

    # 2. Empty quiver (0 edges) must raise ValueError (not return vacuous True)
    empty_q = FiniteQuiver(vertices=(0, 1), edges=(), source_map={}, target_map={})
    with pytest.raises(ValueError, match='at least 1 arrow'):
        _verify_quiver_laws(empty_q)

    # 3. Missing scalar carriers for Algebra verification must raise ValueError (never silently skip)
    incomplete = StructureFixture(instance=CliffordAlgebra(2, 0, 0), samples=({}, {(): 1.0}))
    with pytest.raises(ValueError, match='scalars'):
        _dispatch_protocol(Algebra, incomplete, tol=1e-7)


def test_protocol_extra_attrs_python311_compatibility(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify _protocol_attrs/_protocol_extra_attrs work identically without __protocol_attrs__ (Python 3.11)."""
    import typing
    from typing import Protocol, runtime_checkable

    from algebrax.algebra import CompleteLattice, HasJoin, HeytingAlgebra

    # Direct extra attributes beyond Has*/Law* mixins must be detected on all Python versions
    assert reg._protocol_extra_attrs(HeytingAlgebra) == frozenset({'pseudo_complement'})
    assert reg._protocol_extra_attrs(CompleteLattice) == frozenset({'join_all', 'meet_all'})
    # Semiring's explicit __protocol_attrs__ exclusion of utility classmethods must still hold
    assert reg._protocol_extra_attrs(Semiring) == frozenset()
    # LukasiewiczMVAlgebra lacks pseudo_complement and must never infer HeytingAlgebra
    assert HeytingAlgebra not in reg.get('LukasiewiczMVAlgebra').protocols

    # Exercise fallback paths when __protocol_attrs__ is absent (Python 3.11 behavior)
    @runtime_checkable
    class _LocalProto(HasJoin[Any], Protocol):
        def extra_op(self, x: Any) -> Any: ...

    if '__protocol_attrs__' in _LocalProto.__dict__:
        delattr(_LocalProto, '__protocol_attrs__')

    assert reg._protocol_extra_attrs(_LocalProto) == frozenset({'extra_op'})

    # Also exercise pure MRO fallback if typing._get_protocol_attrs is unavailable
    monkeypatch.setattr(typing, '_get_protocol_attrs', None, raising=False)
    assert reg._protocol_extra_attrs(_LocalProto) == frozenset({'extra_op'})


# ---------------------------------------------------------------------------
# 9. Wave A Architectural Governance Meta-Tests (EP-0001 / EP-0003 / EP-0005)
# ---------------------------------------------------------------------------

_WAVE_C_ALGEBRA_FIXTURES_WITHOUT_SCALARS: frozenset[str] = frozenset({'CoordinateHopfAlgebra'})

_AUDITED_PROTOCOLS_WITHOUT_DIRECT_VERIFIER: frozenset[str] = frozenset(
    {
        'AddCommMonoid',
        'AddGroup',
        'AddMagma',
        'AddMonoid',
        'AddSemigroup',
        'Band',
        'CartesianCategory',
        'CartesianClosedCategory',
        'CommMonoid',
        'CommSemiring',
        'GroupAction',
        'Magma',
        'Module',
        'Monoid',
        'OpCommMonoid',
        'OpMagma',
        'OpMonoid',
        'OpSemigroup',
        'PoissonAlgebra',
        'Quasigroup',
        'Semigroup',
        'Semimodule',
        'SmoothableVariety',
        'VectorSpace',
    }
)

_WAVE_C_SAMPLE_FIXTURE_STATE_DRIFT: frozenset[str] = frozenset(
    {
        'BinomialConvolution',
        'CellPosetCategory',
        'CommGrothendieckRing',
        'GrothendieckGroup',
        'GrothendieckRing',
        'KCollapsed',
        'LawvereMetricCategory',
        'Modular',
        'MonoidAlgebraSemiring',
        'MultivariateBinomialConvolution',
        'MultivariateMoment',
        'OppositeCategory',
        'Polynomial',
        'QuantumClifford',
        'QuotientMonoidAlgebraSemiring',
        'RelationActionAlgebra',
        'Standard',
        'StandardField',
        'StatisticalMoment',
    }
)

_WAVE_CD_UNGUARDED_CONSTRUCTOR_CALLS: frozenset[str] = frozenset(
    {
        'CliffordAlgebra(-1, 0, 0)',
        'MonoidAlgebra(CliffordAlgebra(2,0,0))',
        'PAdicField(2.0, 2.5)',
        'PolynomialAlgebra(TropicalSemiring())',
        'QuotientRing(StandardField(float), object())',
        'QuotientRing(TropicalSemiring(), IntegerModuloIdeal(5))',
        'StandardField(bool)',
        'StandardField(int)',
    }
)


def _state_signature(obj: Any, *, depth: int = 0) -> Any:
    """Deterministic structural snapshot of an algebraic instance's defining constructor state."""
    if depth >= 4:
        return type(obj).__name__
    if obj is None or isinstance(obj, (bool, int, float, complex, str, bytes, type)):
        return (type(obj).__name__, obj)
    if isinstance(obj, (tuple, list)):
        return (type(obj).__name__, tuple(_state_signature(e, depth=depth + 1) for e in obj))
    if isinstance(obj, (set, frozenset)):
        return (
            type(obj).__name__,
            tuple(sorted(repr(_state_signature(e, depth=depth + 1)) for e in obj)),
        )
    if isinstance(obj, Mapping):
        return (
            'Mapping',
            tuple(sorted((repr(k), _state_signature(v, depth=depth + 1)) for k, v in obj.items())),
        )
    if callable(obj) and not hasattr(obj, '__dict__'):
        return ('callable', getattr(obj, '__name__', type(obj).__name__))
    if hasattr(obj, '__dict__'):
        ignored = {'_zero_pred', '_cache', '_is_zero'}
        fields = tuple(
            (k, _state_signature(v, depth=depth + 1))
            for k, v in sorted(obj.__dict__.items())
            if k not in ignored
        )
        return (type(obj).__name__, fields)
    return type(obj).__name__


class _SubAddDummy:
    zero = 0

    def add(self, a: int, b: int) -> int:
        return a - b

    def neg(self, a: int) -> int:
        return -a

    def mul(self, a: int, b: int) -> int:
        return 2 * a + b


class _NonAltDummy:
    zero = 0

    def add(self, a: int, b: int) -> int:
        return a + b

    def neg(self, a: int) -> int:
        return -a

    def mul(self, a: int, b: int) -> int:
        return a - b


class _CommNonJordanDummy:
    """Commutative magma failing ONLY the Jordan identity: (a o b) o a^2 != a o (b o a^2)."""

    zero = 0

    def add(self, a: int, b: int) -> int:
        return a + b

    def neg(self, a: int) -> int:
        return -a

    def mul(self, a: int, b: int) -> int:
        return (a + b) ** 2


class _AnticommNonMalcevDummy:
    """Anticommutative 3D skew-bracket ([e1,e2]=e2, [e1,e3]=e1, [e2,e3]=e2) failing ONLY the Malcev identity."""

    zero = (0.0, 0.0, 0.0)

    def add(self, a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
        return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

    def neg(self, a: tuple[float, float, float]) -> tuple[float, float, float]:
        return (-a[0], -a[1], -a[2])

    def mul(self, a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
        c0 = a[0] * b[2] - a[2] * b[0]
        c1 = (a[0] * b[1] - a[1] * b[0]) + (a[1] * b[2] - a[2] * b[1])
        return (c0, c1, 0.0)


class _NonCocommDummy:
    def coproduct(self, x: float) -> dict[tuple[int, int], float]:
        return {(0, 1): x}


class _BrokenLieDummy:
    zero = 0.0

    def add(self, a: float, b: float) -> float:
        return a + b

    def neg(self, a: float) -> float:
        return -a

    def sub(self, a: float, b: float) -> float:
        return a - b

    def smul(self, r: float, a: float) -> float:
        return r * a

    def mul(self, a: float, b: float) -> float:
        return a + b

    def bracket(self, a: float, b: float) -> float:
        return a + b


class _BrokenCompleteDummy:
    bot = 0
    top = 2

    def join(self, a: int, b: int) -> int:
        return max(a, b)

    def meet(self, a: int, b: int) -> int:
        return min(a, b)

    def complement(self, a: int) -> int:
        return a

    def join_all(self, xs: Any) -> int:
        return 0

    def meet_all(self, xs: Any) -> int:
        return 2


def _build_law_negative_controls() -> dict[type[Any], tuple[Any, tuple[Any, ...]]]:
    """Build isolated Popper negative-control counterexamples for all 19 registered Law* mixins."""
    from algebrax.algebra import (
        LawAddAssociative,
        LawAddCommutative,
        LawAlternative,
        LawAnticommutative,
        LawAssociative,
        LawCocommutative,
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
        OctonionAlgebra,
    )
    from algebrax.lattice import benzene_o6, diamond_m3, f5_flexible_non_moufang, pentagon_n5

    cl2 = CliffordAlgebra(2, 0, 0)
    octo = OctonionAlgebra()
    r_field = StandardField(float)
    sub_dummy = _SubAddDummy()
    n5 = pentagon_n5()
    m3 = diamond_m3()
    o6 = benzene_o6()
    f5 = f5_flexible_non_moufang()
    broken_complete = _BrokenCompleteDummy()
    malcev_samples = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    return {
        LawCommutative: (cl2, ({(1,): 1.0}, {(2,): 1.0})),
        LawAssociative: (octo, ({1: 1.0}, {2: 1.0}, {4: 1.0})),
        LawAddAssociative: (sub_dummy, (1, 2, 3)),
        LawAddCommutative: (sub_dummy, (1, 2)),
        LawIdempotent: (r_field, (1.0, 2.0)),
        LawAnticommutative: (r_field, (1.0, 2.0)),
        LawJordan: (_CommNonJordanDummy(), (0, 1)),
        LawAlternative: (_NonAltDummy(), (1, 2)),
        LawFlexible: (sub_dummy, (1, 2)),
        LawMoufang: (f5, tuple(f5.elements)),
        LawCocommutative: (_NonCocommDummy(), (1.0,)),
        LawMalcev: (_AnticommNonMalcevDummy(), malcev_samples),
        LawLie: (_BrokenLieDummy(), (1.0, 2.0, 3.0)),
        LawModular: (n5, tuple(n5.elements)),
        LawDistributive: (m3, tuple(m3.elements)),
        LawOrthomodular: (o6, tuple(o6.elements)),
        LawComplete: (broken_complete, (0, 1, 2)),
        LawComplemented: (broken_complete, (0, 1, 2)),
        LawTotalInv: (r_field, (0.0, 1.0, 2.0)),
    }


def test_algebra_fixtures_have_commutative_scalar_rings() -> None:
    """Meta-test 5 (EP-0003 / EP-0005): Registered Algebra/NonAssocAlgebra fixtures must use CommRing scalars."""
    from algebrax.algebra import Algebra, CommRing, NonAssocAlgebra
    from algebrax.verification import verify_comm_ring_laws

    missing_or_invalid: set[str] = set()
    for key, entry in reg.catalog().items():
        if Algebra in entry.protocols or NonAssocAlgebra in entry.protocols:
            fix = get_structure_fixture(key)
            if fix.scalars is None or not isinstance(fix.scalars, CommRing) or len(fix.scalar_samples) < 2:
                missing_or_invalid.add(key)
                continue
            res = verify_comm_ring_laws(
                fix.scalars,
                fix.scalar_samples,
                min_count=2,
            )
            if not all(res.values()):
                missing_or_invalid.add(key)

    assert missing_or_invalid == _WAVE_C_ALGEBRA_FIXTURES_WITHOUT_SCALARS, (
        'Algebra/NonAssocAlgebra fixtures with missing or non-CommRing scalars drifted.\n'
        f'  New regressions: {sorted(missing_or_invalid - _WAVE_C_ALGEBRA_FIXTURES_WITHOUT_SCALARS)}\n'
        f'  Fixed (remove from allowlist): {sorted(_WAVE_C_ALGEBRA_FIXTURES_WITHOUT_SCALARS - missing_or_invalid)}'
    )


def test_law_witness_completeness_and_negative_controls() -> None:
    """Meta-test 6 (EP-0003): 100% of reg.laws() have verifiers & isolated Popper falsifiers."""
    from algebrax.algebra import LawJordan, LawLie, LawMalcev
    from algebrax.verification import verify_jordan_laws, verify_malcev_laws

    # 1. Every registered protocol is either in PROTOCOL_VERIFIERS or explicitly audited
    unmapped = frozenset(name for name, proto in reg.protocols().items() if proto not in PROTOCOL_VERIFIERS)
    assert unmapped == _AUDITED_PROTOCOLS_WITHOUT_DIRECT_VERIFIER, (
        'Unmapped protocols in reg.protocols() drifted from audited ledger.\n'
        f'  New unmapped protocols: {sorted(unmapped - _AUDITED_PROTOCOLS_WITHOUT_DIRECT_VERIFIER)}\n'
        f'  Now verified (remove from ledger): {sorted(_AUDITED_PROTOCOLS_WITHOUT_DIRECT_VERIFIER - unmapped)}'
    )

    # 2. Popper negative-control counterexamples for 100% of all 19 Law* mixins
    negative_controls = _build_law_negative_controls()
    assert set(negative_controls.keys()) == set(reg.laws().values()), (
        'Every Law* mixin in reg.laws() must have a Popper negative-control counterexample.'
    )

    # Explicitly assert isolated identity falsification for composite Jordan & Malcev verifiers
    jordan_dummy, jordan_samples = negative_controls[LawJordan]
    assert verify_jordan_laws(jordan_dummy, jordan_samples, min_count=2) == {
        'commutativity': True,
        'jordan_identity': False,
    }
    malcev_dummy, malcev_samples = negative_controls[LawMalcev]
    assert verify_malcev_laws(malcev_dummy, malcev_samples, min_count=3) == {
        'anticommutativity': True,
        'malcev_identity': False,
    }

    for law, (counterexample, samples) in negative_controls.items():
        verdict = verify_law_witnesses(counterexample, (law,), samples)
        assert verdict == {law.__name__: False}, (
            f'Popper negative control failed: {law.__name__} was not falsified on '
            f'{type(counterexample).__name__}: {verdict}'
        )

    # 3. Also exercise LawLie with scalar_samples passed as a single-use generator (EP-0003 §1.2)
    r_field = StandardField(float)
    lie_scalar_verdict = verify_law_witnesses(
        _BrokenLieDummy(),
        (LawLie,),
        (1.0, 2.0, 3.0),
        scalars=r_field,
        scalar_samples=(s for s in (0.0, 1.0, 2.0)),
    )
    assert lie_scalar_verdict == {'LawLie': False}

    # 4. Unrecognized Law* protocols must raise ValueError rather than silently returning {}
    class _UnrecognizedLaw(Protocol):
        @property
        def is_unrecognized(self) -> Literal[True]:
            return True

    with pytest.raises(ValueError, match='Unrecognized or unsupported Law\\* witness'):
        verify_law_witnesses(r_field, (_UnrecognizedLaw,), (0.0, 1.0))


def test_registry_sample_fixture_parity_and_negative_constructor_guards() -> None:
    """Meta-test 7 (EP-0001 / EP-0003): Sample-fixture parity and negative constructor-guard matrix."""
    from algebrax.algebra import (
        CommGrothendieckRing,
        CommMonoidAlgebra,
        CommPolynomialAlgebra,
        CommQuotientRing,
        GaloisField,
        IntegerModuloIdeal,
        ModularField,
        MonoidAlgebra,
        PAdicField,
        PolynomialAlgebra,
        PolynomialModulusIdeal,
        QuotientRing,
    )
    from algebrax.semiring import KCollapsedSemiring

    # 1. Sample-fixture type & constructor-state parity across 100% of registered entries
    state_drift: set[str] = set()
    for key, entry in reg.catalog().items():
        sample = entry.sample_instance()
        fixture = get_structure_fixture(key)
        assert type(sample) is type(fixture.instance), (
            f'{key}: sample_instance() type {type(sample).__name__} != fixture type {type(fixture.instance).__name__}'
        )
        for proto in entry.protocols:
            assert isinstance(sample, proto), f'{key}: sample_instance() failed isinstance(..., {proto.__name__})'
        if _state_signature(sample) != _state_signature(fixture.instance):
            state_drift.add(key)

    assert state_drift == _WAVE_C_SAMPLE_FIXTURE_STATE_DRIFT, (
        'Sample-vs-fixture constructor-state parity drifted from Wave C allowlist.\n'
        f'  New parity divergences: {sorted(state_drift - _WAVE_C_SAMPLE_FIXTURE_STATE_DRIFT)}\n'
        f'  Aligned (remove from allowlist): {sorted(_WAVE_C_SAMPLE_FIXTURE_STATE_DRIFT - state_drift)}'
    )

    # 2. Hardened constructor negative-guard matrix (must raise TypeError or ValueError)
    cl2 = CliffordAlgebra(2, 0, 0)
    trop = TropicalSemiring()
    mod5 = ModularField(5)
    r_field = StandardField(float)
    guarded_bad_calls: list[tuple[str, Any, tuple[type[Exception], ...]]] = [
        ('CommPolynomialAlgebra(Tropical)', lambda: CommPolynomialAlgebra(trop), (TypeError,)),
        ('CommPolynomialAlgebra(Clifford)', lambda: CommPolynomialAlgebra(cl2), (TypeError,)),
        ('PolynomialModulusIdeal(Tropical)', lambda: PolynomialModulusIdeal(trop, {0: 1.0, 2: 1.0}), (TypeError,)),
        (
            'PolynomialModulusIdeal(Clifford)',
            lambda: PolynomialModulusIdeal(cl2, {0: {(): 1.0}, 2: {(): 1.0}}),
            (TypeError,),
        ),
        ('PolynomialModulusIdeal(zero)', lambda: PolynomialModulusIdeal(mod5, {}), (ValueError,)),
        ('CommQuotientRing(Clifford)', lambda: CommQuotientRing(cl2, IntegerModuloIdeal(6)), (TypeError,)),
        ('CommMonoidAlgebra(Clifford)', lambda: CommMonoidAlgebra(cl2), (TypeError,)),
        ('CommGrothendieckRing(Clifford)', lambda: CommGrothendieckRing(cl2), (TypeError,)),
        ('ModularField(4)', lambda: ModularField(4), (ValueError,)),
        ('GaloisField(2, reducible)', lambda: GaloisField(2, [1, 0, 1]), (ValueError,)),
        ('KCollapsedSemiring(-1)', lambda: KCollapsedSemiring(-1), (ValueError,)),
    ]
    for label, factory, exc_types in guarded_bad_calls:
        try:
            factory()
        except exc_types:
            continue
        pytest.fail(f'Constructor guard failed: {label} did not raise {exc_types}')

    # 3. Explicitly tracked Wave C/D unguarded constructor debt (must shrink as Waves C & D harden constructors)
    tracked_debt_calls: list[tuple[str, Any]] = [
        ('CliffordAlgebra(-1, 0, 0)', lambda: CliffordAlgebra(-1, 0, 0)),
        ('StandardField(int)', lambda: StandardField(int)),
        ('StandardField(bool)', lambda: StandardField(bool)),
        ('PolynomialAlgebra(TropicalSemiring())', lambda: PolynomialAlgebra(trop)),
        ('MonoidAlgebra(CliffordAlgebra(2,0,0))', lambda: MonoidAlgebra(cl2)),
        ('PAdicField(2.0, 2.5)', lambda: PAdicField(2.0, 2.5)),  # type: ignore[arg-type]
        ('QuotientRing(StandardField(float), object())', lambda: QuotientRing(r_field, object())),  # type: ignore[arg-type]
        ('QuotientRing(TropicalSemiring(), IntegerModuloIdeal(5))', lambda: QuotientRing(trop, IntegerModuloIdeal(5))),
    ]
    still_unguarded: set[str] = set()
    for label, factory in tracked_debt_calls:
        try:
            factory()
        except (TypeError, ValueError):
            continue
        still_unguarded.add(label)

    assert still_unguarded == _WAVE_CD_UNGUARDED_CONSTRUCTOR_CALLS, (
        'Wave C/D unguarded constructor debt changed.\n'
        f'  New unguarded regressions: {sorted(still_unguarded - _WAVE_CD_UNGUARDED_CONSTRUCTOR_CALLS)}\n'
        f'  Hardened (promote to guarded_bad_calls & remove from debt): '
        f'{sorted(_WAVE_CD_UNGUARDED_CONSTRUCTOR_CALLS - still_unguarded)}'
    )



