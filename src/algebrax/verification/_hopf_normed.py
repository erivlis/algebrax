"""Normed spaces, inner product spaces, Banach contractions, coalgebras, bialgebras, and Hopf verifiers."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Mapping
from decimal import Decimal
from fractions import Fraction
from typing import Any, TypeVar

from algebrax.algebra import Semiring
from algebrax.algebra._hopf import Bialgebra, Coalgebra, HopfAlgebra
from algebrax.algebra._normed import InnerProductSpace, NormedSpace
from algebrax.converters import make_zero_predicate
from algebrax.verification._common import _contains_nan, _float_equal, _require_samples, semiring_elements_equal
from algebrax.verification._magma_group import verify_add_comm_group_laws, verify_monoid_laws

C = TypeVar('C')
R = TypeVar('R')
V = TypeVar('V')

# =============================================================================
# Normed Spaces, Inner Products & Banach Contractions
# =============================================================================


_NUMERIC_SCALARS = (int, float, complex, Fraction, Decimal)


def _scalar_magnitude(r: Any) -> float:
    """Return the numeric magnitude |r| as a float for scalar homogeneity checks."""
    if isinstance(r, _NUMERIC_SCALARS) and not isinstance(r, bool):
        return float(abs(r))
    try:
        return float(abs(r))
    except TypeError:
        return 1.0


def _combine_inner_linear(space: Any, r: Any, uw: Any, vw: Any) -> Any:
    """Compute r * <u, w> + <v, w> safely across float, complex, Fraction, and Decimal scalars."""
    if (
        isinstance(r, _NUMERIC_SCALARS)
        and isinstance(uw, _NUMERIC_SCALARS)
        and isinstance(vw, _NUMERIC_SCALARS)
        and not isinstance(r, bool)
        and not isinstance(uw, bool)
        and not isinstance(vw, bool)
    ):
        has_decimal = isinstance(r, Decimal) or isinstance(uw, Decimal) or isinstance(vw, Decimal)
        has_non_dec = any(isinstance(x, (float, complex, Fraction)) for x in (r, uw, vw))
        if has_decimal and has_non_dec:
            has_complex = isinstance(r, complex) or isinstance(uw, complex) or isinstance(vw, complex)
            cast: Any = complex if has_complex else float
            return cast(r) * cast(uw) + cast(vw)
        return r * uw + vw
    return space.add(space.smul(r, uw), vw)


def verify_triangle_inequality(
    space: NormedSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-9,
) -> bool:
    r"""Verify the triangle inequality $\|u + v\| \le \|u\| + \|v\| + \text{tol}$."""
    sum_uv = space.add(u, v)
    norm_sum = float(space.norm(sum_uv))
    bound = float(space.norm(u)) + float(space.norm(v))
    return math.isfinite(norm_sum) and math.isfinite(bound) and norm_sum <= bound + tol


def verify_cauchy_schwarz(
    space: InnerProductSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-9,
) -> bool:
    r"""Verify the Cauchy-Schwarz inequality.

    $|\langle u, v \rangle|^2 \le \langle u, u \rangle \langle v, v \rangle + \text{tol}$.
    """
    inner_uv = space.inner(u, v)
    lhs = abs(inner_uv) ** 2 if isinstance(inner_uv, complex) else float(inner_uv) ** 2

    inner_uu = space.inner(u, u)
    inner_vv = space.inner(v, v)
    rhs = float(inner_uu.real if isinstance(inner_uu, complex) else inner_uu) * float(
        inner_vv.real if isinstance(inner_vv, complex) else inner_vv
    )
    return math.isfinite(lhs) and math.isfinite(rhs) and lhs <= rhs + tol


def verify_parallelogram_law(
    space: InnerProductSpace[Any, V],
    u: V,
    v: V,
    tol: float = 1e-7,
) -> bool:
    r"""Verify the parallelogram law: $\|u + v\|^2 + \|u - v\|^2 \approx 2(\|u\|^2 + \|v\|^2)$."""
    sum_uv = space.add(u, v)
    diff_uv = space.sub(u, v)
    norm_sum_sq = float(space.norm(sum_uv)) ** 2
    norm_diff_sq = float(space.norm(diff_uv)) ** 2
    lhs = norm_sum_sq + norm_diff_sq

    norm_u_sq = float(space.norm(u)) ** 2
    norm_v_sq = float(space.norm(v)) ** 2
    rhs = 2.0 * (norm_u_sq + norm_v_sq)

    return math.isfinite(lhs) and math.isfinite(rhs) and math.isclose(lhs, rhs, rel_tol=tol, abs_tol=tol)


def verify_contraction_constant(
    space: NormedSpace[Any, V],
    operator: Callable[[V], V],
    samples: Iterable[V],
    gamma: float,
    tol: float = 1e-9,
    min_count: int = 2,
) -> bool:
    r"""Verify that operator $T$ satisfies $\|T(u) - T(v)\| \le \gamma \|u - v\| + \text{tol}$ for all sample pairs."""
    if not (math.isfinite(gamma) and 0.0 <= gamma < 1.0):
        raise ValueError(f'Contraction constant gamma must be finite and in [0, 1), got {gamma}')

    elements = _require_samples(samples, min_count=min_count)
    n = len(elements)
    for i in range(n):
        for j in range(i + 1, n):
            u, v = elements[i], elements[j]
            d_in = float(space.distance(u, v))
            d_out = float(space.distance(operator(u), operator(v)))
            if not (math.isfinite(d_in) and math.isfinite(d_out) and d_out <= gamma * d_in + tol):
                return False
    return True


def verify_normed_space_laws(
    space: NormedSpace[R, V],
    r_samples: Iterable[R],
    v_samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a NormedSpace:
    - Non-negativity: $\|v\| \ge 0$
    - Zero norm: $\|\mathbf{0}\| \approx 0$
    - Positive definiteness: $v \not\approx \mathbf{0} \implies \|v\| > 0$
    - Absolute scalability: $\|\alpha \cdot_s v\| \approx |\alpha| \cdot \|v\|$
    - Triangle inequality: $\|u + v\| \le \|u\| + \|v\|$
    """
    v_elements = _require_samples(v_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    non_zero_vectors = [v for v in v_elements if not semiring_elements_equal(v, space.zero, tol)]
    if not non_zero_vectors:
        raise ValueError('Normed space verification requires at least 1 non-zero sample vector.')

    non_neg = True
    pos_def = True
    zero_norm = _float_equal(float(space.norm(space.zero)), 0.0, tol)
    for v in v_elements:
        nv = float(space.norm(v))
        if not (math.isfinite(nv) and nv >= -tol):
            non_neg = False
            break
    for v in non_zero_vectors:
        nv = float(space.norm(v))
        if not (math.isfinite(nv) and nv > 0.0):
            pos_def = False
            break

    scalability = True
    for r in r_elements:
        r_mag = _scalar_magnitude(r)
        for v in v_elements:
            scaled = space.smul(r, v)
            norm_scaled = float(space.norm(scaled))
            expected = r_mag * float(space.norm(v))
            if not _float_equal(norm_scaled, expected, tol):
                scalability = False
                break
        if not scalability:
            break

    tri = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_triangle_inequality(space, u, v, tol):
            tri = False
            break

    return {
        'non_negativity': non_neg,
        'zero_norm': zero_norm,
        'positive_definiteness': pos_def,
        'absolute_scalability': scalability,
        'triangle_inequality': tri,
    }


def verify_inner_product_space_laws(
    space: InnerProductSpace[R, V],
    r_samples: Iterable[R],
    v_samples: Iterable[V],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of an InnerProductSpace:
    - All NormedSpace axioms
    - Cauchy-Schwarz inequality: $|\langle u, v \rangle|^2 \le \langle u, u \rangle \langle v, v \rangle$
    - Parallelogram law: $\|u+v\|^2 + \|u-v\|^2 \approx 2(\|u\|^2 + \|v\|^2)$
    - Symmetry / Conjugate symmetry: $\langle u, v \rangle \approx \overline{\langle v, u \rangle}$
    - Linearity in first argument:
      $\langle \alpha u + v, w \rangle \approx \alpha \langle u, w \rangle + \langle v, w \rangle$
    """
    v_elements = _require_samples(v_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_normed_space_laws(space, r_elements, v_elements, tol, min_count=min_count)

    cs = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_cauchy_schwarz(space, u, v, tol):
            cs = False
            break

    pl = True
    for u, v in itertools.combinations(v_elements, 2):
        if not verify_parallelogram_law(space, u, v, tol):
            pl = False
            break

    sym = True
    for u, v in itertools.combinations(v_elements, 2):
        uv = space.inner(u, v)
        vu = space.inner(v, u)
        if isinstance(vu, complex):
            vu = vu.conjugate()
        if not semiring_elements_equal(uv, vu, tol):
            sym = False
            break

    lin = True
    for w in v_elements:
        for r in r_elements:
            for u, v in itertools.combinations(v_elements, 2):
                lhs = space.inner(space.add(space.smul(r, u), v), w)
                uw = space.inner(u, w)
                vw = space.inner(v, w)
                rhs = _combine_inner_linear(space, r, uw, vw)
                if not semiring_elements_equal(lhs, rhs, tol):
                    lin = False
                    break
            if not lin:
                break
        if not lin:
            break

    res['cauchy_schwarz'] = cs
    res['parallelogram_law'] = pl
    res['conjugate_symmetry'] = sym
    res['first_argument_linearity'] = lin
    return res


# =============================================================================
# Coalgebra, Bialgebra & Hopf Algebra Axiom Verifiers
# =============================================================================


def _coeff_semiring(coalgebra: Any) -> Semiring[Any] | None:
    for attr in ('coeff_semiring', 'field'):
        sr = getattr(coalgebra, attr, None)
        if isinstance(sr, Semiring):
            return sr
    return None


def _carrier_basis(val: Any, sr: Semiring[Any] | None = None) -> Mapping[Any, Any]:
    """Lift a coproduct basis key into a sparse-dict carrier element, or pass Mapping carriers through.

    Note:
        This shared carrier-lifting convention is used by `verify_coassociativity`,
        `verify_counitality`, `verify_antipode_axiom`, and `_tensor_mul_generic`.
        It assumes `Coalgebra` / `Bialgebra` / `HopfAlgebra` carriers are sparse
        `Mapping[BasisKey, Coeff]` representations (such as `dict` linear combinations
        or `SparseMPoly`), while coproduct keys `(u, v)` may be bare basis keys that
        need lifting to `{key: 1}` before re-entering `coproduct`, `counit`, `mul`,
        or `antipode`. Any future non-mapping `Bialgebra` carrier will require
        explicit basis embedding support rather than dict lifting.
    """
    if isinstance(val, Mapping):
        return val
    return {val: sr.one if sr is not None else 1.0}


def _to_scalar(val: Any) -> float | complex:
    if isinstance(val, complex):
        return val
    return float(val)


def _scalar_close(a: Any, b: Any, tol: float) -> bool:
    return semiring_elements_equal(a, b, tol)


def _accumulate_tensor_term(
    acc: dict[tuple[Any, Any, Any], Any],
    key: tuple[Any, Any, Any],
    alpha: Any,
    beta: Any,
    sr: Semiring[Any] | None,
) -> None:
    if sr is not None:
        prod = sr.mul(alpha, beta)
        acc[key] = sr.add(acc[key], prod) if key in acc else prod
    else:
        acc[key] = acc.get(key, 0.0) + _to_scalar(alpha) * _to_scalar(beta)


def _clean_sparse(val: Any, tol: float, sr: Semiring[Any] | None = None) -> Any:
    if isinstance(val, dict):
        if sr is not None:
            is_zero = make_zero_predicate(sr, tol=tol)
            return {k: v for k, v in val.items() if _contains_nan(v) or not is_zero(v)}
        cleaned: dict[Any, Any] = {}
        for k, v in val.items():
            if _contains_nan(v):
                cleaned[k] = v
            elif isinstance(v, (int, float, complex)) and not isinstance(v, bool):
                mag = abs(v)
                if not (math.isfinite(mag) and mag <= tol):
                    cleaned[k] = v
            else:
                cleaned[k] = v
        return cleaned
    return val


def verify_coassociativity(
    coalgebra: Coalgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify that $(\Delta \otimes \mathrm{id}) \circ \Delta(c) == (\mathrm{id} \otimes \Delta) \circ \Delta(c)$."""
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(coalgebra)
    for c in elements:
        delta_c = coalgebra.coproduct(c)

        # 1. Left parenthesization: (Delta (x) id) Delta(c)
        tensor_left: dict[tuple[Any, Any, Any], Any] = {}
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            delta_u = coalgebra.coproduct(u_basis)
            for (x, y), beta in delta_u.items():
                _accumulate_tensor_term(tensor_left, (x, y, v), alpha, beta, sr)

        # 2. Right parenthesization: (id (x) Delta) Delta(c)
        tensor_right: dict[tuple[Any, Any, Any], Any] = {}
        for (u, v), alpha in delta_c.items():
            v_basis = _carrier_basis(v, sr)
            delta_v = coalgebra.coproduct(v_basis)
            for (y, z), gamma in delta_v.items():
                _accumulate_tensor_term(tensor_right, (u, y, z), alpha, gamma, sr)

        tl_clean = _clean_sparse(tensor_left, tol, sr)
        tr_clean = _clean_sparse(tensor_right, tol, sr)

        if not semiring_elements_equal(tl_clean, tr_clean, tol):
            return False

    return True


def verify_counitality(
    coalgebra: Coalgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify counitality:
    $(\epsilon \otimes \mathrm{id})\Delta(c) == c == (\mathrm{id} \otimes \epsilon)\Delta(c)$.
    """
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(coalgebra)
    for c in elements:
        delta_c = coalgebra.coproduct(c)

        # Left counitality: sum_{(u, v)} alpha * epsilon(u) * v
        left_eval = coalgebra.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            eps_u = coalgebra.counit(u_basis)
            coeff = sr.mul(alpha, eps_u) if sr is not None else _to_scalar(alpha) * _to_scalar(eps_u)
            scaled_v = coalgebra.smul(coeff, v_basis)
            left_eval = coalgebra.add(left_eval, scaled_v)

        c_clean = _clean_sparse(c, tol, sr)
        if not semiring_elements_equal(_clean_sparse(left_eval, tol, sr), c_clean, tol):
            return False

        # Right counitality: sum_{(u, v)} alpha * epsilon(v) * u
        right_eval = coalgebra.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            eps_v = coalgebra.counit(v_basis)
            coeff = sr.mul(alpha, eps_v) if sr is not None else _to_scalar(alpha) * _to_scalar(eps_v)
            scaled_u = coalgebra.smul(coeff, u_basis)
            right_eval = coalgebra.add(right_eval, scaled_u)

        if not semiring_elements_equal(_clean_sparse(right_eval, tol, sr), c_clean, tol):
            return False

    return True


def verify_antipode_axiom(
    hopf: HopfAlgebra[Any, C],
    samples: Iterable[C],
    tol: float = 1e-9,
) -> bool:
    r"""Verify the antipode axiom:
    $$\sum S(c_{(1)}) \cdot c_{(2)} = \epsilon(c) \mathbf{1} = \sum c_{(1)} \cdot S(c_{(2)})$$
    """
    elements = _require_samples(samples, min_count=1)
    sr = _coeff_semiring(hopf)
    one = hopf.one
    for c in elements:
        delta_c = hopf.coproduct(c)
        eps_c = hopf.counit(c)
        expected = hopf.smul(eps_c, one)

        # Left condition: sum S(u) * v
        left_val = hopf.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            s_u = hopf.antipode(u_basis)
            prod = hopf.mul(s_u, v_basis)
            scaled = hopf.smul(alpha if sr is not None else _to_scalar(alpha), prod)
            left_val = hopf.add(left_val, scaled)

        exp_clean = _clean_sparse(expected, tol, sr)
        if not semiring_elements_equal(_clean_sparse(left_val, tol, sr), exp_clean, tol):
            return False

        # Right condition: sum u * S(v)
        right_val = hopf.zero
        for (u, v), alpha in delta_c.items():
            u_basis = _carrier_basis(u, sr)
            v_basis = _carrier_basis(v, sr)
            s_v = hopf.antipode(v_basis)
            prod = hopf.mul(u_basis, s_v)
            scaled = hopf.smul(alpha if sr is not None else _to_scalar(alpha), prod)
            right_val = hopf.add(right_val, scaled)

        if not semiring_elements_equal(_clean_sparse(right_val, tol, sr), exp_clean, tol):
            return False

    return True


def verify_coalgebra_laws(
    coalgebra: Coalgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Coalgebra:
    - Vector space axioms on (C, +, 0, -, smul)
    - Coassociativity: $(\Delta \otimes \mathrm{id}) \circ \Delta = (\mathrm{id} \otimes \Delta) \circ \Delta$
    - Counitality: $(\epsilon \otimes \mathrm{id})\Delta(c) = c = (\mathrm{id} \otimes \epsilon)\Delta(c)$
    """
    c_elements = _require_samples(c_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_add_comm_group_laws(coalgebra, c_elements, tol, min_count=min_count)

    smul = coalgebra.smul
    add_c = coalgebra.add
    c_zero = coalgebra.zero

    dist = True
    for r in r_elements:
        for c1, c2 in itertools.combinations(c_elements, 2):
            lhs = smul(r, add_c(c1, c2))
            rhs = add_c(smul(r, c1), smul(r, c2))
            if not semiring_elements_equal(lhs, rhs, tol):
                dist = False
                break
        if not dist:
            break

    annihil = True
    for r in r_elements:
        if not semiring_elements_equal(smul(r, c_zero), c_zero, tol):
            annihil = False
            break

    res['scalar_distributivity'] = dist
    res['scalar_zero_annihilation'] = annihil
    res['coassociativity'] = verify_coassociativity(coalgebra, c_elements, tol)
    res['counitality'] = verify_counitality(coalgebra, c_elements, tol)
    return res


def _tensor_mul_generic(
    bialgebra: Bialgebra[Any, Any],
    delta_a: dict[tuple[Any, Any], Any],
    delta_b: dict[tuple[Any, Any], Any],
    sr: Semiring[Any] | None,
    tol: float,
    mul_cache: dict[tuple[Any, Any], Mapping[Any, Any]],
) -> dict[tuple[Any, Any], Any]:
    """Compute componentwise tensor product multiplication in B (x) B using only public bialgebra ops."""
    out: dict[tuple[Any, Any], Any] = {}
    for (u1, v1), c1 in delta_a.items():
        for (u2, v2), c2 in delta_b.items():
            c12 = sr.mul(c1, c2) if sr is not None else _to_scalar(c1) * _to_scalar(c2)
            u_key = (u1, u2)
            u_prod = mul_cache.get(u_key)
            if u_prod is None:
                u_prod = _carrier_basis(bialgebra.mul(_carrier_basis(u1, sr), _carrier_basis(u2, sr)), sr)
                mul_cache[u_key] = u_prod
            v_key = (v1, v2)
            v_prod = mul_cache.get(v_key)
            if v_prod is None:
                v_prod = _carrier_basis(bialgebra.mul(_carrier_basis(v1, sr), _carrier_basis(v2, sr)), sr)
                mul_cache[v_key] = v_prod
            for uk, uc in u_prod.items():
                for vk, vc in v_prod.items():
                    key = (uk, vk)
                    if sr is not None:
                        term = sr.mul(sr.mul(c12, uc), vc)
                        out[key] = sr.add(out[key], term) if key in out else term
                    else:
                        out[key] = out.get(key, 0.0) + c12 * _to_scalar(uc) * _to_scalar(vc)
    return _clean_sparse(out, tol, sr)


def _check_bialgebra_distributivity_and_bilinearity(
    bialgebra: Bialgebra[R, C],
    r_elements: list[R],
    c_elements: list[C],
    tol: float,
) -> tuple[bool, bool, bool]:
    """Verify ring distributivity and scalar bilinearity of a bialgebra."""
    add = bialgebra.add
    mul = bialgebra.mul
    smul = bialgebra.smul

    left_dist = True
    right_dist = True
    for a, b, c in itertools.product(c_elements, repeat=3):
        if left_dist and not semiring_elements_equal(mul(a, add(b, c)), add(mul(a, b), mul(a, c)), tol):
            left_dist = False
        if right_dist and not semiring_elements_equal(mul(add(a, b), c), add(mul(a, c), mul(b, c)), tol):
            right_dist = False
        if not left_dist and not right_dist:
            break

    bilinear = True
    for r in r_elements:
        for a, b in itertools.product(c_elements, repeat=2):
            lhs = smul(r, mul(a, b))
            rhs1 = mul(smul(r, a), b)
            rhs2 = mul(a, smul(r, b))
            if not semiring_elements_equal(lhs, rhs1, tol) or not semiring_elements_equal(lhs, rhs2, tol):
                bilinear = False
                break
        if not bilinear:
            break

    return left_dist, right_dist, bilinear


def _check_bialgebra_homomorphisms(
    bialgebra: Bialgebra[R, C],
    c_elements: list[C],
    sr: Semiring[Any] | None,
    tol: float,
) -> tuple[bool, bool, bool]:
    """Verify counit homomorphism, exact Delta(1) = 1 (x) 1, and Delta(a * b) = Delta(a) * Delta(b)."""
    one_scalar: Any = sr.one if sr is not None else 1.0
    one = bialgebra.one

    counit_hom = _scalar_close(bialgebra.counit(one), one_scalar, tol)

    one_dict = _carrier_basis(one, sr)
    expected_delta_one: dict[tuple[Any, Any], Any] = {}
    for k1, c1 in one_dict.items():
        for k2, c2 in one_dict.items():
            expected_delta_one[(k1, k2)] = sr.mul(c1, c2) if sr is not None else _to_scalar(c1) * _to_scalar(c2)
    delta_one_clean = _clean_sparse(bialgebra.coproduct(one), tol, sr)
    coprod_unit = semiring_elements_equal(delta_one_clean, _clean_sparse(expected_delta_one, tol, sr), tol)

    cached_counits = [bialgebra.counit(c) for c in c_elements]
    cached_deltas = [bialgebra.coproduct(c) for c in c_elements]
    mul_cache: dict[tuple[Any, Any], Mapping[Any, Any]] = {}
    coprod_hom = True

    n = len(c_elements)
    for i in range(n):
        a = c_elements[i]
        eps_a = cached_counits[i]
        delta_a = cached_deltas[i]
        for j in range(n):
            b = c_elements[j]
            ab = bialgebra.mul(a, b)
            if counit_hom:
                eps_ab = bialgebra.counit(ab)
                eps_b = cached_counits[j]
                eps_prod = sr.mul(eps_a, eps_b) if sr is not None else _to_scalar(eps_a) * _to_scalar(eps_b)
                if not _scalar_close(eps_ab, eps_prod, tol):
                    counit_hom = False
            if coprod_hom:
                lhs_delta = _clean_sparse(bialgebra.coproduct(ab), tol, sr)
                rhs_delta = _tensor_mul_generic(bialgebra, delta_a, cached_deltas[j], sr, tol, mul_cache)
                if not semiring_elements_equal(lhs_delta, rhs_delta, tol):
                    coprod_hom = False
            if not counit_hom and not coprod_hom:
                break
        if not counit_hom and not coprod_hom:
            break

    return counit_hom, coprod_unit, coprod_hom


def verify_bialgebra_laws(
    bialgebra: Bialgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Bialgebra:
    - Coalgebra axioms
    - Monoid / Algebra axioms for multiplication, distributivity, and scalar bilinearity
    - Homomorphism compatibility of $\Delta$ and $\epsilon$ with multiplication and unit
    """
    c_elements = _require_samples(c_samples, min_count=min_count)
    r_elements = _require_samples(r_samples, min_count=min_count)

    res = verify_coalgebra_laws(bialgebra, r_elements, c_elements, tol, min_count=min_count)
    res.update(verify_monoid_laws(bialgebra, c_elements, tol, min_count=min_count))

    left_dist, right_dist, bilinear = _check_bialgebra_distributivity_and_bilinearity(
        bialgebra, r_elements, c_elements, tol
    )
    sr = _coeff_semiring(bialgebra)
    counit_hom, coprod_unit, coprod_hom = _check_bialgebra_homomorphisms(bialgebra, c_elements, sr, tol)

    res['left_distributivity'] = left_dist
    res['right_distributivity'] = right_dist
    res['scalar_bilinearity'] = bilinear
    res['counit_homomorphism'] = counit_hom
    res['coproduct_unit_preservation'] = coprod_unit
    res['coproduct_homomorphism'] = coprod_hom
    return res


def verify_hopf_algebra_laws(
    hopf: HopfAlgebra[R, C],
    r_samples: Iterable[R],
    c_samples: Iterable[C],
    tol: float = 1e-7,
    min_count: int = 3,
) -> dict[str, bool]:
    r"""Verify axioms of a Hopf Algebra:
    - Bialgebra axioms
    - Antipode axiom: $\mu \circ (S \otimes \mathrm{id}) \circ \Delta = \eta \circ \epsilon$
    """
    r_elements = _require_samples(r_samples, min_count=min_count)
    c_elements = _require_samples(c_samples, min_count=min_count)
    res = verify_bialgebra_laws(hopf, r_elements, c_elements, tol, min_count=min_count)
    res['antipode_axiom'] = verify_antipode_axiom(hopf, c_elements, tol)
    return res
