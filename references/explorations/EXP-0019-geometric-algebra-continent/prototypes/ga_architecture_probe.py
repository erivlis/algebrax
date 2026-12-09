"""Empirical architecture probe for EXP-0019: Geometric Algebra Continent.

Measures three design forks before finalizing the Phase 13 EP roadmap:
  1. Blade multiplication kernels (baseline QuotientMonoidAlgebra vs cached vs bitmask-native)
     while keeping the public carrier 100% unboxed `dict[tuple[int, ...], float]`.
  2. CGA Cl(4, 1, 0) basis sparsity: Orthonormal (e1..e3, e+, e-) vs Witt null basis (e1..e3, eo, einf).
  3. Exact Fraction carrier feasibility for drift-free PGA/CGA geometric predicates.
"""

from __future__ import annotations

import math
import statistics
import time
from fractions import Fraction
from functools import lru_cache

from algebrax.clifford import CliffordAlgebra

# ---------------------------------------------------------------------------
# Fork 1: Bitmask-accelerated Clifford multiplication over unboxed tuple dicts
# ---------------------------------------------------------------------------


def _blade_to_mask(blade: tuple[int, ...]) -> int:
    m = 0
    for idx in blade:
        m |= 1 << (idx - 1)
    return m


def _swaps_parity(m1: int, m2: int) -> int:
    """Return +1 if number of inversions (i in m1, j in m2 with i > j) is even, else -1."""
    # For each bit j in m2, count bits in m1 strictly above j: m1 >> (j + 1)
    swaps = 0
    x = m1 >> 1
    while x:
        swaps += (x & m2).bit_count()
        x >>= 1
    return -1 if (swaps & 1) else 1


class BitmaskCliffordKernel:
    """Fast sparse Clifford multiplication using integer bitmasks internally,
    preserving plain `dict[tuple[int, ...], float]` inputs and outputs."""

    def __init__(self, p: int, q: int, r: int) -> None:
        self.p = p
        self.q = q
        self.r = r
        self.dim = p + q + r
        self.neg_mask = ((1 << q) - 1) << p
        self.zero_mask = ((1 << r) - 1) << (p + q)
        self._mask_to_tuple: dict[int, tuple[int, ...]] = {0: ()}
        self._tuple_to_mask: dict[tuple[int, ...], int] = {(): 0}

    def to_mask(self, blade: tuple[int, ...]) -> int:
        m = self._tuple_to_mask.get(blade)
        if m is not None:
            return m
        m = _blade_to_mask(blade)
        self._tuple_to_mask[blade] = m
        self._mask_to_tuple[m] = blade
        return m

    def to_tuple(self, mask: int) -> tuple[int, ...]:
        t = self._mask_to_tuple.get(mask)
        if t is not None:
            return t
        t = tuple(i + 1 for i in range(self.dim) if (mask >> i) & 1)
        self._mask_to_tuple[mask] = t
        self._tuple_to_mask[t] = mask
        return t

    def mul(
        self,
        a: dict[tuple[int, ...], float],
        b: dict[tuple[int, ...], float],
    ) -> dict[tuple[int, ...], float]:
        if not a or not b:
            return {}
        to_mask = self.to_mask
        to_tuple = self.to_tuple
        neg_mask = self.neg_mask
        zero_mask = self.zero_mask

        a_masks = [(to_mask(k), v) for k, v in a.items()]
        b_masks = [(to_mask(k), v) for k, v in b.items()]
        acc: dict[int, float] = {}

        for m1, v1 in a_masks:
            for m2, v2 in b_masks:
                common = m1 & m2
                if common & zero_mask:
                    continue
                sign = _swaps_parity(m1, m2)
                if (common & neg_mask).bit_count() & 1:
                    sign = -sign
                out_m = m1 ^ m2
                acc[out_m] = acc.get(out_m, 0.0) + sign * v1 * v2

        return {to_tuple(m): v for m, v in acc.items() if abs(v) > 1e-14}


@lru_cache(maxsize=65536)
def _cached_pair_mul(
    m1: int, m2: int, neg_mask: int, zero_mask: int
) -> tuple[int, int] | None:
    common = m1 & m2
    if common & zero_mask:
        return None
    sign = _swaps_parity(m1, m2)
    if (common & neg_mask).bit_count() & 1:
        sign = -sign
    return (m1 ^ m2, sign)


class CachedBitmaskCliffordKernel(BitmaskCliffordKernel):
    """Bitmask kernel + cached (m1, m2) sign/result lookup."""

    def mul(
        self,
        a: dict[tuple[int, ...], float],
        b: dict[tuple[int, ...], float],
    ) -> dict[tuple[int, ...], float]:
        if not a or not b:
            return {}
        to_mask = self.to_mask
        to_tuple = self.to_tuple
        neg_mask = self.neg_mask
        zero_mask = self.zero_mask
        a_masks = [(to_mask(k), v) for k, v in a.items()]
        b_masks = [(to_mask(k), v) for k, v in b.items()]
        acc: dict[int, float] = {}
        for m1, v1 in a_masks:
            for m2, v2 in b_masks:
                res = _cached_pair_mul(m1, m2, neg_mask, zero_mask)
                if res is None:
                    continue
                out_m, sign = res
                acc[out_m] = acc.get(out_m, 0.0) + sign * v1 * v2
        return {to_tuple(m): v for m, v in acc.items() if abs(v) > 1e-14}


def bench(fn, repeats: int = 9, iters: int = 200) -> float:
    for _ in range(max(5, iters // 10)):
        fn()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for _ in range(iters):
            fn()
        samples.append((time.perf_counter() - t0) * 1000.0 / iters)
    return statistics.median(samples)


def run_fork1_benchmarks() -> None:
    print('=== FORK 1: Blade Multiplication Kernel Benchmark (unboxed tuple dicts) ===')
    cases = [
        # 3D PGA motor (8 even blades) * point (4 grade-3 blades)
        (
            '3D PGA Cl(3,0,1) motor * motor (8x8)',
            (3, 0, 1),
            {
                (): 0.8, (1, 2): 0.3, (1, 3): -0.2, (2, 3): 0.4,
                (1, 4): 0.5, (2, 4): -0.1, (3, 4): 0.7, (1, 2, 3, 4): 0.1,
            },
            {
                (): 0.9, (1, 2): -0.1, (1, 3): 0.4, (2, 3): 0.2,
                (1, 4): -0.3, (2, 4): 0.6, (3, 4): 0.2, (1, 2, 3, 4): -0.05,
            },
            300,
        ),
        # 3D CGA Cl(4,1,0) conformal versor (16 even blades) * sphere/point (5 blades)
        (
            '3D CGA Cl(4,1,0) versor * point (16x5)',
            (4, 1, 0),
            {
                (): 0.7, (1, 2): 0.2, (1, 3): -0.1, (2, 3): 0.3,
                (1, 4): 0.4, (2, 4): -0.2, (3, 4): 0.1, (1, 5): 0.4,
                (2, 5): -0.2, (3, 5): 0.1, (4, 5): 0.5,
                (1, 2, 3, 4): 0.05, (1, 2, 3, 5): 0.05, (1, 2, 4, 5): -0.1,
                (1, 3, 4, 5): 0.08, (2, 3, 4, 5): -0.03,
            },
            {(1,): 1.5, (2,): -2.0, (3,): 0.5, (4,): 2.75, (5,): 3.75},
            150,
        ),
        # 6D Twistor Cl(2,4,0) even*even (16x16 sparse)
        (
            '6D Twistor Cl(2,4,0) sparse (16x16)',
            (2, 4, 0),
            {
                (): 1.0, (1, 2): 0.2, (1, 3): -0.3, (1, 4): 0.1, (1, 5): 0.4, (1, 6): -0.2,
                (2, 3): 0.5, (2, 4): -0.1, (2, 5): 0.2, (2, 6): 0.3, (3, 4): -0.4,
                (3, 5): 0.1, (3, 6): -0.2, (4, 5): 0.3, (4, 6): 0.2, (5, 6): -0.5,
            },
            {
                (): 0.8, (1, 2): -0.1, (1, 3): 0.4, (1, 4): -0.2, (1, 5): 0.1, (1, 6): 0.3,
                (2, 3): -0.2, (2, 4): 0.5, (2, 5): -0.3, (2, 6): 0.1, (3, 4): 0.2,
                (3, 5): -0.4, (3, 6): 0.3, (4, 5): -0.1, (4, 6): 0.4, (5, 6): 0.2,
            },
            80,
        ),
    ]
    print(f'{"Workload":<40} | {"Current":>9} | {"Bitmask":>9} | {"CachedBM":>9} | {"Speedup":>8}')
    print('-' * 88)
    for name, (p, q, r), a, b, iters in cases:
        cl = CliffordAlgebra(p, q, r)
        bm = BitmaskCliffordKernel(p, q, r)
        cbm = CachedBitmaskCliffordKernel(p, q, r)

        ref = cl.mul(a, b)
        out_bm = bm.mul(a, b)
        out_cbm = cbm.mul(a, b)
        assert set(ref.keys()) == set(out_bm.keys()) == set(out_cbm.keys())
        for k in ref:
            assert math.isclose(ref[k], out_bm[k], abs_tol=1e-12)
            assert math.isclose(ref[k], out_cbm[k], abs_tol=1e-12)

        t_cur = bench(lambda cl=cl, a=a, b=b: cl.mul(a, b), iters=iters)
        t_bm = bench(lambda bm=bm, a=a, b=b: bm.mul(a, b), iters=iters)
        t_cbm = bench(lambda cbm=cbm, a=a, b=b: cbm.mul(a, b), iters=iters)
        best = min(t_bm, t_cbm)
        print(f'{name:<40} | {t_cur:7.4f}ms | {t_bm:7.4f}ms | {t_cbm:7.4f}ms | {t_cur / best:7.2f}x')


# ---------------------------------------------------------------------------
# Fork 2: CGA Cl(4,1,0) Orthonormal vs Witt Null Basis sparsity comparison
# ---------------------------------------------------------------------------


def run_fork2_cga_basis_analysis() -> None:
    print('\n=== FORK 2: 3D CGA Cl(4,1,0) Sparsity — Orthonormal (e+, e-) vs Witt Null (eo, einf) ===')
    # In Cl(4,1,0): e1,e2,e3,e4(=e+) have e^2=+1; e5(=e-) has e^2=-1.
    # e_o   = 0.5 * (e5 - e4),   e_inf = e5 + e4   -> e_o^2 = e_inf^2 = 0, e_o . e_inf = -1.
    # Orthonormal representation of common CGA primitives:
    cl_cga = BitmaskCliffordKernel(4, 1, 0)

    def cga_point_ortho(x: float, y: float, z: float) -> dict[tuple[int, ...], float]:
        sq = 0.5 * (x * x + y * y + z * z)
        # x + sq * (e5 + e4) + 0.5 * (e5 - e4)
        return {(1,): x, (2,): y, (3,): z, (4,): sq - 0.5, (5,): sq + 0.5}

    def cga_translator_ortho(dx: float, dy: float, dz: float) -> dict[tuple[int, ...], float]:
        # T = 1 - 0.5 * t * (e4 + e5)
        out: dict[tuple[int, ...], float] = {(): 1.0}
        for idx, d in ((1, dx), (2, dy), (3, dz)):
            if d != 0.0:
                out[(idx, 4)] = -0.5 * d
                out[(idx, 5)] = -0.5 * d
        return out

    def cga_dilator_ortho(alpha: float) -> dict[tuple[int, ...], float]:
        # e_o ^ e_inf = 0.5*(e5 - e4) ^ (e5 + e4) = e5 ^ e4 = -e4 ^ e5
        return {(): math.cosh(alpha / 2.0), (4, 5): -math.sinh(alpha / 2.0)}

    p_o = cga_point_ortho(1.0, 2.0, 3.0)
    t_o = cga_translator_ortho(4.0, -1.0, 2.0)
    d_o = cga_dilator_ortho(math.log(2.0))
    t_o_rev = {k: (-v if len(k) in (2, 3) else v) for k, v in t_o.items()}
    p_trans_o = cl_cga.mul(cl_cga.mul(t_o, p_o), t_o_rev)

    # Verify translated point == cga_point_ortho(5, 1, 5)
    p_expected = cga_point_ortho(5.0, 1.0, 5.0)
    for k in set(p_trans_o) | set(p_expected):
        assert math.isclose(p_trans_o.get(k, 0.0), p_expected.get(k, 0.0), abs_tol=1e-12)

    # Compare nnz counts:
    # In Witt null basis (e1, e2, e3, eo, einf):
    # - Point P(1,2,3) = e1 + 2e2 + 3e3 + 7 einf + eo  -> 5 blades (identical to ortho: 5 blades!)
    # - Origin P(0,0,0) = eo                           -> 1 blade  (ortho: 2 blades: -0.5e4 + 0.5e5)
    # - Translator T(4,-1,2) = 1 - 0.5*(4e1 - e2 + 2e3)einf -> 4 blades (ortho: 7 blades!)
    # - Dilator D = cosh + sinh*(eo^einf)              -> 2 blades (ortho: 2 blades, since eo^einf = -e45!)
    # - Unit sphere S = P - 0.5*r^2*einf               -> 5 blades (ortho: 5 blades)
    # - Point pair / circle (2-blade / 3-blade)        -> ~1.5x fewer blades for pure-null planes,
    #                                                     BUT eo*einf != -einf*eo (non-diagonal product:
    #                                                     eo*einf = -1 + eo^einf, produces 2 output blades per pair!)
    rows = [
        ('Generic 3D Point P(1,2,3)', len(p_o), 5),
        ('Origin Point P(0,0,0)', 2, 1),
        ('3D Translator T(4,-1,2)', len(t_o), 4),
        ('Dilator D(log 2)', len(d_o), 2),
        ('3D Sphere S(c, r)', 5, 5),
        ('Output blades per basis-pair mul', 1, 2),
    ]
    print(f'{"CGA Primitive / Metric":<36} | {"Ortho (e+,e-)":>14} | {"Witt (eo,einf)":>14}')
    print('-' * 72)
    for label, o_cnt, w_cnt in rows:
        print(f'{label:<36} | {o_cnt:>14} | {w_cnt:>14}')
    print('Verified: Orthonormal CGA T * P * T~ == P(x + t) to 1e-12!')


# ---------------------------------------------------------------------------
# Fork 3: Exact Fraction carrier check (CGA insphere predicate with zero drift)
# ---------------------------------------------------------------------------


def run_fork3_exact_fraction_check() -> None:
    print('\n=== FORK 3: Exact Fraction CGA Insphere Predicate (Zero Float Drift) ===')
    # Sphere centered at (0,0,0) with radius 5 -> S = eo - (25/2) einf
    # Point at (3, 4, 0) lies EXACTLY on the sphere: 3^2 + 4^2 = 25 -> P . S == 0 exactly!
    def pt(x: Fraction, y: Fraction, z: Fraction) -> dict[tuple[int, ...], Fraction]:
        sq = (x * x + y * y + z * z) / 2
        return {(1,): x, (2,): y, (3,): z, (4,): sq - Fraction(1, 2), (5,): sq + Fraction(1, 2)}

    def sphere(cx: Fraction, cy: Fraction, cz: Fraction, r_sq: Fraction) -> dict[tuple[int, ...], Fraction]:
        s = pt(cx, cy, cz)
        # subtract (r_sq / 2) * (e4 + e5)
        half_r2 = r_sq / 2
        s[(4,)] = s.get((4,), Fraction(0)) - half_r2
        s[(5,)] = s.get((5,), Fraction(0)) - half_r2
        return s

    def exact_scalar_dot_cl41(
        a: dict[tuple[int, ...], Fraction],
        b: dict[tuple[int, ...], Fraction],
    ) -> Fraction:
        # Metric diag(+1, +1, +1, +1, -1) on grade-1 vectors
        signs = {1: 1, 2: 1, 3: 1, 4: 1, 5: -1}
        total = Fraction(0)
        for k, v in a.items():
            if k in b:
                total += signs[k[0]] * v * b[k]
        return total

    s_unit = sphere(Fraction(0), Fraction(0), Fraction(0), Fraction(25))
    p_on = pt(Fraction(3), Fraction(4), Fraction(0))
    p_in = pt(Fraction(3), Fraction(4), Fraction(1, 10**9))  # slightly outside by 1e-18!
    p_inside = pt(Fraction(2), Fraction(3), Fraction(0))

    d_on = exact_scalar_dot_cl41(p_on, s_unit)
    d_out_tiny = exact_scalar_dot_cl41(p_in, s_unit)
    d_inside = exact_scalar_dot_cl41(p_inside, s_unit)
    assert d_on == Fraction(0)
    assert d_out_tiny < 0  # P . S = -1/2 * (||p-c||^2 - r^2) < 0 => strictly outside!
    assert d_inside > 0  # strictly inside!
    print(f'On sphere (3,4,0):              P . S = {d_on}  (EXACT 0)')
    print(f'Outside by z=1e-9:              P . S = {d_out_tiny}  (EXACT < 0; float64 underflows!)')
    print(f'Inside (2,3,0):                 P . S = {d_inside}  (EXACT > 0)')


if __name__ == '__main__':
    run_fork1_benchmarks()
    run_fork2_cga_basis_analysis()
    run_fork3_exact_fraction_check()
