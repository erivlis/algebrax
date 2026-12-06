r"""
Coalgebras, Bialgebras, and Hopf Algebras.

Completes the arrow-reversal categorical duality of algebraic structures:
- Coalgebras with comultiplication $\Delta: C \to C \otimes C$ and counit $\epsilon: C \to R$
- Bialgebras combining compatible algebra and coalgebra structures
- Hopf algebras equipped with an antipode $S: H \to H$ (quantum inverse)
- Concrete Group Hopf algebras, Divided Power coalgebras, and Primitive Enveloping Hopf algebras

All tensor products $C \otimes C$ are represented using unboxed sparse tuple keys `(k1, k2)`.
"""

from __future__ import annotations

import html
from collections.abc import Callable
from functools import lru_cache
from typing import Any, Generic, Literal, Protocol, TypeVar, runtime_checkable

from algebrax.algebra._field import StandardField
from algebrax.algebra._group import Group
from algebrax.algebra._mixins import (
    HasAdd,
    HasAntipode,
    HasConvStar,
    HasCoproduct,
    HasCounit,
    HasMul,
    HasNeg,
    HasOne,
    HasScale,
    HasZero,
    LawAssociative,
    LawCocommutative,
    LawCommutative,
    LawIdempotent,
)
from algebrax.algebra._monoid_algebra import MonoidAlgebra
from algebrax.algebra._ring import Ring
from algebrax.converters import make_zero_predicate
from algebrax.typing import SparseVector

R = TypeVar('R')
C = TypeVar('C')
T = TypeVar('T')
V = TypeVar('V')


@runtime_checkable
class Coalgebra(
    HasScale[R, C],
    HasZero[C],
    HasAdd[C],
    HasNeg[C],
    HasCoproduct[C],
    HasCounit[R, C],
    Protocol[R, C],
):
    r"""A coalgebra $\langle R, C, \cdot_s, \mathbf{0}, +, -, \Delta, \epsilon \rangle$ over ring/field $R$.

    Axioms:
        - Coassociativity: $(\Delta \otimes \mathrm{id}) \circ \Delta = (\mathrm{id} \otimes \Delta) \circ \Delta$.
        - Counitality:
          $(\epsilon \otimes \mathrm{id}) \circ \Delta = \mathrm{id} = (\mathrm{id} \otimes \epsilon) \circ \Delta$.
    """

    def sub(self, a: C, b: C) -> C:
        r"""Vector difference $a - b = a + (-b)$."""
        return self.add(a, self.neg(b))


@runtime_checkable
class Bialgebra(
    HasScale[R, C],
    HasZero[C],
    HasAdd[C],
    HasNeg[C],
    HasOne[C],
    HasMul[C],
    HasCoproduct[C],
    HasCounit[R, C],
    LawAssociative,
    Protocol[R, C],
):
    r"""A bialgebra: flat composition of Algebra and Coalgebra atomic mixins.

    Axioms:
        - Algebra axioms: $(C, +, \mathbf{0}, \cdot, \mathbf{1}, \cdot_s)$ is an associative unital algebra.
        - Coalgebra axioms: $(C, \Delta, \epsilon)$ is a coassociative counital coalgebra.
        - Homomorphism Compatibility:
            $\Delta(a \cdot b) = \Delta(a) \cdot \Delta(b)$,
            $\Delta(\mathbf{1}) = \mathbf{1} \otimes \mathbf{1}$,
            $\epsilon(a \cdot b) = \epsilon(a) \epsilon(b)$,
            $\epsilon(\mathbf{1}) = 1_R$.
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True

    def sub(self, a: C, b: C) -> C:
        r"""Vector difference $a - b = a + (-b)$."""
        return self.add(a, self.neg(b))


@runtime_checkable
class HopfAlgebra(
    HasScale[R, C],
    HasZero[C],
    HasAdd[C],
    HasNeg[C],
    HasOne[C],
    HasMul[C],
    HasCoproduct[C],
    HasCounit[R, C],
    HasAntipode[C],
    LawAssociative,
    Protocol[R, C],
):
    r"""A Hopf algebra: a bialgebra equipped with an antipode $S: C \to C$ satisfying:
    $$\mu \circ (S \otimes \mathrm{id}) \circ \Delta = \eta \circ \epsilon$$
    $$\mu \circ (\mathrm{id} \otimes S) \circ \Delta = \eta \circ \epsilon$$
    where $\mu(a \otimes b) = a \cdot b$ and $\eta(r) = r \cdot_s \mathbf{1}$.
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True

    def sub(self, a: C, b: C) -> C:
        r"""Vector difference $a - b = a + (-b)$."""
        return self.add(a, self.neg(b))


class GroupHopfAlgebra(MonoidAlgebra[Any, T], HopfAlgebra[T, SparseVector[Any, T]], Generic[T]):
    r"""Group Hopf algebra $R[G]$ over unboxed sparse group linear combinations `dict[G, T]`.

    Algebraic Signature:
        $\langle R, R[G], \cdot_s, \mathbf{0}, +, -, \mathbf{1}, \cdot, \Delta, \epsilon, S \rangle$

    - Multiplication: Group convolution $g \cdot h$ (inherited from `MonoidAlgebra`).
    - Coproduct: $\Delta(\sum c_g g) = \sum c_g (g \otimes g)$ (all group elements are group-like).
    - Counit: $\epsilon(\sum c_g g) = \sum c_g$.
    - Antipode: $S(\sum c_g g) = \sum c_g g^{-1}$.
    """

    def __init__(self, group: Group[Any], coeff_semiring: Ring[T] | None = None) -> None:
        if coeff_semiring is None:
            coeff_semiring = StandardField(float)  # type: ignore[assignment]
        elif not isinstance(coeff_semiring, Ring):
            raise TypeError(
                f'GroupHopfAlgebra requires a Ring coefficient structure, got {type(coeff_semiring).__name__}.'
            )
        key_op = getattr(group, 'mul', getattr(group, 'op', None))
        zero_key = getattr(group, 'one', getattr(group, 'identity', getattr(group, 'zero', 0)))
        super().__init__(coeff_semiring, key_op=key_op, zero_key=zero_key)
        self.group = group
        self._is_zero = make_zero_predicate(self.coeff_semiring)

    def coproduct(self, x: SparseVector[Any, T]) -> dict[tuple[Any, Any], T]:
        r"""Comultiplication $\Delta(g) = g \otimes g$."""
        is_zero = self._is_zero
        return {(g, g): coeff for g, coeff in x.items() if not is_zero(coeff)}

    def counit(self, x: SparseVector[Any, T]) -> T:
        r"""Counit $\epsilon(\sum c_g g) = \sum c_g$."""
        acc = self.coeff_semiring.zero
        add_fn = self.coeff_semiring.add
        for coeff in x.values():
            acc = add_fn(acc, coeff)
        return acc

    def antipode(self, x: SparseVector[Any, T]) -> SparseVector[Any, T]:
        r"""Antipode $S(g) = g^{-1}$ extended by linearity."""
        res: dict[Any, T] = {}
        add_fn = self.coeff_semiring.add
        zero = self.coeff_semiring.zero
        inv_fn = self.group.inv
        is_zero = self._is_zero
        for g, coeff in x.items():
            if is_zero(coeff):
                continue
            inv_g = inv_fn(g)
            new_c = add_fn(res.get(inv_g, zero), coeff)
            if is_zero(new_c):
                res.pop(inv_g, None)
            else:
                res[inv_g] = new_c
        return res


class DividedPowerCoalgebra(Coalgebra[float, SparseVector[int, float]]):
    r"""Divided power coalgebra $\Gamma(x) = \bigoplus_{n \ge 0} R \cdot x^{[n]}$.

    Algebraic Signature:
        $\langle \mathbb{R}, \Gamma(x), \cdot_s, \mathbf{0}, +, -, \Delta, \epsilon \rangle$

    Coproduct:
        $$\Delta(x^{[n]}) = \sum_{k=0}^n x^{[k]} \otimes x^{[n-k]}$$
    Counit:
        $$\epsilon(x^{[n]}) = \delta_{n, 0}$$
    """

    @property
    def zero(self) -> SparseVector[int, float]:
        return {}

    def add(
        self,
        a: SparseVector[int, float],
        b: SparseVector[int, float],
    ) -> SparseVector[int, float]:
        res = dict(a)
        for k, v in b.items():
            res[k] = res.get(k, 0.0) + v
        return {k: v for k, v in res.items() if abs(v) > 1e-15}

    def neg(self, a: SparseVector[int, float]) -> SparseVector[int, float]:
        return {k: -v for k, v in a.items() if abs(v) > 1e-15}

    def smul(self, r: float, a: SparseVector[int, float]) -> SparseVector[int, float]:
        rf = float(r)
        if abs(rf) <= 1e-15:
            return {}
        return {k: rf * v for k, v in a.items() if abs(rf * v) > 1e-15}

    def coproduct(self, c: SparseVector[int, float]) -> dict[tuple[int, int], float]:
        r"""Compute $\Delta(x^{[n]}) = \sum_{k=0}^n x^{[k]} \otimes x^{[n-k]}$."""
        tensor: dict[tuple[int, int], float] = {}
        for n, coeff in c.items():
            cf = float(coeff)
            if abs(cf) <= 1e-15:
                continue
            for k in range(n + 1):
                key = (k, n - k)
                tensor[key] = tensor.get(key, 0.0) + cf
        return {k: v for k, v in tensor.items() if abs(v) > 1e-15}

    def counit(self, c: SparseVector[int, float]) -> float:
        r"""Compute $\epsilon(c) = c_0$ (degree 0 coefficient)."""
        return float(c.get(0, 0.0))


# =============================================================================
# Subtraction-Free Idempotent Semibialgebras & Kleene-Hopf Bialgebras
# =============================================================================


@runtime_checkable
class Semibialgebra(
    HasZero[V],
    HasOne[V],
    HasAdd[V],
    HasMul[V],
    HasCoproduct[V],
    HasCounit[Any, V],
    LawIdempotent,
    Protocol[V],
):
    r"""Subtraction-free idempotent bialgebra without additive inverses (`HasNeg`).

    Algebraic Signature:
        $\langle V, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \Delta, \epsilon \rangle$

    Operations:
        - `zero` / `add(a, b)`: Idempotent additive monoid $(\mathbf{0}, \oplus)$.
        - `one` / `mul(a, b)`: Unital multiplicative structure $(\mathbf{1}, \cdot)$.
        - `coproduct(c)`: Coassociative comultiplication $\Delta: V \to V \otimes V$.
        - `counit(c)`: Multiplicative counit $\epsilon$.

    Properties:
        Idempotent semiring compatible with a coassociative counital coalgebra:
        $\Delta(a \cdot b) = \Delta(a) \cdot \Delta(b)$, $\Delta(\mathbf{1}) = \mathbf{1} \otimes \mathbf{1}$,
        $\epsilon(a \cdot b) = \epsilon(a) \land \epsilon(b)$, $\epsilon(\mathbf{1}) = \top$.
    """

    @property
    def is_idempotent(self) -> Literal[True]:
        return True


@runtime_checkable
class KleeneHopfBialgebra(
    HasZero[V],
    HasOne[V],
    HasAdd[V],
    HasMul[V],
    HasCoproduct[V],
    HasCounit[Any, V],
    HasConvStar[V],
    LawIdempotent,
    Protocol[V],
):
    r"""Subtraction-free idempotent bialgebra with convolution Kleene star $\circledast$.

    Replaces the alternating Takeuchi antipode $S = \sum_{n \ge 0} (-1)^n (\mathrm{id} - \eta\epsilon)^{*n}$
    with the subtraction-free convolution Kleene star
    $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)} = \bigoplus_{n \ge 0} \psi_n$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \Delta, \epsilon, \circledast \rangle$

    Operations:
        - `zero` / `add` / `one` / `mul`: Idempotent unital semiring.
        - `coproduct` / `counit`: Compatible coalgebra $(\Delta, \epsilon)$.
        - `conv_star(a)`: Convolution Kleene star $\circledast(a)$ (`HasConvStar[V]`).
    """

    @property
    def is_idempotent(self) -> Literal[True]:
        return True


def _validate_positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f'{name} must be a positive integer >= 1, got {value!r}.')
    return value


class _BooleanKleeneHopfBase(Generic[V]):
    """Shared Boolean-weighted finite-support implementation for Kleene-Hopf bialgebras."""

    __slots__ = ('_max_conv_depth', '_unit_basis')

    def __init__(self, unit_basis: Any, *, max_conv_depth: int = 5) -> None:
        self._unit_basis = unit_basis
        self._max_conv_depth = _validate_positive_int('max_conv_depth', max_conv_depth)

    def _mul_basis(self, u: Any, v: Any) -> frozenset[Any]:
        raise NotImplementedError

    def _delta_basis(self, w: Any) -> frozenset[tuple[Any, Any]]:
        raise NotImplementedError

    def _eps_basis(self, w: Any) -> bool:
        raise NotImplementedError

    @property
    def max_conv_depth(self) -> int:
        """Maximum Adams power depth $d$ summed in `conv_star`."""
        return self._max_conv_depth

    @property
    def zero(self) -> frozenset[Any]:
        return frozenset()

    @property
    def one(self) -> frozenset[Any]:
        return frozenset({self._unit_basis})

    def add(self, a: frozenset[Any], b: frozenset[Any]) -> frozenset[Any]:
        return a | b

    def mul(self, a: frozenset[Any], b: frozenset[Any]) -> frozenset[Any]:
        out: set[Any] = set()
        for u in a:
            for v in b:
                out.update(self._mul_basis(u, v))
        return frozenset(out)

    def coproduct(self, c: frozenset[Any]) -> dict[tuple[Any, Any], bool]:
        out: dict[tuple[Any, Any], bool] = {}
        for w in c:
            for pair in self._delta_basis(w):
                out[pair] = True
        return out

    def counit(self, c: frozenset[Any]) -> bool:
        return any(self._eps_basis(w) for w in c)

    def eta_eps(self, c: frozenset[Any]) -> frozenset[Any]:
        r"""Convolution unit map $(\eta \circ \epsilon)(c)$."""
        return self.one if self.counit(c) else self.zero

    def convolve(
        self,
        f: Callable[[frozenset[Any]], frozenset[Any]],
        g: Callable[[frozenset[Any]], frozenset[Any]],
    ) -> Callable[[frozenset[Any]], frozenset[Any]]:
        r"""Convolution product $(f * g)(x) = \mu \circ (f \otimes g) \circ \Delta(x)$."""

        # Both maps are union-linear and are only ever evaluated on basis singletons here, so each basis
        # value is computed once per convolution level instead of once per coproduct pair. Without this,
        # iterated convolution (Adams powers, `conv_star`) re-evaluates the previous level
        # |Delta(x)|^depth times, which is exponential in word length.
        f_memo: dict[Any, frozenset[Any]] = {}
        g_memo: dict[Any, frozenset[Any]] = {}

        def _on_basis(
            fn: Callable[[frozenset[Any]], frozenset[Any]],
            memo: dict[Any, frozenset[Any]],
            basis: Any,
        ) -> frozenset[Any]:
            if basis not in memo:
                memo[basis] = fn(frozenset({basis}))
            return memo[basis]

        def _conv(x: frozenset[Any]) -> frozenset[Any]:
            acc: set[Any] = set()
            for u, v in self.coproduct(x):
                acc.update(self.mul(_on_basis(f, f_memo, u), _on_basis(g, g_memo, v)))
            return frozenset(acc)

        return _conv

    def adams(self, k: int) -> Callable[[frozenset[Any]], frozenset[Any]]:
        r"""Return the $k$-th Boolean Adams/Hopf power map $\psi_k = \mathrm{id}^{*k}$ ($k \ge 0$)."""
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise ValueError(f'Adams power k must be a non-negative integer, got {k!r}.')
        if k == 0:
            return self.eta_eps

        def _id_map(x: frozenset[Any]) -> frozenset[Any]:
            return x

        cur: Callable[[frozenset[Any]], frozenset[Any]] = _id_map
        for _ in range(1, k):
            cur = self.convolve(cur, _id_map)
        return cur

    def _stabilisation_depth(self, a: frozenset[Any]) -> int | None:
        """Depth beyond which the Boolean support of $\\psi_k(a)$ cannot change, or `None` if unbounded.

        Subclasses whose basis elements have a finite length (words) override this. The default `None`
        means the star is only defined up to `max_conv_depth`.
        """
        return None

    def conv_star(self, a: frozenset[Any]) -> frozenset[Any]:
        r"""Compute the convolution Kleene star $\circledast(a) = \bigoplus_{k=0}^{d} \psi_k(a)$.

        For word bialgebras the Boolean support of $\psi_k(w)$ is constant for $k \ge |w|$, so $d$ is raised
        to $\max(\texttt{max\_conv_depth}, \max_{w \in a} |w|)$ and the star is exact (idempotent). For
        bialgebras without such a bound, $d = \texttt{max\_conv_depth}$ is part of the definition.
        """

        def _id_map(x: frozenset[Any]) -> frozenset[Any]:
            return x

        depth = self._max_conv_depth
        stable = self._stabilisation_depth(a)
        if stable is not None:
            depth = max(depth, stable)

        f: Callable[[frozenset[Any]], frozenset[Any]] = self.eta_eps
        acc: set[Any] = set(f(a))
        for k in range(1, depth + 1):
            f = _id_map if k == 1 else self.convolve(f, _id_map)
            acc.update(f(a))
        return frozenset(acc)


@lru_cache(maxsize=4096)
def _shuffle_words(u: str, v: str) -> frozenset[str]:
    if not u:
        return frozenset({v})
    if not v:
        return frozenset({u})
    res: set[str] = set()
    for s in _shuffle_words(u[1:], v):
        res.add(u[0] + s)
    for s in _shuffle_words(u, v[1:]):
        res.add(v[0] + s)
    return frozenset(res)


@lru_cache(maxsize=4096)
def _unshuffle_word(w: str) -> frozenset[tuple[str, str]]:
    if not w:
        return frozenset({('', '')})
    out: set[tuple[str, str]] = set()
    for u, v in _unshuffle_word(w[1:]):
        out.add((w[0] + u, v))
        out.add((u, w[0] + v))
    return frozenset(out)


class ShuffleDeconcatBialgebra(
    _BooleanKleeneHopfBase[frozenset[str]],
    KleeneHopfBialgebra[frozenset[str]],
    LawAssociative,
    LawCommutative,
):
    r"""Commutative, non-cocommutative Boolean shuffle-deconcatenation Kleene-Hopf bialgebra.

    Algebraic Signature:
        $\langle \mathcal{P}_{\mathrm{fin}}(\Sigma^*), \emptyset, \cup, \{\varepsilon\},
        \shuffle, \Delta_{\mathrm{decat}}, \epsilon, \circledast \rangle$

    Carrier:
        `frozenset[str]` representing finite Boolean-weighted languages of words over $\Sigma$.

    Operations:
        - `mul(a, b)`: Riffle shuffle product $u \shuffle v$ (associative and commutative).
        - `coproduct(c)`: Deconcatenation $\Delta(w) = \sum_{w = uv} u \otimes v$ (non-cocommutative).
        - `counit(c)`: Returns `True` iff the empty word `''` is in `c`.
        - `conv_star(a)`: Convolution Kleene star $\circledast(a)$ yielding the full multiset
          permutation closure of every word in `a` (exact idempotent homomorphism on the
          commutative boundary of the 2x2 Kleene-Hopf phase diagram).

    Properties:
        Idempotent, Associative, Commutative, Non-Cocommutative, Coassociative, Bialgebra-Compatible.
        Satisfies exact idempotence $\circledast^2 = \circledast$ and
        $\circledast(a \shuffle b) = \circledast(a) \shuffle \circledast(b)$.

    Applications:
        Riffle-shuffle concurrency closure, trace interleaving languages, and semi-commutative
        Kleene-Hopf phase-boundary verification.
    """

    __slots__ = ()

    def __init__(self, max_conv_depth: int = 5) -> None:
        super().__init__('', max_conv_depth=max_conv_depth)

    def _stabilisation_depth(self, a: frozenset[str]) -> int:
        return max((len(w) for w in a), default=0)

    def _mul_basis(self, u: str, v: str) -> frozenset[str]:
        return _shuffle_words(u, v)

    def _delta_basis(self, w: str) -> frozenset[tuple[str, str]]:
        return frozenset((w[:i], w[i:]) for i in range(len(w) + 1))

    def _eps_basis(self, w: str) -> bool:
        return w == ''

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ShuffleDeconcatBialgebra):
            return NotImplemented
        return self._max_conv_depth == other._max_conv_depth

    def __hash__(self) -> int:
        return hash((ShuffleDeconcatBialgebra, self._max_conv_depth))

    def __repr__(self) -> str:
        return f'ShuffleDeconcatBialgebra(max_conv_depth={self._max_conv_depth})'

    def _repr_html_(self) -> str:
        return (
            '<div class="algebrax-card">'
            f'<strong>ShuffleDeconcatBialgebra</strong> (Commutative, Non-Cocommutative, depth={self._max_conv_depth})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            r'$$\langle \mathcal{P}_{\mathrm{fin}}(\Sigma^*), \cup, \shuffle, '
            r'\Delta_{\mathrm{decat}}, \circledast \rangle$$'
        )


class ConcatUnshuffleBialgebra(
    _BooleanKleeneHopfBase[frozenset[str]],
    KleeneHopfBialgebra[frozenset[str]],
    LawAssociative,
    LawCocommutative,
):
    r"""Non-commutative, cocommutative Boolean concatenation-unshuffle Kleene-Hopf bialgebra.

    Algebraic Signature:
        $\langle \mathcal{P}_{\mathrm{fin}}(\Sigma^*), \emptyset, \cup, \{\varepsilon\},
        \cdot, \Delta_{\shuffle}, \epsilon, \circledast \rangle$

    Carrier:
        `frozenset[str]` representing finite Boolean-weighted languages of words over $\Sigma$.

    Operations:
        - `mul(a, b)`: Word concatenation $u \cdot v$ (associative, non-commutative).
        - `coproduct(c)`: Unshuffle coproduct $\Delta_{\shuffle}(w) = \sum_{I \sqcup J = [|w|]} w|_I \otimes w|_J$
          (cocommutative).
        - `counit(c)`: Returns `True` iff the empty word `''` is in `c`.
        - `conv_star(a)`: Convolution Kleene star $\circledast(a)$ yielding the full multiset
          permutation closure (idempotent, strictly lax homomorphism on the cocommutative boundary).

    Properties:
        Idempotent, Associative, Non-Commutative, Cocommutative, Coassociative, Bialgebra-Compatible.
        Satisfies $\circledast^2 = \circledast$ and lax multiplicativity
        $\circledast(a) \cdot \circledast(b) \le \circledast(a \cdot b)$.

    Applications:
        Dual of shuffle-deconcatenation, fork-join scatter-gather schedules, and cocommutative
        Kleene-Hopf phase-boundary verification.
    """

    __slots__ = ()

    def __init__(self, max_conv_depth: int = 5) -> None:
        super().__init__('', max_conv_depth=max_conv_depth)

    def _stabilisation_depth(self, a: frozenset[str]) -> int:
        return max((len(w) for w in a), default=0)

    def _mul_basis(self, u: str, v: str) -> frozenset[str]:
        return frozenset({u + v})

    def _delta_basis(self, w: str) -> frozenset[tuple[str, str]]:
        return _unshuffle_word(w)

    def _eps_basis(self, w: str) -> bool:
        return w == ''

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ConcatUnshuffleBialgebra):
            return NotImplemented
        return self._max_conv_depth == other._max_conv_depth

    def __hash__(self) -> int:
        return hash((ConcatUnshuffleBialgebra, self._max_conv_depth))

    def __repr__(self) -> str:
        return f'ConcatUnshuffleBialgebra(max_conv_depth={self._max_conv_depth})'

    def _repr_html_(self) -> str:
        return (
            '<div class="algebrax-card">'
            f'<strong>ConcatUnshuffleBialgebra</strong> (Non-Commutative, Cocommutative, depth={self._max_conv_depth})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return r'$$\langle \mathcal{P}_{\mathrm{fin}}(\Sigma^*), \cup, \cdot, \Delta_{\shuffle}, \circledast \rangle$$'


class NonCommMatrixBialgebra(
    _BooleanKleeneHopfBase[frozenset[tuple[tuple[int, int], ...]]],
    KleeneHopfBialgebra[frozenset[tuple[tuple[int, int], ...]]],
    LawAssociative,
):
    r"""Non-commutative, non-cocommutative Boolean matrix bialgebra $\mathcal{O}_{\mathrm{nc}}(M_n)$.

    Algebraic Signature:
        $\langle \mathcal{O}_{\mathrm{nc}}(M_n), \emptyset, \cup, \{\varepsilon\},
        \cdot, \Delta_M, \epsilon_M, \circledast \rangle$

    Carrier:
        `frozenset[tuple[tuple[int, int], ...]]` of finite formal sums of non-commutative words
        in matrix edge generators $e_{i, j}$ ($0 \le i, j < n$).

    Operations:
        - `mul(a, b)`: Free word concatenation of generator tuples.
        - `coproduct(c)`: Multiplicative matrix comultiplication
          $\Delta(e_{i, j}) = \sum_{k=0}^{n-1} e_{i, k} \otimes e_{k, j}$.
        - `counit(c)`: Kronecker delta $\epsilon(e_{i_1, j_1} \cdots e_{i_m, j_m}) = \prod_r \delta_{i_r, j_r}$.
        - `conv_star(a)`: Convolution Kleene star generating all $i \to j$ walks of length up to
          `max_conv_depth` on $e_{i, j}$; strictly non-idempotent ($\circledast^2$ produces
          2-strand braided walks).
        - `basis_edge(i, j)`: Convenience constructor returning `frozenset({((i, j),)})`.

    Properties:
        Idempotent, Associative, Non-Commutative, Non-Cocommutative, Coassociative, Bialgebra-Compatible.
        Occupies the interior quadrant of the 2x2 Kleene-Hopf phase diagram where $\circledast$
        is neither idempotent nor a multiplicative homomorphism.

    Applications:
        Regular path automata, braided multi-strand walk generation, and non-commutative
        coordinate bialgebra phase-diagram separation.
    """

    __slots__ = ('_dim',)

    def __init__(self, dim: int = 2, max_conv_depth: int = 3) -> None:
        self._dim = _validate_positive_int('dim', dim)
        super().__init__((), max_conv_depth=max_conv_depth)

    @property
    def dim(self) -> int:
        r"""Matrix dimension $n$ of $\mathcal{O}_{\mathrm{nc}}(M_n)$."""
        return self._dim

    def basis_edge(self, i: int, j: int) -> frozenset[tuple[tuple[int, int], ...]]:
        r"""Return the single-generator basis element $\{e_{i, j}\}$."""
        if not (0 <= i < self._dim and 0 <= j < self._dim):
            raise ValueError(f'Edge indices ({i}, {j}) out of range for dim={self._dim}.')
        return frozenset({((i, j),)})

    def _mul_basis(
        self,
        u: tuple[tuple[int, int], ...],
        v: tuple[tuple[int, int], ...],
    ) -> frozenset[tuple[tuple[int, int], ...]]:
        return frozenset({u + v})

    def _delta_basis(
        self,
        w: tuple[tuple[int, int], ...],
    ) -> frozenset[tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int], ...]]]:
        dim = self._dim
        acc: set[tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int], ...]]] = {((), ())}
        for i, j in w:
            if not (0 <= i < dim and 0 <= j < dim):
                raise ValueError(f'Edge indices ({i}, {j}) out of range for dim={dim}.')
            nxt: set[tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int], ...]]] = set()
            for u1, v1 in acc:
                for k in range(dim):
                    nxt.add(((*u1, (i, k)), (*v1, (k, j))))
            acc = nxt
        return frozenset(acc)

    def _eps_basis(self, w: tuple[tuple[int, int], ...]) -> bool:
        return all(i == j for i, j in w)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, NonCommMatrixBialgebra):
            return NotImplemented
        return self._dim == other._dim and self._max_conv_depth == other._max_conv_depth

    def __hash__(self) -> int:
        return hash((NonCommMatrixBialgebra, self._dim, self._max_conv_depth))

    def __repr__(self) -> str:
        return f'NonCommMatrixBialgebra(dim={self._dim}, max_conv_depth={self._max_conv_depth})'

    def _repr_html_(self) -> str:
        n_s = html.escape(str(self._dim))
        return (
            '<div class="algebrax-card">'
            f'<strong>NonCommMatrixBialgebra</strong> O<sub>nc</sub>(M<sub>{n_s}</sub>) '
            f'(Non-Commutative, Non-Cocommutative, depth={self._max_conv_depth})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            rf'$$\mathcal{{O}}_{{\mathrm{{nc}}}}(M_{{{self._dim}}}) = '
            r'\langle \mathbb{B}\langle e_{ij} \rangle, \cup, \cdot, \Delta_M, \circledast \rangle$$'
        )
