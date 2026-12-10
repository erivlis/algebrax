r"""
Exact Cyclic and Negacyclic Number-Theoretic Transforms (NTT) over prime finite fields $\mathbb{F}_p$.

Provides bit-exact integer spectral transforms without IEEE-754 floating-point drift:
- `find_primitive_root_of_unity`: Exact primitive $n$-th root of unity $\omega \in \mathbb{F}_p^\times$.
- `ntt` / `intt`: $O(n \log n)$ radix-2 Cooley-Tukey (with exact general-$n$ fallback) cyclic
  ($\mathbb{F}_p[x]/\langle x^n - 1 \rangle$) and negacyclic ($\mathbb{F}_p[x]/\langle x^n + 1 \rangle$)
  Number-Theoretic Transforms.
- `ntt_convolve`: Exact modular cyclic or negacyclic polynomial multiplication via NTT.
"""

from __future__ import annotations

from algebrax.algebra._field import ModularField
from algebrax.algebra._number_theory import prime_factorization
from algebrax.typing import SparseVector


def _validate_int_positive(val: int, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f'{name} must be an int, got {type(val).__name__}.')
    if val < 1:
        raise ValueError(f'{name} must be >= 1, got {val}.')
    return val


def _validate_prime_and_size(prime: int, n: int, negacyclic: bool, max_n: int) -> ModularField:
    _validate_int_positive(n, 'n')
    _validate_int_positive(max_n, 'max_n')
    if n > max_n:
        raise ValueError(f'Transform size n={n} exceeds safety cap max_n={max_n}.')
    if not isinstance(negacyclic, bool):
        raise TypeError(f'negacyclic must be a bool, got {type(negacyclic).__name__}.')
    if isinstance(prime, bool) or not isinstance(prime, int):
        raise TypeError(f'prime must be an int, got {type(prime).__name__}.')
    return ModularField(prime)


def _validate_primitive_root(prime: int, order: int, root: int) -> int:
    """Validate that ``root`` (reduced mod ``prime``) is a true primitive ``order``-th root of unity."""
    if isinstance(root, bool) or not isinstance(root, int):
        raise TypeError(f'Root of unity omega must be an int, got {type(root).__name__}.')
    w = root % prime
    if w == 0:
        raise ValueError(f'Root of unity must be non-zero modulo {prime}, got {root}.')
    if pow(w, order, prime) != 1:
        raise ValueError(f'omega={root} is not a {order}-th root of unity modulo {prime}.')
    if order > 1:
        for q in prime_factorization(order):
            if pow(w, order // q, prime) == 1:
                raise ValueError(
                    f'omega={root} is not a primitive {order}-th root of unity modulo {prime}: '
                    f'omega^{order // q} == 1 (mod {prime}).'
                )
    return w


def _signal_to_mod_buffer(signal: SparseVector[int, int], n: int, prime: int, name: str) -> tuple[list[int], bool]:
    buf = [0] * n
    has_nonzero = False
    for k, v in signal.items():
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f'{name} index must be an int in [0, {n}), got {k!r}.')
        if k < 0 or k >= n:
            raise ValueError(f'{name} index {k} out of range for transform size n={n}.')
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError(f'{name}[{k}] must be an int, got {type(v).__name__}.')
        vm = v % prime
        if vm != 0:
            buf[k] = vm
            has_nonzero = True
    return buf, has_nonzero


def _ntt_radix2_inplace(a: list[int], root: int, prime: int) -> list[int]:
    """Iterative in-place bit-reversal Cooley-Tukey radix-2 NTT in O(n log n)."""
    n = len(a)
    if n <= 1:
        return a

    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]

    length = 2
    while length <= n:
        wlen = pow(root, n // length, prime)
        half = length >> 1
        twiddles = [1] * half
        w = 1
        for k in range(1, half):
            w = (w * wlen) % prime
            twiddles[k] = w
        for start in range(0, n, length):
            u0 = a[start]
            v0 = a[start + half]
            a[start] = (u0 + v0) % prime
            a[start + half] = (u0 - v0) % prime
            for k in range(1, half):
                u = a[start + k]
                v = (a[start + k + half] * twiddles[k]) % prime
                a[start + k] = (u + v) % prime
                a[start + k + half] = (u - v) % prime
        length <<= 1
    return a


def _ntt_general(values: list[int], root: int, prime: int) -> list[int]:
    """Exact modular DFT fallback for arbitrary n | (prime - 1)."""
    n = len(values)
    if n <= 1:
        return values
    nz = [(j, v) for j, v in enumerate(values) if v != 0]
    if not nz:
        return [0] * n

    w_pows = [1] * n
    cur = 1
    for i in range(1, n):
        cur = (cur * root) % prime
        w_pows[i] = cur

    out = [0] * n
    for k in range(n):
        acc = 0
        for j, v in nz:
            acc += v * w_pows[(j * k) % n]
        out[k] = acc % prime
    return out


def _ntt_core(values: list[int], root: int, prime: int) -> list[int]:
    n = len(values)
    if (n & (n - 1)) == 0:
        return _ntt_radix2_inplace(values, root, prime)
    return _ntt_general(values, root, prime)


def _ntt_dense_forward(
    buf: list[int],
    n: int,
    prime: int,
    cyclic_root: int,
    psi: int,
    negacyclic: bool,
) -> list[int]:
    if negacyclic:
        psi_pow = 1
        for j in range(n):
            if buf[j] != 0:
                buf[j] = (buf[j] * psi_pow) % prime
            psi_pow = (psi_pow * psi) % prime
    return _ntt_core(buf, cyclic_root, prime)


def _ntt_dense_inverse_to_sparse(
    buf: list[int],
    n: int,
    prime: int,
    inv_cyclic_root: int,
    psi_inv: int,
    negacyclic: bool,
) -> dict[int, int]:
    out = _ntt_core(buf, inv_cyclic_root, prime)
    inv_n = pow(n, -1, prime)
    result: dict[int, int] = {}
    if negacyclic:
        psi_inv_pow = 1
        for j, v in enumerate(out):
            if v != 0:
                val = (v * inv_n % prime) * psi_inv_pow % prime
                if val != 0:
                    result[j] = val
            psi_inv_pow = (psi_inv_pow * psi_inv) % prime
    else:
        for j, v in enumerate(out):
            if v != 0:
                val = (v * inv_n) % prime
                if val != 0:
                    result[j] = val
    return result


def find_primitive_root_of_unity(prime: int, n: int) -> int:
    r"""Find an exact primitive $n$-th root of unity $\omega \in \mathbb{F}_p^\times$ (requires $n \mid (p - 1)$)."""
    if isinstance(prime, bool) or not isinstance(prime, int):
        raise TypeError(f'prime must be an int, got {type(prime).__name__}.')
    field = ModularField(prime)
    return field.nth_root_of_unity(n)


def ntt(
    signal: SparseVector[int, int],
    n: int,
    prime: int,
    omega: int | None = None,
    *,
    negacyclic: bool = False,
    max_n: int = 1 << 20,
) -> dict[int, int]:
    r"""Compute the exact Number-Theoretic Transform over $\mathbb{F}_p$.

    - When ``negacyclic=False`` (default): cyclic NTT in $\mathbb{F}_p[x]/\langle x^n - 1 \rangle$
      requiring $n \mid (p - 1)$, $X[k] = \sum_{j=0}^{n-1} x[j]\,\omega^{jk} \bmod p$.
    - When ``negacyclic=True``: negacyclic NTT in $\mathbb{F}_p[x]/\langle x^n + 1 \rangle$
      requiring $2n \mid (p - 1)$ with primitive $2n$-th root $\psi$ ($\psi^2 \equiv \omega \pmod p$),
      pre-twisting $x[j] \mapsto x[j]\psi^j$ prior to cyclic NTT. When ``omega`` is supplied, it
      is reduced modulo ``prime`` and validated as a primitive $n$-th (or $2n$-th) root of unity.

    Uses $O(n \log n)$ radix-2 Cooley-Tukey butterflies when $n$ is a power of 2 and exact
    fallback for arbitrary $n \mid (p - 1)$.
    """
    field = _validate_prime_and_size(prime, n, negacyclic, max_n)
    buf, has_nonzero = _signal_to_mod_buffer(signal, n, prime, 'signal')

    if negacyclic:
        order = 2 * n
        if (prime - 1) % order != 0:
            raise ValueError(
                f'Negacyclic NTT of size {n} requires 2n={order} to divide p - 1 = {prime - 1}.'
            )
        psi = field.nth_root_of_unity(order) if omega is None else _validate_primitive_root(prime, order, omega)
        cyclic_root = (psi * psi) % prime
    else:
        if (prime - 1) % n != 0:
            raise ValueError(f'Cyclic NTT of size {n} requires n={n} to divide p - 1 = {prime - 1}.')
        psi = 1
        cyclic_root = field.nth_root_of_unity(n) if omega is None else _validate_primitive_root(prime, n, omega)

    if not has_nonzero:
        return {}
    out = _ntt_dense_forward(buf, n, prime, cyclic_root, psi, negacyclic)
    return {k: v for k, v in enumerate(out) if v != 0}


def intt(
    spectrum: SparseVector[int, int],
    n: int,
    prime: int,
    omega: int | None = None,
    *,
    negacyclic: bool = False,
    max_n: int = 1 << 20,
) -> dict[int, int]:
    r"""Compute the exact Inverse Number-Theoretic Transform (cyclic or negacyclic) over $\mathbb{F}_p$.

    When ``omega`` is supplied, it is reduced modulo ``prime`` and validated as a primitive
    $n$-th (or $2n$-th when ``negacyclic=True``) root of unity.
    """
    field = _validate_prime_and_size(prime, n, negacyclic, max_n)
    buf, has_nonzero = _signal_to_mod_buffer(spectrum, n, prime, 'spectrum')

    if negacyclic:
        order = 2 * n
        if (prime - 1) % order != 0:
            raise ValueError(
                f'Inverse negacyclic NTT of size {n} requires 2n={order} to divide p - 1 = {prime - 1}.'
            )
        psi = field.nth_root_of_unity(order) if omega is None else _validate_primitive_root(prime, order, omega)
        cyclic_root = (psi * psi) % prime
        psi_inv = pow(psi, -1, prime)
    else:
        if (prime - 1) % n != 0:
            raise ValueError(f'Inverse cyclic NTT of size {n} requires n={n} to divide p - 1 = {prime - 1}.')
        cyclic_root = field.nth_root_of_unity(n) if omega is None else _validate_primitive_root(prime, n, omega)
        psi_inv = 1

    if not has_nonzero:
        return {}
    inv_root = pow(cyclic_root, -1, prime)
    return _ntt_dense_inverse_to_sparse(buf, n, prime, inv_root, psi_inv, negacyclic)


def ntt_convolve(
    a: SparseVector[int, int],
    b: SparseVector[int, int],
    n: int,
    prime: int = 998244353,
    *,
    negacyclic: bool = False,
    max_n: int = 1 << 20,
) -> dict[int, int]:
    r"""Compute exact convolution in $\mathbb{F}_p[x]/\langle x^n - 1 \rangle$ (or $\langle x^n + 1 \rangle$)."""
    field = _validate_prime_and_size(prime, n, negacyclic, max_n)
    root_order = 2 * n if negacyclic else n
    if (prime - 1) % root_order != 0:
        label = 'Negacyclic' if negacyclic else 'Cyclic'
        raise ValueError(f'{label} NTT convolution of size {n} requires {root_order} to divide p - 1 = {prime - 1}.')

    buf_a, nz_a = _signal_to_mod_buffer(a, n, prime, 'a')
    buf_b, nz_b = _signal_to_mod_buffer(b, n, prime, 'b')
    if not nz_a or not nz_b:
        return {}

    root = field.nth_root_of_unity(root_order)
    if negacyclic:
        psi = root
        cyclic_root = (psi * psi) % prime
        psi_inv = pow(psi, -1, prime)
    else:
        psi = 1
        cyclic_root = root
        psi_inv = 1

    fa = _ntt_dense_forward(buf_a, n, prime, cyclic_root, psi, negacyclic)
    fb = _ntt_dense_forward(buf_b, n, prime, cyclic_root, psi, negacyclic)
    fc = [(fa[i] * fb[i]) % prime for i in range(n)]
    if not any(fc):
        return {}
    inv_root = pow(cyclic_root, -1, prime)
    return _ntt_dense_inverse_to_sparse(fc, n, prime, inv_root, psi_inv, negacyclic)


__all__ = [
    'find_primitive_root_of_unity',
    'intt',
    'ntt',
    'ntt_convolve',
]
