r"""
Order, lattice, and non-classical logic protocols for algebraic structures with meet and join operations.

Algebraic Signatures:
    Join-Semilattice:     $\langle V, \vee \rangle$ (associative, commutative, idempotent)
    Meet-Semilattice:     $\langle V, \wedge \rangle$ (associative, commutative, idempotent)
    Lattice:              $\langle V, \vee, \wedge \rangle$ satisfying absorption:
                          $a \wedge (a \vee b) = a$ and $a \vee (a \wedge b) = a$
    Bounded Lattice:      $\langle V, \vee, \wedge, \bot, \top \rangle$ with $\bot \vee a = a, \ \top \wedge a = a$
    Modular Lattice:      $\langle V, \vee, \wedge \rangle$ with
                          $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$
    Distributive Lattice: $\langle V, \vee, \wedge \rangle$ with $a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$
    Complete Lattice:     $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$
    Boolean Algebra:      $\langle V, \vee, \wedge, \bot, \top, \neg \rangle$ (complemented distributive lattice)
    Heyting Algebra:      $\langle V, \vee, \wedge, \bot, \top, \to \rangle$ with $a \wedge x \le b \iff x \le a \to b$
    Ortholattice:         $\langle V, \vee, \wedge, \bot, \top, ^\perp \rangle$ (antitone involutive orthocomplement)
    Orthomodular Lattice: $\langle V, \vee, \wedge, \bot, \top, ^\perp \rangle$ with
                          $a \le b \implies b = a \vee (a^\perp \wedge b)$
    Residuated Lattice:   $\langle V, \vee, \wedge, \bot, \top, \cdot, \mathbf{1}, \backslash, / \rangle$
    Quantale:             $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \backslash, / \rangle$
                          (associative product, no unit; `UnitalQuantale` adds $\mathbf{1}$,
                          `NonAssocQuantale` / `UnitalNonAssocQuantale` drop associativity)
    MV-Algebra:           $\langle V, \vee, \wedge, \bot, \top, \odot, \mathbf{1}, \to, \neg \rangle$
"""

from collections.abc import Iterable
from typing import Protocol, TypeVar, runtime_checkable

from algebrax.algebra._mixins import (
    HasBounds,
    HasComplement,
    HasImplication,
    HasJoin,
    HasMeet,
    HasMul,
    HasOne,
    HasOrthocomplement,
    HasResiduals,
    LawAssociative,
    LawCommutative,
    LawComplemented,
    LawComplete,
    LawDistributive,
    LawModular,
    LawOrthomodular,
)

V = TypeVar('V')


@runtime_checkable
class JoinSemilattice(HasJoin[V], Protocol):
    r"""Carrier equipped with an associative, commutative, idempotent join ($\vee$, sup).

    Algebraic Signature:
        $\langle V, \vee \rangle, \quad a \vee a = a, \quad a \vee b = b \vee a$

    Operations:
        - `join(a, b)`: Least upper bound $\vee$ (`HasJoin[V]`).
    """

    ...


@runtime_checkable
class MeetSemilattice(HasMeet[V], Protocol):
    r"""Carrier equipped with an associative, commutative, idempotent meet ($\wedge$, inf).

    Algebraic Signature:
        $\langle V, \wedge \rangle, \quad a \wedge a = a, \quad a \wedge b = b \wedge a$

    Operations:
        - `meet(a, b)`: Greatest lower bound $\wedge$ (`HasMeet[V]`).
    """

    ...


@runtime_checkable
class Lattice(HasJoin[V], HasMeet[V], Protocol):
    r"""A lattice equipped with join and meet satisfying the absorption laws.

    Algebraic Signature:
        $\langle V, \vee, \wedge \rangle, \quad a \wedge (a \vee b) = a, \quad a \vee (a \wedge b) = a$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)`: Least upper bound $\vee$ (`HasJoin[V]`).
        - `meet(a, b)`: Greatest lower bound $\wedge$ (`HasMeet[V]`).

    Properties:
        - Absorption 1: $a \wedge (a \vee b) = a$.
        - Absorption 2: $a \vee (a \wedge b) = a$.

    Applications:
        Access control role graphs, type inference lattices, CRDT state merges, domain theory.
    """

    ...


@runtime_checkable
class BoundedLattice(HasJoin[V], HasMeet[V], HasBounds[V], Protocol):
    r"""A lattice equipped with bottom ($\bot$) and top ($\top$) elements.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top \rangle$

    Operations:
        - `join(a, b)`: Least upper bound $\vee$ (`HasJoin[V]`).
        - `meet(a, b)`: Greatest lower bound $\wedge$ (`HasMeet[V]`).
        - `bot`: Least element $\bot$ (`HasBounds[V]`).
        - `top`: Greatest element $\top$ (`HasBounds[V]`).
    """

    ...


@runtime_checkable
class ModularLattice(HasJoin[V], HasMeet[V], LawModular, Protocol):
    r"""A lattice satisfying Dedekind's modular law ($a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$).

    Algebraic Signature:
        $\langle V, \vee, \wedge \rangle$ with $a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$

    Operations:
        - `join(a, b)`: Least upper bound $\vee$ (`HasJoin[V]`).
        - `meet(a, b)`: Greatest lower bound $\wedge$ (`HasMeet[V]`).
        - `is_modular_law`: Equational axiom witness (`LawModular`).
    """

    ...


@runtime_checkable
class DistributiveLattice(HasJoin[V], HasMeet[V], LawModular, LawDistributive, Protocol):
    r"""A lattice satisfying mutual distributivity of meet over join and join over meet.

    Algebraic Signature:
        $\langle V, \vee, \wedge \rangle$ with $a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$

    Operations:
        - `join(a, b)`: Least upper bound $\vee$ (`HasJoin[V]`).
        - `meet(a, b)`: Greatest lower bound $\wedge$ (`HasMeet[V]`).
        - `is_modular_law`: Equational modularity witness (`LawModular`).
        - `is_distributive_law`: Equational distributivity witness (`LawDistributive`).
    """

    ...


@runtime_checkable
class CompleteLattice(HasJoin[V], HasMeet[V], HasBounds[V], LawComplete, Protocol):
    r"""A bounded lattice in which every subset admits a supremum ($\bigvee S$) and infimum ($\bigwedge S$).

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$

    Operations:
        - `join(a, b)` / `meet(a, b)`: Binary least upper bound and greatest lower bound.
        - `join_all(elements)` / `meet_all(elements)`: Arbitrary supremum and infimum.
        - `bot` / `top`: Global least and greatest bounds (`HasBounds[V]`).
        - `is_complete_law`: Completeness axiom witness (`LawComplete`).
    """

    def join_all(self, elements: Iterable[V]) -> V: ...

    def meet_all(self, elements: Iterable[V]) -> V: ...


@runtime_checkable
class BooleanAlgebra(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasComplement[V],
    LawModular,
    LawDistributive,
    LawComplemented,
    Protocol,
):
    r"""A complemented distributive lattice equipped with unary negation (complement).

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \neg \rangle, \quad a \vee \neg a = \top, \quad a \wedge \neg a = \bot$

    Operations:
        - `join(a, b)`: Disjunction / least upper bound $\vee$ (`HasJoin[V]`).
        - `meet(a, b)`: Conjunction / greatest lower bound $\wedge$ (`HasMeet[V]`).
        - `bot`: Bottom element $\bot$ (`HasBounds[V]`).
        - `top`: Top element $\top$ (`HasBounds[V]`).
        - `complement(a)`: Unary complement $\neg a$ (`HasComplement[V]`).
        - `is_modular_law` / `is_distributive_law` / `is_complemented_law`: Boolean lattice witnesses.
    """

    ...


@runtime_checkable
class HeytingAlgebra(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasImplication[V],
    LawModular,
    LawDistributive,
    Protocol,
):
    r"""Intuitionistic Heyting algebra where implication is right adjoint to meet.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \to \rangle, \quad a \wedge x \le b \iff x \le a \to b$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Disjunction $\vee$ and conjunction $\wedge$.
        - `bot` / `top`: Falsum $\bot$ and verum $\top$ (`HasBounds[V]`).
        - `implies(a, b)`: Relative pseudo-complement $a \to b$ (`HasImplication[V]`).
        - `pseudo_complement(a)`: Intuitionistic negation $\neg a = a \to \bot$.
        - `is_modular_law` / `is_distributive_law`: Distributivity law witnesses.

    Properties:
        Bounded distributive lattice with Galois residuation $\wedge \dashv \to$.
        Drops excluded middle ($a \vee \neg a = \top$) in general; satisfies Glivenko's
        double-negation closure nucleus.

    Applications:
        Intuitionistic propositional logic, constructive type theory, Alexandroff locales,
        pointless topology, and topos subobject classifiers.
    """

    def pseudo_complement(self, a: V) -> V: ...


@runtime_checkable
class Ortholattice(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasOrthocomplement[V],
    Protocol,
):
    r"""Bounded lattice equipped with an order-reversing involutive orthocomplement $a^\perp$.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, ^\perp \rangle, \quad (a^\perp)^\perp = a, \quad a \vee a^\perp = \top$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Lattice join $\vee$ and meet $\wedge$.
        - `bot` / `top`: Global bounds $\bot, \top$ (`HasBounds[V]`).
        - `ortho(a)`: Involutive antitone orthocomplement $a^\perp$ (`HasOrthocomplement[V]`).

    Properties:
        Bounded lattice with involution $(a^\perp)^\perp = a$, complementation
        $a \vee a^\perp = \top$, $a \wedge a^\perp = \bot$, and antitonicity
        $a \le b \implies b^\perp \le a^\perp$ (De Morgan laws).

    Applications:
        General orthologic, non-distributive quantum logic baselines, and $O_6$ falsification.
    """

    ...


@runtime_checkable
class OrthomodularLattice(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasOrthocomplement[V],
    LawOrthomodular,
    Protocol,
):
    r"""Birkhoff-von Neumann quantum logic lattice satisfying the orthomodular law.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, ^\perp \rangle, \quad a \le b \implies b = a \vee (a^\perp \wedge b)$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Quantum disjunction $\vee$ and conjunction $\wedge$.
        - `bot` / `top`: Impossible ($\bot$) and certain ($\top$) events (`HasBounds[V]`).
        - `ortho(a)`: Orthogonal complement $a^\perp$ (`HasOrthocomplement[V]`).
        - `is_orthomodular_law`: Orthomodularity axiom witness (`LawOrthomodular`).

    Properties:
        Ortholattice satisfying $a \le b \implies b = a \vee (a^\perp \wedge b)$,
        symmetric Foulis-Holland compatibility, and Sasaki projection/hook adjunction.

    Applications:
        Quantum propositional logic, Hilbert-space closed-subspace lattices, spin-1/2
        measurement contexts ($MO_k$), and Sasaki projection algebras.
    """

    ...


@runtime_checkable
class ResiduatedLattice(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasOne[V],
    HasResiduals[V],
    LawAssociative,
    Protocol,
):
    r"""Bounded lattice-ordered associative monoid equipped with left and right Galois residuals.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \cdot, \mathbf{1}, \backslash, / \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Lattice join $\vee$ and meet $\wedge$.
        - `bot` / `top`: Lattice bounds $\bot, \top$ (`HasBounds[V]`).
        - `mul(a, b)` / `one`: Associative monoid product $\cdot$ and identity $\mathbf{1}$.
        - `ldiv(a, b)` / `rdiv(a, b)`: Left residual $a \backslash b$ and right residual $a / b$.
        - `is_associative`: Monoid associativity witness (`LawAssociative`).

    Properties:
        Bilateral Galois residuation:
        $a \cdot x \le b \iff x \le a \backslash b$ and $x \cdot b \le a \iff x \le a / b$.

    Applications:
        Substructural logics (linear, relevance, Lambek calculus), relation algebras,
        action algebras, and quantale semantics.
    """

    ...


@runtime_checkable
class MVAlgebra(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasOne[V],
    HasImplication[V],
    HasComplement[V],
    LawAssociative,
    LawCommutative,
    LawModular,
    LawDistributive,
    Protocol,
):
    r"""Chang MV-algebra for Lukasiewicz many-valued logic with residuated strong conjunction.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \odot, \mathbf{1}, \to, \neg \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$ (e.g. $[0, 1]$, rational $[0, 1] \cap \mathbb{Q}$, or $\text{Ł}_n$).

    Operations:
        - `join(a, b)` / `meet(a, b)`: Lattice disjunction $\vee$ and conjunction $\wedge$.
        - `bot` / `top`: Truth bounds $\bot = 0$ and $\top = 1$ (`HasBounds[V]`).
        - `mul(a, b)` / `one`: Strong conjunction $a \odot b$ with identity $\mathbf{1} = \top$.
        - `implies(a, b)`: Residuated Lukasiewicz implication $a \to b = \neg a \oplus b$.
        - `complement(a)`: Involutive negation $\neg a$ with $\neg\neg a = a$.

    Properties:
        Distributive bounded lattice with commutative associative monoid $(\odot, \mathbf{1})$,
        Wajsberg axiom $(a \to b) \to b = (b \to a) \to a = a \vee b$, and residuation
        $a \odot x \le b \iff x \le a \to b$.

    Applications:
        Lukasiewicz many-valued logic, continuous-truth fuzzy reasoning, Mundici AF C*-algebra
        invariants, and exact rational/discrete $\text{Ł}_n$ verification.
    """

    ...


@runtime_checkable
class NonAssocQuantale(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasResiduals[V],
    LawComplete,
    Protocol,
):
    r"""Non-associative, non-unital quantale: a complete lattice with a join-preserving product.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \backslash, / \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Binary lattice join $\vee$ and meet $\wedge$.
        - `join_all(elements)` / `meet_all(elements)`: Arbitrary supremum $\bigvee$ and infimum $\bigwedge$.
        - `bot` / `top`: Global least and greatest bounds (`HasBounds[V]`).
        - `mul(a, b)`: Product $\cdot$ preserving arbitrary joins in each argument; no associativity is assumed.
        - `ldiv(a, b)` / `rdiv(a, b)`: Exact left and right Galois residuals $a \backslash b, a / b$.

    Properties:
        Residuals exist without associativity, because the product preserves joins in each argument
        (adjoint functor theorem for complete lattices). This protocol deliberately carries no
        `LawAssociative` witness, so `isinstance(x, LawAssociative)` stays `False` for its instances unless
        they also declare associativity (see `Quantale`).

    Applications:
        Common base of the Jordan, alternative, flexible-alternative and Moufang quantales.
    """

    def join_all(self, elements: Iterable[V]) -> V: ...

    def meet_all(self, elements: Iterable[V]) -> V: ...


@runtime_checkable
class UnitalNonAssocQuantale(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasOne[V],
    HasResiduals[V],
    LawComplete,
    Protocol,
):
    r"""Unital non-associative quantale: `NonAssocQuantale` with a two-sided unit $\mathbf{1}$.

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \mathbf{1}, \backslash, / \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - Everything in `NonAssocQuantale`.
        - `one`: Two-sided unit $\mathbf{1} \cdot a = a \cdot \mathbf{1} = a$.

    Properties:
        Without associativity the Kleene closure is not $\bigvee_n a^n$ (powers depend on bracketing). Where a
        concrete structure defines `star`, it is the least fixed point of $y \mapsto \mathbf{1} \vee a \cdot y$
        (left-nested), with $a^+ = a \cdot a^*$. The right-nested fixed point
        $y \mapsto \mathbf{1} \vee y \cdot a$ may differ for non-commutative non-associative products.

    Applications:
        Jordan, alternative, flexible-alternative and Moufang quantales over subtraction-free idempotent
        carriers.
    """

    def join_all(self, elements: Iterable[V]) -> V: ...

    def meet_all(self, elements: Iterable[V]) -> V: ...


@runtime_checkable
class Quantale(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasResiduals[V],
    LawComplete,
    LawAssociative,
    Protocol,
):
    r"""Quantale in the original (Mulvey / Rosenthal) sense: a complete lattice with an associative product.

    The product preserves arbitrary joins in each argument. No unit is required; the unital case is
    `UnitalQuantale` (the setting for Kleene and action algebras).

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \backslash, / \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Binary lattice join $\vee$ and meet $\wedge$.
        - `join_all(elements)` / `meet_all(elements)`: Arbitrary supremum $\bigvee$ and infimum $\bigwedge$.
        - `bot` / `top`: Global least and greatest bounds (`HasBounds[V]`).
        - `mul(a, b)`: Associative join-preserving product $\cdot$.
        - `ldiv(a, b)` / `rdiv(a, b)`: Exact left and right Galois residuals $a \backslash b, a / b$.
        - `is_complete_law` / `is_associative`: Completeness and associativity law witnesses.

    Properties:
        Complete residuated semigroup: $a \cdot \bigvee S = \bigvee \{a \cdot s \mid s \in S\}$ and
        $(\bigvee S) \cdot b = \bigvee \{s \cdot b \mid s \in S\}$, automatically inducing bilateral Galois
        residuals.

    Applications:
        Pointless non-commutative topology, Girard-style phase semantics without units, and ideal lattices
        of rings and C*-algebras.
    """

    def join_all(self, elements: Iterable[V]) -> V: ...

    def meet_all(self, elements: Iterable[V]) -> V: ...


@runtime_checkable
class UnitalQuantale(
    HasJoin[V],
    HasMeet[V],
    HasBounds[V],
    HasMul[V],
    HasOne[V],
    HasResiduals[V],
    LawComplete,
    LawAssociative,
    Protocol,
):
    r"""Unital quantale: a `Quantale` with a two-sided unit $\mathbf{1}$ (the Kleene / action-algebra setting).

    Algebraic Signature:
        $\langle V, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \mathbf{1}, \backslash, / \rangle$

    Carrier:
        Arbitrary unboxed carrier $V$.

    Operations:
        - Everything in `Quantale`.
        - `one`: Two-sided unit $\mathbf{1}$.

    Properties:
        Complete residuated lattice-ordered monoid. The Kleene closure
        $a^* = \bigvee_{n \ge 0} a^n$ exists and is the least fixed point of
        $y \mapsto \mathbf{1} \vee a \cdot y$; associativity makes the powers unambiguous. `HasStar` and
        Pratt induction require the unit, which is why `ActionAlgebra` is compatible with `UnitalQuantale`
        and not with a bare `Quantale`.

    Applications:
        Action algebras, relational calculus, linear logic phase semantics, and process-algebraic trace
        semantics.
    """

    def join_all(self, elements: Iterable[V]) -> V: ...

    def meet_all(self, elements: Iterable[V]) -> V: ...
