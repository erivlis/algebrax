"""Finite group representation, induction, Lie representation, and invariant theory verifiers."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from typing import Any

from algebrax.converters import sparse_matrices_equal
from algebrax.verification._common import _require_samples


def _is_finite_scalar(val: Any) -> bool:
    """Return True if a real or complex scalar is finite."""
    c = complex(val)
    return math.isfinite(c.real) and math.isfinite(c.imag)


def _complex_close(a: Any, b: Any, tol: float) -> bool:
    """Return True if two real/complex scalars are both finite and within tol."""
    ca = complex(a)
    cb = complex(b)
    return _is_finite_scalar(ca) and _is_finite_scalar(cb) and abs(ca - cb) <= tol


def _infer_identity_and_inverses(
    elements: Sequence[Any],
    mult: Callable[[Any, Any], Any],
) -> tuple[Any | None, dict[Any, Any]]:
    """Infer two-sided identity and element inverses from a finite group multiplication table."""
    identity = None
    for candidate in elements:
        if all(mult(candidate, x) == x and mult(x, candidate) == x for x in elements):
            identity = candidate
            break
    inv_map: dict[Any, Any] = {}
    if identity is not None:
        for g in elements:
            for h in elements:
                if mult(g, h) == identity and mult(h, g) == identity:
                    inv_map[g] = h
                    break
    return identity, inv_map


def _resolve_rep_context(
    elements: Iterable[Any] | Any,
    mult: Callable[[Any, Any], Any] | None,
    identity: Any | None,
    inv: Callable[[Any], Any] | None,
) -> tuple[list[Any], Callable[[Any, Any], Any], Any | None, Callable[[Any], Any] | None]:
    """Extract element list, multiplication, identity, and inverse from a FiniteGroup or raw arguments."""
    from algebrax.group.finite import FiniteGroup

    if isinstance(elements, FiniteGroup):
        resolved_mult = elements.mul if mult is None else mult
        resolved_id = elements.one if identity is None else identity
        resolved_inv = elements.inv if inv is None else inv
        return list(elements.elements), resolved_mult, resolved_id, resolved_inv

    if mult is None:
        raise ValueError('mult callable is required when elements is not a FiniteGroup.')
    return _require_samples(elements, min_count=1), mult, identity, inv


def _resolve_rep_identity_and_inv(
    elem_list: list[Any],
    mult: Callable[[Any, Any], Any],
    identity: Any | None,
    inv: Callable[[Any], Any] | None,
) -> tuple[Any | None, Callable[[Any], Any] | None]:
    """Resolve group identity element and inverse lookup callable."""
    inferred_id, inv_map = _infer_identity_and_inverses(elem_list, mult)
    resolved_id = identity if identity is not None else inferred_id
    if inv is not None:
        return resolved_id, inv
    if len(inv_map) == len(elem_list):
        return resolved_id, inv_map.get
    return resolved_id, None


def _check_rep_multiplicativity(
    rep: Any,
    elem_list: list[Any],
    mult: Callable[[Any, Any], Any],
    tol: float,
) -> bool:
    """Verify rho(g * h) == rho(g) @ rho(h) across all pairs."""
    from algebrax.matrix.core import dot

    for g in elem_list:
        rg = rep(g)
        for h in elem_list:
            if not sparse_matrices_equal(dot(rg, rep(h)), rep(mult(g, h)), tol=tol):
                return False
    return True


def _check_rep_class_invariance(
    rep: Any,
    elem_list: list[Any],
    mult: Callable[[Any, Any], Any],
    inv_lookup: Callable[[Any], Any] | None,
    tol: float,
) -> bool:
    """Verify character class invariance chi(h * g * h^-1) == chi(g)."""
    from algebrax.matrix.core import trace

    if inv_lookup is None:
        return False
    for g in elem_list:
        chi_g = complex(trace(rep(g)))
        for h in elem_list:
            conj = mult(mult(h, g), inv_lookup(h))
            if not _complex_close(trace(rep(conj)), chi_g, tol):
                return False
    return True


def verify_representation_homomorphism(
    rep: Any,
    elements: Iterable[Any] | Any,
    mult: Callable[[Any, Any], Any] | None = None,
    identity: Any | None = None,
    inv: Callable[[Any], Any] | None = None,
    tol: float = 1e-7,
) -> dict[str, bool]:
    r"""Verify group representation axioms for $\rho : G \to \mathrm{GL}(V)$:
    - Multiplicativity: $\rho(g \cdot h) = \rho(g)\rho(h)$ for all $g, h \in G$
    - Identity Preservation: $\rho(e) = \mathbf{I}_d$
    - Class Function Invariance: $\chi(h g h^{-1}) = \chi(g)$
    """
    elem_list, resolved_mult, resolved_id, resolved_inv = _resolve_rep_context(
        elements, mult, identity, inv
    )
    e, inv_lookup = _resolve_rep_identity_and_inv(elem_list, resolved_mult, resolved_id, resolved_inv)

    mult_ok = _check_rep_multiplicativity(rep, elem_list, resolved_mult, tol)
    id_mat = {i: {i: 1.0} for i in range(rep.dimension)}
    id_ok = e is not None and sparse_matrices_equal(rep(e), id_mat, tol=tol)
    class_inv_ok = _check_rep_class_invariance(rep, elem_list, resolved_mult, inv_lookup, tol)

    return {
        'multiplicativity': mult_ok,
        'identity_preservation': id_ok,
        'class_function_invariance': class_inv_ok,
    }


def _check_schur_row_orthogonality(table: Any, n_irreps: int, tol: float) -> bool:
    """Verify first Schur orthogonality relation: <chi_i, chi_j> == delta_ij."""
    if n_irreps <= 0 or len(table.table) != n_irreps:
        return False
    for i in range(n_irreps):
        for j in range(n_irreps):
            expected = 1.0 + 0.0j if i == j else 0.0 + 0.0j
            ip = table.inner_product(table.table[i], table.table[j])
            if not _complex_close(ip, expected, tol):
                return False
    return True


def _check_schur_col_orthogonality(table: Any, n_classes: int, tol: float) -> bool:
    """Verify second Schur orthogonality relation across conjugacy class columns."""
    if n_classes <= 0 or len(table.class_sizes) != n_classes:
        return False
    for a in range(n_classes):
        for b in range(n_classes):
            col_sum = sum(complex(row[a]) * complex(row[b]).conjugate() for row in table.table)
            expected = (table.group_order / table.class_sizes[a]) if a == b else 0.0
            if not _complex_close(col_sum, expected, tol):
                return False
    return True


def verify_schur_orthogonality(table: Any, tol: float = 1e-7) -> dict[str, bool]:
    r"""Verify first and second Schur orthogonality relations for a `CharacterTable`:
    - Row Orthogonality: $\langle \chi_i, \chi_j \rangle = \delta_{ij}$
    - Column Orthogonality: $\sum_i \chi_i(C_a) \overline{\chi_i(C_b)} = \frac{|G|}{|C_a|} \delta_{ab}$
    """
    row_ok = _check_schur_row_orthogonality(table, len(table.irreps), tol)
    col_ok = _check_schur_col_orthogonality(table, len(table.classes), tol)

    return {
        'row_orthogonality': row_ok,
        'column_orthogonality': col_ok,
    }


def verify_burnside_dimension_formula(
    table: Any,
    identity_idx: int = 0,
    tol: float = 1e-7,
) -> dict[str, bool]:
    r"""Verify Burnside's irrep degree theorem and conjugacy-class count equality:
    - Dimension Square Sum: $\sum_{i} (\dim V_i)^2 = |G|$
    - Class-Irrep Count Equality: $|\mathrm{Irr}(G)| = |\mathrm{Conj}(G)|$
    """
    dims = [row[identity_idx] for row in table.table]
    pos_int_dims = all(
        _is_finite_scalar(d)
        and abs(complex(d).imag) <= tol
        and complex(d).real > 0.5
        and abs(complex(d).real - round(complex(d).real)) <= tol
        for d in dims
    )
    dim_sq_sum = sum(round(complex(d).real) ** 2 for d in dims) if pos_int_dims else -1
    sum_ok = pos_int_dims and dim_sq_sum == table.group_order
    count_ok = len(table.irreps) == len(table.classes) and sum(table.class_sizes) == table.group_order
    return {
        'dimension_square_sum': sum_ok,
        'class_irrep_count_equality': count_ok,
    }


def verify_schurs_lemma(
    op: Any,
    rep1: Any,
    rep2: Any,
    elements: Iterable[Any] | Any,
    is_equivalent: bool = False,
    tol: float = 1e-7,
) -> dict[str, bool]:
    r"""Verify Schur's Lemma for a $G$-equivariant intertwiner $T : V_1 \to V_2$:
    - Intertwining: $T \rho_1(g) = \rho_2(g) T$ for all $g \in G$
    - Schur Consequence: $T = \mathbf{0}$ if inequivalent; $T = \lambda \mathbf{I}$ if equal irreps.
    """
    from algebrax.group.finite import FiniteGroup
    from algebrax.matrix.core import trace
    from algebrax.rep.group import is_intertwiner

    raw_elems = elements.elements if isinstance(elements, FiniteGroup) else elements
    elem_list = _require_samples(raw_elems, min_count=1)
    intertwines = is_intertwiner(op, rep1, rep2, elem_list, tol=tol)

    if not is_equivalent:
        schur_ok = sparse_matrices_equal(op, {}, tol=tol)
    elif rep1.dimension != rep2.dimension or rep1.dimension <= 0:
        schur_ok = False
    else:
        lam = complex(trace(op)) / rep1.dimension
        scalar_id = {i: {i: lam} for i in range(rep1.dimension)}
        schur_ok = sparse_matrices_equal(op, scalar_id, tol=tol)

    return {
        'intertwining': intertwines,
        'schur_consequence': schur_ok,
    }


def verify_frobenius_reciprocity(
    char_w: Any,
    char_v: Any,
    group: Any,
    subgroup: Any,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify Frobenius reciprocity and induced degree scaling for $H \le G$:
    - Frobenius Reciprocity: $\langle \chi_{\operatorname{Ind}_H^G(W)}, \chi_V \rangle_G =
      \langle \chi_W, \chi_{\operatorname{Res}_H^G(V)} \rangle_H$
    - Induced Degree Formula: $\chi_{\operatorname{Ind}_H^G(W)}(e) = [G : H] \, \chi_W(e)$
    - Class Function Invariance: $\chi_W$ on $H$ and $\chi_V$ on $G$ are conjugation-invariant
    """
    from algebrax.rep.induction import (
        _as_subgroup,
        _character_element_map,
        _is_class_function_map,
        character_inner_product,
        induced_character,
    )

    h_group = _as_subgroup(group, subgroup)
    map_w = _character_element_map(char_w, h_group)
    map_v = _character_element_map(char_v, group)
    ind_w = induced_character(char_w, group, h_group)
    ind_w_map = _character_element_map(ind_w, group)

    lhs = character_inner_product(ind_w, map_v, group)
    res_v_map = {h: map_v[h] for h in h_group.elements}
    rhs = character_inner_product(map_w, res_v_map, h_group)

    index = group.order // h_group.order
    expected_deg = index * map_w[h_group.identity]
    class_ok = _is_class_function_map(map_w, h_group, tol) and _is_class_function_map(map_v, group, tol)

    return {
        'frobenius_reciprocity': _complex_close(lhs, rhs, tol),
        'induced_degree_formula': _complex_close(ind_w_map[group.identity], expected_deg, tol),
        'class_function_invariance': class_ok,
    }


def verify_transitivity_of_induction(
    char_k: Any,
    group_g: Any,
    subgroup_h: Any,
    subgroup_k: Any,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify transitivity of representation induction across a subgroup chain $K \le H \le G$:
    - Transitivity Equality: $\chi_{\operatorname{Ind}_H^G(\operatorname{Ind}_K^H(W))} =
      \chi_{\operatorname{Ind}_K^G(W)}$
    - Degree Multiplicativity: $\dim \operatorname{Ind}_K^G(W) = [G : H][H : K] \dim W$
    - Class Function Invariance: $\chi_W$ is conjugation-invariant on $K$
    """
    from algebrax.rep.induction import (
        _as_subgroup,
        _character_element_map,
        _is_class_function_map,
        induced_character,
    )

    h_group = _as_subgroup(group_g, subgroup_h)
    k_group = _as_subgroup(h_group, subgroup_k)
    map_k = _character_element_map(char_k, k_group)

    ind_k_to_h = induced_character(char_k, h_group, k_group)
    two_step = induced_character(ind_k_to_h, group_g, h_group)
    direct = induced_character(char_k, group_g, k_group)

    two_step_map = _character_element_map(two_step, group_g)
    direct_map = _character_element_map(direct, group_g)

    eq_ok = all(_complex_close(two_step_map[g], direct_map[g], tol) for g in group_g.elements)
    expected_deg = (group_g.order // k_group.order) * map_k[k_group.identity]
    deg_ok = two_step.degree == direct.degree and _complex_close(direct_map[group_g.identity], expected_deg, tol)
    class_ok = _is_class_function_map(map_k, k_group, tol)

    return {
        'transitivity_character_equality': eq_ok,
        'degree_multiplicativity': deg_ok,
        'class_function_invariance': class_ok,
    }


def verify_mackey_intertwining(
    char_h: Any,
    char_k: Any,
    group: Any,
    subgroup_h: Any,
    subgroup_k: Any,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify Mackey's intertwining number formula over double cosets $K \backslash G / H$:
    - Mackey Equality: $\langle \chi_{\operatorname{Ind}_H^G W}, \chi_{\operatorname{Ind}_K^G V} \rangle_G =
      \sum_{s \in K \backslash G / H} \langle {}^s W, \operatorname{Res}_{K \cap s H s^{-1}}^K V \rangle$
    - Non-Negative Integer Intertwining: The Mackey sum evaluates to a non-negative integer
    - Double Coset Partition: $\sum_{s \in K \backslash G / H} |K s H| = |G|$
    """
    from algebrax.rep.induction import (
        _as_subgroup,
        _mackey_intertwining_complex,
        character_inner_product,
        induced_character,
    )

    h_group = _as_subgroup(group, subgroup_h)
    k_group = _as_subgroup(group, subgroup_k)

    ind_h = induced_character(char_h, group, h_group)
    ind_k = induced_character(char_k, group, k_group)
    direct_ip = character_inner_product(ind_h, ind_k, group)
    mackey_sum = _mackey_intertwining_complex(char_h, char_k, group, h_group, k_group)

    d_cosets = group.double_cosets(k_group, h_group)
    partition_ok = sum(len(dc) for dc in d_cosets) == group.order
    equality_ok = _complex_close(direct_ip, mackey_sum, tol)
    int_ok = (
        _is_finite_scalar(mackey_sum)
        and abs(mackey_sum.imag) <= tol
        and mackey_sum.real >= -tol
        and abs(mackey_sum.real - round(mackey_sum.real)) <= tol
    )

    return {
        'mackey_intertwining_equality': equality_ok,
        'nonnegative_integer_intertwining': int_ok,
        'double_coset_partition_order': partition_ok,
    }


def _sparse_mat_commutator(a: Any, b: Any) -> dict[int, dict[int, Any]]:
    """Compute the matrix commutator [A, B] = AB - BA for sparse matrices."""
    from algebrax.matrix.core import add, dot
    from algebrax.rep.group import _scale_matrix

    return add(dot(a, b), _scale_matrix(dot(b, a), -1.0))


def _sparse_mat_is_zero(mat: Any, tol: float) -> bool:
    """Return True if all entries of a sparse matrix are finite and have magnitude <= tol."""
    return all(_is_finite_scalar(v) and abs(complex(v)) <= tol for row in mat.values() for v in row.values())


def _eval_lie_rep_linear(rep: Any, coeffs: dict[int, Any]) -> dict[int, dict[int, Any]]:
    """Evaluate a Lie representation on a sparse linear combination of basis generators."""
    return rep(coeffs)


def verify_lie_representation_homomorphism(
    rep: Any,
    algebra: Any = None,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify that $\rho : \mathfrak{g} \to \mathfrak{gl}(V)$ is a valid Lie algebra representation:
    - Bracket Preservation: $\rho([X_i, X_j]) = [\rho(X_i), \rho(X_j)]$ for all basis pairs $(i, j)$
    - Antisymmetry: $[\rho(X_i), \rho(X_j)] + [\rho(X_j), \rho(X_i)] = 0$ and $[\rho(X_i), \rho(X_i)] = 0$
    - Jacobi Identity: $[\rho(X_i), [\rho(X_j), \rho(X_k)]] + \text{cyclic} = \mathbf{0}$
    """
    from algebrax.matrix.core import add
    from algebrax.rep.lie import _resolve_algebra

    alg = _resolve_algebra(rep, algebra)
    n = alg.dim
    if n <= 0:
        raise ValueError(f'Lie representation verification requires positive algebra dimension, got {n}.')
    gens = [rep({i: 1.0}) for i in range(n)]

    bracket_ok = True
    antisym_ok = True
    for i in range(n):
        if not _sparse_mat_is_zero(_sparse_mat_commutator(gens[i], gens[i]), tol):
            antisym_ok = False
        for j in range(n):
            comm_ij = _sparse_mat_commutator(gens[i], gens[j])
            expected = _eval_lie_rep_linear(rep, alg.bracket({i: 1.0}, {j: 1.0}))
            if not sparse_matrices_equal(comm_ij, expected, tol=tol):
                bracket_ok = False
            comm_ji = _sparse_mat_commutator(gens[j], gens[i])
            if not _sparse_mat_is_zero(add(comm_ij, comm_ji), tol):
                antisym_ok = False

    jacobi_ok = True
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                t1 = _sparse_mat_commutator(gens[i], _sparse_mat_commutator(gens[j], gens[k]))
                t2 = _sparse_mat_commutator(gens[j], _sparse_mat_commutator(gens[k], gens[i]))
                t3 = _sparse_mat_commutator(gens[k], _sparse_mat_commutator(gens[i], gens[j]))
                if not _sparse_mat_is_zero(add(add(t1, t2), t3), tol):
                    jacobi_ok = False
                    break
            if not jacobi_ok:
                break
        if not jacobi_ok:
            break

    return {
        'bracket_preservation': bracket_ok,
        'antisymmetry': antisym_ok,
        'jacobi_identity': jacobi_ok,
    }


def verify_casimir_commutativity(
    rep: Any,
    algebra: Any = None,
    killing_metric_inv: Any = None,
    expected_eigenvalue: float | complex | None = None,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify that the quadratic Casimir operator $C = \sum_{i,j} g^{ij} \rho(X_i)\rho(X_j)$
    commutes with all generators ($[C, \rho(X_k)] = \mathbf{0}$) and optionally equals
    $\lambda \mathbf{I}$ when `expected_eigenvalue` is provided (Schur's lemma / Freudenthal check).
    """
    from algebrax.rep.lie import _resolve_algebra, quadratic_casimir

    alg = _resolve_algebra(rep, algebra)
    casimir = quadratic_casimir(rep, algebra=alg, killing_metric_inv=killing_metric_inv)

    commutes_ok = all(
        _sparse_mat_is_zero(_sparse_mat_commutator(casimir, rep({k: 1.0})), tol)
        for k in range(alg.dim)
    )
    results: dict[str, bool] = {'casimir_commutes': commutes_ok}

    if expected_eigenvalue is not None:
        scaled_id = {i: {i: expected_eigenvalue} for i in range(rep.dimension)}
        results['eigenvalue_matches'] = sparse_matrices_equal(casimir, scaled_id, tol=tol)

    return results


def _check_cg_selection_rules(
    cg_tensor: dict[tuple[tuple[int, int], int, int], float],
    j1_halves: int,
    j2_halves: int,
) -> bool:
    """Validate angular-momentum selection rules for all stored entries of a CG tensor."""
    j_min = abs(j1_halves - j2_halves)
    j_max = j1_halves + j2_halves
    for (j_h, m_h), m1_h, m2_h in cg_tensor:
        if m_h != m1_h + m2_h:
            return False
        if not (j_min <= j_h <= j_max) or (j_h - j_max) % 2 != 0:
            return False
        if abs(m_h) > j_h or abs(m1_h) > j1_halves or abs(m2_h) > j2_halves:
            return False
    return True


def verify_clebsch_gordan_coupling(
    j1_halves: int,
    j2_halves: int,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify the Clebsch-Gordan coupling matrix $U$ and sparse 3-tensor for spins $j_1, j_2$:
    - Orthogonality: $U^T U = \mathbf{I}$ and $U U^T = \mathbf{I}$
    - Selection Rules: $m = m_1 + m_2$ and $|j_1 - j_2| \le j \le j_1 + j_2$ on all stored entries
    - Intertwiner Equivariance: $U^T (\rho_{j_1} \otimes \rho_{j_2})(X) U = \bigoplus_j \rho_j(X)$ on $\mathfrak{su}(2)$
    """
    from algebrax.matrix.core import dot, transpose
    from algebrax.rep.lie import direct_sum_lie_rep, spin_representation
    from algebrax.tensor.coupling import clebsch_gordan_matrix, clebsch_gordan_tensor

    u_mat, coupled_basis = clebsch_gordan_matrix(j1_halves, j2_halves)
    cg_tensor = clebsch_gordan_tensor(j1_halves, j2_halves)
    dim = (j1_halves + 1) * (j2_halves + 1)
    ident = {i: {i: 1.0} for i in range(dim)}

    u_t = transpose(u_mat)
    orth_ok = (
        len(coupled_basis) == dim
        and sparse_matrices_equal(dot(u_t, u_mat), ident, tol=tol)
        and sparse_matrices_equal(dot(u_mat, u_t), ident, tol=tol)
    )
    sel_ok = _check_cg_selection_rules(cg_tensor, j1_halves, j2_halves)

    rep1 = spin_representation(j1_halves, form='su2')
    rep2 = spin_representation(j2_halves, form='su2')
    tensor_rep = rep1.tensor_product(rep2)

    j_values = list(range(j1_halves + j2_halves, abs(j1_halves - j2_halves) - 1, -2))
    coupled_rep = direct_sum_lie_rep([spin_representation(j_h, form='su2') for j_h in j_values])

    equiv_ok = all(
        sparse_matrices_equal(
            dot(dot(u_t, tensor_rep.generator_matrix(k)), u_mat),
            coupled_rep.generator_matrix(k),
            tol=tol,
        )
        for k in range(tensor_rep.algebra.dim)
    )

    return {
        'orthogonality': orth_ok,
        'selection_rules': sel_ok,
        'intertwiner_equivariance': equiv_ok,
    }


# =============================================================================
# Invariant Theory, Molien Series & Higher-Order Casimir Polynomials
# =============================================================================


def verify_reynolds_idempotency(
    reynolds_fn: Callable[[Callable[[Sequence[Any]], Any]], Callable[[Sequence[Any]], Any]],
    test_poly: Callable[[Sequence[Any]], Any],
    test_point: Sequence[float | complex],
    tol: float = 1e-11,
) -> dict[str, bool]:
    r"""Verify idempotency of a polynomial Reynolds projection operator:
    $$\mathcal{R}(\mathcal{R}(f))(\mathbf{x}) = \mathcal{R}(f)(\mathbf{x})$$
    """
    once = reynolds_fn(test_poly)
    twice = reynolds_fn(once)
    v1 = once(test_point)
    v2 = twice(test_point)
    finite_ok = _is_finite_scalar(v1) and _is_finite_scalar(v2)
    idem_ok = finite_ok and abs(complex(v2) - complex(v1)) <= tol
    return {
        'reynolds_idempotency': idem_ok,
        'finite_values': finite_ok,
    }


def verify_polynomial_invariance(
    poly: Callable[[Sequence[Any]], Any] | dict[tuple[int, ...], float | complex],
    rep: Any,
    elements_or_group: Any,
    dimension: int | None = None,
    num_probes: int = 50,
    seed: int = 42,
    tol: float = 1e-11,
) -> dict[str, bool]:
    r"""Verify group invariance of a polynomial $f(\rho(g)\mathbf{x}) = f(\mathbf{x})$ across
    deterministic Gaussian probe vectors and every element $g \in G$.

    Accepts either a callable $f(\mathbf{x})$ or an unboxed sparse polynomial
    `dict[tuple[int, ...], float | complex]`.
    """
    import random

    from algebrax.group.finite import FiniteGroup
    from algebrax.rep.invariant import _apply_rep_to_vector, evaluate_sparse_polynomial

    if num_probes <= 0:
        raise ValueError(f'num_probes must be positive, got {num_probes}.')

    dim = rep.dimension if dimension is None else dimension
    if dim <= 0:
        raise ValueError(f'dimension must be positive, got {dim}.')

    elements = (
        list(elements_or_group.elements)
        if isinstance(elements_or_group, FiniteGroup)
        else list(elements_or_group)
    )
    if not elements:
        raise ValueError('elements_or_group must be non-empty.')

    poly_fn: Callable[[Sequence[Any]], Any]
    if isinstance(poly, dict):
        poly_dict = poly
        poly_fn = lambda x: evaluate_sparse_polynomial(poly_dict, x)  # noqa: E731
    else:
        poly_fn = poly

    mats = [rep(g) for g in elements]
    rng = random.Random(seed)
    invariant_ok = True
    probes_checked = 0

    for _ in range(num_probes):
        x = [rng.gauss(0.0, 1.0) for _ in range(dim)]
        base_val = complex(poly_fn(x))
        if not _is_finite_scalar(base_val):
            invariant_ok = False
            break
        for mat in mats:
            gx = _apply_rep_to_vector(mat, x)
            moved_val = complex(poly_fn(gx))
            if not _complex_close(moved_val, base_val, tol):
                invariant_ok = False
                break
        if not invariant_ok:
            break
        probes_checked += 1

    return {
        'polynomial_invariance': invariant_ok,
        'probe_coverage': probes_checked == num_probes,
    }


def verify_molien_expansion(
    series: Any,
    actual_dimensions: Iterable[int],
) -> dict[str, bool]:
    r"""Verify that a `MolienSeries` Hilbert-Poincare expansion matches empirical homogeneous
    invariant subspace dimensions $\dim K[V]_d^G$ for $d = 0, \dots, D$.
    """
    dims = list(actual_dimensions)
    if not dims:
        raise ValueError('actual_dimensions must be non-empty.')
    expected = series.series(len(dims) - 1)
    return {
        'expansion_matches': list(expected) == dims,
        'nonnegative_dimensions': all(d >= 0 for d in dims) and all(e >= 0 for e in expected),
        'degree_zero_unit': dims[0] == 1 and expected[0] == 1,
    }


def _check_cubic_total_symmetry(
    d_tensor: dict[tuple[int, int, int], float | complex],
    tol: float,
) -> bool:
    """Return True if d_{ijk} is finite and invariant under all 6 permutations of (i, j, k)."""
    for (i, j, k), val in d_tensor.items():
        c_val = complex(val)
        if not _is_finite_scalar(c_val):
            return False
        for perm in itertools.permutations((i, j, k)):
            if not _complex_close(d_tensor.get(perm, 0.0), c_val, tol):
                return False
    return True


def _check_cubic_ad_invariance(
    algebra: Any,
    d_tensor: dict[tuple[int, int, int], float | complex],
    tol: float,
) -> bool:
    """Return True if sum_l (f_{a i}^l d_{l j k} + f_{a j}^l d_{i l k} + f_{a k}^l d_{i j l}) == 0."""
    n = algebra.dim
    brackets = [[algebra.bracket({a: 1.0}, {i: 1.0}) for i in range(n)] for a in range(n)]
    for a in range(n):
        br_a = brackets[a]
        for i in range(n):
            br_ai = br_a[i]
            for j in range(n):
                br_aj = br_a[j]
                for k in range(n):
                    total = 0.0 + 0.0j
                    for idx_l, f_val in br_ai.items():
                        total += complex(f_val) * complex(d_tensor.get((idx_l, j, k), 0.0))
                    for idx_l, f_val in br_aj.items():
                        total += complex(f_val) * complex(d_tensor.get((i, idx_l, k), 0.0))
                    for idx_l, f_val in br_a[k].items():
                        total += complex(f_val) * complex(d_tensor.get((i, j, idx_l), 0.0))
                    if not (_is_finite_scalar(total) and abs(total) <= tol):
                        return False
    return True


def verify_cubic_casimir_invariance(
    algebra: Any,
    d_tensor: dict[tuple[int, int, int], float | complex] | None = None,
    rep: Any = None,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify total symmetry and Lie-algebra ad-invariance of a cubic symmetric invariant tensor $d_{ijk}$:
    - Total Symmetry: $d_{\sigma(i)\sigma(j)\sigma(k)} = d_{ijk}$ for all $\sigma \in S_3$
    - Adjoint Invariance: $\sum_l (f_{ai}^l d_{ljk} + f_{aj}^l d_{ilk} + f_{ak}^l d_{ijl}) = 0$
    """
    from algebrax.rep.lie import cubic_casimir_tensor

    tensor = cubic_casimir_tensor(algebra, rep=rep, tol=tol) if d_tensor is None else d_tensor
    return {
        'total_symmetry': _check_cubic_total_symmetry(tensor, tol),
        'ad_invariance': _check_cubic_ad_invariance(algebra, tensor, tol),
    }
