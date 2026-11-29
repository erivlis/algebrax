"""Built-in semiring catalog registry and domain taxonomy metadata.

Projects the 33 canonical semiring classes and their domain tags as read-only
`MappingProxyType` views directly from `algebrax.registry` (single source of truth).
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import cache
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from algebrax.algebra._semiring import Semiring

    DOMAIN_TAGS: Mapping[str, str]

_LEGACY_SEMIRING_KEYS: Mapping[str, str] = MappingProxyType({
    'MonoidAlgebraSemiring': 'MonoidAlgebra',
    'QuotientMonoidAlgebraSemiring': 'QuotientMonoidAlgebra',
})

_LEGACY_TO_REGISTRY_KEYS: Mapping[str, str] = MappingProxyType({
    legacy: canonical for canonical, legacy in _LEGACY_SEMIRING_KEYS.items()
})


@cache
def semiring_catalog() -> Mapping[str, type[Semiring[Any]]]:
    """Return a read-only registry mapping the 33 built-in semiring keys to their classes."""
    from algebrax.registry import catalog

    projected: dict[str, type[Semiring[Any]]] = {}
    for key, entry in catalog(tag='semiring-catalog').items():
        legacy_key = _LEGACY_SEMIRING_KEYS.get(key, key)
        projected[legacy_key] = entry.product_type
    return MappingProxyType(projected)


@cache
def _build_domain_tags() -> Mapping[str, str]:
    """Project read-only `key -> domain` tags for the 33 built-in semiring catalog keys."""
    from algebrax.registry import catalog

    tags: dict[str, str] = {}
    for key, entry in catalog(tag='semiring-catalog').items():
        legacy_key = _LEGACY_SEMIRING_KEYS.get(key, key)
        tags[legacy_key] = entry.domain
    return MappingProxyType(tags)


def __getattr__(name: str) -> Any:
    if name == 'DOMAIN_TAGS':
        return _build_domain_tags()
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


__all__ = [
    'DOMAIN_TAGS',
    'semiring_catalog',
]
