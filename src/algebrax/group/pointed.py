r"""
Pointed Groups With Zero: Zero-Adjoined Group Constructions ($G^0 = G \cup \{\mathbf{0}\}$).

Algebraic Signatures:
    Zero-Adjoined Group:
        $\langle G \cup \{\mathbf{0}\}, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$
        with $\mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$ and
        $a \ne \mathbf{0} \implies a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$
    Zero-Adjoined Commutative Group:
        $\langle G \cup \{\mathbf{0}\}, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$
        with $a \cdot b = b \cdot a$
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar, cast

from algebrax.algebra._group import CommGroup, CommGroupWithZero, Group, GroupWithZero
from algebrax.algebra._mixins import HasContains

V = TypeVar('V')
Z = TypeVar('Z')


class ZeroAdjoinedGroup(GroupWithZero[V | Z], Generic[V, Z]):
    r"""Group $G$ adjoined with a disjoint absorbing zero element $G^0 = G \cup \{\mathbf{0}\}$.

    Implements `GroupWithZero` (`HasZero`, `HasZeroPred`, `HasOne`, `HasMul`, `HasInv`,
    `LawAssociative`) without `LawTotalInv`: zero absorbs products
    ($\mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$), non-zero elements invert via `base_group`,
    and `inv(zero)` / `div(a, zero)` raise `ZeroDivisionError`.

    Algebraic Signature:
        $\langle G \cup \{\mathbf{0}\}, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$

    Carrier:
        Disjoint union $G \sqcup \{\mathbf{0}\}$ of the base group carrier and the adjoined zero `zero`.

    Operations:
        - `zero`: Absorbing zero element $\mathbf{0}$ (defaults to `None`).
        - `is_zero(a)`: Predicate returning `True` iff $a$ equals `zero`.
        - `one`: Multiplicative identity $\mathbf{1}$ delegated from `base_group.one`.
        - `mul(a, b)`: Associative product with $\mathbf{0} \cdot x = x \cdot \mathbf{0} = \mathbf{0}$.
        - `inv(a)`: Two-sided inverse in `base_group` for non-zero $a$; raises `ZeroDivisionError` on zero.
        - `div(a, b)`: Quotient $a \cdot b^{-1}$ for non-zero $b$; raises `ZeroDivisionError` on zero denominator.

    Properties:
        - Zero Absorption: $\forall a \in G^0,\ \mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$.
        - Non-Zero Invertibility: $\forall a \in G,\ a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$.
        - Zero-Division Guard: `inv(zero)` and `div(a, zero)` raise `ZeroDivisionError`.

    Applications:
        Pointed unit groups $G^0$, projective scaling factors, Brandt semigroup bases, and pure `GroupWithZero` models.
    """

    __slots__ = ('_group', '_name', '_zero')
    _group: Group[V]
    _zero: Z
    _name: str

    def __init__(
        self,
        group: Group[V],
        *,
        zero: Z = cast(Any, None),
        name: str = '',
    ) -> None:
        if not isinstance(group, Group):
            raise TypeError(f'ZeroAdjoinedGroup requires a Group instance, got {type(group).__name__}.')
        if (zero is None and group.one is None) or (zero is not None and group.one is not None and zero == group.one):
            raise ValueError(f'Adjoined zero {zero!r} collides with group identity {group.one!r}.')
        if isinstance(group, HasContains):
            try:
                in_group = group.contains(zero)
            except TypeError:
                in_group = False
            if in_group:
                raise ValueError(f'Adjoined zero {zero!r} collides with an element of base group.')
        object.__setattr__(self, '_group', group)
        object.__setattr__(self, '_zero', zero)
        if not self.is_zero(self._zero):
            raise ValueError(f'Adjoined zero {zero!r} fails reflexivity (is_zero(zero) is False).')
        base_name = getattr(group, 'name', '')
        object.__setattr__(self, '_name', name or (f'{base_name}_0' if base_name else ''))

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable; cannot set attribute {name!r}.')

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable; cannot delete attribute {name!r}.')

    @property
    def base_group(self) -> Group[V]:
        """Underlying total `Group[V]` of non-zero units."""
        return self._group

    @property
    def name(self) -> str:
        """Optional human-readable label for this zero-adjoined group."""
        return self._name

    @property
    def zero(self) -> Z:
        """Adjoined absorbing zero element."""
        return self._zero

    def is_zero(self, a: V | Z) -> bool:
        """Return True iff `a` equals the adjoined zero element."""
        if self._zero is None:
            return a is None
        return bool(a == self._zero)

    @property
    def one(self) -> V:
        """Multiplicative identity element delegated from `base_group.one`."""
        return self._group.one

    def mul(self, a: V | Z, b: V | Z) -> V | Z:
        r"""Multiply elements with zero absorption $\mathbf{0} \cdot x = x \cdot \mathbf{0} = \mathbf{0}$."""
        if self.is_zero(a) or self.is_zero(b):
            return self._zero
        return self._group.mul(cast(V, a), cast(V, b))

    def inv(self, a: V | Z) -> V:
        r"""Invert non-zero elements via `base_group.inv(a)`; raise `ZeroDivisionError` on zero."""
        if self.is_zero(a):
            raise ZeroDivisionError('Zero element has no multiplicative inverse in ZeroAdjoinedGroup.')
        return self._group.inv(cast(V, a))

    def div(self, a: V | Z, b: V | Z) -> V | Z:
        r"""Divide $a$ by $b$ ($a \cdot b^{-1}$) for non-zero $b$; raise `ZeroDivisionError` when `is_zero(b)`."""
        if self.is_zero(b):
            raise ZeroDivisionError('Division by zero in ZeroAdjoinedGroup.')
        if self.is_zero(a):
            return self._zero
        return self._group.div(cast(V, a), cast(V, b))

    def as_commutative(self) -> ZeroAdjoinedCommGroup[V, Z]:
        """Narrow to `ZeroAdjoinedCommGroup[V, Z]` if base group is commutative; raise `ValueError` otherwise."""
        if isinstance(self, ZeroAdjoinedCommGroup):
            return self
        if isinstance(self._group, CommGroup):
            return ZeroAdjoinedCommGroup(
                self._group,
                zero=self._zero,
                name=self._name,
            )
        if hasattr(self._group, 'as_commutative'):
            comm_base = self._group.as_commutative()  # type: ignore[attr-defined]
            return ZeroAdjoinedCommGroup(
                comm_base,
                zero=self._zero,
                name=self._name,
            )
        raise ValueError(f'Base group {self._group!r} is not commutative and cannot be narrowed.')

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ZeroAdjoinedGroup):
            return NotImplemented
        return bool(self._group == other._group and self._zero == other._zero)

    def __hash__(self) -> int:
        return hash((self._group, self._zero))

    def __repr__(self) -> str:
        label = f"'{self._name}', " if self._name else ''
        return f'{type(self).__name__}({label}zero={self._zero!r}, base_group={self._group!r})'


class ZeroAdjoinedCommGroup(ZeroAdjoinedGroup[V, Z], CommGroupWithZero[V | Z], Generic[V, Z]):
    r"""Commutative group adjoined with a disjoint absorbing zero element $G^0 = G \cup \{\mathbf{0}\}$.

    Refines `ZeroAdjoinedGroup` with `CommGroupWithZero` (`LawAssociative`, `LawCommutative`),
    requiring a commutative base group (`CommGroup`).

    Algebraic Signature:
        $\langle G \cup \{\mathbf{0}\}, \mathbf{0}, \operatorname{is\_zero}, \mathbf{1}, \cdot, ^{-1} \rangle$
        with $a \cdot b = b \cdot a$

    Carrier:
        Disjoint union $G \sqcup \{\mathbf{0}\}$ of an abelian base group carrier and the adjoined zero.

    Operations:
        - `zero`: Absorbing zero element $\mathbf{0}$ (defaults to `None`).
        - `is_zero(a)`: Predicate returning `True` iff $a$ equals `zero`.
        - `one`: Multiplicative identity $\mathbf{1}$ delegated from `base_group.one`.
        - `mul(a, b)`: Commutative, associative product with zero absorption.
        - `inv(a)`: Two-sided inverse in `base_group` for non-zero $a$; raises `ZeroDivisionError` on zero.
        - `div(a, b)`: Quotient $a \cdot b^{-1}$ for non-zero $b$; raises `ZeroDivisionError` on zero denominator.

    Properties:
        - Commutative & Associative Multiplication with Zero Absorption.
        - Non-Zero Invertibility & Zero-Division Guard (`ZeroDivisionError`).

    Applications:
        Abelian pointed unit groups $A^0$, field multiplicative skeletons, and commutative `CommGroupWithZero` models.
    """

    __slots__ = ()

    def __init__(
        self,
        group: CommGroup[V],
        *,
        zero: Z = cast(Any, None),
        name: str = '',
    ) -> None:
        if not isinstance(group, CommGroup):
            if hasattr(group, 'as_commutative'):
                group = group.as_commutative()  # type: ignore[attr-defined]
            else:
                raise ValueError(f'ZeroAdjoinedCommGroup requires a CommGroup base group, got {type(group).__name__}.')
        super().__init__(group, zero=zero, name=name)


__all__ = [
    'ZeroAdjoinedCommGroup',
    'ZeroAdjoinedGroup',
]
