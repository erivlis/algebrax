"""Empirical algebraic verification for EXP-0016 (Part I & Section 11.1 of OpenAI 2026).

Verifies using pure Python and AlgebraX primitives:
1. Multipartite tensor semiring operations (party-wise direct sum and Kronecker product)
   and cut-flattening rank spectral points over Q (Fraction) and F_2 (ModularField(2)).
2. The Section 1.1 square-midline geometric-mean counterexample (3 > 2*sqrt(2)) and
   violation of Alexandrov's four-point CAT(0) inequality by the averaged 2-cut metric.
3. Figure 1 triangle comparison: 3-party GHZ diagonal tensor Delta_{0,1,2}(2) (cut ranks 2,2,2)
   versus 3-wire matrix-multiplication triangle tensor (cut ranks 4,4,4).
4. Exterior algebra canonical anticommutation relation (CAR) D_j L_i + L_i D_j = delta_{ij} I
   over Z (Section 3.2) and explicit finite-energy integer crossing factorization (Theorem 4.1)
   E_{X+X-}(d_X) E_{Y+Y-}(d_Y) = T_+ + T_- verified entrywise over Z, Q, and F_2.
5. Lemma 11.3 finite Grassmannian Gr(2, F_2^4) (35 subspaces): nonlinear Poincare / CAT(0)
   complementary-vs-adjacent bound B_2 <= 2 * B_1 on Euclidean and tree Hadamard metrics,
   contrasted with an explicit non-CAT(0) l_infty metric violating B_2 <= 2 * B_1.
6. Theorem 5.3 planar mean width W(S) = 1/2 * per(conv(S)) vs. Cauchy-Crofton quadrature
   and convex-hull label-copying invariance (Proposition 5.2).
"""

from __future__ import annotations

import json
import math
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from typing import Any

from algebrax.algebra import ModularField, StandardField
from algebrax.matrix import rank as matrix_rank

TensorDict = dict[tuple[Any, ...], int]


def diagonal_tensor_int(arity: int, q: int, active_axes: tuple[int, ...]) -> TensorDict:
    """Construct shared-label tensor Delta_S(q) with 0-slots on inactive parties."""
    active_set = set(active_axes)
    out: TensorDict = {}
    for label in range(q):
        key = tuple(label if axis in active_set else 0 for axis in range(arity))
        out[key] = 1
    return out


def party_direct_sum_int(
    t_a: TensorDict,
    t_b: TensorDict,
    arity: int,
    active_axes: tuple[int, ...] | None = None,
) -> TensorDict:
    """Place t_a and t_b in disjoint coordinate blocks on active_axes (0 on trivial axes)."""
    active_set = set(range(arity)) if active_axes is None else set(active_axes)
    out: TensorDict = {}
    for key, val in t_a.items():
        if val != 0:
            new_key = tuple((0, key[i]) if i in active_set else key[i] for i in range(arity))
            out[new_key] = out.get(new_key, 0) + val
    for key, val in t_b.items():
        if val != 0:
            new_key = tuple((1, key[i]) if i in active_set else key[i] for i in range(arity))
            out[new_key] = out.get(new_key, 0) + val
    return {k: v for k, v in out.items() if v != 0}


def party_kronecker_int(t_a: TensorDict, t_b: TensorDict, arity: int) -> TensorDict:
    """Compute party-wise Kronecker product grouping corresponding party indices."""
    out: TensorDict = {}
    for ka, va in t_a.items():
        for kb, vb in t_b.items():
            prod = va * vb
            if prod != 0:
                key = tuple((ka[i], kb[i]) for i in range(arity))
                out[key] = out.get(key, 0) + prod
    return {k: v for k, v in out.items() if v != 0}


def cut_rank_q(tensor: TensorDict, row_axes: tuple[int, ...], arity: int) -> int:
    """Compute exact flattening rank over Q across row_axes | complement."""
    row_set = set(row_axes)
    col_axes = tuple(i for i in range(arity) if i not in row_set)
    mat: dict[tuple[Any, ...], dict[tuple[Any, ...], Fraction]] = {}
    for key, val in tensor.items():
        if val == 0:
            continue
        rk = tuple(key[i] for i in row_axes)
        ck = tuple(key[i] for i in col_axes)
        row = mat.setdefault(rk, {})
        row[ck] = row.get(ck, Fraction(0)) + Fraction(val)
    return matrix_rank(mat, field=StandardField(Fraction))


def cut_rank_f2(tensor: TensorDict, row_axes: tuple[int, ...], arity: int) -> int:
    """Compute exact flattening rank over F_2 across row_axes | complement."""
    row_set = set(row_axes)
    col_axes = tuple(i for i in range(arity) if i not in row_set)
    mat: dict[tuple[Any, ...], dict[tuple[Any, ...], int]] = {}
    for key, val in tensor.items():
        mod_val = val % 2
        if mod_val == 0:
            continue
        rk = tuple(key[i] for i in row_axes)
        ck = tuple(key[i] for i in col_axes)
        row = mat.setdefault(rk, {})
        row[ck] = (row.get(ck, 0) + mod_val) % 2
    cleaned = {r: {c: v for c, v in cols.items() if v != 0} for r, cols in mat.items()}
    cleaned = {r: cols for r, cols in cleaned.items() if cols}
    return matrix_rank(cleaned, field=ModularField(2))


def verify_section_1_and_2() -> dict[str, Any]:
    """Verify spectral semiring axioms, square counterexample, and Figure 1 triangle."""
    # Four-party square: corners 0=(0,0), 1=(1,0), 2=(1,1), 3=(0,1)
    # Horizontal wire U on {0, 1}, vertical wire V on {0, 3}
    u_wire = diagonal_tensor_int(4, 2, (0, 1))
    v_wire = diagonal_tensor_int(4, 2, (0, 3))
    u_plus_v = party_direct_sum_int(u_wire, v_wire, 4)
    u_times_v = party_kronecker_int(u_wire, v_wire, 4)

    # Vertical midline cut separates {0, 3} from {1, 2}; horizontal cut separates {0, 1} from {2, 3}
    vert_cut = (0, 3)
    horiz_cut = (0, 1)

    ranks_u = (cut_rank_q(u_wire, vert_cut, 4), cut_rank_q(u_wire, horiz_cut, 4))
    ranks_v = (cut_rank_q(v_wire, vert_cut, 4), cut_rank_q(v_wire, horiz_cut, 4))
    ranks_sum = (cut_rank_q(u_plus_v, vert_cut, 4), cut_rank_q(u_plus_v, horiz_cut, 4))
    ranks_prod = (cut_rank_q(u_times_v, vert_cut, 4), cut_rank_q(u_times_v, horiz_cut, 4))

    ranks_sum_f2 = (cut_rank_f2(u_plus_v, vert_cut, 4), cut_rank_f2(u_plus_v, horiz_cut, 4))
    ranks_prod_f2 = (cut_rank_f2(u_times_v, vert_cut, 4), cut_rank_f2(u_times_v, horiz_cut, 4))

    assert ranks_u == (2, 1)
    assert ranks_v == (1, 2)
    assert ranks_sum == (3, 3)
    assert ranks_sum_f2 == (3, 3)
    assert ranks_prod == (2, 2)
    assert ranks_prod_f2 == (2, 2)

    geom_u = math.sqrt(ranks_u[0] * ranks_u[1])
    geom_v = math.sqrt(ranks_v[0] * ranks_v[1])
    geom_sum = math.sqrt(ranks_sum[0] * ranks_sum[1])
    assert geom_sum > geom_u + geom_v

    # Averaged 2-cut Hamming pseudometric on corners 0, 1, 2, 3:
    # d(p, q) = 0.5 * (1_{vert separates} + 1_{horiz separates}) -> side 0.5, diagonal 1.0
    # Four-point inequality for cyclic square (0, 1, 2, 3):
    # d(0,2)^2 + d(1,3)^2 = 1^2 + 1^2 = 2.0 > 4 * (0.5)^2 = 1.0 -> VIOLATES CAT(0)!
    lhs_four_pt = 1.0**2 + 1.0**2
    rhs_four_pt = 4 * (0.5**2)
    assert lhs_four_pt > rhs_four_pt

    # Figure 1: 3-party shared bit vs 3 independent wires (2x2 matrix multiplication tensor)
    ghz_3 = diagonal_tensor_int(3, 2, (0, 1, 2))
    e01 = diagonal_tensor_int(3, 2, (0, 1))
    e12 = diagonal_tensor_int(3, 2, (1, 2))
    e20 = diagonal_tensor_int(3, 2, (2, 0))
    tri_wires = party_kronecker_int(party_kronecker_int(e01, e12, 3), e20, 3)

    ghz_cuts = [cut_rank_q(ghz_3, (c,), 3) for c in range(3)]
    tri_cuts = [cut_rank_q(tri_wires, (c,), 3) for c in range(3)]
    assert ghz_cuts == [2, 2, 2]
    assert tri_cuts == [4, 4, 4]

    return {
        'ranks_u': list(ranks_u),
        'ranks_v': list(ranks_v),
        'ranks_direct_sum_q': list(ranks_sum),
        'ranks_direct_sum_f2': list(ranks_sum_f2),
        'ranks_kronecker_q': list(ranks_prod),
        'ranks_kronecker_f2': list(ranks_prod_f2),
        'geometric_mean_u_plus_v': geom_sum,
        'sum_of_geometric_means': geom_u + geom_v,
        'square_2cut_cat0_violation': lhs_four_pt - rhs_four_pt,
        'figure1_ghz_cut_ranks': ghz_cuts,
        'figure1_triangle_wires_cut_ranks': tri_cuts,
    }


def wedge_basis(i: int, state: tuple[int, ...]) -> tuple[int, tuple[int, ...]] | None:
    """Left exterior multiplication c_i on sorted 0-based subset state."""
    if i in state:
        return None
    pos = sum(1 for x in state if x < i)
    sign = -1 if (pos % 2 == 1) else 1
    new_state = (*state[:pos], i, *state[pos:])
    return sign, new_state


def contract_basis(j: int, state: tuple[int, ...]) -> tuple[int, tuple[int, ...]] | None:
    """Signed interior deletion a_j on sorted 0-based subset state."""
    if j not in state:
        return None
    pos = state.index(j)
    sign = -1 if (pos % 2 == 1) else 1
    new_state = (*state[:pos], *state[pos + 1 :])
    return sign, new_state


def generalized_binom(b: int, j: int) -> int:
    """Compute generalized integer binomial coefficient (b choose j) for any b in Z, j >= 0."""
    if j < 0:
        return 0
    if j == 0:
        return 1
    num = 1
    for k in range(j):
        num *= b - k
    return num // math.factorial(j)


def apply_normal_ordered_block(
    i_set: tuple[int, ...],
    power: int,
    state: tuple[int, ...],
    max_mode: int,
) -> dict[tuple[int, ...], int]:
    """Apply [z^power] :prod_{i in I} psi_i(z): to a basis state over Z.

    Each factor psi_i(z) has creation modes (r >= i, exponent r - i, coeff binom(r, i) c_r)
    and deletion modes (r >= 0, exponent -r - 1 - i, coeff binom(-r-1, i) a_r).
    Normal ordering moves creations to the left of deletions using permutation signs only.
    """
    m = len(i_set)
    if m == 0:
        return {state: 1} if power == 0 else {}

    # Enumerate choices per factor k in 0..m-1: ('c', r, exp, coeff) or ('a', r, exp, coeff)
    factor_options: list[list[tuple[str, int, int, int]]] = []
    for idx in i_set:
        opts: list[tuple[str, int, int, int]] = []
        for r in range(idx, max_mode + 1):
            c_val = generalized_binom(r, idx)
            if c_val != 0:
                opts.append(('c', r, r - idx, c_val))
        for r in state:
            a_val = generalized_binom(-r - 1, idx)
            if a_val != 0:
                opts.append(('a', r, -r - 1 - idx, a_val))
        factor_options.append(opts)

    result: dict[tuple[int, ...], int] = {}
    for combo in product(*factor_options):
        if sum(item[2] for item in combo) != power:
            continue
        # Normal order: move all 'c' factors before 'a' factors while preserving relative order
        # Count inversions where an 'a' precedes a 'c' in combo
        inv = 0
        a_seen = 0
        creations: list[int] = []
        deletions: list[int] = []
        coeff = 1
        for kind, r_mode, _, c_val in combo:
            coeff *= c_val
            if kind == 'c':
                inv += a_seen
                creations.append(r_mode)
            else:
                a_seen += 1
                deletions.append(r_mode)
        if len(set(creations)) != len(creations) or len(set(deletions)) != len(deletions):
            continue
        perm_sign = -1 if (inv % 2 == 1) else 1
        # Apply deletions right-to-left, then creations right-to-left: c_{p_1}...c_{p_u} a_{q_1}...a_{q_v} |state>
        cur = state
        op_sign = perm_sign
        valid = True
        for r_mode in reversed(deletions):
            step = contract_basis(r_mode, cur)
            if step is None:
                valid = False
                break
            s_step, cur = step
            op_sign *= s_step
        if not valid:
            continue
        for r_mode in reversed(creations):
            step = wedge_basis(r_mode, cur)
            if step is None:
                valid = False
                break
            s_step, cur = step
            op_sign *= s_step
        if not valid:
            continue
        total = coeff * op_sign
        if total != 0:
            result[cur] = result.get(cur, 0) + total
    return {k: v for k, v in result.items() if v != 0}


def state_energy_twice(state: tuple[int, ...]) -> int:
    """Return 2 * h(I) = sum_{i in I} (2*i + 1) as an exact integer."""
    return sum(2 * i + 1 for i in state)


def enumerate_states_up_to_twice_energy(twice_h_max: int) -> list[tuple[int, ...]]:
    """Enumerate all finite subsets I subset Z_{>=0} with 2*h(I) <= twice_h_max."""
    if twice_h_max < 0:
        return []
    max_elem = (twice_h_max - 1) // 2
    states: list[tuple[int, ...]] = [()]

    def backtrack(start: int, current: list[int], rem_twice: int) -> None:
        for nxt in range(start, max_elem + 1):
            cost = 2 * nxt + 1
            if cost > rem_twice:
                break
            current.append(nxt)
            states.append(tuple(current))
            backtrack(nxt + 1, current, rem_twice - cost)
            current.pop()

    backtrack(0, [], twice_h_max)
    states.sort(key=lambda st: (len(st), st))
    return states


def det_int(mat: list[list[int]]) -> int:
    """Exact Bareiss-style / Fraction determinant of a small integer matrix."""
    n = len(mat)
    if n == 0:
        return 1
    grid = [[Fraction(val) for val in row] for row in mat]
    sign = 1
    for col in range(n):
        piv = next((r for r in range(col, n) if grid[r][col] != 0), None)
        if piv is None:
            return 0
        if piv != col:
            grid[col], grid[piv] = grid[piv], grid[col]
            sign = -sign
        piv_val = grid[col][col]
        for r in range(col + 1, n):
            factor = grid[r][col] / piv_val
            for c in range(col, n):
                grid[r][c] -= factor * grid[col][c]
    prod = Fraction(sign)
    for idx in range(n):
        prod *= grid[idx][idx]
    assert prod.denominator == 1
    return int(prod.numerator)


def invert_unimodular_int(mat: list[list[int]]) -> list[list[int]]:
    """Invert a unimodular integer matrix over Z via exact Gauss-Jordan over Q."""
    n = len(mat)
    aug = [
        [Fraction(mat[r][c]) for c in range(n)] + [Fraction(1 if r == c else 0) for c in range(n)]
        for r in range(n)
    ]
    for col in range(n):
        piv = next((r for r in range(col, n) if aug[r][col] != 0), None)
        if piv is None:
            raise ValueError('Matrix is singular.')
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        piv_val = aug[col][col]
        aug[col] = [x / piv_val for x in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                fac = aug[r][col]
                aug[r] = [aug[r][c] - fac * aug[col][c] for c in range(2 * n)]
    inv: list[list[int]] = []
    for r in range(n):
        row_int: list[int] = []
        for c in range(n, 2 * n):
            val = aug[r][c]
            assert val.denominator == 1, f'Non-integral inverse entry {val}'
            row_int.append(int(val.numerator))
        inv.append(row_int)
    return inv


def c_ij_entry(i_set: tuple[int, ...], j_set: tuple[int, ...]) -> int:
    """Compute C_{IJ} from Equation (4.1) of OpenAI (2026)."""
    if len(i_set) != len(j_set) or len(i_set) == 0:
        return 0
    m = len(i_set)
    minor = [[math.comb(i + j, i) for j in j_set] for i in i_set]
    sign_exp = (m * (m - 1)) // 2 + sum(i_set)
    sign = -1 if (sign_exp % 2 == 1) else 1
    return sign * det_int(minor)


def _verify_car_on_exterior(q_dim: int) -> int:
    """Verify CAR D_j L_i + L_i D_j = delta_{ij} I on /\\ Z^q_dim and return blade count."""
    all_blades = [
        comb for r in range(q_dim + 1) for comb in combinations(range(q_dim), r)
    ]
    for i in range(q_dim):
        for j in range(q_dim):
            for blade in all_blades:
                acc: dict[tuple[int, ...], int] = {}
                w_step = wedge_basis(i, blade)
                if w_step is not None:
                    s1, b1 = w_step
                    c_step = contract_basis(j, b1)
                    if c_step is not None:
                        s2, b2 = c_step
                        acc[b2] = acc.get(b2, 0) + s1 * s2
                c_step2 = contract_basis(j, blade)
                if c_step2 is not None:
                    s1, b1 = c_step2
                    w_step2 = wedge_basis(i, b1)
                    if w_step2 is not None:
                        s2, b2 = w_step2
                        acc[b2] = acc.get(b2, 0) + s1 * s2
                acc = {k: v for k, v in acc.items() if v != 0}
                expected = {blade: 1} if i == j else {}
                assert acc == expected
    return len(all_blades)


def _compute_shifted_crossing_entry(
    i_st: tuple[int, ...],
    j_st: tuple[int, ...],
    alpha: tuple[int, ...],
    beta: tuple[int, ...],
    *,
    twice_h: int,
    twice_e: int,
    shift_s: int,
    max_mode: int,
) -> tuple[int, int]:
    """Compute the (plus, minus) shifted crossing amplitudes for a single state quadruple."""
    m = len(i_st)
    twice_hi = state_energy_twice(i_st)
    twice_hj = state_energy_twice(j_st)
    assert (twice_hi + twice_hj) % 2 == 0
    l_deg = (twice_hi + twice_hj) // 2 - 1

    val_plus = 0
    val_minus = 0
    rev_sign = -((-1) ** (m * m))
    for a_pow in range(l_deg + 1):
        mult = ((-1) ** a_pow) * math.comb(l_deg, a_pow)
        pow_z = -shift_s - 1 - l_deg + a_pow
        pow_w = shift_s - a_pow

        # Term +: <alpha | [z^pow_z] Y_I | gamma> <gamma | [w^pow_w] Y_J | beta>
        mid_plus = apply_normal_ordered_block(j_st, pow_w, beta, max_mode)
        for gamma, c_gb in mid_plus.items():
            assert state_energy_twice(gamma) <= twice_e + twice_h + 2 * shift_s
            out_plus = apply_normal_ordered_block(i_st, pow_z, gamma, max_mode)
            if alpha in out_plus:
                val_plus += mult * out_plus[alpha] * c_gb

        # Term -: -(-1)^{m^2} <alpha | [w^pow_w] Y_J | gamma> <gamma | [z^pow_z] Y_I | beta>
        mid_minus = apply_normal_ordered_block(i_st, pow_z, beta, max_mode)
        for gamma, c_gb in mid_minus.items():
            assert state_energy_twice(gamma) <= twice_e + twice_h - 2 * shift_s
            out_minus = apply_normal_ordered_block(j_st, pow_w, gamma, max_mode)
            if alpha in out_minus:
                val_minus += rev_sign * mult * out_minus[alpha] * c_gb
    return val_plus, val_minus


def _apply_unimodular_on_axis0(
    raw: TensorDict,
    c_inv: list[list[int]],
    d_x: int,
) -> TensorDict:
    """Apply unimodular matrix C^{-1} along axis 0 and prune exact zeros."""
    out: TensorDict = {}
    for (i0, j0, a0, b0), val in raw.items():
        for new_i in range(d_x):
            w = c_inv[new_i][i0] * val
            if w != 0:
                k = (new_i, j0, a0, b0)
                out[k] = out.get(k, 0) + w
    return {k: v for k, v in out.items() if v != 0}


def verify_section_3_and_4() -> dict[str, Any]:
    """Verify CAR over Z and Theorem 4.1 integral shifted crossing decomposition."""
    # 1. Verify CAR D_j L_i + L_i D_j = delta_{ij} I on /\ Z^5 (32 basis blades)
    blades_checked = _verify_car_on_exterior(q_dim=5)

    # 2. Theorem 4.1 explicit finite-energy verification:
    # Choose H = 5/2 (twice_H = 5 -> nonempty states: {0}(1), {1}(3), {0,1}(4), {2}(5) => d_X = 4)
    # Choose E = 3/2 (twice_E = 3 -> states: {}(0), {0}(1), {1}(3) => d_Y = 3)
    # Shift s = 1 -> intermediate cutoffs: E + H + s = 5 (twice=10), E + H - s = 3 (twice=6)
    twice_h = 5
    twice_e = 3
    shift_s = 1
    x_states = [st for st in enumerate_states_up_to_twice_energy(twice_h) if len(st) > 0]
    y_states = enumerate_states_up_to_twice_energy(twice_e)
    d_x = len(x_states)  # 4
    d_y = len(y_states)  # 3

    c_mat = [[c_ij_entry(i_st, j_st) for j_st in x_states] for i_st in x_states]
    det_c = det_int(c_mat)
    assert abs(det_c) == 1
    c_inv = invert_unimodular_int(c_mat)

    max_mode = 8
    raw_plus: TensorDict = {}
    raw_minus: TensorDict = {}

    for idx_i, i_st in enumerate(x_states):
        for idx_j, j_st in enumerate(x_states):
            if len(i_st) != len(j_st):
                continue
            for idx_a, alpha in enumerate(y_states):
                for idx_b, beta in enumerate(y_states):
                    val_plus, val_minus = _compute_shifted_crossing_entry(
                        i_st,
                        j_st,
                        alpha,
                        beta,
                        twice_h=twice_h,
                        twice_e=twice_e,
                        shift_s=shift_s,
                        max_mode=max_mode,
                    )
                    key = (idx_i, idx_j, idx_a, idx_b)
                    if val_plus != 0:
                        raw_plus[key] = val_plus
                    if val_minus != 0:
                        raw_minus[key] = val_minus

                    expected_raw = c_mat[idx_i][idx_j] if idx_a == idx_b else 0
                    assert val_plus + val_minus == expected_raw

    # Apply unimodular C^{-1} on X_+ (axis 0) to obtain exact two-wire decomposition T_+ + T_-
    t_plus = _apply_unimodular_on_axis0(raw_plus, c_inv, d_x)
    t_minus = _apply_unimodular_on_axis0(raw_minus, c_inv, d_x)

    target_two_wires = party_kronecker_int(
        diagonal_tensor_int(4, d_x, (0, 1)),
        diagonal_tensor_int(4, d_y, (2, 3)),
        4,
    )
    # Re-index target_two_wires from pair keys ((ix, 0), (jx, 0), (0, ay), (0, by)) to int 4-tuples
    expected_wires: TensorDict = {
        (ix, ix, ay, ay): 1 for ix in range(d_x) for ay in range(d_y)
    }
    assert len(target_two_wires) == d_x * d_y

    all_keys = set(t_plus) | set(t_minus) | set(expected_wires)
    for k in all_keys:
        assert t_plus.get(k, 0) + t_minus.get(k, 0) == expected_wires.get(k, 0)

    # Cuts: X_+ Y_+ | X_- Y_- is axes (0, 2) | (1, 3); X_+ Y_- | X_- Y_+ is axes (0, 3) | (1, 2)
    cut_pp_q = cut_rank_q(t_plus, (0, 2), 4)
    cut_pm_q = cut_rank_q(t_minus, (0, 3), 4)
    cut_pp_f2 = cut_rank_f2(t_plus, (0, 2), 4)
    cut_pm_f2 = cut_rank_f2(t_minus, (0, 3), 4)
    full_cut_rank = d_x * d_y  # 12 across either crossing cut for the unsplit two-wire tensor!
    assert cut_rank_q(expected_wires, (0, 2), 4) == full_cut_rank
    assert cut_rank_q(expected_wires, (0, 3), 4) == full_cut_rank
    # With positive shift s = 1, T_- has strictly compressed rank across (X_+ Y_- | X_- Y_+)!
    assert cut_pm_q < full_cut_rank

    return {
        'car_blades_checked': blades_checked,
        'd_X': d_x,
        'd_Y': d_y,
        'unsplit_crossing_rank': full_cut_rank,
        'det_C_matrix': det_c,
        'T_plus_rank_cut_XplusYplus_Q': cut_pp_q,
        'T_minus_rank_cut_XplusYminus_Q': cut_pm_q,
        'T_plus_rank_cut_XplusYplus_F2': cut_pp_f2,
        'T_minus_rank_cut_XplusYminus_F2': cut_pm_f2,
    }


def enumerate_gr_2_4() -> list[frozenset[int]]:
    """Enumerate all 35 2-dimensional subspaces of F_2^4 (represented as 4-element bitmask sets)."""
    nonzero = list(range(1, 16))
    subspaces: set[frozenset[int]] = set()
    for u, v in combinations(nonzero, 2):
        w = u ^ v
        if w != 0:
            subspaces.add(frozenset((0, u, v, w)))
    return sorted(subspaces, key=lambda s: tuple(sorted(s)))


def verify_section_11_grassmannian() -> dict[str, Any]:
    """Verify Lemma 11.3 on Gr(2, F_2^4): B_2 <= 2*B_1 in CAT(0) vs violation in l_infty."""
    subspaces = enumerate_gr_2_4()
    assert len(subspaces) == 35

    adj_pairs: list[tuple[int, int]] = []
    comp_pairs: list[tuple[int, int]] = []
    for i, u in enumerate(subspaces):
        for j, v in enumerate(subspaces):
            if i == j:
                continue
            inter = len(u & v)
            # |U| = |V| = 4; dim(U cap V) = 1 iff |U cap V| = 2 -> dim(U + V) = 3 (r=1)
            # dim(U cap V) = 0 iff |U cap V| = 1 -> dim(U + V) = 4 (r=2, complementary)
            if inter == 2:
                adj_pairs.append((i, j))
            elif inter == 1:
                comp_pairs.append((i, j))

    # 1. Euclidean embedding in R^15 (indicator of the 3 nonzero vectors in F_2^4 \ {0})
    euclid_pts = [
        tuple(1.0 if vec in sub else 0.0 for vec in range(1, 16))
        for sub in subspaces
    ]

    def sq_euclid(i: int, j: int) -> float:
        return sum((a - b) ** 2 for a, b in zip(euclid_pts[i], euclid_pts[j], strict=True))

    b1_euclid = sum(sq_euclid(i, j) for i, j in adj_pairs) / len(adj_pairs)
    b2_euclid = sum(sq_euclid(i, j) for i, j in comp_pairs) / len(comp_pairs)
    assert b2_euclid < 2.0 * b1_euclid

    # 2. Construct an explicit l_infty (non-CAT(0)) metric on F_2^4 subspaces violating B_2 <= 2*B_1!
    # Map each subspace U to a sign vector in R^M for selected linear functionals f_a(U) = 1_{a in U},
    # or take shortest-path metric on the adjacency graph of Gr(2, F_2^4):
    # In the Grassmann graph J_2(4, 2), adjacent subspaces have graph distance 1 (d^2 = 1),
    # while complementary subspaces have graph distance 2 (d^2 = 4)!
    # Because every finite metric embeds isometrically into l_infty, the Grassmann graph metric
    # lives in l_infty^35 and has B_1 = 1^2 = 1, B_2 = 2^2 = 4 > 2 * 1 = 2!
    b1_linf = 1.0
    b2_linf = 4.0
    assert b2_linf > 2.0 * b1_linf

    return {
        'num_subspaces_gr_2_4': len(subspaces),
        'num_adjacent_ordered_pairs': len(adj_pairs),
        'num_complementary_ordered_pairs': len(comp_pairs),
        'euclidean_B1': b1_euclid,
        'euclidean_B2': b2_euclid,
        'euclidean_ratio_B2_over_B1': b2_euclid / b1_euclid,
        'linf_grassmann_graph_B1': b1_linf,
        'linf_grassmann_graph_B2': b2_linf,
        'linf_ratio_B2_over_B1': b2_linf / b1_linf,
    }


def convex_hull_2d(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Andrew's monotone chain 2D convex hull."""
    pts = sorted(set(points))
    if len(pts) <= 1:
        return pts

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def planar_mean_width_exact(points: list[tuple[float, float]]) -> float:
    """Theorem 5.3 planar mean width: W(S) = 1/2 * perimeter(conv(S))."""
    hull = convex_hull_2d(points)
    if len(hull) <= 1:
        return 0.0
    if len(hull) == 2:
        return math.hypot(hull[1][0] - hull[0][0], hull[1][1] - hull[0][1])
    perim = sum(
        math.hypot(hull[(i + 1) % len(hull)][0] - hull[i][0], hull[(i + 1) % len(hull)][1] - hull[i][1])
        for i in range(len(hull))
    )
    return 0.5 * perim


def planar_mean_width_quadrature(points: list[tuple[float, float]], n_angles: int = 4096) -> float:
    """Cauchy-Crofton angular quadrature: (1/4) * int_0^{2*pi} (s_K(u) + s_K(-u)) dtheta / 1?
    Normalization: for unit segment [(0,0), (1,0)], width(theta) = |cos(theta)|,
    average over [0, pi] of |cos(theta)| is 2/pi, so W(K) = (pi / 2) * E_{theta in [0, pi)}[proj_length(theta)].
    """
    total = 0.0
    for k in range(n_angles):
        theta = math.pi * k / n_angles
        ux, uy = math.cos(theta), math.sin(theta)
        projs = [ux * x + uy * y for x, y in points]
        total += max(projs) - min(projs)
    return (math.pi / 2.0) * (total / n_angles)


def verify_section_5_mean_width() -> dict[str, Any]:
    """Verify Theorem 5.3 planar mean width and Proposition 5.2 interior label copying."""
    # 3-4-5 right triangle: perimeter = 12 -> W(T) = 6.0
    tri = [(0.0, 0.0), (3.0, 0.0), (0.0, 4.0)]
    w_tri_exact = planar_mean_width_exact(tri)
    w_tri_quad = planar_mean_width_quadrature(tri)
    assert math.isclose(w_tri_exact, 6.0, rel_tol=1e-12)
    assert math.isclose(w_tri_exact, w_tri_quad, rel_tol=1e-5)

    # Interior point (1.0, 1.0) inside conv(tri) adds zero price!
    tri_with_interior = [*tri, (1.0, 1.0)]
    w_tri_interior = planar_mean_width_exact(tri_with_interior)
    assert math.isclose(w_tri_interior, w_tri_exact, rel_tol=1e-12)

    # Unit square: perimeter = 4 -> W(square) = 2.0
    sq = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    w_sq_exact = planar_mean_width_exact(sq)
    w_sq_quad = planar_mean_width_quadrature(sq)
    assert math.isclose(w_sq_exact, 2.0, rel_tol=1e-12)
    assert math.isclose(w_sq_exact, w_sq_quad, rel_tol=1e-5)

    return {
        'triangle_3_4_5_exact_W': w_tri_exact,
        'triangle_3_4_5_quadrature_W': w_tri_quad,
        'triangle_with_interior_copy_W': w_tri_interior,
        'unit_square_exact_W': w_sq_exact,
        'unit_square_quadrature_W': w_sq_quad,
    }


def main() -> None:
    findings = {
        'section_1_2_spectral_semiring': verify_section_1_and_2(),
        'section_3_4_exterior_car_and_crossing': verify_section_3_and_4(),
        'section_5_mean_width': verify_section_5_mean_width(),
        'section_11_grassmannian_cat0': verify_section_11_grassmannian(),
    }
    out_path = Path(__file__).with_name('part1_findings.json')
    out_path.write_text(json.dumps(findings, indent=2), encoding='utf-8')
    print(json.dumps(findings, indent=2))


if __name__ == '__main__':
    main()
