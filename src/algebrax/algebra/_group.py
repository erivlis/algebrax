r"""
Group protocols for single-operation algebraic structures with multiplicative or pointed inverses.

Algebraic Signatures:
    Group:                       $\langle V, \mathbf{1}, \cdot, ^{-1} \rangle$
                                 with $a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$
    Commutative Group (Abelian): $\langle V, \mathbf{1}, \cdot, ^{-1} \rangle$ with $a \cdot b = b \cdot a$
    Group With Zero:             $\langle V, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$
                                 with $\mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$ and
                                 $a \ne \mathbf{0} \implies a \cdot a^{-1} = \mathbf{1}$
    Commutative Group With Zero: $\langle V, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$
                                 with $a \cdot b = b \cdot a$
    Additive Group:              $\langle V, \mathbf{0}, +, - \rangle$ with $a + (-a) = (-a) + a = \mathbf{0}$
    Additive Commutative Group:  $\langle V, \mathbf{0}, +, - \rangle$ with $a + b = b + a$
    Group Action:                $\cdot: G \times X \to X$ with $g \cdot (h \cdot x) = (g h) \cdot x$
                                 and $\mathbf{1} \cdot x = x$
"""

from typing import Literal, Protocol, TypeVar, runtime_checkable

from algebrax.algebra._mixins import (
    HasInv,
    HasNeg,
    HasOne,
    HasZero,
    HasZeroPred,
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    LawCommutative,
    LawTotalInv,
)

G = TypeVar('G')
V = TypeVar('V')
X = TypeVar('X')


@runtime_checkable
class Group(HasOne[V], HasInv[V], LawAssociative, LawTotalInv, Protocol):
    r"""A monoid where every element possesses a two-sided multiplicative inverse $a^{-1}$.

    Algebraic Signature:
        $\langle V, \mathbf{1}, \cdot, ^{-1} \rangle, \quad a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `one`: Neutral group identity element (`HasOne[V]`).
        - `mul(a, b)`: Associative group multiplication (`HasMul[V]` via `HasInv[V]`).
        - `inv(a)`: Total multiplicative two-sided inverse $a^{-1}$ (`HasInv[V]`).
        - `div(a, b)`: Derived quotient $a \cdot b^{-1}$ (`HasInv[V]`).

    Properties:
        - Associativity: $(a \cdot b) \cdot c = a \cdot (b \cdot c)$ (`LawAssociative`).
        - Total Invertibility: $\forall a \in V, \ a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$ (`LawTotalInv`).
        - Quotient Duality: $a / b = a \cdot b^{-1}$.

    Applications:
        Discrete and continuous symmetries, permutation groups, geometric rotations, ciphers, reversible computing.
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True

    @property
    def is_total_inv(self) -> Literal[True]:
        return True


@runtime_checkable
class CommGroup(HasOne[V], HasInv[V], LawAssociative, LawCommutative, LawTotalInv, Protocol):
    r"""An abelian group satisfying associativity, commutativity, and total invertibility.

    Algebraic Signature:
        $\langle V, \mathbf{1}, \cdot, ^{-1} \rangle$ with $a \cdot b = b \cdot a$

    Operations:
        - `one`: Neutral group identity element (`HasOne[V]`).
        - `mul(a, b)`: Commutative, associative multiplication (`HasMul[V]` via `HasInv[V]`).
        - `inv(a)`: Total multiplicative two-sided inverse $a^{-1}$ (`HasInv[V]`).
        - `div(a, b)`: Derived quotient $a \cdot b^{-1}$ (`HasInv[V]`).
        - `is_total_inv`: Total invertibility witness (`LawTotalInv`).
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True

    @property
    def is_commutative(self) -> Literal[True]:
        return True

    @property
    def is_total_inv(self) -> Literal[True]:
        return True


@runtime_checkable
class GroupWithZero(HasZeroPred[V], HasOne[V], HasInv[V], LawAssociative, Protocol):
    r"""A monoid with an absorbing zero where every non-zero element has a two-sided inverse.

    Algebraic Signature:
        $\langle V, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$ partitioned into $\{\mathbf{0}\}$ and units
        $V^\times = V \setminus \{\mathbf{0}\}$.

    Operations:
        - `zero`: Absorbing zero element ($\mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$,
          `HasZero[V]` via `HasZeroPred[V]`).
        - `is_zero(a)`: Predicate testing whether $a == \mathbf{0}$ (`HasZeroPred[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Associative multiplication (`HasMul[V]` via `HasInv[V]`).
        - `inv(a)`: Two-sided inverse $a^{-1}$ for non-zero $a$ (`HasInv[V]`).
        - `div(a, b)`: Derived quotient $a \cdot b^{-1}$ for non-zero $b$ (`HasInv[V]`).

    Contracts:
        - If `is_zero(b)` is true, `inv(b)` and `div(a, b)` MUST raise `ZeroDivisionError`.
        - Does NOT carry `LawTotalInv`; distinct from total `Group[V]` at runtime.

    Applications:
        Multiplicative unit monoids with zero, projective scaling, division rings, and fields.
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True


@runtime_checkable
class CommGroupWithZero(
    HasZeroPred[V],
    HasOne[V],
    HasInv[V],
    LawAssociative,
    LawCommutative,
    Protocol,
):
    r"""A commutative group with an absorbing zero element: $a \cdot b = b \cdot a$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$ with $a \cdot b = b \cdot a$

    Operations:
        - `zero`: Absorbing zero element (`HasZero[V]` via `HasZeroPred[V]`).
        - `is_zero(a)`: Predicate testing whether $a == \mathbf{0}$ (`HasZeroPred[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Commutative, associative multiplication (`HasMul[V]` via `HasInv[V]`).
        - `inv(a)`: Two-sided inverse $a^{-1}$ for non-zero $a$ (`HasInv[V]`).
        - `div(a, b)`: Derived quotient $a \cdot b^{-1}$ for non-zero $b$ (`HasInv[V]`).

    Contracts:
        - If `is_zero(b)` is true, `inv(b)` and `div(a, b)` MUST raise `ZeroDivisionError`.
    """

    @property
    def is_associative(self) -> Literal[True]:
        return True

    @property
    def is_commutative(self) -> Literal[True]:
        return True


# --- Additive Dual Branch ---


@runtime_checkable
class AddGroup(HasZero[V], HasNeg[V], LawAddAssociative, Protocol):
    r"""An additive monoid where every element possesses an additive inverse (negation) $-a$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, - \rangle, \quad a + (-a) = (-a) + a = \mathbf{0}$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Associative addition (`HasAdd[V]` via `HasNeg[V]`).
        - `neg(a)`: Additive inverse $-a$ (`HasNeg[V]`).
        - `sub(a, b)`: Derived difference $a - b = a + (-b)$ (`HasNeg[V]`).
    """

    @property
    def is_add_associative(self) -> Literal[True]:
        return True


@runtime_checkable
class AddCommGroup(HasZero[V], HasNeg[V], LawAddAssociative, LawAddCommutative, Protocol):
    r"""An additive abelian group satisfying associativity and commutativity: $a + b = b + a$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, - \rangle$ with $a + b = b + a$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Commutative, associative addition (`HasAdd[V]` via `HasNeg[V]`).
        - `neg(a)`: Additive inverse $-a$ (`HasNeg[V]`).
        - `sub(a, b)`: Derived difference $a - b = a + (-b)$ (`HasNeg[V]`).
    """

    @property
    def is_add_associative(self) -> Literal[True]:
        return True

    @property
    def is_add_commutative(self) -> Literal[True]:
        return True


# --- Group Action Protocol ---


@runtime_checkable
class GroupAction(Protocol[G, X]):
    r"""Group $G$ acting on a set $X$ via a left action: $\cdot: G \times X \to X$.

    Algebraic Signature:
        $\langle G, X, \operatorname{gact} \rangle$
        with $g \cdot (h \cdot x) = (g h) \cdot x$ and $\mathbf{1}_G \cdot x = x$

    Operations:
        - `gact(g, x)`: Left action of $g \in G$ on $x \in X$.
    """

    def gact(self, g: G, x: X) -> X: ...
