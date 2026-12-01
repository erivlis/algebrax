r"""
Formal Concept Analysis (FCA): packed-bitmask formal contexts $(G, M, I)$,
Ganter's lectic NextClosure concept lattice enumeration, and canonical
Duquenne-Guigues implication bases.

Algebraic Signatures:
    Formal Context:     $\mathbb{K} = (G, M, I)$ with polarity $A \subseteq B' \iff B \subseteq A'$
    Concept Lattice:    $\underline{\mathfrak{B}}(\mathbb{K}) = \{ (A, B) \mid A' = B,\ B' = A \}$
    Canonical Basis:    Duquenne-Guigues stem basis $\{ P \Rightarrow P'' \setminus P \mid P \text{ pseudo-intent} \}$
"""

from __future__ import annotations

import html
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from algebrax.lattice._families import _inclusion_up_masks, _validate_positive_int, power_set_lattice
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._galois import GaloisConnection
from algebrax.lattice._poset import FinitePoset, _compute_down_masks

G = TypeVar('G', bound=Hashable)
M = TypeVar('M', bound=Hashable)


def _lin_closure(mask: int, impl_pairs: Sequence[tuple[int, int]]) -> int:
    """Compute the bitmask implication closure of `mask` under `(premise, conclusion)` bitmask pairs."""
    cur = mask
    while True:
        changed = False
        for prem, conc in impl_pairs:
            if (cur & prem) == prem and (cur | conc) != cur:
                cur |= conc
                changed = True
        if not changed:
            return cur


def _next_closure_step(cur: int, n_attr: int, closure_fn: Callable[[int], int]) -> int | None:
    """Advance one step in Ganter's lectic NextClosure order over `n_attr` attributes."""
    for i in range(n_attr - 1, -1, -1):
        bit_i = 1 << i
        if not (cur & bit_i):
            prefix_mask = bit_i - 1
            cand = closure_fn((cur & prefix_mask) | bit_i)
            if (cand & prefix_mask) == (cur & prefix_mask):
                return cand
    return None


@dataclass(frozen=True)
class FormalConcept(Generic[G, M]):
    r"""Formal concept $(A, B)$ of a context $(G, M, I)$ satisfying $A' = B$ and $B' = A$."""

    extent: frozenset[G]
    intent: frozenset[M]


@dataclass(frozen=True)
class Implication(Generic[M]):
    r"""Attribute implication $P \Rightarrow Q$ (canonical form: $P \cap Q = \emptyset$, $Q \neq \emptyset$)."""

    premise: frozenset[M]
    conclusion: frozenset[M]

    def __str__(self) -> str:
        prem = ', '.join(sorted(str(x) for x in self.premise))
        conc = ', '.join(sorted(str(x) for x in self.conclusion))
        return f'{{{prem}}} => {{{conc}}}'


class FormalContext(Generic[G, M]):
    r"""Formal context $\mathbb{K} = (G, M, I)$ backed by packed Python integer bitmasks.

    Algebraic Signature:
        $\langle G, M, I \subseteq G \times M \rangle$ inducing $(\cdot)' \dashv (\cdot)'$

    Carrier:
        Distinct hashable objects $G$, distinct hashable attributes $M$, and packed integer
        row/column incidence bitmasks for $O(\text{popcount})$ derivation operators.

    Operations:
        - `intent(objects)` / `extent(attributes)` / `closure(attributes)`: Galois derivation and closure.
        - `concepts()` / `concept_lattice()`: Ganter NextClosure concept lattice enumeration.
        - `pseudo_intents()` / `duquenne_guigues_basis()`: Canonical minimal implication stem basis.
        - `galois_connection()`: Antitone polarity $\mathcal{P}(G) \rightleftarrows \mathcal{P}(M)^{\mathrm{op}}$.

    Properties:
        Immutable, zero-dependency, exact bitmask FCA engine.

    Applications:
        Algebraic taxonomy discovery, rule mining, ontology engineering, and lattice concept hierarchies.
    """

    __slots__ = (
        '_all_attr_mask',
        '_all_obj_mask',
        '_attr_ext',
        '_attr_index',
        '_attributes',
        '_hash_cache',
        '_n_attr',
        '_n_obj',
        '_obj_index',
        '_obj_int',
        '_objects',
    )

    def __init__(
        self,
        objects: Sequence[G],
        attributes: Sequence[M],
        incidence: Mapping[G, Iterable[M]] | Iterable[tuple[G, M]],
    ) -> None:
        """Construct a FormalContext from objects, attributes, and an incidence relation.

        Args:
            objects: Sequence of distinct hashable objects $G$.
            attributes: Sequence of distinct hashable attributes $M$.
            incidence: Either a mapping `obj -> iterable of attributes` or an iterable of `(obj, attr)` pairs.

        Raises:
            ValueError: If objects or attributes contain duplicates, or if incidence references
                any object or attribute outside the declared domains.
        """
        objs = tuple(objects)
        attrs = tuple(attributes)
        obj_index: dict[G, int] = {}
        for idx, g in enumerate(objs):
            if g in obj_index:
                raise ValueError(f'Duplicate object {g!r} in FormalContext.')
            obj_index[g] = idx
        attr_index: dict[M, int] = {}
        for idx, m in enumerate(attrs):
            if m in attr_index:
                raise ValueError(f'Duplicate attribute {m!r} in FormalContext.')
            attr_index[m] = idx

        n_obj = len(objs)
        n_attr = len(attrs)
        attr_ext = [0] * n_attr
        obj_int = [0] * n_obj

        if isinstance(incidence, Mapping):
            for g, g_attrs in incidence.items():
                gi = obj_index.get(g)
                if gi is None:
                    raise ValueError(f'Incidence references unknown object {g!r}.')
                for m in g_attrs:
                    mi = attr_index.get(m)
                    if mi is None:
                        raise ValueError(f'Incidence references unknown attribute {m!r} for object {g!r}.')
                    attr_ext[mi] |= 1 << gi
                    obj_int[gi] |= 1 << mi
        else:
            for pair in incidence:
                try:
                    g, m = pair
                except (TypeError, ValueError) as exc:
                    raise ValueError(f'Incidence entries must be (object, attribute) pairs, got {pair!r}.') from exc
                gi = obj_index.get(g)
                if gi is None:
                    raise ValueError(f'Incidence references unknown object {g!r}.')
                mi = attr_index.get(m)
                if mi is None:
                    raise ValueError(f'Incidence references unknown attribute {m!r} for object {g!r}.')
                attr_ext[mi] |= 1 << gi
                obj_int[gi] |= 1 << mi

        self._objects = objs
        self._attributes = attrs
        self._obj_index = obj_index
        self._attr_index = attr_index
        self._n_obj = n_obj
        self._n_attr = n_attr
        self._attr_ext = tuple(attr_ext)
        self._obj_int = tuple(obj_int)
        self._all_obj_mask = (1 << n_obj) - 1
        self._all_attr_mask = (1 << n_attr) - 1
        self._hash_cache: int | None = None

    @classmethod
    def from_incidence(
        cls,
        objects: Sequence[G],
        attributes: Sequence[M],
        incidence: Mapping[G, Iterable[M]] | Iterable[tuple[G, M]],
    ) -> FormalContext[G, M]:
        """Construct a FormalContext from objects, attributes, and an incidence mapping or pair iterable."""
        return cls(objects, attributes, incidence)

    @classmethod
    def from_registry(
        cls,
        entries: Mapping[str, Any] | None = None,
        *,
        include_protocols: bool = True,
        include_laws: bool = True,
        include_tags: bool = False,
    ) -> FormalContext[str, str]:
        """Build a FormalContext[str, str] from AlgebraX registry `StructureEntry` records.

        Lazily queries `algebrax.registry.catalog()` when `entries` is `None`, keeping module
        coupling strictly unidirectional.

        Args:
            entries: Optional mapping of structure keys to `StructureEntry` records (defaults to full catalog).
            include_protocols: Include declared protocol names (`p.__name__`) as attributes.
            include_laws: Include declared law witness names (`w.__name__`) as attributes.
            include_tags: Include registry tags as attributes.

        Returns:
            `FormalContext[str, str]` mapping each registered structure key to its algebraic traits.
        """
        if entries is None:
            from algebrax.registry import catalog

            entries = catalog()

        objects = tuple(entries.keys())
        attr_set: set[str] = set()
        incidence: dict[str, set[str]] = {}

        for key, entry in entries.items():
            traits: set[str] = set()
            if include_protocols:
                traits.update(p.__name__ for p in entry.protocols)
            if include_laws:
                traits.update(w.__name__ for w in entry.laws)
            if include_tags:
                traits.update(entry.tags)
            incidence[key] = traits
            attr_set.update(traits)

        attributes = tuple(sorted(attr_set))
        return FormalContext(objects, attributes, incidence)

    @property
    def objects(self) -> tuple[G, ...]:
        """Ordered tuple of objects $G$."""
        return self._objects

    @property
    def attributes(self) -> tuple[M, ...]:
        """Ordered tuple of attributes $M$."""
        return self._attributes

    def _encode_objects(self, objects: Iterable[G]) -> int:
        mask = 0
        idx_map = self._obj_index
        for g in objects:
            gi = idx_map.get(g)
            if gi is None:
                raise ValueError(f'Unknown object {g!r} not in FormalContext.')
            mask |= 1 << gi
        return mask

    def _encode_attributes(self, attributes: Iterable[M]) -> int:
        mask = 0
        idx_map = self._attr_index
        for m in attributes:
            mi = idx_map.get(m)
            if mi is None:
                raise ValueError(f'Unknown attribute {m!r} not in FormalContext.')
            mask |= 1 << mi
        return mask

    def _decode_objects(self, mask: int) -> frozenset[G]:
        objs = self._objects
        out: list[G] = []
        rem = mask
        while rem:
            lsb = rem & -rem
            out.append(objs[lsb.bit_length() - 1])
            rem ^= lsb
        return frozenset(out)

    def _decode_attributes(self, mask: int) -> frozenset[M]:
        attrs = self._attributes
        out: list[M] = []
        rem = mask
        while rem:
            lsb = rem & -rem
            out.append(attrs[lsb.bit_length() - 1])
            rem ^= lsb
        return frozenset(out)

    def _extent_mask(self, attr_mask: int) -> int:
        res = self._all_obj_mask
        attr_ext = self._attr_ext
        rem = attr_mask
        while rem:
            lsb = rem & -rem
            res &= attr_ext[lsb.bit_length() - 1]
            rem ^= lsb
        return res

    def _intent_mask(self, obj_mask: int) -> int:
        res = self._all_attr_mask
        obj_int = self._obj_int
        rem = obj_mask
        while rem:
            lsb = rem & -rem
            res &= obj_int[lsb.bit_length() - 1]
            rem ^= lsb
        return res

    def _close_intent_mask(self, attr_mask: int) -> int:
        return self._intent_mask(self._extent_mask(attr_mask))

    def intent(self, objects: Iterable[G]) -> frozenset[M]:
        r"""Return the common attribute intent $A' = \{m \in M \mid \forall g \in A,\ (g, m) \in I\}$."""
        return self._decode_attributes(self._intent_mask(self._encode_objects(objects)))

    def extent(self, attributes: Iterable[M]) -> frozenset[G]:
        r"""Return the common object extent $B' = \{g \in G \mid \forall m \in B,\ (g, m) \in I\}$."""
        return self._decode_objects(self._extent_mask(self._encode_attributes(attributes)))

    def closure(self, attributes: Iterable[M]) -> frozenset[M]:
        r"""Return the Galois attribute closure $B'' = (B')'$."""
        return self._decode_attributes(self._close_intent_mask(self._encode_attributes(attributes)))

    def _enumerate_concept_masks(self, max_concepts: int | None) -> list[tuple[int, int]]:
        if max_concepts is not None:
            _validate_positive_int(max_concepts, 'max_concepts')
        pairs: list[tuple[int, int]] = []
        cur: int | None = self._close_intent_mask(0)
        while cur is not None:
            pairs.append((self._extent_mask(cur), cur))
            if max_concepts is not None and len(pairs) > max_concepts:
                raise ValueError(
                    f'FormalContext exceeds max_concepts={max_concepts}. Pass a larger max_concepts or None.'
                )
            cur = _next_closure_step(cur, self._n_attr, self._close_intent_mask)
        pairs.sort(key=lambda p: (p[0].bit_count(), p[0]))
        return pairs

    def concepts(self, *, max_concepts: int | None = 10_000) -> tuple[FormalConcept[G, M], ...]:
        r"""Enumerate all formal concepts $(A, B)$ via Ganter's lectic NextClosure algorithm.

        Args:
            max_concepts: Guardrail cap on total concept count (`None` disables the cap; default `10_000`).

        Raises:
            ValueError: If `max_concepts < 1` or concept count exceeds `max_concepts`.
        """
        pairs = self._enumerate_concept_masks(max_concepts)
        return tuple(FormalConcept(self._decode_objects(ext), self._decode_attributes(inten)) for ext, inten in pairs)

    def concept_lattice(self, *, max_concepts: int | None = 1000) -> FiniteLattice[FormalConcept[G, M]]:
        r"""Construct the complete concept lattice $\underline{\mathfrak{B}}(\mathbb{K})$ ordered by extent inclusion.

        Args:
            max_concepts: Guardrail cap on total concept count (`None` disables the cap; default `1000`).

        Raises:
            ValueError: If `max_concepts < 1` or concept count exceeds `max_concepts`.
        """
        pairs = self._enumerate_concept_masks(max_concepts)
        concepts = tuple(
            FormalConcept(self._decode_objects(ext), self._decode_attributes(inten)) for ext, inten in pairs
        )
        ext_masks = tuple(ext for ext, _ in pairs)
        up_tuple = _inclusion_up_masks(ext_masks)
        down_tuple = _compute_down_masks(up_tuple)
        return FiniteLattice.from_poset(FinitePoset._from_masks(concepts, up_tuple, down_tuple))

    def _enumerate_dg_masks(self, max_implications: int | None) -> list[tuple[int, int]]:
        if max_implications is not None:
            _validate_positive_int(max_implications, 'max_implications')
        impl_pairs: list[tuple[int, int]] = []

        def lin_close(mask: int) -> int:
            return _lin_closure(mask, impl_pairs)

        cur: int | None = lin_close(0)
        while cur is not None:
            closed = self._close_intent_mask(cur)
            if closed != cur:
                impl_pairs.append((cur, closed))
                if max_implications is not None and len(impl_pairs) > max_implications:
                    raise ValueError(
                        f'Duquenne-Guigues basis exceeds max_implications={max_implications}. '
                        'Pass a larger max_implications or None.'
                    )
            cur = _next_closure_step(cur, self._n_attr, lin_close)
        return impl_pairs

    def pseudo_intents(self, *, max_implications: int | None = 10_000) -> tuple[frozenset[M], ...]:
        r"""Return all pseudo-intents of the context in Ganter lectic order.

        Args:
            max_implications: Guardrail cap on pseudo-intent count (`None` disables the cap; default `10_000`).
        """
        pairs = self._enumerate_dg_masks(max_implications)
        return tuple(self._decode_attributes(prem) for prem, _ in pairs)

    def duquenne_guigues_basis(self, *, max_implications: int | None = 10_000) -> tuple[Implication[M], ...]:
        r"""Compute the canonical minimum-cardinality Duquenne-Guigues implication basis.

        Args:
            max_implications: Guardrail cap on basis size (`None` disables the cap; default `10_000`).

        Returns:
            Tuple of `Implication[M]` rules $P \Rightarrow (P'' \setminus P)$ for every pseudo-intent $P$.

        Raises:
            ValueError: If `max_implications < 1` or basis size exceeds `max_implications`.
        """
        pairs = self._enumerate_dg_masks(max_implications)
        return tuple(
            Implication(
                premise=self._decode_attributes(prem),
                conclusion=self._decode_attributes(closed & ~prem),
            )
            for prem, closed in pairs
        )

    def galois_connection(self, *, max_elements: int = 1024) -> GaloisConnection[frozenset[G], frozenset[M]]:
        r"""Return the antitone Galois polarity $\mathcal{P}(G) \rightleftarrows \mathcal{P}(M)^{\mathrm{op}}$.

        Args:
            max_elements: Guardrail cap forwarded to `power_set_lattice` (default `1024`).

        Raises:
            ValueError: If $2^{|G|}$ or $2^{|M|}$ exceeds `max_elements`.
        """
        pow_g = power_set_lattice(self._objects, max_elements=max_elements)
        pow_m = power_set_lattice(self._attributes, max_elements=max_elements)
        return GaloisConnection.antitone(pow_g, pow_m, self.intent, self.extent, validate=True)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FormalContext):
            return NotImplemented
        if self._n_obj != other._n_obj or self._n_attr != other._n_attr:
            return False
        if self._obj_index.keys() != other._obj_index.keys() or self._attr_index.keys() != other._attr_index.keys():
            return False
        return all(
            self._decode_attributes(self._obj_int[i]) == other._decode_attributes(other._obj_int[other._obj_index[g]])
            for i, g in enumerate(self._objects)
        )

    def __hash__(self) -> int:
        if self._hash_cache is None:
            self._hash_cache = hash(
                (
                    frozenset(self._objects),
                    frozenset(self._attributes),
                    frozenset((g, self._decode_attributes(self._obj_int[i])) for i, g in enumerate(self._objects)),
                )
            )
        return self._hash_cache

    def __repr__(self) -> str:
        nnz = sum(m.bit_count() for m in self._obj_int)
        return f'FormalContext(|G|={self._n_obj}, |M|={self._n_attr}, |I|={nnz})'

    def _repr_latex_(self) -> str:
        nnz = sum(m.bit_count() for m in self._obj_int)
        return (
            f'$$\\mathbb{{K}} = (G, M, I), \\quad |G| = {self._n_obj}, '
            f'\\quad |M| = {self._n_attr}, \\quad |I| = {nnz}$$'
        )

    def _repr_html_(self) -> str:
        nnz = sum(m.bit_count() for m in self._obj_int)
        max_rows = min(self._n_obj, 8)
        max_cols = min(self._n_attr, 8)
        header_cells = ''.join(
            f"<th style='padding:2px 6px;border-bottom:1px solid #cbd5e1;color:#334155;'>"
            f'{html.escape(str(self._attributes[j]))}</th>'
            for j in range(max_cols)
        )
        if self._n_attr > max_cols:
            header_cells += "<th style='padding:2px 6px;border-bottom:1px solid #cbd5e1;color:#64748b;'>&hellip;</th>"

        body_rows: list[str] = []
        for i in range(max_rows):
            row_mask = self._obj_int[i]
            cells = ''.join(
                "<td style='padding:2px 6px;text-align:center;'>"
                f'{"&times;" if (row_mask >> j) & 1 else "&middot;"}</td>'
                for j in range(max_cols)
            )
            if self._n_attr > max_cols:
                cells += "<td style='padding:2px 6px;text-align:center;color:#64748b;'>&hellip;</td>"
            body_rows.append(
                f"<tr><td style='padding:2px 8px 2px 0;color:#475569;font-weight:600;'>"
                f'{html.escape(str(self._objects[i]))}</td>{cells}</tr>'
            )
        if self._n_obj > max_rows:
            body_rows.append(
                f"<tr><td colspan='{max_cols + 2}' style='padding:2px 0;color:#64748b;'>"
                f'&hellip; (+{self._n_obj - max_rows} more objects)</td></tr>'
            )

        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 640px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>FormalContext</div>"
            f"<div style='font-size: 12px; color: #64748b; margin-top: 2px;'>"
            f'|G| = <b>{self._n_obj}</b>, |M| = <b>{self._n_attr}</b>, |I| = <b>{nnz}</b></div>'
            "<table style='border-collapse: collapse; font-family: monospace; font-size: 12px; margin-top: 8px;'>"
            f'<thead><tr><th></th>{header_cells}</tr></thead>'
            f'<tbody>{"".join(body_rows)}</tbody>'
            '</table></div>'
        )
