r"""
Order-theoretic, lattice, matroid, and non-classical logic law verifiers: poset axioms, modularity,
distributivity, completeness, Birkhoff representation duality, Rota Zeta/Möbius inversion,
Galois connections, closure/interior operators, Knaster-Tarski fixed points, FCA bases,
Heyting algebras, MV-algebras, ortholattices, orthomodular lattices, residuated lattices,
matroid rank axioms, Whitney-Rota geometric lattice cryptomorphism, and Tutte identities.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Hashable, Iterable, Sequence
from typing import Any, TypeVar

from algebrax.algebra._lattice import (
    CompleteLattice,
    HeytingAlgebra,
    Lattice,
    MVAlgebra,
    Ortholattice,
    OrthomodularLattice,
    ResiduatedLattice,
)
from algebrax.algebra._ring import Ring
from algebrax.lattice._fca import FormalContext, Implication, _lin_closure, _next_closure_step
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._galois import (
    ClosureOperator,
    GaloisConnection,
    InteriorOperator,
    greatest_fixpoint,
    least_fixpoint,
    tarski_fixpoints,
)
from algebrax.lattice._matroid import FiniteMatroid, matroid_from_geometric_lattice
from algebrax.lattice._poset import FinitePoset, _is_ring_zero, _ring_int_scale
from algebrax.matrix.core import dot as matrix_dot
from algebrax.typing import SparseVector
from algebrax.verification._common import _require_samples, semiring_elements_equal
from algebrax.verification._magma_group import (
    verify_bounded_lattice_laws,
    verify_distributive_lattice_laws,
    verify_lattice_laws,
)

T = TypeVar('T', bound=Hashable)
V = TypeVar('V')
A = TypeVar('A', bound=Hashable)
B = TypeVar('B', bound=Hashable)
G = TypeVar('G', bound=Hashable)
M = TypeVar('M', bound=Hashable)


def _resolve_lattice_samples(
    lattice: Any,
    samples: Iterable[V] | None,
    min_count: int,
) -> list[V]:
    """Resolve explicit samples or default to a finite lattice's elements."""
    raw = lattice.elements if samples is None and hasattr(lattice, 'elements') else samples
    if raw is None:
        raise ValueError('samples must be provided for structures without an .elements attribute.')
    return _require_samples(raw, min_count=min_count)


def verify_poset_laws(
    poset: FinitePoset[T] | FiniteLattice[T],
    samples: Iterable[T] | None = None,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Verify partial-order axioms on a poset: reflexivity, antisymmetry, and transitivity."""
    raw = poset.elements if samples is None else samples
    elements = _require_samples(raw, min_count=min_count)
    leq = poset.leq

    reflexive = all(leq(a, a) for a in elements)
    antisymmetric = all((not (leq(a, b) and leq(b, a))) or (a == b) for a, b in itertools.product(elements, repeat=2))
    transitive = all((not (leq(a, b) and leq(b, c))) or leq(a, c) for a, b, c in itertools.product(elements, repeat=3))
    return {
        'reflexivity': reflexive,
        'antisymmetry': antisymmetric,
        'transitivity': transitive,
    }


def verify_modular_laws(
    lattice: Lattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify lattice laws plus Dedekind modularity: $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    res = verify_lattice_laws(lattice, elements, tol=tol, min_count=min_count)
    join = lattice.join
    meet = lattice.meet

    modular = True
    for a, b, c in itertools.product(elements, repeat=3):
        if semiring_elements_equal(join(a, c), c, tol):
            lhs = join(a, meet(b, c))
            rhs = meet(join(a, b), c)
            if not semiring_elements_equal(lhs, rhs, tol):
                modular = False
                break

    res['modularity'] = modular
    return res


def verify_distributive_laws(
    lattice: Lattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify lattice laws plus mutual distributivity of meet and join."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    return verify_distributive_lattice_laws(lattice, elements, tol=tol, min_count=min_count)  # type: ignore[arg-type]


def verify_complete_lattice_laws(
    lattice: CompleteLattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 1,
) -> dict[str, bool]:
    r"""Verify bounded lattice laws plus empty and finite subset supremum/infimum consistency."""
    elements = _resolve_lattice_samples(lattice, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(lattice, elements, tol=tol, min_count=min_count)
    join = lattice.join
    meet = lattice.meet
    join_all = lattice.join_all
    meet_all = lattice.meet_all

    empty_join_ok = semiring_elements_equal(join_all(()), lattice.bot, tol)
    empty_meet_ok = semiring_elements_equal(meet_all(()), lattice.top, tol)

    subsets: list[tuple[V, ...]] = [(x,) for x in elements]
    subsets.extend(itertools.combinations(elements, 2))
    subsets.append(tuple(elements))

    sup_ok = True
    inf_ok = True
    for sub in subsets:
        sup_val = join_all(sub)
        inf_val = meet_all(sub)

        iter_sup = lattice.bot
        iter_inf = lattice.top
        for item in sub:
            iter_sup = join(iter_sup, item)
            iter_inf = meet(iter_inf, item)

        if not semiring_elements_equal(sup_val, iter_sup, tol):
            sup_ok = False
        if not semiring_elements_equal(inf_val, iter_inf, tol):
            inf_ok = False
        for item in sub:
            if not semiring_elements_equal(join(item, sup_val), sup_val, tol):
                sup_ok = False
            if not semiring_elements_equal(meet(item, inf_val), inf_val, tol):
                inf_ok = False

    res['empty_join_is_bot'] = empty_join_ok
    res['empty_meet_is_top'] = empty_meet_ok
    res['subset_supremum'] = sup_ok
    res['subset_infimum'] = inf_ok
    return res


def verify_birkhoff_duality(lattice: FiniteLattice[T]) -> dict[str, bool]:
    r"""Verify Birkhoff's Representation Theorem $L \cong \mathcal{O}(J(L))$ for a finite lattice."""
    if not isinstance(lattice, FiniteLattice):
        raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')

    if not lattice.is_distributive():
        return {
            'is_distributive': False,
            'cardinality_match': False,
            'bijection_round_trip': False,
            'join_homomorphism': False,
            'meet_homomorphism': False,
        }

    if len(lattice) == 1:
        return {
            'is_distributive': True,
            'cardinality_match': True,
            'bijection_round_trip': True,
            'join_homomorphism': True,
            'meet_homomorphism': True,
        }

    j_poset = lattice.birkhoff_dual()
    ideal_lat = j_poset.order_ideal_lattice()
    j_elems = j_poset.elements
    ideal_set = set(ideal_lat.elements)

    eta: dict[T, frozenset[T]] = {x: frozenset(j for j in j_elems if lattice.leq(j, x)) for x in lattice.elements}

    card_ok = len(ideal_lat) == len(lattice)
    round_trip_ok = all(eta[x] in ideal_set and lattice.join_all(eta[x]) == x for x in lattice.elements) and all(
        eta[lattice.join_all(ideal)] == ideal for ideal in ideal_lat.elements
    )

    join_hom_ok = all(
        eta[lattice.join(x, y)] == (eta[x] | eta[y]) for x, y in itertools.product(lattice.elements, repeat=2)
    )
    meet_hom_ok = all(
        eta[lattice.meet(x, y)] == (eta[x] & eta[y]) for x, y in itertools.product(lattice.elements, repeat=2)
    )

    return {
        'is_distributive': True,
        'cardinality_match': card_ok,
        'bijection_round_trip': round_trip_ok,
        'join_homomorphism': join_hom_ok,
        'meet_homomorphism': meet_hom_ok,
    }


def verify_rota_mobius_inversion(
    poset: FinitePoset[T] | FiniteLattice[T],
    signal: SparseVector[T, Any] | None = None,
    ring: Ring[Any] | None = None,
    tol: float = 1e-7,
) -> dict[str, bool]:
    r"""Verify Rota incidence algebra inversion $\zeta \mu = \mu \zeta = I$ and transform round-trips."""
    zeta = poset.zeta_matrix()
    mu = poset.mobius_matrix()
    identity = {e: {e: 1} for e in poset.elements}

    right_inv = semiring_elements_equal(matrix_dot(zeta, mu), identity, tol)
    left_inv = semiring_elements_equal(matrix_dot(mu, zeta), identity, tol)

    if signal is None:
        if ring is None:
            sig: dict[T, Any] = {e: idx + 1 for idx, e in enumerate(poset.elements)}
        else:
            sig = {}
            for idx, e in enumerate(poset.elements):
                val = _ring_int_scale(ring, ring.one, idx + 1)
                if not _is_ring_zero(ring, val):
                    sig[e] = val
            if not sig:
                sig = {poset.elements[0]: ring.one}
    else:
        if ring is None:
            sig = {k: v for k, v in signal.items() if v != 0}
        else:
            sig = {k: v for k, v in signal.items() if not _is_ring_zero(ring, v)}
        if not sig:
            raise ValueError('signal must contain at least one non-zero entry for non-vacuous Rota verification.')

    recovered_z = poset.mobius_transform(poset.zeta_transform(sig, ring=ring), ring=ring)
    recovered_m = poset.zeta_transform(poset.mobius_transform(sig, ring=ring), ring=ring)

    return {
        'zeta_mobius_right_inverse': right_inv,
        'zeta_mobius_left_inverse': left_inv,
        'mobius_inverts_zeta_transform': semiring_elements_equal(recovered_z, sig, tol),
        'zeta_inverts_mobius_transform': semiring_elements_equal(recovered_m, sig, tol),
    }


def verify_galois_connection(conn: GaloisConnection[A, B]) -> dict[str, bool]:
    r"""Verify monotone Galois connection laws, unit/counit inequalities, and fixed-point isomorphism.

    Checks monotonicity of `lower` and `upper`, the adjunction equivalence
    $f(a) \le_Q b \iff a \le_P g(b)$ independently (without trusting cached state), unit/counit bounds
    ($a \le_P g(f(a))$, $f(g(b)) \le_Q b$), and the canonical order isomorphism
    $\operatorname{Fix}(g \circ f) \cong \operatorname{Fix}(f \circ g)$.
    """
    if not isinstance(conn, GaloisConnection):
        raise TypeError(f'Expected GaloisConnection, got {type(conn).__name__}.')

    src = conn.source
    tgt = conn.target
    f = conn.lower
    g = conn.upper

    lower_monotone = all(tgt.leq(f(u), f(v)) for u, v in src.covers())
    upper_monotone = all(src.leq(g(u), g(v)) for u, v in tgt.covers())
    adj_ok = all(tgt.leq(f(a), b) == src.leq(a, g(b)) for a in src.elements for b in tgt.elements)
    unit_ok = all(src.leq(a, g(f(a))) for a in src.elements)
    counit_ok = all(tgt.leq(f(g(b)), b) for b in tgt.elements)

    fix_c = [a for a in src.elements if g(f(a)) == a]
    fix_k = [b for b in tgt.elements if f(g(b)) == b]
    fix_k_set = set(fix_k)
    fix_c_set = set(fix_c)
    iso_ok = (
        len(fix_c) == len(fix_k)
        and all(f(a) in fix_k_set and g(f(a)) == a for a in fix_c)
        and all(g(b) in fix_c_set and f(g(b)) == b for b in fix_k)
        and all(src.leq(a1, a2) == tgt.leq(f(a1), f(a2)) for a1, a2 in itertools.product(fix_c, repeat=2))
    )

    return {
        'lower_monotone': lower_monotone,
        'upper_monotone': upper_monotone,
        'adjunction_equivalence': adj_ok,
        'unit_inflationary': unit_ok,
        'counit_deflationary': counit_ok,
        'closed_open_isomorphism': iso_ok,
    }


def verify_closure_operator(op: ClosureOperator[T]) -> dict[str, bool]:
    r"""Verify Moore closure axioms: extensivity, monotonicity, idempotence, and meet-closure."""
    if not isinstance(op, ClosureOperator):
        raise TypeError(f'Expected ClosureOperator, got {type(op).__name__}.')

    poset = op.poset
    elems = poset.elements

    extensive = all(poset.leq(x, op(x)) for x in elems)
    monotone = all(poset.leq(op(u), op(v)) for u, v in poset.covers())
    idempotent = all(op(op(x)) == op(x) for x in elems)

    # Moore meet-closure: whenever two closed elements have a greatest lower bound in P, it is closed
    down_to_idx = {m: idx for idx, m in enumerate(poset._down_masks)}
    closed_indices = [i for i, ci in enumerate(op._map_idx) if ci == i]
    moore_ok = True
    for idx_a, ia in enumerate(closed_indices):
        down_a = poset._down_masks[ia]
        for ib in closed_indices[idx_a + 1 :]:
            glb = down_to_idx.get(down_a & poset._down_masks[ib])
            if glb is not None and op._map_idx[glb] != glb:
                moore_ok = False
                break
        if not moore_ok:
            break

    return {
        'extensive': extensive,
        'monotone': monotone,
        'idempotent': idempotent,
        'moore_meet_closed': moore_ok,
    }


def verify_interior_operator(op: InteriorOperator[T]) -> dict[str, bool]:
    r"""Verify kernel/interior axioms: contractivity, monotonicity, idempotence, and join-closure."""
    if not isinstance(op, InteriorOperator):
        raise TypeError(f'Expected InteriorOperator, got {type(op).__name__}.')

    poset = op.poset
    elems = poset.elements

    contractive = all(poset.leq(op(x), x) for x in elems)
    monotone = all(poset.leq(op(u), op(v)) for u, v in poset.covers())
    idempotent = all(op(op(x)) == op(x) for x in elems)

    # Dual Moore join-closure: whenever two open elements have a least upper bound in P, it is open
    up_to_idx = {m: idx for idx, m in enumerate(poset._up_masks)}
    open_indices = [i for i, ki in enumerate(op._map_idx) if ki == i]
    join_ok = True
    for idx_a, ia in enumerate(open_indices):
        up_a = poset._up_masks[ia]
        for ib in open_indices[idx_a + 1 :]:
            lub = up_to_idx.get(up_a & poset._up_masks[ib])
            if lub is not None and op._map_idx[lub] != lub:
                join_ok = False
                break
        if not join_ok:
            break

    return {
        'contractive': contractive,
        'monotone': monotone,
        'idempotent': idempotent,
        'join_closed': join_ok,
    }


def verify_tarski_fixpoints(lattice: FiniteLattice[T], f: Callable[[T], T]) -> dict[str, bool]:
    r"""Verify Knaster-Tarski fixed-point theorem for an endomorphism $f: L \to L$.

    Raises:
        TypeError: If `lattice` is not a `FiniteLattice`.
        ValueError: If `f` maps any element outside `lattice`.
    """
    if not isinstance(lattice, FiniteLattice):
        raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')

    f_vals: dict[T, T] = {}
    for x in lattice.elements:
        fx = f(x)
        if fx not in lattice:
            raise ValueError(f'Endomorphism f({x!r}) = {fx!r} is not an element of the lattice.')
        f_vals[x] = fx

    monotone = all(lattice.leq(f_vals[u], f_vals[v]) for u, v in lattice.poset.covers())
    if not monotone:
        return {
            'monotone': False,
            'fixpoints_exact': False,
            'complete_lattice': False,
            'least_fixpoint_matches_bot': False,
            'greatest_fixpoint_matches_top': False,
        }

    fp_lat = tarski_fixpoints(lattice, f)
    expected_fps = {x for x, fx in f_vals.items() if fx == x}
    fixpoints_exact = set(fp_lat.elements) == expected_fps
    complete_ok = all(verify_complete_lattice_laws(fp_lat).values())
    lfp_ok = fp_lat.bot == least_fixpoint(lattice, f)
    gfp_ok = fp_lat.top == greatest_fixpoint(lattice, f)

    return {
        'monotone': True,
        'fixpoints_exact': fixpoints_exact,
        'complete_lattice': complete_ok,
        'least_fixpoint_matches_bot': lfp_ok,
        'greatest_fixpoint_matches_top': gfp_ok,
    }


def verify_duquenne_guigues_basis(
    ctx: FormalContext[G, M],
    basis: Sequence[Implication[M]] | None = None,
    *,
    max_checks: int | None = 10_000,
) -> dict[str, bool]:
    r"""Verify soundness, completeness, non-redundancy, and canonicality of a Duquenne-Guigues basis.

    Returns a dictionary with six exact checks:
    - `non_trivial_disjoint`: every rule has non-empty conclusion disjoint from its premise
      ($Q \neq \emptyset$, $P \cap Q = \emptyset$).
    - `sound`: every object satisfying premise $P$ also satisfies conclusion $Q$.
    - `complete`: every basis-closed attribute set is context-closed (NextClosure completeness).
    - `minimal`: no rule's conclusion is derivable from the remaining rules (non-redundancy).
    - `pseudo_intent_premises`: premises are distinct and each is closed under all remaining rules.
    - `full_conclusions`: every rule's conclusion saturates the premise closure ($P \cup Q = P''$).
    """
    if not isinstance(ctx, FormalContext):
        raise TypeError(f'Expected FormalContext, got {type(ctx).__name__}.')
    if max_checks is not None:
        from algebrax.lattice._families import _validate_positive_int

        _validate_positive_int(max_checks, 'max_checks')

    rules = ctx.duquenne_guigues_basis() if basis is None else tuple(basis)

    non_trivial_disjoint = all(bool(r.conclusion) and r.premise.isdisjoint(r.conclusion) for r in rules)
    encoded: list[tuple[int, int]] = [
        (ctx._encode_attributes(r.premise), ctx._encode_attributes(r.conclusion)) for r in rules
    ]

    # Soundness: every object satisfying premise P must satisfy conclusion Q
    sound = True
    for row_mask in ctx._obj_int:
        for prem_m, conc_m in encoded:
            if (row_mask & prem_m) == prem_m and (row_mask & conc_m) != conc_m:
                sound = False
                break
        if not sound:
            break

    # Completeness: every basis-closed attribute set must be context-closed (NextClosure check)
    def lin_close(mask: int) -> int:
        return _lin_closure(mask, encoded)

    complete = True
    checked = 0
    cur: int | None = lin_close(0)
    while cur is not None:
        if ctx._close_intent_mask(cur) != cur:
            complete = False
            break
        checked += 1
        if max_checks is not None and checked > max_checks:
            raise ValueError(
                f'Implication basis completeness check exceeded max_checks={max_checks} closed sets. '
                'Pass a larger max_checks or None.'
            )
        cur = _next_closure_step(cur, ctx._n_attr, lin_close)

    # Minimality (non-redundancy) and canonical Duquenne-Guigues stem conditions
    minimal = True
    pseudo_intent_premises = len({p for p, _ in encoded}) == len(encoded)
    full_conclusions = True
    for idx, (prem_m, conc_m) in enumerate(encoded):
        if (prem_m | conc_m) != ctx._close_intent_mask(prem_m):
            full_conclusions = False
        others = encoded[:idx] + encoded[idx + 1 :]
        derived = _lin_closure(prem_m, others)
        if (derived & conc_m) == conc_m:
            minimal = False
        if derived != prem_m:
            pseudo_intent_premises = False

    return {
        'non_trivial_disjoint': non_trivial_disjoint,
        'sound': sound,
        'complete': complete,
        'minimal': minimal,
        'pseudo_intent_premises': pseudo_intent_premises,
        'full_conclusions': full_conclusions,
    }


def verify_heyting_laws(
    alg: HeytingAlgebra[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Heyting algebra axioms: bounded distributive lattice, $\wedge \dashv \to$ adjunction,
    pseudo-complement consistency, and Glivenko double-negation nucleus laws.
    """
    elements = _resolve_lattice_samples(alg, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(alg, elements, tol=tol, min_count=min_count)
    dist_res = verify_distributive_laws(alg, elements, tol=tol, min_count=min_count)
    res.update(dist_res)

    join = alg.join
    meet = alg.meet
    implies = alg.implies
    neg = alg.pseudo_complement
    bot = alg.bot

    def leq(u: V, v: V) -> bool:
        return semiring_elements_equal(join(u, v), v, tol)

    adj_ok = all(leq(meet(a, x), b) == leq(x, implies(a, b)) for a, b, x in itertools.product(elements, repeat=3))
    pcomp_ok = all(semiring_elements_equal(neg(a), implies(a, bot), tol) for a in elements)
    dn_infl = all(leq(a, neg(neg(a))) for a in elements)
    dn_idem = all(semiring_elements_equal(neg(neg(neg(neg(a)))), neg(neg(a)), tol) for a in elements)
    dn_meet = all(
        semiring_elements_equal(neg(neg(meet(a, b))), meet(neg(neg(a)), neg(neg(b))), tol)
        for a, b in itertools.product(elements, repeat=2)
    )

    res['implication_adjunction'] = adj_ok
    res['pseudo_complement_definition'] = pcomp_ok
    res['double_negation_inflationary'] = dn_infl
    res['double_negation_idempotent'] = dn_idem
    res['double_negation_meet_homomorphism'] = dn_meet

    dn_fn = getattr(alg, 'double_negation', None)
    if callable(dn_fn):
        res['double_negation_consistency'] = all(semiring_elements_equal(dn_fn(a), neg(neg(a)), tol) for a in elements)
    return res


def verify_mv_algebra_laws(
    alg: MVAlgebra[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Chang/Wajsberg MV-algebra axioms: bounded distributive lattice, commutative monoid
    $(\odot, \mathbf{1})$, involutive negation, Chang negation-implication link, Wajsberg axiom,
    and $\odot \dashv \to$ residuation.
    """
    elements = _resolve_lattice_samples(alg, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(alg, elements, tol=tol, min_count=min_count)
    dist_res = verify_distributive_laws(alg, elements, tol=tol, min_count=min_count)
    res.update(dist_res)

    join = alg.join
    meet = alg.meet
    mul = alg.mul
    implies = alg.implies
    comp = alg.complement
    bot = alg.bot
    top = alg.top
    one = alg.one

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    mul_assoc = all(eq(mul(mul(a, b), c), mul(a, mul(b, c))) for a, b, c in itertools.product(elements, repeat=3))
    mul_comm = all(eq(mul(a, b), mul(b, a)) for a, b in itertools.product(elements, repeat=2))
    mul_id = eq(one, top) and all(eq(mul(a, one), a) and eq(mul(one, a), a) for a in elements)
    neg_inv = eq(comp(bot), top) and eq(comp(top), bot) and all(eq(comp(comp(a)), a) for a in elements)
    neg_imp_link = all(
        eq(comp(a), implies(a, bot)) and eq(mul(a, b), comp(implies(a, comp(b))))
        for a, b in itertools.product(elements, repeat=2)
    )
    wajsberg = all(
        eq(implies(implies(a, b), b), implies(implies(b, a), a)) and eq(implies(implies(a, b), b), join(a, b))
        for a, b in itertools.product(elements, repeat=2)
    )
    residuation = all(leq(mul(a, x), b) == leq(x, implies(a, b)) for a, b, x in itertools.product(elements, repeat=3))
    de_morgan = all(
        eq(comp(join(a, b)), meet(comp(a), comp(b))) and eq(comp(meet(a, b)), join(comp(a), comp(b)))
        for a, b in itertools.product(elements, repeat=2)
    )

    res['mul_associativity'] = mul_assoc
    res['mul_commutativity'] = mul_comm
    res['mul_identity'] = mul_id
    res['negation_involution'] = neg_inv
    res['negation_implication_consistency'] = neg_imp_link
    res['wajsberg_join_axiom'] = wajsberg
    res['implication_residuation'] = residuation
    res['de_morgan_duality'] = de_morgan

    oplus = getattr(alg, 'oplus', None)
    if callable(oplus):
        res['strong_disjunction_consistency'] = all(
            eq(oplus(a, b), implies(comp(a), b)) and eq(oplus(a, b), comp(mul(comp(a), comp(b))))
            for a, b in itertools.product(elements, repeat=2)
        )
    return res


def verify_ortholattice_laws(
    alg: Ortholattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify ortholattice axioms: bounded lattice, involution $(a^\perp)^\perp = a$,
    complementation, antitonicity, and De Morgan duality.
    """
    elements = _resolve_lattice_samples(alg, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(alg, elements, tol=tol, min_count=min_count)

    join = alg.join
    meet = alg.meet
    ortho = alg.ortho
    bot = alg.bot
    top = alg.top

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    involution = all(eq(ortho(ortho(a)), a) for a in elements)
    complementation = all(eq(join(a, ortho(a)), top) and eq(meet(a, ortho(a)), bot) for a in elements)
    antitone = all((not leq(a, b)) or leq(ortho(b), ortho(a)) for a, b in itertools.product(elements, repeat=2))
    de_morgan = all(
        eq(ortho(join(a, b)), meet(ortho(a), ortho(b))) and eq(ortho(meet(a, b)), join(ortho(a), ortho(b)))
        for a, b in itertools.product(elements, repeat=2)
    )

    res['ortho_involution'] = involution
    res['ortho_complementation'] = complementation
    res['ortho_antitonicity'] = antitone
    res['ortho_de_morgan'] = de_morgan
    return res


def verify_orthomodular_laws(
    alg: OrthomodularLattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify Birkhoff-von Neumann orthomodular lattice axioms: ortholattice laws,
    orthomodular identity $a \le b \implies b = a \vee (a^\perp \wedge b)$, Sasaki adjunction
    $\varphi_a(b) \le c \iff b \le a \to_S c$, and compatibility symmetry.
    """
    elements = _resolve_lattice_samples(alg, samples, min_count=min_count)
    res = verify_ortholattice_laws(alg, elements, tol=tol, min_count=min_count)

    join = alg.join
    meet = alg.meet
    ortho = alg.ortho

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    def phi(a: V, b: V) -> V:
        return meet(a, join(ortho(a), b))

    def hook(a: V, b: V) -> V:
        return join(ortho(a), meet(a, b))

    def comm(a: V, b: V) -> bool:
        return eq(join(meet(a, b), meet(a, ortho(b))), a)

    oml = all((not leq(a, b)) or eq(join(a, meet(ortho(a), b)), b) for a, b in itertools.product(elements, repeat=2))
    sasaki_adj = all(leq(phi(a, b), c) == leq(b, hook(a, c)) for a, b, c in itertools.product(elements, repeat=3))
    compat_sym = all(comm(a, b) == comm(b, a) for a, b in itertools.product(elements, repeat=2))

    sasaki_proj_fn = getattr(alg, 'sasaki_projection', None)
    sasaki_hook_fn = getattr(alg, 'sasaki_hook', None)
    if callable(sasaki_proj_fn):
        sasaki_adj = sasaki_adj and all(
            eq(sasaki_proj_fn(a, b), phi(a, b)) for a, b in itertools.product(elements, repeat=2)
        )
    if callable(sasaki_hook_fn):
        sasaki_adj = sasaki_adj and all(
            eq(sasaki_hook_fn(a, b), hook(a, b)) for a, b in itertools.product(elements, repeat=2)
        )

    res['orthomodular_law'] = oml
    res['sasaki_adjunction'] = sasaki_adj
    res['compatibility_symmetry'] = compat_sym

    commutes_fn = getattr(alg, 'commutes', None)
    if callable(commutes_fn):
        res['compatibility_consistency'] = all(
            bool(commutes_fn(a, b)) == comm(a, b) for a, b in itertools.product(elements, repeat=2)
        )
    return res


def verify_residuated_lattice_laws(
    alg: ResiduatedLattice[V],
    samples: Iterable[V] | None = None,
    tol: float = 1e-7,
    min_count: int = 2,
) -> dict[str, bool]:
    r"""Verify residuated lattice axioms: bounded lattice, associative monoid $(\cdot, \mathbf{1})$,
    bottom annihilation ($\bot \cdot a = a \cdot \bot = \bot$), bilateral Galois residuation
    ($a \cdot x \le b \iff x \le a \backslash b$ and $x \cdot b \le a \iff x \le a / b$),
    and join preservation.
    """
    elements = _resolve_lattice_samples(alg, samples, min_count=min_count)
    res = verify_bounded_lattice_laws(alg, elements, tol=tol, min_count=min_count)

    join = alg.join
    mul = alg.mul
    one = alg.one
    bot = alg.bot
    ldiv = alg.ldiv
    rdiv = alg.rdiv

    def eq(u: V, v: V) -> bool:
        return semiring_elements_equal(u, v, tol)

    def leq(u: V, v: V) -> bool:
        return eq(join(u, v), v)

    mul_assoc = all(eq(mul(mul(a, b), c), mul(a, mul(b, c))) for a, b, c in itertools.product(elements, repeat=3))
    mul_id = all(eq(mul(a, one), a) and eq(mul(one, a), a) for a in elements)
    bot_annihil = all(eq(mul(bot, a), bot) and eq(mul(a, bot), bot) for a in elements)
    left_res = all(leq(mul(a, x), b) == leq(x, ldiv(a, b)) for a, b, x in itertools.product(elements, repeat=3))
    right_res = all(leq(mul(x, b), a) == leq(x, rdiv(a, b)) for a, b, x in itertools.product(elements, repeat=3))
    preserves_join = all(
        eq(mul(a, join(b, c)), join(mul(a, b), mul(a, c))) and eq(mul(join(a, b), c), join(mul(a, c), mul(b, c)))
        for a, b, c in itertools.product(elements, repeat=3)
    )

    res['mul_associativity'] = mul_assoc
    res['mul_identity'] = mul_id
    res['bottom_annihilation'] = bot_annihil
    res['left_residuation'] = left_res
    res['right_residuation'] = right_res
    res['mul_preserves_join'] = preserves_join
    return res


def _check_matroid_submodularity(ranks: list[int], n: int) -> bool:
    """Check submodularity via the equivalent O(n^2 2^n) local condition on all pairs {x, y}."""
    total = 1 << n
    for mask in range(total):
        rm = ranks[mask]
        absent = [1 << i for i in range(n) if not ((mask >> i) & 1)]
        for idx_a, bx in enumerate(absent):
            rx = ranks[mask | bx]
            for by in absent[idx_a + 1 :]:
                if ranks[mask | bx | by] + rm > rx + ranks[mask | by]:
                    return False
    return True


def verify_matroid_rank_axioms(
    matroid: FiniteMatroid[Any],
    *,
    max_ground_size: int = 12,
) -> dict[str, bool]:
    r"""Verify matroid rank axioms on a `FiniteMatroid`:
    $r(\emptyset) = 0$, $0 \le r(A) \le |A|$, monotonicity $A \subseteq B \implies r(A) \le r(B)$,
    and submodularity $r(A \cup B) + r(A \cap B) \le r(A) + r(B)$.
    """
    if not isinstance(matroid, FiniteMatroid):
        raise TypeError(f'Expected FiniteMatroid, got {type(matroid).__name__}.')
    if isinstance(max_ground_size, bool) or not isinstance(max_ground_size, int) or max_ground_size < 0:
        raise ValueError(f'max_ground_size must be an integer >= 0, got {max_ground_size!r}.')
    n = len(matroid)
    if n > max_ground_size:
        raise ValueError(
            f'Exhaustive rank axiom verification requires |E| <= {max_ground_size} (got {n}); '
            'pass a larger max_ground_size to override.'
        )

    total = 1 << n
    ranks = [matroid._raw_rank_mask(mask) for mask in range(total)]

    empty_ok = ranks[0] == 0
    card_ok = all(0 <= ranks[mask] <= mask.bit_count() for mask in range(total))
    mono_ok = True
    for mask in range(total):
        rm = ranks[mask]
        for i in range(n):
            bit = 1 << i
            if not (mask & bit) and ranks[mask | bit] < rm:
                mono_ok = False
                break
        if not mono_ok:
            break
    submod_ok = _check_matroid_submodularity(ranks, n)

    return {
        'empty_rank_zero': empty_ok,
        'cardinality_bound': card_ok,
        'monotonicity': mono_ok,
        'submodularity': submod_ok,
    }


def _check_matroid_round_trip(
    matroid: FiniteMatroid[Any],
    lat: FiniteLattice[frozenset[Any]],
) -> bool:
    """Verify Whitney-Rota round-trip recovery via matroid_from_geometric_lattice(L(M))."""
    recovered = matroid_from_geometric_lattice(lat)
    atoms = lat.atoms()
    if recovered.ground != atoms:
        return False

    if matroid.is_simple():
        atom_set = set(atoms)
        if len(recovered) != len(matroid) or not all(frozenset({e}) in atom_set for e in matroid.ground):
            return False
        if len(matroid) <= 12:
            for mask in range(1 << len(matroid)):
                sub = matroid._mask_to_frozenset(mask)
                atom_sub = frozenset(frozenset({e}) for e in sub)
                if recovered.rank(atom_sub) != matroid._rank_mask(mask):
                    return False
        else:
            for flat in lat.elements:
                atom_sub = frozenset(frozenset({e}) for e in flat)
                if recovered.rank(atom_sub) != matroid.rank(flat):
                    return False
        return True

    # For non-simple matroids, recovered is the simplification si(M) on the rank-1 flats (atoms).
    for flat in lat.elements:
        below_atoms = frozenset(a for a in atoms if a <= flat)
        if recovered.rank(below_atoms) != matroid.rank(flat):
            return False
    return len(recovered.flat_lattice()) == len(lat)


def verify_matroid_cryptomorphism(
    matroid: FiniteMatroid[Any],
    *,
    max_flats: int = 10_000,
) -> dict[str, bool]:
    r"""Verify the Whitney-Rota cryptomorphism between a matroid $M$ and its geometric flat lattice $\mathcal{L}(M)$."""
    if not isinstance(matroid, FiniteMatroid):
        raise TypeError(f'Expected FiniteMatroid, got {type(matroid).__name__}.')

    lat = matroid.flat_lattice(max_flats=max_flats)
    is_atomistic = lat.is_atomistic()
    is_upper_semi = lat.is_upper_semimodular()
    is_geom = is_atomistic and is_upper_semi
    lat_ranks = lat.ranks()
    rank_match = lat_ranks is not None and all(lat_ranks[flat] == matroid.rank(flat) for flat in lat.elements)
    round_trip = _check_matroid_round_trip(matroid, lat) if is_geom else False

    return {
        'flat_lattice_is_atomistic': is_atomistic,
        'flat_lattice_is_upper_semimodular': is_upper_semi,
        'flat_lattice_is_geometric': is_geom,
        'rank_matches_lattice_rank': rank_match,
        'round_trip_isomorphism': round_trip,
    }


def _tutte_to_characteristic(tutte: dict[tuple[int, int], int], full_rank: int) -> dict[int, int]:
    r"""Expand $(-1)^{r(M)} T_M(1 - t, 0)$ into an exact sparse univariate polynomial `dict[int, int]`."""
    sign = -1 if (full_rank % 2) else 1
    poly: dict[int, int] = {}
    for (i, j), coeff in tutte.items():
        if j != 0:
            continue
        for k in range(i + 1):
            term = sign * coeff * math.comb(i, k) * (-1 if (k % 2) else 1)
            poly[k] = poly.get(k, 0) + term
    return {deg: c for deg, c in sorted(poly.items(), reverse=True) if c != 0}


def verify_tutte_identities(
    matroid: FiniteMatroid[Any],
    *,
    allow_large: bool = False,
    max_ground_size: int = 18,
    max_flats: int = 10_000,
) -> dict[str, bool]:
    r"""Verify exact cross-theorem Tutte polynomial identities on a `FiniteMatroid`:
    1. Rota-Tutte characteristic identity: $\chi_M(t) = (-1)^{r(M)} T_M(1 - t, 0)$.
    2. Matroid duality symmetry: $T_{M^*}(x, y) = T_M(y, x)$.
    3. Basis count evaluation: $T_M(1, 1) = |\mathcal{B}(M)|$.
    4. Total subset count evaluation: $T_M(2, 2) = 2^{|E|}$.
    """
    if not isinstance(matroid, FiniteMatroid):
        raise TypeError(f'Expected FiniteMatroid, got {type(matroid).__name__}.')

    tutte = matroid.tutte_polynomial(allow_large=allow_large, max_ground_size=max_ground_size)
    chi = matroid.characteristic_polynomial(max_flats=max_flats)
    expected_chi = _tutte_to_characteristic(tutte, matroid.rank())

    dual_tutte = matroid.dual().tutte_polynomial(allow_large=allow_large, max_ground_size=max_ground_size)
    swapped_tutte = dict(sorted(((j, i), c) for (i, j), c in tutte.items()))

    basis_count_ok = matroid.evaluate_tutte(1, 1, allow_large=allow_large, max_ground_size=max_ground_size) == len(
        matroid.bases()
    )
    subset_count_ok = matroid.evaluate_tutte(2, 2, allow_large=allow_large, max_ground_size=max_ground_size) == (
        1 << len(matroid)
    )

    return {
        'rota_tutte_characteristic': chi == expected_chi,
        'duality_symmetry': dual_tutte == swapped_tutte,
        'basis_count': basis_count_ok,
        'total_subset_count': subset_count_ok,
    }
