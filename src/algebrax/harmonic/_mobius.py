r"""
Fast $O(n 2^n)$ Boolean-Lattice Zeta / Möbius Transforms and Join / Meet Convolutions.

Implements Yates / Sum-over-Subsets (SOS) bitmask transforms on $2^{[n]}$:
- `fast_zeta_transform`: Downward subset sum ($A \subseteq S$) or upward superset sum ($A \supseteq S$),
  supporting subtraction-free `Semiring` carriers (e.g., Tropical, Boolean) as well as rings.
- `fast_mobius_transform`: Exact inverse of `fast_zeta_transform` over Python arithmetic or any `Ring[V]`.
- `lattice_join_convolve`: Union convolution $(f *_\vee g)(S) = \sum_{A \cup B = S} f(A)g(B)$.
- `lattice_meet_convolve`: Intersection convolution $(f *_\wedge g)(S) = \sum_{A \cap B = S} f(A)g(B)$.
"""

from __future__ import annotations

from typing import Any, Literal, TypeVar

from algebrax.algebra._ring import Ring
from algebrax.algebra._semiring import Semiring
from algebrax.converters import make_zero_predicate
from algebrax.typing import SparseVector

V = TypeVar('V')


def _validate_bitmask_params(n_bits: int, max_bits: int, direction: str) -> int:
    if isinstance(max_bits, bool) or not isinstance(max_bits, int):
        raise TypeError(f'max_bits must be an int, got {type(max_bits).__name__}.')
    if max_bits < 0:
        raise ValueError(f'max_bits must be >= 0, got {max_bits}.')
    if isinstance(n_bits, bool) or not isinstance(n_bits, int):
        raise TypeError(f'n_bits must be an int, got {type(n_bits).__name__}.')
    if n_bits < 0:
        raise ValueError(f'n_bits must be >= 0, got {n_bits}.')
    if n_bits > max_bits:
        raise ValueError(
            f'n_bits={n_bits} exceeds safety cap max_bits={max_bits} (2^{n_bits} dense states). '
            'Pass a larger max_bits explicitly to override.'
        )
    if direction not in ('down', 'up'):
        raise ValueError(f"direction must be 'down' or 'up', got {direction!r}.")
    return 1 << n_bits


def _validate_bitmask_key(mask: int, size: int, name: str) -> None:
    if isinstance(mask, bool) or not isinstance(mask, int):
        raise TypeError(f'{name} bitmask key must be an int in [0, {size}), got {mask!r}.')
    if mask < 0 or mask >= size:
        raise ValueError(f'{name} bitmask key {mask} out of range [0, {size}).')


def _sos_inplace_plain(
    buf: list[Any],
    n_bits: int,
    size: int,
    direction: Literal['down', 'up'],
    invert: bool,
) -> None:
    if direction == 'down':
        if invert:
            for bit in range(n_bits):
                step = 1 << bit
                span = step << 1
                for start in range(0, size, span):
                    for low in range(start, start + step):
                        buf[low + step] = buf[low + step] - buf[low]
        else:
            for bit in range(n_bits):
                step = 1 << bit
                span = step << 1
                for start in range(0, size, span):
                    for low in range(start, start + step):
                        buf[low + step] = buf[low + step] + buf[low]
    else:
        if invert:
            for bit in range(n_bits):
                step = 1 << bit
                span = step << 1
                for start in range(0, size, span):
                    for low in range(start, start + step):
                        buf[low] = buf[low] - buf[low + step]
        else:
            for bit in range(n_bits):
                step = 1 << bit
                span = step << 1
                for start in range(0, size, span):
                    for low in range(start, start + step):
                        buf[low] = buf[low] + buf[low + step]


def _sos_inplace_op(
    buf: list[V],
    n_bits: int,
    size: int,
    direction: Literal['down', 'up'],
    op: Any,
) -> None:
    if direction == 'down':
        for bit in range(n_bits):
            step = 1 << bit
            span = step << 1
            for start in range(0, size, span):
                for low in range(start, start + step):
                    high = low + step
                    buf[high] = op(buf[high], buf[low])
    else:
        for bit in range(n_bits):
            step = 1 << bit
            span = step << 1
            for start in range(0, size, span):
                for low in range(start, start + step):
                    buf[low] = op(buf[low], buf[low + step])


def _load_plain_buffer(signal: SparseVector[int, Any], size: int, name: str) -> tuple[list[Any], bool]:
    buf: list[Any] = [0] * size
    has_nonzero = False
    for mask, val in signal.items():
        _validate_bitmask_key(mask, size, name)
        if isinstance(val, bool):
            raise TypeError(
                f'{name}[{mask}] cannot be bool when no semiring/ring is provided; pass semiring=BooleanSemiring().'
            )
        if val != 0:
            buf[mask] = val
            has_nonzero = True
    return buf, has_nonzero


def _load_semiring_buffer(
    signal: SparseVector[int, V],
    size: int,
    semiring: Semiring[V] | Ring[V],
    name: str,
) -> tuple[list[V], bool]:
    is_zero = make_zero_predicate(semiring)
    add_fn = semiring.add
    zero = semiring.zero
    rbuf: list[V] = [zero] * size
    has_nonzero = False
    for mask, val in signal.items():
        _validate_bitmask_key(mask, size, name)
        canon = add_fn(zero, val)
        if not is_zero(canon):
            rbuf[mask] = canon
            has_nonzero = True
    return rbuf, has_nonzero


def fast_zeta_transform(
    signal: SparseVector[int, V],
    n_bits: int,
    *,
    direction: Literal['down', 'up'] = 'down',
    semiring: Semiring[V] | Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute the $O(n 2^n)$ Fast Zeta Transform on Boolean lattice $2^{[n]}$.

    - ``direction='down'``: $(Z_{\downarrow} f)(S) = \bigoplus_{A \subseteq S} f(A)$ (subset sum).
    - ``direction='up'``: $(Z_{\uparrow} f)(S) = \bigoplus_{A \supseteq S} f(A)$ (superset sum).

    Supports subtraction-free ``Semiring`` carriers (e.g., Tropical, Boolean) as well as rings.
    """
    size = _validate_bitmask_params(n_bits, max_bits, direction)
    if semiring is not None and not isinstance(semiring, (Semiring, Ring)):
        raise TypeError(f'semiring must satisfy Semiring or Ring protocol, got {type(semiring).__name__}.')

    if semiring is None:
        buf, has_nonzero = _load_plain_buffer(signal, size, 'signal')
        if not has_nonzero:
            return {}
        _sos_inplace_plain(buf, n_bits, size, direction, invert=False)
        return {mask: val for mask, val in enumerate(buf) if val != 0}

    rbuf, has_nonzero = _load_semiring_buffer(signal, size, semiring, 'signal')
    if not has_nonzero:
        return {}
    _sos_inplace_op(rbuf, n_bits, size, direction, semiring.add)
    is_zero = make_zero_predicate(semiring)
    return {mask: val for mask, val in enumerate(rbuf) if not is_zero(val)}


def fast_mobius_transform(
    zeta_spectrum: SparseVector[int, V],
    n_bits: int,
    *,
    direction: Literal['down', 'up'] = 'down',
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute the $O(n 2^n)$ Fast Möbius Transform inverting :func:`fast_zeta_transform` on $2^{[n]}$."""
    size = _validate_bitmask_params(n_bits, max_bits, direction)
    if ring is not None and not isinstance(ring, Ring):
        raise TypeError(f'ring must satisfy Ring protocol, got {type(ring).__name__}.')

    if ring is None:
        buf, has_nonzero = _load_plain_buffer(zeta_spectrum, size, 'zeta_spectrum')
        if not has_nonzero:
            return {}
        _sos_inplace_plain(buf, n_bits, size, direction, invert=True)
        return {mask: val for mask, val in enumerate(buf) if val != 0}

    rbuf, has_nonzero = _load_semiring_buffer(zeta_spectrum, size, ring, 'zeta_spectrum')
    if not has_nonzero:
        return {}
    _sos_inplace_op(rbuf, n_bits, size, direction, ring.sub)
    is_zero = make_zero_predicate(ring)
    return {mask: val for mask, val in enumerate(rbuf) if not is_zero(val)}


def _boolean_lattice_convolve(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    direction: Literal['down', 'up'],
    ring: Ring[V] | None,
    max_bits: int,
) -> dict[int, V]:
    size = _validate_bitmask_params(n_bits, max_bits, direction)
    if ring is not None and not isinstance(ring, Ring):
        raise TypeError(f'ring must satisfy Ring protocol, got {type(ring).__name__}.')

    if ring is None:
        bf, nzf = _load_plain_buffer(f, size, 'f')
        bg, nzg = _load_plain_buffer(g, size, 'g')
        if not nzf or not nzg:
            return {}
        _sos_inplace_plain(bf, n_bits, size, direction, invert=False)
        _sos_inplace_plain(bg, n_bits, size, direction, invert=False)
        bh = [bf[i] * bg[i] for i in range(size)]
        if not any(v != 0 for v in bh):
            return {}
        _sos_inplace_plain(bh, n_bits, size, direction, invert=True)
        return {mask: val for mask, val in enumerate(bh) if val != 0}

    rf, nzf = _load_semiring_buffer(f, size, ring, 'f')
    rg, nzg = _load_semiring_buffer(g, size, ring, 'g')
    if not nzf or not nzg:
        return {}
    _sos_inplace_op(rf, n_bits, size, direction, ring.add)
    _sos_inplace_op(rg, n_bits, size, direction, ring.add)
    mul_fn = ring.mul
    is_zero = make_zero_predicate(ring)
    rh = [mul_fn(rf[i], rg[i]) for i in range(size)]
    if all(is_zero(v) for v in rh):
        return {}
    _sos_inplace_op(rh, n_bits, size, direction, ring.sub)
    return {mask: val for mask, val in enumerate(rh) if not is_zero(val)}


def lattice_join_convolve(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    *,
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute subset union (join) convolution $(f *_\vee g)(S) = \sum_{A \cup B = S} f(A)g(B)$."""
    return _boolean_lattice_convolve(f, g, n_bits, 'down', ring, max_bits)


def lattice_meet_convolve(
    f: SparseVector[int, V],
    g: SparseVector[int, V],
    n_bits: int,
    *,
    ring: Ring[V] | None = None,
    max_bits: int = 20,
) -> dict[int, V]:
    r"""Compute subset intersection (meet) convolution $(f *_\wedge g)(S) = \sum_{A \cap B = S} f(A)g(B)$."""
    return _boolean_lattice_convolve(f, g, n_bits, 'up', ring, max_bits)


__all__ = [
    'fast_mobius_transform',
    'fast_zeta_transform',
    'lattice_join_convolve',
    'lattice_meet_convolve',
]
