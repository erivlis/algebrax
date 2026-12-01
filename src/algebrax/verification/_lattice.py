r"""
Order-theoretic and lattice law verifiers: poset axioms, modularity, distributivity,
completeness, Birkhoff representation duality, Rota Zeta/Möbius inversion, Galois
connections, closure/interior operators, Knaster-Tarski fixed points, and FCA bases.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Hashable, Iterable, Sequence
from typing import Any, TypeVar

from algebrax.algebra._lattice import CompleteLattice, Lattice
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
