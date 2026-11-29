r"""Automated SMT / Z3 Formal Verification Proofs (Layer 8 — Deductive Verification).

Two-tier grounded formal verification over $\mathbb{R}$, $\mathbb{Z}$, and $\mathbb{B}$ using
`z3-solver` (`solver.check(Not(Law)) == unsat`) with bounded CI timeouts (`timeout=5000`):

- **Tier 1 — Direct Z3 Symbolic Execution Over Live `algebrax` Code**:
  Executes production `DualNumberAlgebra`, `ExpectationSemiring`, `BinomialConvolutionSemiring`,
  `matrix.dot`, `matrix.transpose`, and `MatrixCategory.compose` directly on `z3.ArithRef`
  expressions (using test-local Z3 carrier semirings with `is_zero = False` — zero Z3 hooks
  in `src/algebrax/`).
- **Tier 2 — Grounded Spec-to-Implementation Bridge & Meta-Falsification**:
  Pairs Z3 universal proofs for branching structures (`BooleanSemiring`, `TropicalSemiring`,
  `ArcticSemiring`, `BottleneckSemiring`, `LukasiewiczSemiring`, and 3-node
  `LawvereMetricCategory` tropical closure $(I \oplus D)^{\otimes 2}$) with mandatory live-code
  conformance checks (exhaustive over $\mathbb{B}^3$; Z3 model extraction + Hypothesis
  differential sampling for continuous domains) and meta-falsification tests proving broken
  structures yield `z3.sat` counterexamples.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from algebrax.category.enriched import LawvereMetricCategory
from algebrax.category.matrix import MatrixCategory
from algebrax.matrix.core import dot, transpose
from algebrax.semiring import (
    ArcticSemiring,
    BinomialConvolutionSemiring,
    BooleanSemiring,
    BottleneckSemiring,
    DualNumberAlgebra,
    ExpectationSemiring,
    LukasiewiczSemiring,
    Semiring,
    TropicalSemiring,
)

z3 = pytest.importorskip('z3')

pytestmark = [pytest.mark.verification, pytest.mark.formal_smt, pytest.mark.smt]

_Z3_TIMEOUT_MS = 5000


def _make_solver(*constraints: z3.BoolRef) -> z3.Solver:
    """Create a bounded Z3 solver with the standard CI timeout."""
    solver = z3.Solver()
    solver.set('timeout', _Z3_TIMEOUT_MS)
    for c in constraints:
        solver.add(c)
    return solver


def _assert_unsat(negated_law: z3.BoolRef, *constraints: z3.BoolRef, description: str = '') -> None:
    """Prove a universal mathematical law by verifying that its negation is unsatisfiable in Z3."""
    solver = _make_solver(*constraints)
    solver.add(negated_law)
    result = solver.check()
    assert result == z3.unsat, (
        f'Z3 failed to prove {description}: result={result}'
        + (f', model={solver.model()}' if result == z3.sat else '')
    )


def _assert_sat(formula: z3.BoolRef, *constraints: z3.BoolRef, description: str = '') -> z3.ModelRef:
    """Verify that a counterexample formula is satisfiable in Z3 and return the witness model."""
    solver = _make_solver(*constraints)
    solver.add(formula)
    result = solver.check()
    assert result == z3.sat, f'Expected Z3 counterexample (sat) for {description}, got {result}'
    return solver.model()


def _z3_real_to_float(model: z3.ModelRef, var: z3.ArithRef) -> float:
    """Convert a Z3 rational/real model assignment to a Python float."""
    val = model.eval(var, model_completion=True)
    if z3.is_rational_value(val):
        return float(val.numerator_as_long()) / float(val.denominator_as_long())
    return float(str(val).replace('?', ''))


# ---------------------------------------------------------------------------
# Test-Local Z3 Carrier Semirings (Zero Z3 Dependencies in Production Code)
# ---------------------------------------------------------------------------


class _Z3RealSemiring(Semiring[Any]):
    """Test-local standard (+, *) semiring carrying symbolic z3.ArithRef values."""

    @property
    def zero(self) -> Any:
        return z3.RealVal(0)

    @property
    def one(self) -> Any:
        return z3.RealVal(1)

    def add(self, a: Any, b: Any) -> Any:
        return a + b

    def mul(self, a: Any, b: Any) -> Any:
        return a * b

    def is_zero(self, a: Any) -> bool:
        return False


class _Z3TropicalSemiring(Semiring[Any]):
    """Test-local tropical (min, +) semiring carrying symbolic z3.ArithRef values."""

    @property
    def zero(self) -> Any:
        return z3.RealVal(10**9)

    @property
    def one(self) -> Any:
        return z3.RealVal(0)

    def add(self, a: Any, b: Any) -> Any:
        return z3.If(a <= b, a, b)

    def mul(self, a: Any, b: Any) -> Any:
        return a + b

    def is_zero(self, a: Any) -> bool:
        return False


def _sym_2x2(prefix: str) -> dict[int, dict[int, Any]]:
    """Build a 2x2 sparse dictionary matrix populated with symbolic Z3 reals."""
    e00, e01, e10, e11 = z3.Reals(f'{prefix}00 {prefix}01 {prefix}10 {prefix}11')
    return {0: {0: e00, 1: e01}, 1: {0: e10, 1: e11}}


def _assert_tuple_eq(lhs: tuple[Any, ...], rhs: tuple[Any, ...], description: str) -> None:
    """Prove symbolic tuple equality componentwise in Z3."""
    assert len(lhs) == len(rhs)
    _assert_unsat(
        z3.Or(*(u != v for u, v in zip(lhs, rhs, strict=True))),
        description=description,
    )


def _assert_matrix_eq(
    m1: dict[int, dict[int, Any]],
    m2: dict[int, dict[int, Any]],
    keys: tuple[int, ...],
    description: str,
) -> None:
    """Prove symbolic sparse matrix equality over `keys x keys` in Z3."""
    _assert_unsat(
        z3.Or(*(m1[i][j] != m2[i][j] for i in keys for j in keys)),
        description=description,
    )


# ===========================================================================
# TIER 1: Direct Z3 Symbolic Execution Over Live `algebrax` Implementations
# ===========================================================================


def test_tier1_dual_number_and_expectation_direct_symbolic_proof() -> None:
    """Directly execute live DualNumberAlgebra and ExpectationSemiring on z3.ArithRef tuples."""
    a0, a1, b0, b1, c0, c1 = z3.Reals('a0 a1 b0 b1 c0 c1')
    a: Any = (a0, a1)
    b: Any = (b0, b1)
    c: Any = (c0, c1)

    for sr in (DualNumberAlgebra(), ExpectationSemiring()):
        name = type(sr).__name__
        zero: Any = (z3.RealVal(0), z3.RealVal(0))
        one: Any = (z3.RealVal(1), z3.RealVal(0))

        # Verify live zero/one constants match symbolic identities
        assert sr.zero == (0.0, 0.0)
        assert sr.one == (1.0, 0.0)

        # Additive & multiplicative identities and annihilation
        _assert_tuple_eq(sr.add(a, zero), a, f'{name} add identity')
        _assert_tuple_eq(sr.mul(a, one), a, f'{name} mul identity')
        _assert_tuple_eq(sr.mul(a, zero), zero, f'{name} annihilation')

        # Commutativity & associativity
        _assert_tuple_eq(sr.add(a, b), sr.add(b, a), f'{name} add commutativity')
        _assert_tuple_eq(sr.mul(a, b), sr.mul(b, a), f'{name} mul commutativity')
        _assert_tuple_eq(
            sr.add(sr.add(a, b), c),
            sr.add(a, sr.add(b, c)),
            f'{name} add associativity',
        )
        _assert_tuple_eq(
            sr.mul(sr.mul(a, b), c),
            sr.mul(a, sr.mul(b, c)),
            f'{name} mul associativity',
        )

        # Distributivity
        _assert_tuple_eq(
            sr.mul(a, sr.add(b, c)),
            sr.add(sr.mul(a, b), sr.mul(a, c)),
            f'{name} left distributivity',
        )
        _assert_tuple_eq(
            sr.mul(sr.add(a, b), c),
            sr.add(sr.mul(a, c), sr.mul(b, c)),
            f'{name} right distributivity',
        )

        # Additive inverse & Leibniz derivation rule on DualNumberAlgebra
        _assert_tuple_eq(sr.add(a, sr.neg(a)), zero, f'{name} additive inverse')
        ab = sr.mul(a, b)
        _assert_unsat(
            z3.Or(ab[0] != a0 * b0, ab[1] != a0 * b1 + a1 * b0),
            description=f'{name} Leibniz derivation rule',
        )


def test_tier1_binomial_convolution_direct_symbolic_proof() -> None:
    """Directly execute live BinomialConvolutionSemiring(order=2) on z3.ArithRef 3-tuples."""
    sr = BinomialConvolutionSemiring(order=2)
    a: Any = tuple(z3.Reals('a0 a1 a2'))
    b: Any = tuple(z3.Reals('b0 b1 b2'))
    c: Any = tuple(z3.Reals('c0 c1 c2'))
    zero: Any = (z3.RealVal(0), z3.RealVal(0), z3.RealVal(0))
    one: Any = (z3.RealVal(1), z3.RealVal(0), z3.RealVal(0))

    assert sr.zero == (0.0, 0.0, 0.0)
    assert sr.one == (1.0, 0.0, 0.0)

    _assert_tuple_eq(sr.add(a, zero), a, 'Binomial(2) add identity')
    _assert_tuple_eq(sr.mul(a, one), a, 'Binomial(2) mul identity')
    _assert_tuple_eq(sr.mul(a, zero), zero, 'Binomial(2) annihilation')
    _assert_tuple_eq(sr.mul(a, b), sr.mul(b, a), 'Binomial(2) mul commutativity')
    _assert_tuple_eq(
        sr.mul(sr.mul(a, b), c),
        sr.mul(a, sr.mul(b, c)),
        'Binomial(2) mul associativity',
    )
    _assert_tuple_eq(
        sr.mul(a, sr.add(b, c)),
        sr.add(sr.mul(a, b), sr.mul(a, c)),
        'Binomial(2) left distributivity',
    )
    _assert_tuple_eq(
        sr.mul(sr.add(a, b), c),
        sr.add(sr.mul(a, c), sr.mul(b, c)),
        'Binomial(2) right distributivity',
    )


def test_tier1_matrix_dot_transpose_and_category_direct_symbolic_proof() -> None:
    """Directly execute live matrix.dot, matrix.transpose, and MatrixCategory.compose on Z3 2x2 matrices."""
    mat_a = _sym_2x2('a')
    mat_b = _sym_2x2('b')
    mat_c = _sym_2x2('c')

    for sr, label in ((_Z3RealSemiring(), 'Real'), (_Z3TropicalSemiring(), 'Tropical')):
        cat: MatrixCategory[int, Any] = MatrixCategory(sr)

        # 1. Associativity via live MatrixCategory.compose (which delegates to matrix.dot)
        ab_c = cat.compose(cat.compose(mat_a, mat_b), mat_c)
        a_bc = cat.compose(mat_a, cat.compose(mat_b, mat_c))
        _assert_matrix_eq(ab_c, a_bc, (0, 1), f'{label} 2x2 MatrixCategory.compose associativity')

        # 2. Transpose duality via live matrix.dot & matrix.transpose: (A @ B)^T == B^T @ A^T
        ab_t = transpose(dot(mat_a, mat_b, semiring=sr))
        bt_at = dot(transpose(mat_b), transpose(mat_a), semiring=sr)
        _assert_matrix_eq(ab_t, bt_at, (0, 1), f'{label} 2x2 transpose duality')

    # 3. Rectangular morphism chain f: 1x2, g: 2x2, h: 2x1 in live MatrixCategory
    f1, f2, h1, h2 = z3.Reals('f1 f2 h1 h2')
    mor_f = {0: {0: f1, 1: f2}}
    mor_g = mat_b
    mor_h = {0: {0: h1}, 1: {0: h2}}
    real_cat: MatrixCategory[int, Any] = MatrixCategory(_Z3RealSemiring())
    lhs = real_cat.compose(real_cat.compose(mor_f, mor_g), mor_h)
    rhs = real_cat.compose(mor_f, real_cat.compose(mor_g, mor_h))
    _assert_unsat(
        lhs[0][0] != rhs[0][0],
        description='Live MatrixCategory rectangular morphism associativity',
    )


# ===========================================================================
# TIER 2: Grounded Spec-to-Implementation Proofs & Differential Conformance
# ===========================================================================


def _check_spec_matches_live(
    spec_op: Callable[[Any, Any], Any],
    live_op: Callable[[float, float], float],
    xs: list[float],
    ys: list[float],
    tol: float = 1e-9,
) -> None:
    """Evaluate a Z3 specification formula at concrete points and assert agreement with live code."""
    u, v = z3.Reals('u v')
    expr = spec_op(u, v)
    for x, y in zip(xs, ys, strict=True):
        val = z3.simplify(z3.substitute(expr, (u, z3.RealVal(str(x))), (v, z3.RealVal(str(y)))))
        spec_num = float(val.numerator_as_long()) / float(val.denominator_as_long())
        live_num = live_op(x, y)
        assert abs(spec_num - live_num) <= tol, f'Spec/live mismatch at ({x}, {y}): {spec_num} != {live_num}'


def test_tier2_tropical_semiring_grounded_proof() -> None:
    """Prove Tropical (min, +) dioid axioms in Z3 and ground the spec against live TropicalSemiring."""
    a, b, c = z3.Reals('a b c')

    def trop_add(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        return z3.If(x <= y, x, y)

    def trop_mul(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        return x + y

    one = z3.RealVal(0)
    _assert_unsat(trop_add(a, b) != trop_add(b, a), description='Tropical add commutativity')
    _assert_unsat(
        trop_add(trop_add(a, b), c) != trop_add(a, trop_add(b, c)),
        description='Tropical add associativity',
    )
    _assert_unsat(trop_add(a, a) != a, description='Tropical add idempotence')
    _assert_unsat(
        trop_mul(trop_mul(a, b), c) != trop_mul(a, trop_mul(b, c)),
        description='Tropical mul associativity',
    )
    _assert_unsat(trop_mul(a, one) != a, description='Tropical mul identity')
    _assert_unsat(
        trop_mul(a, trop_add(b, c)) != trop_add(trop_mul(a, b), trop_mul(a, c)),
        description='Tropical left distributivity',
    )
    _assert_unsat(
        trop_mul(trop_add(a, b), c) != trop_add(trop_mul(a, c), trop_mul(b, c)),
        description='Tropical right distributivity',
    )
    a_star = z3.RealVal(0)
    _assert_unsat(
        a_star != trop_add(one, trop_mul(a, a_star)),
        a >= 0,
        description='Tropical Kleene star fixed point for a >= 0',
    )

    # Live conformance bridge against production TropicalSemiring
    live = TropicalSemiring()
    assert live.one == 0.0
    assert live.zero == float('inf')
    pts_x = [-3.5, 0.0, 2.25, 10.0, 4.5]
    pts_y = [1.5, -2.0, 2.25, -4.0, 7.5]
    _check_spec_matches_live(trop_add, live.add, pts_x, pts_y)
    _check_spec_matches_live(trop_mul, live.mul, pts_x, pts_y)
    assert live.star(0.0) == 0.0
    assert live.star(3.5) == 0.0


def test_tier2_arctic_and_bottleneck_grounded_proof() -> None:
    """Prove Arctic (max, +) and Bottleneck (max, min) axioms in Z3 and ground against live classes."""
    a, b, c = z3.Reals('a b c')

    def z3_max(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        return z3.If(x >= y, x, y)

    def z3_min(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        return z3.If(x <= y, x, y)

    # Arctic proofs
    _assert_unsat(
        a + z3_max(b, c) != z3_max(a + b, a + c),
        description='Arctic left distributivity',
    )
    _assert_unsat(
        z3_max(z3_max(a, b), c) != z3_max(a, z3_max(b, c)),
        description='Arctic add associativity',
    )

    # Bottleneck proofs
    _assert_unsat(
        z3_min(a, z3_max(b, c)) != z3_max(z3_min(a, b), z3_min(a, c)),
        description='Bottleneck left distributivity',
    )
    _assert_unsat(
        z3_max(a, z3_min(b, c)) != z3_min(z3_max(a, b), z3_max(a, c)),
        description='Bottleneck dual distributivity',
    )
    _assert_unsat(z3_max(a, z3_min(a, b)) != a, description='Bottleneck absorption max(a, min(a, b))')
    _assert_unsat(z3_min(a, z3_max(a, b)) != a, description='Bottleneck absorption min(a, max(a, b))')

    # Live conformance bridge against ArcticSemiring & BottleneckSemiring
    pts_x = [-5.0, 0.0, 1.5, 4.25, -1.25]
    pts_y = [2.0, -3.5, 1.5, 0.5, -1.25]
    arctic = ArcticSemiring()
    _check_spec_matches_live(z3_max, arctic.add, pts_x, pts_y)
    _check_spec_matches_live(lambda x, y: x + y, arctic.mul, pts_x, pts_y)

    bottleneck = BottleneckSemiring()
    _check_spec_matches_live(z3_max, bottleneck.add, pts_x, pts_y)
    _check_spec_matches_live(z3_min, bottleneck.mul, pts_x, pts_y)


def test_tier2_lukasiewicz_semiring_grounded_proof() -> None:
    """Prove Lukasiewicz axioms over [0, 1]^3 in Z3 and ground against live LukasiewiczSemiring."""
    a, b, c = z3.Reals('a b c')
    unit_cube = [a >= 0, a <= 1, b >= 0, b <= 1, c >= 0, c <= 1]

    def luk_add(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        return z3.If(x >= y, x, y)

    def luk_mul(x: z3.ArithRef, y: z3.ArithRef) -> z3.ArithRef:
        val = x + y - 1
        return z3.If(val >= 0, val, z3.RealVal(0))

    zero = z3.RealVal(0)
    one = z3.RealVal(1)

    _assert_unsat(luk_add(a, zero) != a, *unit_cube, description='Lukasiewicz add identity')
    _assert_unsat(luk_mul(a, one) != a, *unit_cube, description='Lukasiewicz mul identity')
    _assert_unsat(luk_mul(a, zero) != zero, *unit_cube, description='Lukasiewicz annihilation')
    _assert_unsat(
        luk_mul(luk_mul(a, b), c) != luk_mul(a, luk_mul(b, c)),
        *unit_cube,
        description='Lukasiewicz t-norm associativity',
    )
    _assert_unsat(
        luk_mul(a, luk_add(b, c)) != luk_add(luk_mul(a, b), luk_mul(a, c)),
        *unit_cube,
        description='Lukasiewicz left distributivity',
    )

    live = LukasiewiczSemiring()
    pts_x = [0.0, 0.25, 0.5, 0.75, 1.0]
    pts_y = [1.0, 0.5, 0.5, 0.75, 0.25]
    _check_spec_matches_live(luk_add, live.add, pts_x, pts_y)
    _check_spec_matches_live(luk_mul, live.mul, pts_x, pts_y)


def test_tier2_boolean_semiring_exhaustive_grounded_proof() -> None:
    """Prove Boolean laws in Z3 and verify exhaustive conformance on live BooleanSemiring over B^3."""
    a, b, c = z3.Bools('a b c')

    _assert_unsat(
        z3.And(a, z3.Or(b, c)) != z3.Or(z3.And(a, b), z3.And(a, c)),
        description='Boolean left distributivity',
    )
    _assert_unsat(z3.Or(a, z3.And(a, b)) != a, description='Boolean absorption')
    _assert_unsat(
        z3.Not(z3.Or(a, b)) != z3.And(z3.Not(a), z3.Not(b)),
        description='De Morgan law for OR',
    )
    _assert_unsat(
        z3.Not(z3.And(a, b)) != z3.Or(z3.Not(a), z3.Not(b)),
        description='De Morgan law for AND',
    )

    # Exhaustive conformance over all 8 triples in B^3
    live = BooleanSemiring()
    assert live.zero is False
    assert live.one is True
    for x in (False, True):
        for y in (False, True):
            assert live.add(x, y) is (x or y)
            assert live.mul(x, y) is (x and y)
            assert live.add(x, live.mul(x, y)) is x
            for z in (False, True):
                assert live.mul(x, live.add(y, z)) is live.add(live.mul(x, y), live.mul(x, z))


def test_tier2_lawvere_3node_tropical_closure_grounded_proof() -> None:
    """Prove 3-node tropical metric closure (I (+) D)^2 satisfies Lawvere axioms via live matrix.dot."""
    trop = _Z3TropicalSemiring()
    d = {
        i: {j: z3.Real(f'd_{i}_{j}') for j in range(3)}
        for i in range(3)
    }
    non_neg = [d[i][j] >= 0 for i in range(3) for j in range(3)]

    # Reflexive step R = I (+) D (diagonal clamped to min(0, d_ii) = 0 for d_ii >= 0)
    r_mat = {
        i: {j: (z3.If(z3.RealVal(0) <= d[i][j], z3.RealVal(0), d[i][j]) if i == j else d[i][j]) for j in range(3)}
        for i in range(3)
    }
    # 3-node closure C = R (x) R executed directly through live algebrax.matrix.core.dot
    closure = dot(r_mat, r_mat, semiring=trop)

    # 1. Enriched identity: C_ii == 0 for all i in {0, 1, 2}
    _assert_unsat(
        z3.Or(*(closure[i][i] != z3.RealVal(0) for i in range(3))),
        *non_neg,
        description='Lawvere 3-node closure identity C[i,i] == 0',
    )

    # 2. Universal triangle inequality: C_ik <= C_ij + C_jk for all i, j, k in {0, 1, 2}
    _assert_unsat(
        z3.Or(*(closure[i][k] > closure[i][j] + closure[j][k] for i in range(3) for j in range(3) for k in range(3))),
        *non_neg,
        description='Lawvere 3-node triangle inequality C[i,k] <= C[i,j] + C[j,k]',
    )

    # 3. Ground against live LawvereMetricCategory using a Z3 model with a non-trivial shortcut
    model = _assert_sat(
        d[0][2] > d[0][1] + d[1][2],
        *non_neg,
        d[0][1] >= 1,
        d[1][2] >= 1,
        d[0][2] <= 20,
        description='Non-trivial 3-node Lawvere shortcut witness',
    )
    concrete_d = {
        i: {j: _z3_real_to_float(model, d[i][j]) for j in range(3)}
        for i in range(3)
    }
    raw_cat = LawvereMetricCategory(concrete_d)
    assert not raw_cat.satisfies_triangle_inequality()
    closed_cat = LawvereMetricCategory(raw_cat.metric_closure())
    assert closed_cat.satisfies_triangle_inequality()


@settings(max_examples=25, deadline=None)
@given(
    x=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False, allow_infinity=False),
    y=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False, allow_infinity=False),
    u=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    v=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    d01=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
    d12=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
    d02=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
)
def test_tier2_hypothesis_live_bridge(
    x: float,
    y: float,
    u: float,
    v: float,
    d01: float,
    d12: float,
    d02: float,
) -> None:
    """Differential Hypothesis bridge confirming live implementations match the Z3 specifications."""
    assert TropicalSemiring().add(x, y) == min(x, y)
    assert TropicalSemiring().mul(x, y) == x + y
    assert ArcticSemiring().add(x, y) == max(x, y)
    assert ArcticSemiring().mul(x, y) == x + y
    assert BottleneckSemiring().add(x, y) == max(x, y)
    assert BottleneckSemiring().mul(x, y) == min(x, y)
    assert LukasiewiczSemiring().add(u, v) == max(u, v)
    assert LukasiewiczSemiring().mul(u, v) == max(0.0, u + v - 1.0)

    cat = LawvereMetricCategory({0: {1: d01, 2: d02}, 1: {2: d12}, 2: {0: d01 + d12}})
    closed = LawvereMetricCategory(cat.metric_closure())
    assert closed.satisfies_triangle_inequality()


# ===========================================================================
# META-FALSIFICATION: Prove Z3 Detects Broken Semirings and Broken Matrix Dot
# ===========================================================================


def test_meta_falsification_broken_semiring_and_dot_yield_sat_counterexamples() -> None:
    """Meta-falsification: broken DualNumberAlgebra and broken matrix dot must produce z3.sat."""

    class _BrokenDualAlgebra(DualNumberAlgebra):
        def mul(self, a: tuple[Any, Any], b: tuple[Any, Any]) -> tuple[Any, Any]:
            # Subtle bug: drops the second Leibniz cross term (breaks commutativity & associativity)
            return a[0] * b[0], a[0] * b[1]

    broken = _BrokenDualAlgebra()
    a0, a1, b0, b1 = z3.Reals('a0 a1 b0 b1')
    ab = broken.mul((a0, a1), (b0, b1))
    ba = broken.mul((b0, b1), (a0, a1))
    model = _assert_sat(
        z3.Or(ab[0] != ba[0], ab[1] != ba[1]),
        description='Broken DualNumberAlgebra commutativity falsification',
    )
    # Confirm the Z3 counterexample ALSO falsifies the live broken Python implementation
    ca = (_z3_real_to_float(model, a0), _z3_real_to_float(model, a1))
    cb = (_z3_real_to_float(model, b0), _z3_real_to_float(model, b1))
    assert broken.mul(ca, cb) != broken.mul(cb, ca)

    # Broken matrix multiplication (wrong column index in k=1 term) must fail transpose duality
    def _broken_dot(m1: dict[int, dict[int, Any]], m2: dict[int, dict[int, Any]]) -> dict[int, dict[int, Any]]:
        return {
            i: {j: m1[i][0] * m2[0][j] + m1[i][1] * m2[1][0] for j in (0, 1)}
            for i in (0, 1)
        }

    mat_a = _sym_2x2('ma')
    mat_b = _sym_2x2('mb')
    ab_t = transpose(_broken_dot(mat_a, mat_b))
    bt_at = _broken_dot(transpose(mat_b), transpose(mat_a))
    _assert_sat(
        z3.Or(*(ab_t[i][j] != bt_at[i][j] for i in (0, 1) for j in (0, 1))),
        description='Broken dot transpose duality falsification',
    )
