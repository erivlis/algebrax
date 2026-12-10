---
title: "EP-0241: Unified Ore Skew-Polynomial Algebras, D-Finite Closure & Frobenius Solvers"
description: "Unify differential, shift, difference, q-difference, Jackson q-derivative, characteristic-p Frobenius (Drinfeld K{tau}), and Mahler operators into one OreAlgebra R[D; sigma, delta] with xgcd, opposite/adjoint left-right duality, skew evaluation, D-finite closure, diff-shift transforms, and Frobenius solvers."
icon: lucide/function-square
status: draft
---

# EP-0241: Unified Ore Skew-Polynomial Algebras, D-Finite Closure & Frobenius Solvers

| Field             | Value                                                                                                  |
|:------------------|:-------------------------------------------------------------------------------------------------------|
| **EP**            | 0241                                                                                                   |
| **Title**         | Unified Ore Skew-Polynomial Algebras, D-Finite Closure & Frobenius Solvers                             |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                            |
| **Sponsor**       | Core Maintainers                                                                                       |
| **Delegate**      | ⚖️ Noether (Operator Unification), ⚡ Shannon (Content Normalization) & 🔬 Popper (LCLM Oracles)       |
| **Status**        | Draft                                                                                                  |
| **Type**          | Standards Track                                                                                        |
| **Created**       | 2026-11-15                                                                                             |
| **Updated**       | 2026-12-09                                                                                             |
| **Replaces**      | —                                                                                                      |
| **Superseded-By** | —                                                                                                      |

---

## Abstract

This proposal introduces [`OreAlgebra`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0011-differential-and-ore-algebras/README.md) ($R[\partial; \sigma, \delta]$), a unified non-commutative skew-polynomial operator ring parameterized by an exact base ring/field $R$, an injective endomorphism $\sigma: R \to R$ (with optional inverse $\sigma^{-1}$ when bijective), and a $\sigma$-derivation $\delta: R \to R$ satisfying $\partial \cdot r = \sigma(r)\partial + \delta(r)$. Following the **Mode vs. Type** and **Factory Method for Specialization** heuristics, a single `OreAlgebra` engine with seven preset classmethods (`differential`, `shift`, `difference`, `q_difference`, `q_derivative`, `frobenius`, `mahler`) delivers:

1. **Unified Skew Arithmetic, Extended Euclidean Division & Left/Right Duality (`right_divmod`, `right_xgcd`, `gcrd`, `lclm`, `opposite`, `adjoint`, `left_divmod`, `gcld`, `lcrm`)**: Exact right Euclidean division, Bézout cofactors $u a + v b = g$, and involutive opposite-ring adjoints $A^{\mathrm{op}} = R[\partial^*; \sigma^{-1}, -\delta \circ \sigma^{-1}]$ that collapse left division, `gcld`, and `lcrm` into 3-line delegations—covering characteristic-$0$ linear operators, Jackson $q$-derivatives, Mahler automatic-sequence operators, and characteristic-$p$ Frobenius rings $K\{\tau\} = K[\tau; c \mapsto c^q, 0]$.
2. **Executable Action, Lam–Leroy Skew Evaluation & Constructive $D$-Finite Closure (`apply`, `skew_eval`, `lclm`, `symmetric_product`)**: Direct operator application, generalized skew remainder evaluation via norm sequences $N_k(a)$, and automatic synthesis of exact linear ODEs and recurrences annihilating sums $f + g$ and products $f \cdot g$.
3. **Differential $\leftrightarrow$ Shift Duality, Frobenius Analysis & Companion Matrices (`to_shift_operator`, `to_differential_operator`, `lagrange_adjoint`, `to_euler_form`, `indicial_polynomial`, `differential_newton_polygon`, `differential_companion_matrix`, `guess_ore_operator`)**: Exact generating-function conversion between ODEs and recurrences, Sturm–Liouville Lagrange adjoints, Frobenius indicial roots, Katz irregularity slopes, and first-order matrix systems $\partial Y = C_L Y$ (`algebrax.matrix` & `EP-0163` Magnus/BCH bridge).

---

## Motivation

In computational mathematics, linear ODEs ($\partial_x$), recurrence relations ($S_n$), finite differences ($\Delta = S_n - 1$), $q$-dilation ($Q_q$), Jackson $q$-derivatives ($D_q$), Mahler automatic-sequence operators ($M_k$), and characteristic-$p$ Frobenius skew polynomials ($\tau c = c^q \tau$) are traditionally implemented as separate codebases despite obeying identical Euclidean and closure theorems:

1. **Bridging Phase 10 Shift Models to Arbitrary Linear Operators**: [`EP-0231`](EP-0231-algebraic-signal-processing-ntt-and-mobius-transforms.md) models constant-coefficient finite shift filters via commutative `CommQuotientRing`s. Polynomial-coefficient recurrences (e.g., $n S_n - (n+1)$ or Fibonacci $S_n^2 - S_n - 1$) fail to commute with $n$ and require an **Ore skew-polynomial ring**, while generating-function duality ($x\partial_x \leftrightarrow n,\; x \leftrightarrow S_n^{-1}$) links differential and shift modes bijectively.
2. **Automatic Closure of Special Functions & Sequences**: Proving identities like $\exp(x) + \cos(x)$ or synthesizing a recurrence for $a_n = F_n + n$ requires $\operatorname{lclm}(L_1, L_2)$ over non-commutative operator rings.
3. **Algebraic Singularity Extraction Before Numeric Evaluation**: Before running numeric ODE integrators or Taylor series around a singular point like Bessel's $x^2 y'' + xy' + (x^2 - \nu^2)y = 0$, the Euler operator $\theta = x\partial_x$ extracts the exact indicial roots $\rho = \pm \nu$ purely algebraically.
4. **Characteristic-$p$ Drinfeld Arithmetic, Quantum $q$-Calculus & Automatic Sequences Without Core Bloat**:
   - Over $A = \mathbb{F}_q[T]$, a Drinfeld module $\phi: A \to K\{\tau\}$ maps $T$ to a sparse additive polynomial $\phi_T = \theta + g_1\tau + \dots + g_r\tau^r$, and isogenies are right Euclidean factors in $K\{\tau\} = K[\tau; \sigma_q, 0]$; `OreAlgebra.frobenius` unlocks Carlitz/Drinfeld modules and Anderson $t$-motives (via non-commutative `matrix.dot`) without a dedicated Drinfeld package.
   - Jackson $q$-derivatives $D_q f(x) = \frac{f(qx) - f(x)}{(q - 1)x}$ bridge to quantum groups (`EP-0215`), while Mahler operators $M_k: f(x) \mapsto f(x^k)$ bridge directly to `algebrax.automata` (Christol/Cobham automatic sequences such as Thue–Morse and Rudin–Shapiro).

---

## Rationale

Validated in [**EXP-0011**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0011-differential-and-ore-algebras/README.md) (Experiments 2 and 6) and aligned with the Grand Council and **Phase 8.5 (`EP-0250`–`EP-0254`)**:

- **⚖️ Emmy Noether (Operator Unification, Opposite-Ring Duality & Generating-Function Bijection)**:
  Differential ($\sigma = \mathrm{id}, \delta = \frac{d}{dx}$), shift ($\sigma(p(n)) = p(n+1), \delta = 0$), forward-difference ($\sigma = S_n, \delta = S_n - \mathrm{id}$), $q$-dilation ($\sigma(p(x)) = p(qx), \delta = 0$), Jackson $q$-derivative ($\sigma(p(x)) = p(qx), \delta = D_q$), $q$-Frobenius ($\sigma(c) = c^q, \delta = 0$), and Mahler ($\sigma(p(x)) = p(x^k), \delta = 0$) are all instances of one algebraic law $\partial r = \sigma(r)\partial + \delta(r)$.
  - **Left/Right Duality via `opposite()`**: Whenever $\sigma$ is bijective (`sigma_inv` provided), the involutive anti-isomorphism $\ast: R[\partial; \sigma, \delta] \to R[\partial^*; \sigma^{-1}, -\delta \circ \sigma^{-1}]$ satisfies $(a \cdot b)^* = b^* \star a^*$ and $(a^*)^* = a$, turning `left_divmod`, `gcld`, and `lcrm` into 3-line delegations to `opposite().right_divmod / gcrd / lclm` with zero duplicated division or nullspace code—and yielding exact same-ring Lagrange adjoints $L^\dagger$ under $\partial^* \mapsto -\partial$ for differential operators.
  - **Forward-Only Right Division**: `right_divmod`, `right_xgcd`, `gcrd`, and `lclm` only evaluate $\sigma$ forward (requiring no $\sigma^{-1}$), so they work uniformly even over non-automorphic presets (`mahler`, or `frobenius` over imperfect $\mathbb{F}_q(T)$).
  - **Matrix & Generating-Function Bridges**: `to_shift_operator` $\leftrightarrow$ `to_differential_operator` live as free functions next to `to_euler_form` (keeping `OreAlgebra[R]` domain-agnostic), `differential_companion_matrix` mirrors Phase 9's Stickelberger companion matrix (`EP-0221`), and `matrix.dot` (strict left-to-right `sr.mul(val1, val2)`) lifts $K\{\tau\}$ directly to Anderson $t$-motives. `OreAlgebra` strictly inherits non-commutative `Ring` (never `CommRing`/`LawCommutative`, consistent with `EP-0250`), and exact `Fraction` scalars align with `EP-0251`'s widened `typing.N`.
- **⚡ Claude Shannon (Primitive Content Reduction, Sparse Operators & Shared Exact Kernels)**:
  Ore operators are unboxed `dict[int, R]` mappings (operator order $\to$ coefficient in $R$). Mandatory primitive-part/content GCD normalization prevents coefficient swell in `right_divmod`, `right_xgcd`, `gcrd`, and `lclm`. Linear solves inside `lclm`, `symmetric_product`, and `guess_ore_operator` reuse Phase 8.5 [`EP-0251`](EP-0251-sparse-linear-algebra-kernel-decompositions-and-hot-paths.md)'s consolidated `matrix.nullspace` / `sparse_rref` kernels (zero duplicated elimination loops), and all left-sided operations delegate through `opposite()`.
- **🔬 Karl Popper (Falsifiable Divisibility, Bézout, Remainder & Annihilation Laws)**:
  Prototyping in `EXP-0011` caught a subtle degree-bound bug in `lclm` (`deg(u1) == deg(b) - deg(gcrd)`, not `deg(a) - deg(gcrd)`). Every operation carries a sharp algebraic oracle: `right_xgcd` satisfies $u a + v b == g$; `skew_eval(op, a)` equals the remainder of `right_divmod(op, ∂ - a)` (Lam–Leroy Remainder Theorem); `adjoint` satisfies $(a \cdot b)^* == b^* \star a^*$; `lclm` and `symmetric_product` satisfy exact right-divisibility and zero series/sequence residual; adhering to Phase 8.5 [`EP-0253`](EP-0253-verification-engine-hardening-and-grounded-proofs.md) non-vacuous sample contracts.
- **🛡️ The Golem (Exact Field / Domain Mandate, Honest Action Semantics & Hygiene)**:
  Like `WeylLeftIdeal` (`EP-0240`), Ore Euclidean `gcrd`/`lclm` MUST reject IEEE-754 floating-point base coefficients, requiring exact fields/integral domains (`StandardField(Fraction)`, primality-validated `ModularField(p)` from `EP-0250`, `GaloisField`, or polynomial rings over exact fields). Calling `opposite()`, `adjoint()`, `left_divmod()`, `gcld()`, or `lcrm()` when `sigma_inv is None` MUST raise `ValueError` explicitly. Similarly, `apply(op, target, action=None)` never silently guesses $\partial(1)$ on `kind == "custom"` (since $\partial_x(1) = \Delta(1) = D_q(1) = 0$ whereas $S(1) = Q_q(1) = \tau(1) = M_k(1) = 1$). Modules obey `EP-0254` hygiene (public-only cross-package imports, zero `EP-XXXX` references in `src/`).

---

## Specification

### 1. Mode-Parameterized `OreAlgebra` (`src/algebrax/differential/ore.py`)

```python
from __future__ import annotations

from collections.abc import Callable
from typing import Generic, Literal, TypeVar

from algebrax.algebra import Field, HasSkewDerivation, LawAssociative, Ring

R = TypeVar("R")
T = TypeVar("T")
OreOp = dict[int, R]  # Maps operator power D^k -> coefficient in R
OreKind = Literal[
    "differential",
    "shift",
    "difference",
    "q_difference",
    "q_derivative",
    "frobenius",
    "mahler",
    "custom",
]


class OreAlgebra(Ring[OreOp[R]], LawAssociative, Generic[R]):
    r"""Ore Skew-Polynomial Ring $R[\partial; \sigma, \delta]$ with commutation $\partial r = \sigma(r)\partial + \delta(r)$.

    Carrier:
        `dict[int, R]` (Sparse mapping from operator order $k \in \mathbb{N}_0$ to coefficient $c_k \in R$).
    """

    def __init__(
        self,
        base_ring: Ring[R],
        sigma: Callable[[R], R],
        delta: Callable[[R], R],
        kind: OreKind = "custom",
        sigma_inv: Callable[[R], R] | None = None,
    ) -> None: ...

    # ------------------------------------------------------------------
    # Factory Presets (Mode vs. Type)
    # ------------------------------------------------------------------

    @classmethod
    def differential(cls, base_ring: Ring[R], deriv: Callable[[R], R]) -> "OreAlgebra[R]":
        """Construct differential Ore algebra R[D_x; id, d/dx] (automatically sets sigma_inv=id)."""
        ...

    @classmethod
    def shift(
        cls,
        base_ring: Ring[R],
        shift_fn: Callable[[R], R],
        shift_inv_fn: Callable[[R], R] | None = None,
    ) -> "OreAlgebra[R]":
        """Construct shift/recurrence Ore algebra R[S_n; p(n)->p(n+1), 0]."""
        ...

    @classmethod
    def difference(
        cls,
        base_ring: Ring[R],
        shift_fn: Callable[[R], R],
        shift_inv_fn: Callable[[R], R] | None = None,
    ) -> "OreAlgebra[R]":
        """Construct forward-difference Ore algebra R[Delta; S, S - id]."""
        ...

    @classmethod
    def q_difference(
        cls,
        base_ring: Ring[R],
        dilate_fn: Callable[[R], R],
        dilate_inv_fn: Callable[[R], R] | None = None,
    ) -> "OreAlgebra[R]":
        r"""Construct $q$-dilation (multiplicative shift) Ore algebra $R[Q_q; p(x) \mapsto p(qx), 0]$."""
        ...

    @classmethod
    def q_derivative(
        cls,
        base_ring: Ring[R],
        dilate_fn: Callable[[R], R],
        q_deriv_fn: Callable[[R], R],
        dilate_inv_fn: Callable[[R], R] | None = None,
    ) -> "OreAlgebra[R]":
        r"""Construct Jackson $q$-derivative Ore algebra $R[D_q; p(x) \mapsto p(qx), \frac{p(qx)-p(x)}{(q-1)x}]$."""
        ...

    @classmethod
    def frobenius(
        cls,
        base_field: Field[R],
        q: int,
        frob_fn: Callable[[R], R] | None = None,
        frob_inv_fn: Callable[[R], R] | None = None,
    ) -> "OreAlgebra[R]":
        r"""Construct characteristic-$p$ Frobenius skew-polynomial ring $K\{\tau\} = K[\tau; c \mapsto c^q, 0]$.

        Satisfies $\tau \cdot c = c^q \tau$ (representing additive polynomials $\sum c_i X^{q^i}$).
        Requires prime-power $q \ge 2$ compatible with `base_field`; defaults `frob_fn` to exact
        binary exponentiation `power(base_field, c, q)` (and auto-derives `frob_inv_fn` on finite
        `ModularField` / `GaloisField` when omitted).
        """
        ...

    @classmethod
    def mahler(cls, base_ring: Ring[R], mahler_fn: Callable[[R], R]) -> "OreAlgebra[R]":
        r"""Construct Mahler Ore algebra $R[M_k; p(x) \mapsto p(x^k), 0]$ (non-invertible $\sigma$, `sigma_inv=None`)."""
        ...

    # ------------------------------------------------------------------
    # Right Euclidean Division, Bézout Cofactors & D-Finite Closure
    # ------------------------------------------------------------------

    def right_divmod(self, a: OreOp[R], b: OreOp[R]) -> tuple[OreOp[R], OreOp[R]]:
        """Right Euclidean division a = q * b + r (with content normalization over fraction fields)."""
        ...

    def right_xgcd(self, a: OreOp[R], b: OreOp[R]) -> tuple[OreOp[R], OreOp[R], OreOp[R]]:
        """Extended right Euclidean algorithm returning (g, u, v) with u * a + v * b == g = gcrd(a, b)."""
        ...

    def gcrd(self, a: OreOp[R], b: OreOp[R]) -> OreOp[R]:
        """Greatest Common Right Divisor of Ore operators a and b."""
        ...

    def lclm(self, a: OreOp[R], b: OreOp[R]) -> OreOp[R]:
        """Least Common Left Multiple annihilating f + g whenever a(f)=0 and b(g)=0."""
        ...

    def symmetric_product(self, a: OreOp[R], b: OreOp[R]) -> OreOp[R]:
        """Minimal-order Ore operator annihilating the product f * g whenever a(f)=0 and b(g)=0."""
        ...

    # ------------------------------------------------------------------
    # Opposite-Ring Adjoint & Left Euclidean Duality (requires sigma_inv)
    # ------------------------------------------------------------------

    def opposite(self) -> "OreAlgebra[R]":
        r"""Return opposite Ore algebra $R[\partial^*; \sigma^{-1}, -\delta \circ \sigma^{-1}]$. Raises `ValueError` if `sigma_inv` is None."""
        ...

    def adjoint(self, op: OreOp[R]) -> OreOp[R]:
        r"""Map `op` via the involutive anti-isomorphism $\ast: A \to A^{\mathrm{op}}$ satisfying $(ab)^* = b^* \star a^*$."""
        ...

    def left_divmod(self, a: OreOp[R], b: OreOp[R]) -> tuple[OreOp[R], OreOp[R]]:
        """Left Euclidean division a = b * q + r (delegates to `opposite().right_divmod` via `adjoint`)."""
        ...

    def gcld(self, a: OreOp[R], b: OreOp[R]) -> OreOp[R]:
        """Greatest Common Left Divisor (delegates to `opposite().gcrd` via `adjoint`)."""
        ...

    def lcrm(self, a: OreOp[R], b: OreOp[R]) -> OreOp[R]:
        """Least Common Right Multiple (delegates to `opposite().lclm` via `adjoint`)."""
        ...

    # ------------------------------------------------------------------
    # Lam-Leroy Skew Evaluation & Executable Operator Action
    # ------------------------------------------------------------------

    def skew_eval(self, op: OreOp[R], a: R) -> R:
        r"""Lam-Leroy skew evaluation $\sum c_k N_k(a)$ ($N_0=1, N_{k+1}=\sigma(N_k)a+\delta(N_k)$), equal to `right_divmod(op, D - a)[1]`."""
        ...

    def apply(
        self,
        op: OreOp[R],
        target: T,
        action: Callable[[T], T] | None = None,
    ) -> T:
        r"""Evaluate $\sum c_k \partial^k(\text{target})$. Uses canonical preset action on `base_ring` when `action` is None; requires explicit `action` for `kind == 'custom'`."""
        ...
```

### 2. Frobenius Analysis, Diff $\leftrightarrow$ Shift Transforms, Companion Matrices & $D$-Finite Guessing (`src/algebrax/differential/frobenius.py`)

```python
def to_euler_form(diff_op: OreOp[UniPoly[V]]) -> dict[int, UniPoly[V]]:
    r"""Rewrite differential operator in Euler variable $\theta = x\partial_x$ using $x^k \partial_x^k = \prod_{j=0}^{k-1}(\theta - j)$."""
    ...


def to_shift_operator(diff_op: OreOp[UniPoly[V]], field: Field[V]) -> OreOp[UniPoly[V]]:
    r"""Convert polynomial-coefficient ODE $L(x, \partial_x)$ for $y(x) = \sum a_n x^n$ to shift recurrence $R(n, S_n)$ via $x\partial_x \leftrightarrow n,\; x^k \leftrightarrow S_n^{-k}$."""
    ...


def to_differential_operator(shift_op: OreOp[UniPoly[V]], field: Field[V]) -> OreOp[UniPoly[V]]:
    r"""Inverse generating-function transform converting shift recurrence $R(n, S_n)$ for $(a_n)$ back to $L(x, \partial_x)$ for $y(x) = \sum a_n x^n$."""
    ...


def lagrange_adjoint(diff_op: OreOp[UniPoly[V]], field: Field[V]) -> OreOp[UniPoly[V]]:
    r"""Compute same-ring formal Lagrange adjoint $L^\dagger = \sum_k (-\partial_x)^k c_k(x)$ (via $\partial^* \mapsto -\partial_x$ on `OreAlgebra.adjoint`); self-adjoint iff $L^\dagger == L$."""
    ...


def indicial_polynomial(diff_op: OreOp[UniPoly[V]], point: V | None = None) -> UniPoly[V]:
    r"""Extract Frobenius indicial polynomial $I(\rho) \in k[\rho]$ at a regular singular point (default $x = 0$)."""
    ...


def differential_newton_polygon(
    diff_op: OreOp[UniPoly[V]],
) -> tuple[tuple[tuple[int, int], ...], tuple[V, ...]]:
    r"""Compute lower convex hull of $(k, \operatorname{val}_0(c_k) - k)$ and Katz irregularity slopes.

    All slopes $\le 0$ iff regular singular (Fuchsian); positive slopes $\lambda_i > 0$ give irregular
    exponential growth exponents $\exp(c x^{-\lambda_i})$ (bridging `EP-0222` `NewtonPolytope`).
    """
    ...


def differential_companion_matrix(
    monic_op: OreOp[RationalFunc[V]],
) -> SparseMatrix[int, RationalFunc[V]]:
    r"""Convert order-$m$ monic Ore operator $\partial^m + \sum_{k=0}^{m-1} a_k \partial^k$ into its $m \times m$ companion matrix $C_L$ ($\partial Y = C_L Y$)."""
    ...


def guess_ore_operator(
    samples: Sequence[V],
    mode: Literal["differential", "shift"],
    field: Field[V],
    max_order: int = 4,
    max_poly_deg: int = 3,
) -> OreOp[UniPoly[V]] | None:
    r"""D-finite Pade/recurrence guessing: synthesize minimal Ore annihilator from Taylor coefficients or sequence terms."""
    ...
```

### 3. Verification Oracles (`src/algebrax/verification/_differential.py`)

Exported publicly via `algebrax.verification` (complying with Phase 8.5 [`EP-0253`](EP-0253-verification-engine-hardening-and-grounded-proofs.md) non-vacuous sample contracts, parameterized cleanly across all seven presets):

- `verify_ore_algebra_laws(ore, op_a, op_b, sample_coeffs)`:
  1. Verifies skew commutation $\partial \cdot r == \sigma(r)\partial + \delta(r)$ and non-commutative associativity.
  2. Verifies `right_divmod` reconstruction $a == q \cdot b + r$ ($\deg(r) < \deg(b)$) and `right_xgcd` Bézout identity $u \cdot a + v \cdot b == g == \operatorname{gcrd}(a, b)$.
  3. Verifies `lclm(a, b)` is right-divisible by both `a` and `b` and satisfies $\deg(\operatorname{lclm}) = \deg(a) + \deg(b) - \deg(\operatorname{gcrd})$.
  4. When `sigma_inv` is provided, verifies `opposite()` / `adjoint()` involutive anti-homomorphism $(a \cdot b)^* == b^* \star a^*$, $(a^*)^* == a$, and `left_divmod`/`gcld`/`lcrm` reconstruction; when `sigma_inv is None` (e.g., `mahler`), verifies explicit `ValueError` rejection.
  5. Verifies Lam–Leroy Remainder Theorem `right_divmod(op, D - a)[1] == {0: skew_eval(op, a)}` and `apply` linearity/homomorphism.
  6. Verifies `to_shift_operator` $\leftrightarrow$ `to_differential_operator` round-trip equivalence (e.g., Catalan ODE $\leftrightarrow$ $(n+2)S_n - (4n+2)$), `lagrange_adjoint` Sturm–Liouville self-adjointness ($L^\dagger == L$), `indicial_polynomial` roots, `differential_newton_polygon` Katz slopes (slope $0$ on Fuchsian, $3/2$ on Airy at $\infty$), and `guess_ore_operator` held-out annihilation.
  7. Preset-specific oracles: for `frobenius`, verifies $\tau \cdot c == c^q \tau$, additive-polynomial composition $(a \cdot b)(x) == a(b(x))$ over `ModularField`/`GaloisField`, and `right_divmod`/`gcrd` isogeny divisibility; for `q_derivative`, verifies Jackson Leibniz law $D_q(fg) == \sigma(f)D_q(g) + D_q(f)g$; for `mahler`, verifies automatic-sequence functional annihilation (e.g., Thue–Morse).

---

## Backwards Compatibility

100% additive and backwards compatible. Preserves all existing `EP-0231` shift signal models and `algebrax.matrix` / `EP-0163` solvers while exposing `differential_companion_matrix` as a clean bridge.

---

## How to Teach This / Documentation Plan

- **User Guide**: Add `docs/guide/differential/ore_and_dfinite.md` showcasing how one `OreAlgebra` unifies ODEs ($\exp x + \cos x$), recurrences ($F_n + n$), forward differences, $q$-dilation vs. Jackson $q$-derivatives, Mahler automatic sequences (Thue–Morse), characteristic-$p$ Frobenius skew polynomials $K\{\tau\}$, opposite-ring left/right duality, diff $\leftrightarrow$ shift generating-function transforms, Bessel singular exponents, Newton-polygon irregularity slopes, and $D$-finite guessing.
- **Recipes**:
  - Add `recipes/dfinite_closure_and_frobenius.py` synthesizing annihilators for special-function sums/products, converting Catalan's ODE $\leftrightarrow$ recurrence, checking Sturm–Liouville Lagrange self-adjointness, guessing recurrences/ODEs, and analyzing Bessel/Airy singularities.
  - Add `recipes/drinfeld_modules_and_function_fields.py` composing `OreAlgebra.frobenius`, `right_xgcd`, `skew_eval`, `GaloisField`, `matrix.det`, and non-commutative `matrix.dot` to demonstrate the Carlitz module, rank-2 Drinfeld modules & $j$-invariants, Moore determinants, isogenies via `right_divmod`/`gcrd`, and Anderson $t$-motives (bridging to [`EP-0209`](EP-0209-langlands-root-duality-hecke-padic-valuations.md)).

---

## Reference Implementation

Prototyped and verified in [`references/explorations/EXP-0011-differential-and-ore-algebras/sources/prototype_differential_algebra.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0011-differential-and-ore-algebras/sources/prototype_differential_algebra.py) (Experiments 2, 6, and 9).

---

## Rejected Ideas

1. **Separate Class Hierarchy (`DifferentialOreAlgebra`, `ShiftOreAlgebra`, `QShiftOreAlgebra`, `QDerivOreAlgebra`, `FrobeniusOreAlgebra`, `MahlerOreAlgebra`)**:
   - *Rejected*: Violates `PRINCIPLES.md` (**Mode vs. Type** & **Factory Method for Specialization**). One `OreAlgebra` parameterized by `(sigma, delta, sigma_inv)` with preset classmethods eliminates 7x boilerplate.
2. **Rational-Function-Only Arithmetic Without Pseudo-Division Support**:
   - *Rejected*: For polynomial bases $k[x]$ (including multi-variable rings in creative telescoping), pseudo-division with content normalization avoids constructing heavy nested rational fraction fields on every reduction step.
3. **Dedicated Core `algebrax.drinfeld` / General Function-Field Package**:
   - *Rejected*: General genus-$g$ function fields (places, divisor class groups, Riemann–Roch spaces, Drinfeld modular curves, shtukas) belong in full arithmetic-geometry CAS systems (SageMath/Magma) and would add isolated maintenance gravity. By contrast, the sparse algebraic core—skew polynomials $K\{\tau\}$, Drinfeld modules over $\mathbb{F}_q[T]$, Moore matrices, and Anderson $t$-motives—falls out compositionally from `OreAlgebra.frobenius`, `GaloisField`, and non-commutative `matrix.dot` as a Tier-4 recipe with zero new Tier-3 package sprawl.
4. **Multivariate Ore Gröbner Bases, Arbitrary-Order Factorization, Skew Jacobson Normal Form & Skew-Code Decoders Inside `EP-0241`**:
   - *Rejected (Dennis Point)*: Multivariate differential Gröbner ideals already live in [`EP-0240`](EP-0240-differential-rings-weyl-algebras-and-kahler-differentials.md) (`WeylAlgebra`), and bounded-order operator factorization is scoped in [`EP-0243`](EP-0243-picard-vessiot-differential-galois-and-kovacic.md). Keeping `OreAlgebra` strictly univariate preserves its clean Euclidean PID structure, while Jacobson normal form waits for commutative PID Smith Normal Form and Gabidulin/skew-RS decoders belong in Tier-4 recipes built on `right_xgcd` + `skew_eval`.
5. **Duplicating Separate Left-Division / `gcld` / `lcrm` Implementations**:
   - *Rejected*: Delegating `left_divmod`, `gcld`, and `lcrm` through the involutive opposite-ring anti-isomorphism `opposite()` / `adjoint()` eliminates parallel non-commutative division and nullspace codepaths while guaranteeing algebraic duality by construction.

---

## Open Questions

- [ ] Whether to add a `ModularField(p)` + CRT multi-modular reconstruction backend inside `OreAlgebra.lclm` and `guess_ore_operator` as a first-class escape hatch for degree $> 10$ rational operators.

---

## Change Log

* **2026-11-15:**
  * Initial Draft authored for Phase 11 from `EXP-0011`.
  * Added `differential_newton_polygon` (Katz slopes) and `guess_ore_operator` ($D$-finite Padé/recurrence guessing) validated in `EXP-0011` Experiment 9.
* **2026-11-26:**
  * Aligned with Phase 8.5 (`EP-0250`–`EP-0254`): switched private `algebra._*` imports to public `algebrax.algebra`, aligned `CommQuotientRing` and primality-validated `ModularField(p)`, documented `EP-0251` exact `matrix.nullspace`/`sparse_rref` reuse, updated verification path to `src/algebrax/verification/_differential.py`, and noted `EP-0253`/`EP-0254` contracts.
* **2026-12-09:**
  * Added three additional presets (`q_derivative`, `frobenius`, `mahler`) alongside optional `sigma_inv` on `OreAlgebra`, distinguishing Jackson $q$-derivatives from $q$-dilation (`q_difference`) and bridging characteristic-$p$ Drinfeld $K\{\tau\}$ rings and automatic sequences (`automata.py`).
  * Added `right_xgcd`, opposite-ring duality (`opposite`, `adjoint`) with 3-line delegated `left_divmod`/`gcld`/`lcrm`, Lam–Leroy `skew_eval`, honest-action `apply`, and free-function bridges (`to_shift_operator`, `to_differential_operator`, `lagrange_adjoint`) in `frobenius.py`.
  * Expanded verification oracles, planned the `recipes/drinfeld_modules_and_function_fields.py` Tier-4 recipe, and documented Dennis-Point rejections (standalone `algebrax.drinfeld`, multivariate Ore Gröbner bases, arbitrary-order factorization, skew Jacobson normal form, and duplicated left-division engines).


