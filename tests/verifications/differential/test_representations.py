"""Comparative (Differential) verification — Group, Lie, Quantum & Quiver Representations.

Verifies AlgebraX group representations/character tables, Clebsch-Gordan tensors & Lie exp_map,
Molien series & cubic Casimir invariants, quantum U_q(sl_2) / Yang-Baxter / Jones polynomials,
and quiver representations / Tits form / Gabriel ADE classification against SymPy, NumPy, and SciPy.
"""

from __future__ import annotations

import cmath
import math
from typing import Any

import pytest

import algebrax as ax

np = pytest.importorskip('numpy')
scipy_linalg = pytest.importorskip('scipy.linalg')
sp = pytest.importorskip('sympy')

pytestmark = [pytest.mark.verification, pytest.mark.differential]


def test_differential_group_representations_and_character_tables_vs_numpy_sympy() -> None:  # noqa: C901
    """Verify CharacterTable class invariants vs SymPy and Maschke isotypic projectors via NumPy."""
    from sympy.combinatorics.named_groups import AlternatingGroup as SymPyAlternatingGroup
    from sympy.combinatorics.named_groups import CyclicGroup as SymPyCyclicGroup
    from sympy.combinatorics.named_groups import DihedralGroup as SymPyDihedralGroup
    from sympy.combinatorics.named_groups import SymmetricGroup as SymPySymmetricGroup

    from algebrax.group import (
        FiniteGroup,
        alternating_group,
        cyclic_group,
        dihedral_group,
        quaternion_group,
        symmetric_group,
    )
    from algebrax.rep import (
        CharacterTable,
        a4_character_table,
        cyclic_character_table,
        dihedral_character_table,
        is_intertwiner,
        isotypic_projector,
        q8_character_table,
        regular_rep,
        reynolds_average,
        s3_character_table,
        s4_character_table,
    )
    from algebrax.verification import (
        verify_burnside_dimension_formula,
        verify_representation_homomorphism,
        verify_schur_orthogonality,
    )

    def _class_index_map(grp: FiniteGroup[Any], tbl: CharacterTable, name: str) -> dict[Any, int]:
        if name == 'C5':
            return {g: int(g) for g in grp.elements}
        if name == 'S3':
            return {g: tbl.classes.index({1: '1^3', 2: '2^1 1^1', 3: '3^1'}[grp.order_of(g)]) for g in grp.elements}
        if name == 'S4':
            size_of = {g: len(cls) for cls in grp.conjugacy_classes() for g in cls}
            mapping: dict[Any, int] = {}
            for g in grp.elements:
                ord_g, sz_g = grp.order_of(g), size_of[g]
                if ord_g == 1:
                    col = '1^4'
                elif ord_g == 2:
                    col = '2 1^2' if sz_g == 6 else '2^2'
                elif ord_g == 3:
                    col = '3 1'
                else:
                    col = '4'
                mapping[g] = tbl.classes.index(col)
            return mapping
        if name == 'A4':
            classes = grp.conjugacy_classes()
            c_123 = next(c for c in classes if (1, 2, 0, 3) in c)
            c_132 = next(c for c in classes if (2, 0, 1, 3) in c)
            mapping = {}
            for g in grp.elements:
                if g == grp.identity:
                    col = 'e'
                elif grp.order_of(g) == 2:
                    col = '(12)(34)'
                elif g in c_123:
                    col = '(123)'
                else:
                    assert g in c_132
                    col = '(132)'
                mapping[g] = tbl.classes.index(col)
            return mapping
        if name == 'D4':
            label_for = {
                'r0': 'e',
                'r1': 'r^1',
                'r3': 'r^1',
                'r2': 'r^2',
                's0': 's_even',
                's2': 's_even',
                's1': 's_odd',
                's3': 's_odd',
            }
            return {g: tbl.classes.index(label_for[str(g)]) for g in grp.elements}
        label_for_q8 = {
            '1': '{1}',
            '-1': '{-1}',
            'i': '{+-i}',
            '-i': '{+-i}',
            'j': '{+-j}',
            '-j': '{+-j}',
            'k': '{+-k}',
            '-k': '{+-k}',
        }
        return {g: tbl.classes.index(label_for_q8[str(g)]) for g in grp.elements}

    table_pairs: list[tuple[str, CharacterTable, FiniteGroup[Any], Any]] = [
        ('C5', cyclic_character_table(5), cyclic_group(5), SymPyCyclicGroup(5)),
        ('S3', s3_character_table(), symmetric_group(3), SymPySymmetricGroup(3)),
        ('S4', s4_character_table(), symmetric_group(4), SymPySymmetricGroup(4)),
        ('A4', a4_character_table(), alternating_group(4), SymPyAlternatingGroup(4)),
        ('D4', dihedral_character_table(4), dihedral_group(4), SymPyDihedralGroup(4)),
        ('Q8', q8_character_table(), quaternion_group(), None),
    ]

    for tag, tbl, grp, sym_g in table_pairs:
        assert tbl.group_order == grp.order
        assert all(verify_schur_orthogonality(tbl).values())
        assert all(verify_burnside_dimension_formula(tbl).values())
        if sym_g is not None:
            assert sorted(tbl.class_sizes) == sorted(len(c) for c in sym_g.conjugacy_classes())

        reg = regular_rep(grp)
        assert all(verify_representation_homomorphism(reg, grp).values())

        d = reg.dimension
        assert d == grp.order
        class_map = _class_index_map(grp, tbl, tag)

        projectors_np: list[np.ndarray] = []
        for irrep_idx, _irrep_name in enumerate(tbl.irreps):
            row = tbl.table[irrep_idx]
            dim_chi = round(complex(row[0]).real)
            chi_map = {g: complex(row[class_map[g]]) for g in grp.elements}
            p_sparse = isotypic_projector(reg, grp, chi_map, irrep_dim=dim_chi)
            p_np = np.asarray(ax.converters.to_numpy(p_sparse, shape=(d, d)), dtype=np.complex128)

            np.testing.assert_allclose(p_np @ p_np, p_np, rtol=1e-9, atol=1e-9)
            assert math.isclose(float(np.real(np.trace(p_np))), float(dim_chi**2), rel_tol=1e-9, abs_tol=1e-9)
            assert is_intertwiner(p_sparse, reg, reg, grp)
            projectors_np.append(p_np)

        np.testing.assert_allclose(sum(projectors_np), np.eye(d, dtype=np.complex128), rtol=1e-9, atol=1e-9)
        for i, pi in enumerate(projectors_np):
            for j, pj in enumerate(projectors_np):
                if i != j:
                    np.testing.assert_allclose(pi @ pj, np.zeros((d, d), dtype=np.complex128), atol=1e-9)

        seed_mat = {r: {c: float((r + 2 * c) % 5 - 2) for c in range(d)} for r in range(d)}
        avg_op = reynolds_average(seed_mat, reg, reg, grp)
        assert is_intertwiner(avg_op, reg, reg, grp)


def test_differential_clebsch_gordan_and_lie_expm_vs_sympy_scipy() -> None:
    """Verify sparse Clebsch-Gordan tensors vs. sympy.physics.quantum.cg.CG and exp_map vs. scipy.linalg.expm."""
    from sympy.physics.quantum.cg import CG

    from algebrax.rep.lie import (
        clebsch_gordan_coefficient,
        clebsch_gordan_tensor,
        spin_representation,
    )

    for j1_h, j2_h in [(1, 1), (2, 1), (2, 2), (3, 2)]:
        cg_tensor = clebsch_gordan_tensor(j1_h, j2_h)
        sympy_nonzero: set[tuple[tuple[int, int], int, int]] = set()
        for j_h in range(abs(j1_h - j2_h), j1_h + j2_h + 1, 2):
            for m_h in range(-j_h, j_h + 1, 2):
                for m1_h in range(-j1_h, j1_h + 1, 2):
                    m2_h = m_h - m1_h
                    if abs(m2_h) > j2_h:
                        continue
                    sp_val = float(
                        CG(
                            sp.Rational(j1_h, 2),
                            sp.Rational(m1_h, 2),
                            sp.Rational(j2_h, 2),
                            sp.Rational(m2_h, 2),
                            sp.Rational(j_h, 2),
                            sp.Rational(m_h, 2),
                        )
                        .doit()
                        .evalf()
                    )
                    ax_val = clebsch_gordan_coefficient(j1_h, m1_h, j2_h, m2_h, j_h, m_h)
                    assert math.isclose(ax_val, sp_val, rel_tol=1e-12, abs_tol=1e-12)
                    if abs(sp_val) > 1e-14:
                        sympy_nonzero.add(((j_h, m_h), m1_h, m2_h))
                        assert math.isclose(
                            cg_tensor[((j_h, m_h), m1_h, m2_h)],
                            sp_val,
                            rel_tol=1e-12,
                            abs_tol=1e-12,
                        )
        assert set(cg_tensor.keys()) == sympy_nonzero

    rng = np.random.default_rng(21101)
    for j_h in (1, 2, 3):
        rep_j = spin_representation(j_h, form='su2')
        dim = rep_j.dimension
        coeffs = {k: float(v) for k, v in enumerate(rng.normal(0.0, 1.5, size=3))}
        rho_x_np = ax.converters.to_numpy(rep_j.evaluate(coeffs), shape=(dim, dim))
        exp_ax_np = ax.converters.to_numpy(rep_j.exp_map(coeffs), shape=(dim, dim))
        exp_sp_np = scipy_linalg.expm(rho_x_np)
        np.testing.assert_allclose(exp_ax_np, exp_sp_np, rtol=1e-11, atol=1e-11)


def test_differential_molien_series_and_cubic_casimir_vs_sympy() -> None:
    """Verify compute_molien_series and cubic_casimir_tensor/operator against exact SymPy oracles."""
    from algebrax.group import dihedral_group, quaternion_group, symmetric_group
    from algebrax.lie.classical import sl_n
    from algebrax.rep import (
        compute_molien_series,
        cubic_casimir_operator,
        cubic_casimir_tensor,
        defining_representation,
        dihedral_rep,
        quaternion_rep,
        symmetric_defining_rep,
    )

    t = sp.Symbol('t')
    max_deg = 12

    def _to_sympy_mat(sparse_mat: Any, n: int) -> sp.Matrix:
        rows: list[list[Any]] = []
        for i in range(n):
            row_dict = sparse_mat.get(i, {})
            row: list[Any] = []
            for j in range(n):
                val = complex(row_dict.get(j, 0.0))
                re = sp.nsimplify(val.real, tolerance=1e-10, rational=False)
                im = sp.nsimplify(val.imag, tolerance=1e-10, rational=False)
                row.append(re + sp.I * im)
            rows.append(row)
        return sp.Matrix(rows)

    cases: list[tuple[Any, Any]] = [
        (dihedral_group(2), dihedral_rep(2)),
        (dihedral_group(4), dihedral_rep(4)),
        (symmetric_group(3), symmetric_defining_rep(3)),
        (quaternion_group(), quaternion_rep()),
    ]
    for grp, rep in cases:
        molien = compute_molien_series(rep, grp)
        dim = rep.dimension
        eye_n = sp.eye(dim)
        sym_sum = sp.Integer(0)
        for g in grp.elements:
            m_sp = _to_sympy_mat(rep(g), dim)
            sym_sum += sp.Integer(1) / (eye_n - t * m_sp).det()
        sym_molien = sp.simplify(sym_sum / sp.Integer(grp.order))
        sym_poly = sp.series(sym_molien, t, 0, max_deg + 1).removeO().as_poly(t)
        expected_dims = [int(sym_poly.nth(d)) for d in range(max_deg + 1)]
        assert molien.series(max_deg) == expected_dims

    alg = sl_n(3)
    fund = defining_representation(alg)
    dual = fund.dual()
    d_ax = cubic_casimir_tensor(alg)

    sp_gens = [_to_sympy_mat(fund.generator_matrix(i), 3) for i in range(alg.dim)]
    sp_d: dict[tuple[int, int, int], sp.Expr] = {}
    for i in range(alg.dim):
        for j in range(alg.dim):
            for k in range(alg.dim):
                val_sp = (sp_gens[i] * (sp_gens[j] * sp_gens[k] + sp_gens[k] * sp_gens[j])).trace()
                if val_sp != 0:
                    sp_d[(i, j, k)] = val_sp
                    assert math.isclose(
                        float(complex(d_ax[(i, j, k)]).real),
                        float(val_sp),
                        rel_tol=1e-11,
                        abs_tol=1e-11,
                    )
    assert set(d_ax.keys()) == set(sp_d.keys())

    killing_sp = _to_sympy_mat(alg.killing_matrix(), alg.dim)
    killing_inv_sp = killing_sp.inv()
    c3_fund_sp = sp.zeros(3, 3)
    for (a, b, c), d_abc in sp_d.items():
        ta = sum((killing_inv_sp[i, a] * sp_gens[i] for i in range(alg.dim)), sp.zeros(3, 3))
        tb = sum((killing_inv_sp[j, b] * sp_gens[j] for j in range(alg.dim)), sp.zeros(3, 3))
        tc = sum((killing_inv_sp[k, c] * sp_gens[k] for k in range(alg.dim)), sp.zeros(3, 3))
        c3_fund_sp += d_abc * (ta * tb * tc)

    c3_fund_ax = cubic_casimir_operator(fund, d_tensor=d_ax)
    c3_dual_ax = cubic_casimir_operator(dual, d_tensor=d_ax)
    for r in range(3):
        for c in range(3):
            expected_val = float(c3_fund_sp[r, c])
            got_fund = float(complex(c3_fund_ax.get(r, {}).get(c, 0.0)).real)
            got_dual = float(complex(c3_dual_ax.get(r, {}).get(c, 0.0)).real)
            assert math.isclose(got_fund, expected_val, rel_tol=1e-10, abs_tol=1e-10)
            assert math.isclose(got_dual, -expected_val, rel_tol=1e-10, abs_tol=1e-10)


def test_differential_quantum_groups_yang_baxter_and_jones_vs_sympy() -> None:
    """Verify QuantumSL2 spin-j reps, universal R-matrix QYBE, and Jones polynomial against SymPy."""
    from algebrax.rep import (
        QuantumSL2,
        jones_polynomial_eval,
        universal_r_matrix_sl2_fundamental,
    )

    q = sp.Symbol('q')
    t = q ** (-2)

    def _q_int(n: int) -> sp.Expr:
        return sp.simplify((q**n - q ** (-n)) / (q - 1 / q))

    r_sp = sp.Matrix(
        [
            [q, 0, 0, 0],
            [0, 1, 0, 0],
            [0, q - 1 / q, 1, 0],
            [0, 0, 0, q],
        ]
    )
    eye2 = sp.eye(2)
    r12_sp = sp.kronecker_product(r_sp, eye2)
    r23_sp = sp.kronecker_product(eye2, r_sp)
    r13_sp = sp.zeros(8, 8)
    for r_op in range(4):
        i, k = divmod(r_op, 2)
        for c_op in range(4):
            val = r_sp[r_op, c_op]
            if val != 0:
                ip, kp = divmod(c_op, 2)
                for j in range(2):
                    r13_sp[(i * 2 + j) * 2 + k, (ip * 2 + j) * 2 + kp] = val

    qybe_diff = sp.simplify(r12_sp * r13_sp * r23_sp - r23_sp * r13_sp * r12_sp)
    assert qybe_diff == sp.zeros(8, 8)

    q_probes = [1.35 + 0.0j, cmath.exp(0.37j), 1.12 * cmath.exp(-0.55j)]
    for q_val in q_probes:
        r_ax = universal_r_matrix_sl2_fundamental(q_val)
        r_eval = r_sp.subs(q, complex(q_val))
        for r_idx in range(4):
            for c_idx in range(4):
                got = complex(r_ax.get(r_idx, {}).get(c_idx, 0.0))
                exp = complex(r_eval[r_idx, c_idx].evalf())
                assert abs(got - exp) < 1e-12

    for j_halves in (1, 2, 3):
        dim = j_halves + 1
        e_sp = sp.zeros(dim, dim)
        f_sp = sp.zeros(dim, dim)
        k_sp = sp.zeros(dim, dim)
        for idx in range(dim):
            k_sp[idx, idx] = q ** (j_halves - 2 * idx)
        for p in range(1, dim):
            entry = sp.sqrt(_q_int(p) * _q_int(dim - p))
            e_sp[p - 1, p] = entry
            f_sp[p, p - 1] = entry

        assert sp.simplify(k_sp * e_sp * k_sp.inv() - (q**2) * e_sp) == sp.zeros(dim, dim)
        assert sp.simplify(k_sp * f_sp * k_sp.inv() - (q ** (-2)) * f_sp) == sp.zeros(dim, dim)
        assert sp.simplify(e_sp * f_sp - f_sp * e_sp - (k_sp - k_sp.inv()) / (q - 1 / q)) == sp.zeros(dim, dim)

        for q_val in q_probes:
            rep_ax = QuantumSL2(q_val).spin_representation(j_halves)
            for name, mat_sp in (('E', e_sp), ('F', f_sp), ('K', k_sp)):
                mat_eval = mat_sp.subs(q, complex(q_val))
                for r_idx in range(dim):
                    for c_idx in range(dim):
                        got = complex(rep_ax[name].get(r_idx, {}).get(c_idx, 0.0))
                        exp = complex(mat_eval[r_idx, c_idx].evalf())
                        assert abs(got - exp) < 1e-11

    knot_oracles: list[tuple[list[int], int, sp.Expr]] = [
        ([], 1, sp.Integer(1)),
        ([1], 2, sp.Integer(1)),
        ([], 2, -(q + 1 / q)),
        ([1, 1], 2, -(1 / q + q ** (-5))),
        ([1, 1, 1], 2, t + t**3 - t**4),
        ([-1, -1, -1], 2, t ** (-1) + t ** (-3) - t ** (-4)),
        ([1, -2, 1, -2], 3, t ** (-2) - t ** (-1) + 1 - t + t**2),
    ]
    for q_val in q_probes:
        for braid_word, strands, sym_expr in knot_oracles:
            got_v = jones_polynomial_eval(braid_word, strands, q_val)
            exp_v = complex(sym_expr.subs(q, complex(q_val)).evalf())
            assert abs(got_v - exp_v) < 1e-10


def test_differential_quiver_tits_form_and_gabriel_ade_vs_sympy() -> None:
    """Verify Tits quadratic form, Gabriel ADE/tame/wild classification, and PathAlgebra against SymPy."""
    from algebrax.category import FiniteQuiver
    from algebrax.rep import (
        QuiverRepresentation,
        classify_representation_type,
        cycle_quiver,
        dynkin_quiver,
        gabriel_positive_roots,
        kronecker_quiver,
        path_algebra,
        tits_quadratic_form,
    )

    def _tree_arms(arms: tuple[int, int, int]) -> FiniteQuiver[int, str]:
        verts = [0]
        edges: list[tuple[str, int, int]] = []
        nxt = 1
        e_idx = 0
        for arm_len in arms:
            prev = 0
            for _ in range(arm_len):
                verts.append(nxt)
                edges.append((f'e{e_idx}', prev, nxt))
                prev = nxt
                nxt += 1
                e_idx += 1
        return FiniteQuiver.from_edges(verts, edges)

    ade_quivers = [
        (dynkin_quiver('A', 2), 3),
        (dynkin_quiver('A', 4), 10),
        (dynkin_quiver('D', 4), 12),
        (dynkin_quiver('D', 5), 20),
        (dynkin_quiver('E6'), 36),
        (dynkin_quiver('E7'), 63),
        (dynkin_quiver('E8'), 120),
    ]
    for q_ade, expected_root_count in ade_quivers:
        c_sp = sp.Matrix(q_ade.symmetric_cartan_matrix())
        assert c_sp.is_positive_definite is True
        assert classify_representation_type(q_ade) == 'finite'
        roots = gabriel_positive_roots(q_ade)
        assert len(roots) == expected_root_count
        for r in roots:
            d_vec = sp.Matrix([r[v] for v in q_ade.vertices])
            q_sym = sp.Rational(1, 2) * (d_vec.T * c_sp * d_vec)[0, 0]
            assert q_sym == sp.Integer(1)
            assert tits_quadratic_form(q_ade, r) == 1

    tame_quivers = [
        cycle_quiver(1),
        kronecker_quiver(2),
        cycle_quiver(4),
        _tree_arms((2, 2, 2)),
        _tree_arms((1, 3, 3)),
        _tree_arms((1, 2, 5)),
    ]
    for q_tame in tame_quivers:
        c_sp = sp.Matrix(q_tame.symmetric_cartan_matrix())
        assert c_sp.is_positive_definite is False
        assert c_sp.is_positive_semidefinite is True
        assert c_sp.det() == 0
        assert classify_representation_type(q_tame) == 'tame'
        null_basis = c_sp.nullspace()
        assert len(null_basis) == 1
        delta_sp = null_basis[0]
        lcm_den = sp.ilcm(1, *(sp.Rational(x).q for x in delta_sp))
        delta_int = [int(x * lcm_den) for x in delta_sp]
        assert tits_quadratic_form(q_tame, delta_int) == 0

    wild_quivers = [
        kronecker_quiver(3),
        _tree_arms((1, 2, 6)),
        FiniteQuiver.from_edges((0, 1, 2, 3, 4, 5), [(f'e{i}', i, 0) for i in range(1, 6)]),
    ]
    for q_wild in wild_quivers:
        c_sp = sp.Matrix(q_wild.symmetric_cartan_matrix())
        assert c_sp.is_positive_semidefinite is False
        assert classify_representation_type(q_wild) == 'wild'

    q_a3 = dynkin_quiver('A', 3)
    m0_sp = sp.Matrix([[1, 2], [0, -1]])
    m1_sp = sp.Matrix([[3, 4]])
    rep = QuiverRepresentation(
        quiver=q_a3,
        dimensions={0: 2, 1: 2, 2: 1},
        edge_maps={
            'e0': {0: {0: 1.0, 1: 2.0}, 1: {1: -1.0}},
            'e1': {0: {0: 3.0, 1: 4.0}},
        },
    )
    kq = path_algebra(q_a3)
    p01 = kq.mul(kq.arrow('e0'), kq.arrow('e1'))
    phi_p01 = rep(p01)
    assert phi_p01 == rep.evaluate(p01)
    expected_block = m1_sp * m0_sp
    for col in range(2):
        assert math.isclose(
            float(phi_p01.get(4, {}).get(col, 0.0)),
            float(expected_block[0, col]),
            rel_tol=1e-12,
            abs_tol=1e-12,
        )
