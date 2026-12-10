r"""
Shared exact integer number-theory primitives for finite fields, Stickelberger solvers, and NTTs.

Provides zero-dependency, pure-Python arithmetic routines:
- `is_probable_prime`: Deterministic 13-base Miller-Rabin primality test for all integers
  below $3{,}317{,}044{,}064{,}679{,}887{,}385{,}961{,}981 \approx 3.317 \times 10^{24}$
  (covering all 64-bit integers and beyond; strong probable-prime test above that threshold).
- `pollard_rho`: Pollard's rho composite integer factorization.
- `prime_factorization`: Complete sorted prime factorization $\{p_i: e_i\}$ of positive integers.
- `int_divisors`: Sorted positive divisors of non-zero integers derived from prime factorization.
"""

from __future__ import annotations

import math

# Deterministic Miller-Rabin base set up to psi_13 = 3,317,044,064,679,887,385,961,981 (Sorenson & Webster, 2017)
_SMALL_PRIMES: tuple[int, ...] = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


def is_probable_prime(n: int) -> bool:
    """Return True if integer ``n >= 2`` passes the 13-base Miller-Rabin test.

    Mathematically exact (deterministic) for all ``n < 3_317_044_064_679_887_385_961_981``
    (including all 64-bit integers) and a strong probable-prime test above that threshold.
    Returns False for booleans, non-integers, and integers ``< 2``.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for a in _SMALL_PRIMES:
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_rho(n: int) -> int:
    """Return a non-trivial factor of composite integer ``n > 1`` via Pollard's rho."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f'pollard_rho requires an int, got {type(n).__name__}.')
    if n <= 1:
        raise ValueError(f'pollard_rho requires an integer n > 1, got {n}.')
    if n % 2 == 0:
        return 2
    # Check exact square first so rho never stalls on p^2
    root = math.isqrt(n)
    if root * root == n:
        return root
    for c in range(1, 64):
        x = 2
        y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if 1 < d < n:
            return d
    # Fallback trial division if rho stalls
    for d in range(3, root + 1, 2):
        if n % d == 0:
            return d
    return n


def prime_factorization(n: int) -> dict[int, int]:
    """Return sorted exact prime factorization ``{p: exponent}`` of positive integer ``n >= 1``."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f'prime_factorization requires an int, got {type(n).__name__}.')
    if n <= 0:
        raise ValueError(f'prime_factorization requires a positive integer n >= 1, got {n}.')
    factors: dict[int, int] = {}
    if n == 1:
        return factors
    for p in _SMALL_PRIMES:
        while n % p == 0:
            factors[p] = factors.get(p, 0) + 1
            n //= p
    stack = [n] if n > 1 else []
    while stack:
        cur = stack.pop()
        if cur == 1:
            continue
        if is_probable_prime(cur):
            factors[cur] = factors.get(cur, 0) + 1
            continue
        d = pollard_rho(cur)
        if d == cur:
            factors[cur] = factors.get(cur, 0) + 1
            continue
        stack.append(d)
        stack.append(cur // d)
    return dict(sorted(factors.items()))


def int_divisors(n: int) -> list[int]:
    """Return all positive divisors of a non-zero integer ``n`` in ascending order."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f'int_divisors requires an int, got {type(n).__name__}.')
    if n == 0:
        raise ValueError('int_divisors is undefined for n = 0 (infinitely many positive divisors).')
    divisors = [1]
    for p, exp in prime_factorization(abs(n)).items():
        next_divs: list[int] = []
        p_pow = 1
        for _ in range(exp + 1):
            for d in divisors:
                next_divs.append(d * p_pow)
            p_pow *= p
        divisors = next_divs
    divisors.sort()
    return divisors
