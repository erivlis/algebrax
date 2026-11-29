"""Quantum group, Yang-Baxter, Artin braid, and quiver representation verifiers."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from algebrax.converters import sparse_matrices_equal
from algebrax.verification._rep_group_lie import _is_finite_scalar


def _sparse_complex_scale(
    mat: dict[int, dict[int, Any]],
    scalar: complex,
    tol: float,
) -> dict[int, dict[int, complex]]:
    """Scale a sparse complex matrix by scalar and prune finite entries below tol."""
    out: dict[int, dict[int, complex]] = {}
    for r, row in mat.items():
        scaled = {
            c: scalar * complex(v)
            for c, v in row.items()
            if not _is_finite_scalar(scalar * complex(v)) or abs(scalar * complex(v)) > tol
        }
        if scaled:
            out[r] = scaled
    return out


def _sparse_complex_sub(
    lhs: dict[int, dict[int, Any]],
    rhs: dict[int, dict[int, Any]],
    tol: float,
) -> dict[int, dict[int, complex]]:
    """Compute lhs - rhs for two sparse complex matrices, preserving non-finite entries."""
    out: dict[int, dict[int, complex]] = {}
    for r in set(lhs.keys()) | set(rhs.keys()):
        row_l = lhs.get(r, {})
        row_r = rhs.get(r, {})
        diff: dict[int, complex] = {}
        for c in set(row_l.keys()) | set(row_r.keys()):
            val = complex(row_l.get(c, 0.0)) - complex(row_r.get(c, 0.0))
            if not _is_finite_scalar(val) or abs(val) > tol:
                diff[c] = val
        if diff:
            out[r] = diff
    return out


def verify_quantum_sl2_relations(
    q: complex,
    rep: dict[str, dict[int, dict[int, Any]]],
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify the Drinfeld-Jimbo defining relations of $U_q(\mathfrak{sl}_2)$ on a representation:

    - `k_inverse`: $K K^{-1} = I = K^{-1} K$
    - `k_e_commutation`: $K E K^{-1} = q^2 E$
    - `k_f_commutation`: $K F K^{-1} = q^{-2} F$
    - `e_f_commutator`: $[E, F] = (K - K^{-1}) / (q - q^{-1})$ (or the smooth classical
      L'Hopital Cartan relation $[H, E] = 2E$, $[H, F] = -2F$ for $H = [E, F]$ at $q \to \pm 1$).
    """
    from algebrax.matrix.core import dot

    qc = complex(q)
    if not _is_finite_scalar(qc) or abs(qc) <= 1e-15:
        raise ValueError('q must be finite and non-zero.')

    e_mat = rep['E']
    f_mat = rep['F']
    k_mat = rep['K']
    k_inv_mat = rep['K_inv']

    max_idx = -1
    for mat in (e_mat, f_mat, k_mat, k_inv_mat):
        for r, row in mat.items():
            max_idx = max(max_idx, r)
            for c in row:
                max_idx = max(max_idx, c)
    dim = max_idx + 1
    if dim <= 0:
        raise ValueError('Quantum sl2 verification requires non-empty generator matrices (dim > 0).')
    eye = {i: {i: 1.0 + 0.0j} for i in range(dim)}

    k_inv_ok = sparse_matrices_equal(dot(k_mat, k_inv_mat), eye, tol=tol) and sparse_matrices_equal(
        dot(k_inv_mat, k_mat), eye, tol=tol
    )
    ke_kinv = dot(dot(k_mat, e_mat), k_inv_mat)
    kf_kinv = dot(dot(k_mat, f_mat), k_inv_mat)
    k_e_ok = sparse_matrices_equal(ke_kinv, _sparse_complex_scale(e_mat, qc**2, tol * 1e-3), tol=tol)
    k_f_ok = sparse_matrices_equal(kf_kinv, _sparse_complex_scale(f_mat, qc ** (-2), tol * 1e-3), tol=tol)

    comm_ef = _sparse_complex_sub(dot(e_mat, f_mat), dot(f_mat, e_mat), tol * 1e-3)
    q_diff = qc - 1.0 / qc
    if abs(q_diff) > 1e-10:
        rhs_ef = _sparse_complex_scale(_sparse_complex_sub(k_mat, k_inv_mat, tol * 1e-3), 1.0 / q_diff, tol * 1e-3)
        ef_ok = sparse_matrices_equal(comm_ef, rhs_ef, tol=tol)
    else:
        # Smooth q -> +/-1 classical L'Hopital check on H = [E, F]
        diag_ok = all(r == c for r, row in comm_ef.items() for c in row)
        sign = 1.0 if abs(qc - 1.0) <= 1e-10 or (dim % 2 == 0) else -1.0
        he_comm = _sparse_complex_sub(dot(comm_ef, e_mat), dot(e_mat, comm_ef), tol * 1e-3)
        hf_comm = _sparse_complex_sub(dot(comm_ef, f_mat), dot(f_mat, comm_ef), tol * 1e-3)
        ef_ok = (
            diag_ok
            and sparse_matrices_equal(he_comm, _sparse_complex_scale(e_mat, 2.0 * sign, tol * 1e-3), tol=tol)
            and sparse_matrices_equal(hf_comm, _sparse_complex_scale(f_mat, -2.0 * sign, tol * 1e-3), tol=tol)
        )

    return {
        'k_inverse': k_inv_ok,
        'k_e_commutation': k_e_ok,
        'k_f_commutation': k_f_ok,
        'e_f_commutator': ef_ok,
    }


def verify_yang_baxter_equation(
    r_matrix: dict[int, dict[int, Any]],
    dim: int = 2,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify the Quantum Yang-Baxter Equation $R_{12} R_{13} R_{23} = R_{23} R_{13} R_{12}$
    and the equivalent braided relation $B_1 B_2 B_1 = B_2 B_1 B_2$ for $B = P \circ R$
    using pure sparse coordinate embeddings in $V^{\otimes 3}$.
    """
    from algebrax.matrix.core import dot
    from algebrax.rep.quantum import _embed_r13_operator, _embed_two_site_operator, braiding_operator

    if dim < 1:
        raise ValueError(f'dim must be >= 1, got {dim}.')

    r_norm = {
        r: {
            c: complex(v)
            for c, v in row.items()
            if not _is_finite_scalar(v) or abs(complex(v)) > tol * 1e-3
        }
        for r, row in r_matrix.items()
    }
    r_norm = {r: row for r, row in r_norm.items() if row}
    non_zero = bool(r_norm)

    r12 = _embed_two_site_operator(r_norm, 0, 3, dim=dim, tol=tol * 1e-3)
    r13 = _embed_r13_operator(r_norm, dim=dim, tol=tol * 1e-3)
    r23 = _embed_two_site_operator(r_norm, 1, 3, dim=dim, tol=tol * 1e-3)

    lhs = dot(dot(r12, r13), r23)
    rhs = dot(dot(r23, r13), r12)
    qybe_ok = sparse_matrices_equal(lhs, rhs, tol=tol)

    b_mat = braiding_operator(r_norm, dim=dim)
    b1 = _embed_two_site_operator(b_mat, 0, 3, dim=dim, tol=tol * 1e-3)
    b2 = _embed_two_site_operator(b_mat, 1, 3, dim=dim, tol=tol * 1e-3)
    braid_lhs = dot(dot(b1, b2), b1)
    braid_rhs = dot(dot(b2, b1), b2)
    braid_ok = sparse_matrices_equal(braid_lhs, braid_rhs, tol=tol)

    return {
        'non_zero': non_zero,
        'yang_baxter': qybe_ok,
        'braid_form': braid_ok,
    }


def verify_artin_braid_relations(
    b1: dict[int, dict[int, Any]],
    b2: dict[int, dict[int, Any]],
    b3: dict[int, dict[int, Any]] | None = None,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify the Artin braid group relations on sparse strand operators:

    - `braid_relation`: $B_1 B_2 B_1 = B_2 B_1 B_2$
    - If `b3` is provided (for $n \ge 4$ strands):
      - `far_commutativity`: $B_1 B_3 = B_3 B_1$
      - `braid_relation_23`: $B_2 B_3 B_2 = B_3 B_2 B_3$
    """
    from algebrax.matrix.core import dot

    if not b1 or not b2:
        raise ValueError('Artin braid verification requires non-empty braid operators b1 and b2.')
    if b3 is not None and not b3:
        raise ValueError('Artin braid verification requires a non-empty braid operator b3 when provided.')

    res: dict[str, bool] = {
        'braid_relation': sparse_matrices_equal(dot(dot(b1, b2), b1), dot(dot(b2, b1), b2), tol=tol),
    }
    if b3 is not None:
        res['far_commutativity'] = sparse_matrices_equal(dot(b1, b3), dot(b3, b1), tol=tol)
        res['braid_relation_23'] = sparse_matrices_equal(dot(dot(b2, b3), b2), dot(dot(b3, b2), b3), tol=tol)
    return res


# =============================================================================
# Quiver Representations, Tits Form & Gabriel's ADE Theorem
# =============================================================================


def verify_quiver_morphism_commutation(
    rep1: Any,
    rep2: Any,
    morphism_maps: dict[Any, dict[int, dict[int, Any]]],
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify that vertex linear maps $f = \{f_v : V_v^{(1)} \to V_v^{(2)}\}$ form a valid
    morphism of quiver representations:

    - `same_quiver`: `rep1.quiver == rep2.quiver`
    - `vertex_coverage`: every vertex $v \in V_Q$ has a map in `morphism_maps`
    - `dimension_compatibility`: every entry of $f_v$ lies in $[0, d_v^{(2)}) \times [0, d_v^{(1)})$
    - `edge_commutation`: $f_{t(\alpha)} \circ M_\alpha = N_\alpha \circ f_{s(\alpha)}$ for all $\alpha \in E_Q$.
    """
    from algebrax.rep.quiver import _compose_morphism_check

    same_quiver = bool(rep1.quiver == rep2.quiver)
    if not same_quiver:
        return {
            'same_quiver': False,
            'vertex_coverage': False,
            'dimension_compatibility': False,
            'edge_commutation': False,
        }

    verts = rep1.quiver.vertices
    coverage = all(v in morphism_maps for v in verts)
    if not coverage:
        return {
            'same_quiver': True,
            'vertex_coverage': False,
            'dimension_compatibility': False,
            'edge_commutation': False,
        }

    dims_ok = True
    for v in verts:
        d_in = rep1.dimensions[v]
        d_out = rep2.dimensions[v]
        for r, row in morphism_maps[v].items():
            if r < 0 or r >= d_out:
                dims_ok = False
                break
            for c, val in row.items():
                if (not _is_finite_scalar(val) or abs(complex(val)) > tol * 1e-3) and (c < 0 or c >= d_in):
                    dims_ok = False
                    break
            if not dims_ok:
                break
        if not dims_ok:
            break

    comm_ok = dims_ok and _compose_morphism_check(rep1, rep2, morphism_maps, tol)
    return {
        'same_quiver': True,
        'vertex_coverage': True,
        'dimension_compatibility': dims_ok,
        'edge_commutation': comm_ok,
    }


def verify_quiver_direct_sum(
    rep1: Any,
    rep2: Any,
    direct_sum_rep: Any,
    tol: float = 1e-9,
) -> dict[str, bool]:
    r"""Verify that `direct_sum_rep` is a split biproduct $M \oplus N$ of `rep1` and `rep2`
    via canonical inclusion morphisms $\iota_1, \iota_2$ and projection morphisms $\pi_1, \pi_2$.
    """
    if rep1.quiver != rep2.quiver or rep1.quiver != direct_sum_rep.quiver:
        return {
            'dimension_additivity': False,
            'inclusion_1_morphism': False,
            'inclusion_2_morphism': False,
            'projection_1_morphism': False,
            'projection_2_morphism': False,
        }

    quiver = rep1.quiver
    dim_add = all(
        direct_sum_rep.dimensions[v] == rep1.dimensions[v] + rep2.dimensions[v]
        for v in quiver.vertices
    )
    if not dim_add:
        return {
            'dimension_additivity': False,
            'inclusion_1_morphism': False,
            'inclusion_2_morphism': False,
            'projection_1_morphism': False,
            'projection_2_morphism': False,
        }

    iota1: dict[Any, dict[int, dict[int, float]]] = {}
    iota2: dict[Any, dict[int, dict[int, float]]] = {}
    pi1: dict[Any, dict[int, dict[int, float]]] = {}
    pi2: dict[Any, dict[int, dict[int, float]]] = {}

    for v in quiver.vertices:
        d1 = rep1.dimensions[v]
        d2 = rep2.dimensions[v]
        iota1[v] = {i: {i: 1.0} for i in range(d1)}
        iota2[v] = {d1 + i: {i: 1.0} for i in range(d2)}
        pi1[v] = {i: {i: 1.0} for i in range(d1)}
        pi2[v] = {i: {d1 + i: 1.0} for i in range(d2)}

    inc1_ok = all(verify_quiver_morphism_commutation(rep1, direct_sum_rep, iota1, tol).values())
    inc2_ok = all(verify_quiver_morphism_commutation(rep2, direct_sum_rep, iota2, tol).values())
    proj1_ok = all(verify_quiver_morphism_commutation(direct_sum_rep, rep1, pi1, tol).values())
    proj2_ok = all(verify_quiver_morphism_commutation(direct_sum_rep, rep2, pi2, tol).values())

    return {
        'dimension_additivity': True,
        'inclusion_1_morphism': inc1_ok,
        'inclusion_2_morphism': inc2_ok,
        'projection_1_morphism': proj1_ok,
        'projection_2_morphism': proj2_ok,
    }


def verify_tits_positive_definiteness(
    quiver: Any,
    samples: Iterable[dict[Any, int] | Sequence[int]] | None = None,
) -> dict[str, bool]:
    r"""Verify Gabriel's ADE positive-definiteness criterion on the Euler-Tits quadratic form $q_Q$:

    - `positive_definite`: Exact rational congruence $U^T C_Q U = D$ confirms $C_Q \succ 0$
    - `samples_positive`: $q_Q(\mathbf{d}) > 0$ on all non-zero probe vectors (including any
      exact rational non-positive witness vector when $C_Q$ is not positive definite)
    - `ade_classification`: `classify_representation_type(quiver) == 'finite'`
    - `roots_unit_tits`: Every positive root $\alpha \in \Phi^+$ satisfies $q_Q(\alpha) = 1$
    """
    from algebrax.rep.quiver import (
        _analyze_symmetric_form,
        classify_representation_type,
        gabriel_positive_roots,
        tits_quadratic_form,
    )

    cartan = quiver.symmetric_cartan_matrix()
    definiteness, witness = _analyze_symmetric_form(cartan)
    pd_ok = definiteness == 'positive_definite'
    is_ade = classify_representation_type(quiver) == 'finite'

    probe_vecs: list[dict[Any, int] | Sequence[int]] = []
    n = quiver.num_vertices
    if samples is not None:
        probe_vecs.extend(samples)
    else:
        for i in range(n):
            probe_vecs.append([1 if k == i else 0 for k in range(n)])
        if n > 0:
            probe_vecs.append([1] * n)
    if witness is not None:
        probe_vecs.append(witness)

    samples_pos = True
    for vec in probe_vecs:
        is_zero = all(v == 0 for v in (vec.values() if isinstance(vec, dict) else vec))
        if not is_zero and tits_quadratic_form(quiver, vec) <= 0:
            samples_pos = False
            break

    roots_ok = False
    if is_ade:
        pos_roots = gabriel_positive_roots(quiver)
        roots_ok = all(tits_quadratic_form(quiver, r) == 1 for r in pos_roots)

    return {
        'positive_definite': pd_ok,
        'samples_positive': samples_pos,
        'ade_classification': is_ade,
        'roots_unit_tits': roots_ok,
    }
