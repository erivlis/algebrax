r"""
Semiring, StarSemiring, and KleeneAlgebra protocols for two-operation algebraic structures.

Algebraic Signatures:
    Semiring:      $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$
    StarSemiring:  $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$
    KleeneAlgebra: $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$ with $a \oplus a = a$
"""

import inspect
from collections.abc import Mapping
from functools import cache
from types import MappingProxyType
from typing import Any, Literal, Protocol, TypeVar, runtime_checkable

from algebrax.algebra._helpers import nsum as _nsum
from algebrax.algebra._helpers import power as _power
from algebrax.algebra._mixins import (
    HasAdd,
    HasMul,
    HasOne,
    HasPlus,
    HasStar,
    HasZero,
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    LawCommutative,
    LawIdempotent,
)

V = TypeVar('V')


def _required_init_params(target_cls: type[Any]) -> tuple[str, ...]:
    """Return mandatory constructor parameter names for target_cls."""
    try:
        sig = inspect.signature(target_cls)
    except (TypeError, ValueError):
        return ()
    return tuple(
        p.name
        for p in sig.parameters.values()
        if p.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
        and p.default is inspect.Parameter.empty
    )


@runtime_checkable
class Semiring(HasZero[V], HasAdd[V], HasOne[V], HasMul[V], Protocol):
    r"""A mathematical Semiring (Rig / Hemiring) $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$.

    Combines an additive commutative monoid $\langle V, \mathbf{0}, + \rangle$
    and a multiplicative monoid $\langle V, \mathbf{1}, \cdot \rangle$ satisfying:
    - Distributivity: $a \cdot (b + c) = (a \cdot b) + (a \cdot c)$
                      $(a + b) \cdot c = (a \cdot c) + (b \cdot c)$
    - Annihilation:   $\mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Commutative, associative addition (`HasAdd[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Associative multiplication (`HasMul[V]`).
    """

    def nsum(self, a: V, n: int) -> V:
        r"""The $n$-fold sum of a value ($a \oplus a \oplus \cdots \oplus a$).

        Equivalent to scalar multiplication in a module.
        $n$ must be non-negative for semirings that are not rings.
        """
        return _nsum(self, a, n)

    def power(self, a: V, n: int) -> V:
        r"""The $n$-th power of a value ($a \otimes a \otimes \cdots \otimes a$).

        $n$ must be non-negative.
        """
        return _power(self, a, n)

    def _repr_latex_(self) -> str:
        """Return LaTeX representation for rich display in Jupyter Notebooks."""
        from algebrax.display import extract_algebraic_signature

        sig = extract_algebraic_signature(self)
        return f'$${sig}$$' if sig else ''

    def _repr_html_(self) -> str:
        """Return HTML representation for rich display in Jupyter Notebooks."""
        from algebrax.display import semiring_card

        return semiring_card(self)

    @staticmethod
    @cache
    def registry() -> Mapping[str, Any]:
        """Return a read-only registry of all built-in semirings with parsed AMDS metadata."""
        from algebrax.display import get_algebraic_metadata

        cat = Semiring.catalog()
        return MappingProxyType({name: get_algebraic_metadata(cls) for name, cls in cat.items()})

    @staticmethod
    @cache
    def catalog() -> Mapping[str, type['Semiring']]:
        """Return a read-only discoverable registry of all built-in semiring types.

        Returns:
            A read-only mapping from human-readable semiring names to their class types.
        """
        from algebrax.semiring._registry import semiring_catalog

        return semiring_catalog()

    @classmethod
    def default(cls) -> 'Semiring[Any]':
        """Return the canonical default semiring instance (StandardSemiring)."""
        from algebrax.semiring.arithmetic import StandardSemiring

        return StandardSemiring()

    @classmethod
    def normalize(
        cls,
        s: 'Semiring[V] | type[Semiring[V]] | str | None' = None,
    ) -> 'Semiring[V]':
        """Normalize a semiring argument to a concrete instance.

        Handles None (returns default), class types (instantiates),
        string catalog keys (e.g. 'Tropical', 'boolean'), or existing instances.
        Raises a descriptive TypeError if a parameterized semiring class is passed by name or class.
        """
        if s is None:
            return cls.default()  # type: ignore[return-value]

        if isinstance(s, str):
            cat = cls.catalog()
            lookup = {k.lower(): v for k, v in cat.items()}
            key = s.lower().removesuffix('semiring')
            if key not in lookup:
                raise KeyError(f"Unknown semiring '{s}'. Available: {list(cat.keys())}")
            target_cls = lookup[key]
            req = _required_init_params(target_cls)
            if req:
                params = ', '.join(req)
                raise TypeError(
                    f"Semiring '{s}' ({target_cls.__name__}) requires constructor parameters "
                    f'({params}) and cannot be instantiated by name alone. '
                    f'Instantiate {target_cls.__name__}({params}) directly instead.'
                )
            return target_cls()  # type: ignore[return-value]

        if isinstance(s, type):
            req = _required_init_params(s)
            if req:
                params = ', '.join(req)
                raise TypeError(
                    f'Semiring class {s.__name__} requires constructor parameters ({params}) '
                    f'and cannot be instantiated with zero arguments.'
                )
            return s()

        return s

    create = normalize

    @classmethod
    def __subclasshook__(cls, subclass: type) -> bool:
        if cls is Semiring:
            attrs = {'zero', 'one', 'add', 'mul'}
            return all(
                any(attr in B.__dict__ or attr in getattr(B, '__annotations__', {}) for B in subclass.__mro__)
                for attr in attrs
            )
        return NotImplemented


# Explicitly restrict structural protocol attrs to pure algebraic operations,
# excluding utility classmethods/staticmethods (normalize, catalog, default, etc.)
Semiring.__protocol_attrs__ = frozenset({'zero', 'one', 'add', 'mul'})


@runtime_checkable
class CommSemiring(
    HasZero[V],
    HasAdd[V],
    HasOne[V],
    HasMul[V],
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    LawCommutative,
    Protocol,
):
    r"""A commutative semiring $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$ with $a \cdot b = b \cdot a$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$ with $a \cdot b = b \cdot a$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Commutative, associative addition (`HasAdd[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Commutative, associative multiplication (`HasMul[V]`).
    """

    @property
    def is_commutative(self) -> Literal[True]:
        return True


@runtime_checkable
class StarSemiring(
    HasZero[V],
    HasAdd[V],
    HasOne[V],
    HasMul[V],
    HasStar[V],
    HasPlus[V],
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    Protocol,
):
    r"""A Star Semiring (Closed / Conway Semiring) $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$.

    Equipped with a unary Kleene star closure operation $*: V \to V$ satisfying:
        $a^* = \mathbf{1} + a \cdot a^* = \mathbf{1} + a^* \cdot a$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Commutative, associative addition (`HasAdd[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Associative multiplication (`HasMul[V]`).
        - `star(a)`: Kleene closure $\mathbf{1} + a + a^2 + \cdots$ (`HasStar[V]`).
        - `plus(a)`: Strict positive iteration $a \cdot a^* = a^* \cdot a$ (`HasPlus[V]`).
    """

    def plus(self, a: V) -> V:
        r"""Strict positive iteration: $a^+ = a \cdot a^*$.

        In any unital star semiring, $a^+ = a \cdot a^* = a^* \cdot a$.
        """
        return self.mul(a, self.star(a))


# Canonical mathematical synonyms:
ClosedSemiring = StarSemiring
ConwaySemiring = StarSemiring


@runtime_checkable
class KleeneAlgebra(
    HasZero[V],
    HasAdd[V],
    HasOne[V],
    HasMul[V],
    HasStar[V],
    HasPlus[V],
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    LawIdempotent,
    Protocol,
):
    r"""A Kleene Algebra $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$ with $a \oplus a = a$.

    An idempotent star semiring ($a \oplus a = a$) satisfying Kozen's induction axioms:
        $\mathbf{1} + a \cdot a^* \le a^*, \quad b + a \cdot x \le x \implies a^* \cdot b \le x$.

    Algebraic Signature:
        $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^* \rangle$ with $a \oplus a = a$

    Operations:
        - `zero`: Additive neutral element (`HasZero[V]`).
        - `add(a, b)`: Idempotent, commutative, associative addition (`HasAdd[V]`).
        - `one`: Multiplicative identity element (`HasOne[V]`).
        - `mul(a, b)`: Associative multiplication (`HasMul[V]`).
        - `star(a)`: Kleene closure $\mathbf{1} + a + a^2 + \cdots$ (`HasStar[V]`).
        - `plus(a)`: Strict positive iteration $a \cdot a^*$ (`HasPlus[V]`).
    """

    def plus(self, a: V) -> V:
        r"""Strict positive iteration: $a^+ = a \cdot a^*$.

        In any unital star semiring, $a^+ = a \cdot a^* = a^* \cdot a$.
        """
        return self.mul(a, self.star(a))

    @property
    def is_idempotent(self) -> Literal[True]:
        return True


__all__ = [
    'ClosedSemiring',
    'CommSemiring',
    'ConwaySemiring',
    'KleeneAlgebra',
    'Semiring',
    'StarSemiring',
]
