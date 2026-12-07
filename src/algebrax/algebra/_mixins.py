r"""
Atomic operational mixin protocols for single-principle algebraic capabilities.

Algebraic Signatures:
    HasZero:       $\langle V, \mathbf{0} \rangle$
    HasZeroPred:   $\langle V, \operatorname{is\_zero} \rangle$
    HasOne:        $\langle V, \mathbf{1} \rangle$
    HasAdd:        $\langle V, + \rangle$
    HasNeg:        $\langle V, - \rangle$
    HasMul:        $\langle V, \cdot \rangle$
    HasInv:        $\langle V, ^{-1} \rangle$
    HasScale:      $\langle R, M, \cdot_s \rangle$
    HasStar:       $\langle V, ^* \rangle$
    HasPlus:       $\langle V, ^+ \rangle$
    HasResiduals:  $\langle V, \backslash, / \rangle$
    HasJoin:           $\langle V, \vee \rangle$
    HasMeet:           $\langle V, \wedge \rangle$
    HasBounds:         $\langle V, \bot, \top \rangle$
    HasComplement:     $\langle V, \neg \rangle$
    HasImplication:    $\langle V, \to \rangle$
    HasOrthocomplement:$\langle V, ^\perp \rangle$
    HasOp:             $\langle V, \operatorname{op} \rangle$
    HasIdentity:   $\langle V, \operatorname{identity} \rangle$
    HasBracket:    $\langle V, [\cdot, \cdot] \rangle$
    HasNorm:       $\langle V, \|\cdot\| \rangle$
    HasInner:      $\langle R, V, \langle \cdot, \cdot \rangle \rangle$
    HasCoproduct:  $\langle C, \Delta \rangle$
    HasCounit:     $\langle R, C, \epsilon \rangle$
    HasAntipode:   $\langle H, S \rangle$
    HasConvStar:   $\langle V, \circledast \rangle$
    HasBasis:      $\langle V, \operatorname{basis} \rangle$
    HasDerivation: $\langle V, \partial_i \rangle$

Law Witnesses:
    LawCommutative, LawAnticommutative, LawAssociative, LawTotalInv,
    LawAddAssociative, LawAddCommutative,
    LawJordan, LawAlternative, LawFlexible, LawMoufang, LawMalcev, LawLie,
    LawIdempotent, LawCocommutative,
    LawModular, LawDistributive, LawComplemented, LawOrthomodular, LawComplete
"""

from typing import Any, Literal, Protocol, TypeVar, runtime_checkable

V = TypeVar('V')
R = TypeVar('R')
M = TypeVar('M')
C = TypeVar('C')
H = TypeVar('H')


@runtime_checkable
class HasZero(Protocol[V]):
    r"""Additive neutral element $\mathbf{0}$.

    Algebraic Signature:
        $\langle V, \mathbf{0} \rangle$
    """

    @property
    def zero(self) -> V: ...


@runtime_checkable
class HasZeroPred(HasZero[V], Protocol):
    r"""Zero-divisor predicate `is_zero(a)` testing whether an element equals $\mathbf{0}$.

    Extends `HasZero[V]` so the default `is_zero(a) = (a == self.zero)` is type-safe and
    self-contained without external base assumptions.

    Algebraic Signature:
        $\langle V, \mathbf{0}, \operatorname{is\_zero} \rangle$
    """

    def is_zero(self, a: V) -> bool:
        """Return True if element is the additive zero."""
        return a == self.zero


@runtime_checkable
class HasOne(Protocol[V]):
    r"""Multiplicative neutral element $\mathbf{1}$.

    Algebraic Signature:
        $\langle V, \mathbf{1} \rangle$
    """

    @property
    def one(self) -> V: ...


@runtime_checkable
class HasAdd(Protocol[V]):
    r"""Binary addition operation $+: V \times V \to V$.

    Algebraic Signature:
        $\langle V, + \rangle$
    """

    def add(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasNeg(HasAdd[V], Protocol):
    r"""Additive inverse $-: V \to V$ and derived subtraction $a - b = a + (-b)$.

    Extends `HasAdd[V]` so the default `sub(a, b) = self.add(a, self.neg(b))` is type-safe
    and self-contained.

    Algebraic Signature:
        $\langle V, +, - \rangle$
    """

    def neg(self, a: V) -> V: ...

    def sub(self, a: V, b: V) -> V:
        """Difference a - b = a + neg(b)."""
        return self.add(a, self.neg(b))


@runtime_checkable
class HasMul(Protocol[V]):
    r"""Binary multiplication operation $\cdot: V \times V \to V$.

    Algebraic Signature:
        $\langle V, \cdot \rangle$
    """

    def mul(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasInv(HasMul[V], Protocol):
    r"""Multiplicative inverse $^{-1}: V \to V$ and derived quotient $a / b = a \cdot b^{-1}$.

    Extends `HasMul[V]` so the default `div(a, b) = self.mul(a, self.inv(b))` is type-safe
    and self-contained.

    Algebraic Signature:
        $\langle V, \cdot, ^{-1} \rangle$
    """

    def inv(self, a: V) -> V: ...

    def div(self, a: V, b: V) -> V:
        """Quotient a / b = a * inv(b)."""
        return self.mul(a, self.inv(b))


@runtime_checkable
class HasScale(Protocol[R, M]):
    r"""External scalar multiplication $\cdot_s: R \times M \to M$.

    Algebraic Signature:
        $\langle R, M, \cdot_s \rangle$
    """

    def smul(self, r: R, m: M) -> M: ...


@runtime_checkable
class HasStar(Protocol[V]):
    r"""Kleene closure operation $a^* = \mathbf{1} \oplus a \oplus a^2 \oplus \cdots$.

    Note: Denotes idempotent/convergent Kleene star closure in semirings and automata,
    distinct from involutive conjugate/adjoint operations ($a^\dagger$) in $^*$-algebras.

    Algebraic Signature:
        $\langle V, ^* \rangle$
    """

    def star(self, a: V) -> V: ...


@runtime_checkable
class HasPlus(Protocol[V]):
    r"""Strict non-empty iteration closure $a^+ = a \cdot a^* = a^* \cdot a$.

    Algebraic Signature:
        $\langle V, ^+ \rangle$
    """

    def plus(self, a: V) -> V: ...


@runtime_checkable
class HasResiduals(Protocol[V]):
    r"""Left and right residuation / division operators adjoint to multiplication:
    $a \cdot x \le b \iff x \le a \backslash b$ (left residual: `ldiv(a, b)`)
    $x \cdot b \le a \iff x \le a / b$ (right residual: `rdiv(a, b)`)

    Algebraic Signature:
        $\langle V, \backslash, / \rangle$
    """

    def ldiv(self, a: V, b: V) -> V: ...

    def rdiv(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasJoin(Protocol[V]):
    r"""Lattice least upper bound (join) $\vee: V \times V \to V$.

    Algebraic Signature:
        $\langle V, \vee \rangle$
    """

    def join(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasMeet(Protocol[V]):
    r"""Lattice greatest lower bound (meet) $\wedge: V \times V \to V$.

    Algebraic Signature:
        $\langle V, \wedge \rangle$
    """

    def meet(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasBounds(Protocol[V]):
    r"""Lattice bottom ($\bot$) and top ($\top$) bounds.

    Algebraic Signature:
        $\langle V, \bot, \top \rangle$
    """

    @property
    def bot(self) -> V: ...

    @property
    def top(self) -> V: ...


@runtime_checkable
class HasComplement(Protocol[V]):
    r"""Unary lattice complement $\neg: V \to V$.

    Algebraic Signature:
        $\langle V, \neg \rangle$
    """

    def complement(self, a: V) -> V: ...


@runtime_checkable
class HasImplication(Protocol[V]):
    r"""Relative pseudo-complement / residuated implication $a \to b$.

    Algebraic Signature:
        $\langle V, \to \rangle$
    """

    def implies(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasOrthocomplement(Protocol[V]):
    r"""Order-reversing involutive orthocomplement $a^\perp$ satisfying $a^{\perp\perp} = a$.

    Algebraic Signature:
        $\langle V, ^\perp \rangle$
    """

    def ortho(self, a: V) -> V: ...


@runtime_checkable
class HasOp(Protocol[V]):
    r"""Domain-agnostic binary operation $\operatorname{op}: V \times V \to V$.

    Algebraic Signature:
        $\langle V, \operatorname{op} \rangle$
    """

    def op(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasIdentity(Protocol[V]):
    r"""Domain-agnostic neutral identity element.

    Algebraic Signature:
        $\langle V, \operatorname{identity} \rangle$
    """

    @property
    def identity(self) -> V: ...


@runtime_checkable
class HasBracket(Protocol[V]):
    r"""Bilinear bracket operation $[\cdot, \cdot]: V \times V \to V$.

    Algebraic Signature:
        $\langle V, [\cdot, \cdot] \rangle$
    """

    def bracket(self, a: V, b: V) -> V: ...


@runtime_checkable
class HasContains(Protocol[V]):
    r"""Substructure membership predicate `contains(element)` ($\in$).

    Algebraic Signature:
        $\langle V, \operatorname{contains} \rangle$
    """

    def contains(self, element: V) -> bool: ...


@runtime_checkable
class HasReduce(Protocol[V]):
    r"""Canonical normal-form / coset reduction `reduce(element)` ($\bmod I$).

    Algebraic Signature:
        $\langle V, \operatorname{reduce} \rangle$
    """

    def reduce(self, element: V) -> V: ...


@runtime_checkable
class HasGenerator(Protocol[V]):
    r"""Single principal generating element `generator` ($a$ in $I = (a)$).

    Algebraic Signature:
        $\langle V, \operatorname{generator} \rangle$
    """

    @property
    def generator(self) -> V: ...


@runtime_checkable
class HasBasis(Protocol[V]):
    r"""Finite generating basis `basis` ($\langle g_1, \dots, g_t \rangle$) generalizing `HasGenerator`.

    Algebraic Signature:
        $\langle V, \operatorname{basis} \rangle$
    """

    @property
    def basis(self) -> tuple[V, ...]: ...


@runtime_checkable
class HasDerivation(Protocol[V]):
    r"""Formal algebraic derivation $\partial_i: V \to V$ satisfying the Leibniz rule
    $\partial_i(ab) = \partial_i(a)b + a\partial_i(b)$.

    Algebraic Signature:
        $\langle V, \partial_i \rangle$
    """

    def diff(self, a: V, var_index: int = 0) -> V: ...


@runtime_checkable
class HasNorm(Protocol[V]):
    r"""Atomic operational mixin for structures equipped with a norm $\|v\| \ge 0$.

    Algebraic Signature:
        $\|\cdot\|: V \to \mathbb{R}_{\ge 0}$
    """

    def norm(self, v: V) -> float: ...


@runtime_checkable
class HasInner(Protocol[R, V]):
    r"""Atomic operational mixin for structures equipped with a scalar inner product $\langle u, v \rangle$.

    Algebraic Signature:
        $\langle \cdot, \cdot \rangle: V \times V \to R$
    """

    def inner(self, u: V, v: V) -> R: ...


@runtime_checkable
class HasCoproduct(Protocol[C]):
    r"""Atomic operational mixin for structures equipped with a coproduct $\Delta: C \to C \otimes C$.

    Algebraic Signature:
        $\Delta: C \to C \otimes C$
    """

    def coproduct(self, c: C) -> dict[tuple[Any, Any], Any]: ...


@runtime_checkable
class HasCounit(Protocol[R, C]):
    r"""Atomic operational mixin for structures equipped with a counit $\epsilon: C \to R$.

    Algebraic Signature:
        $\epsilon: C \to R$
    """

    def counit(self, c: C) -> R: ...


@runtime_checkable
class HasAntipode(Protocol[H]):
    r"""Atomic operational mixin for structures equipped with an antipode $S: H \to H$.

    Algebraic Signature:
        $S: H \to H$
    """

    def antipode(self, h: H) -> H: ...


@runtime_checkable
class HasConvStar(Protocol[V]):
    r"""Convolution Kleene star $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$.

    Defined on idempotent bialgebras.

    Algebraic Signature:
        $\langle V, \circledast \rangle$
    """

    def conv_star(self, a: V) -> V: ...


# =============================================================================
# Pillar 2: Layer 1 Law Witness Mixins
# Zero-cost equational axiom markers for static typing and runtime differentiation.
# =============================================================================


@runtime_checkable
class LawCommutative(Protocol):
    r"""Equational axiom witness: binary multiplication or addition is commutative ($a \cdot b = b \cdot a$)."""

    @property
    def is_commutative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawAnticommutative(Protocol):
    r"""Equational axiom witness: binary multiplication or bracket is anticommutative ($[a, b] = -[b, a]$)."""

    @property
    def is_anticommutative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawAssociative(Protocol):
    r"""Equational axiom witness: binary multiplication is associative ($(a \cdot b) \cdot c = a \cdot (b \cdot c)$)."""

    @property
    def is_associative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawAddAssociative(Protocol):
    r"""Equational axiom witness: binary addition is associative ($(a + b) + c = a + (b + c)$)."""

    @property
    def is_add_associative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawAddCommutative(Protocol):
    r"""Equational axiom witness: binary addition is commutative ($a + b = b + a$)."""

    @property
    def is_add_commutative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawJordan(Protocol):
    r"""Equational axiom witness: satisfies Jordan identity ($(a \circ b) \circ a^2 = a \circ (b \circ a^2)$)."""

    @property
    def is_jordan(self) -> Literal[True]:
        return True


@runtime_checkable
class LawAlternative(Protocol):
    r"""Equational axiom witness: satisfies Artin alternativity.
    Identities: $(a \cdot a) \cdot b = a \cdot (a \cdot b)$ and $(b \cdot a) \cdot a = b \cdot (a \cdot a)$.
    """

    @property
    def is_alternative(self) -> Literal[True]:
        return True


@runtime_checkable
class LawMalcev(Protocol):
    r"""Equational axiom witness: satisfies Malcev identity ($J(x, y, x \cdot z) = J(x, y, z) \cdot x$)."""

    @property
    def is_malcev(self) -> Literal[True]:
        return True


@runtime_checkable
class LawLie(Protocol):
    r"""Equational axiom witness: satisfies Jacobi identity ($[[x, y], z] + [[y, z], x] + [[z, x], y] = \mathbf{0}$)."""

    @property
    def is_lie(self) -> Literal[True]:
        return True


@runtime_checkable
class LawIdempotent(Protocol):
    r"""Equational axiom witness: binary addition is idempotent ($a \oplus a = a$)."""

    @property
    def is_idempotent(self) -> Literal[True]:
        return True


@runtime_checkable
class LawModular(Protocol):
    r"""Equational axiom witness: lattice modularity ($a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$)."""

    @property
    def is_modular_law(self) -> Literal[True]:
        return True


@runtime_checkable
class LawDistributive(Protocol):
    r"""Equational axiom witness: lattice distributivity ($a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$)."""

    @property
    def is_distributive_law(self) -> Literal[True]:
        return True


@runtime_checkable
class LawComplemented(Protocol):
    r"""Equational axiom witness: lattice complementation ($a \vee \neg a = \top$ and $a \wedge \neg a = \bot$)."""

    @property
    def is_complemented_law(self) -> Literal[True]:
        return True


@runtime_checkable
class LawOrthomodular(Protocol):
    r"""Equational axiom witness: orthomodular law ($a \le b \implies b = a \vee (a^\perp \wedge b)$)."""

    @property
    def is_orthomodular_law(self) -> Literal[True]:
        return True


@runtime_checkable
class LawComplete(Protocol):
    r"""Order axiom witness: all subsets admit a supremum ($\bigvee S$) and infimum ($\bigwedge S$)."""

    @property
    def is_complete_law(self) -> Literal[True]:
        return True


@runtime_checkable
class LawTotalInv(Protocol):
    r"""Equational axiom witness: multiplicative inversion is total
    ($\forall a \in V,\, a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$)."""

    @property
    def is_total_inv(self) -> Literal[True]:
        return True


@runtime_checkable
class LawFlexible(Protocol):
    r"""Equational axiom witness: flexibility identity ($(a \cdot b) \cdot a = a \cdot (b \cdot a)$)."""

    @property
    def is_flexible(self) -> Literal[True]:
        return True


@runtime_checkable
class LawMoufang(Protocol):
    r"""Equational axiom witness: left, right, and middle Moufang identities."""

    @property
    def is_moufang(self) -> Literal[True]:
        return True


@runtime_checkable
class LawCocommutative(Protocol):
    r"""Coalgebraic axiom witness: cocommutative coproduct ($\tau \circ \Delta = \Delta$)."""

    @property
    def is_cocommutative(self) -> Literal[True]:
        return True
