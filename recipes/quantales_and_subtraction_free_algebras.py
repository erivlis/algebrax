# %%
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "algebrax",
# ]
# [tool.uv.sources]
# algebrax = { path = ".." }
# ///

# %% [markdown]
# # Quantales, Scott Domains & Subtraction-Free Non-Associative Algebras
#
# ## Theoretical Foundations
# 1. **Quantales & Scott Domains**: A **unital quantale**
#    $\langle Q, \bigvee, \cdot, \mathbf{1}, \backslash, /, ^* \rangle$ unites complete lattices
#    with associative `ActionAlgebra` residuation and least fixed-point Kleene closure. Dropping
#    the top element $\top$ yields a **Scott domain** $\langle D, \le, \bot, \ll \rangle$—a
#    bounded-complete algebraic dcpo supporting Kleene ascending-chain fixed points.
# 2. **Special vs. Exceptional Jordan Quantales ($M_n(\mathbb{T})^+$, $J_4$, $E_5$)**:
#    Symmetrizing tropical matrices via $A \circ B = AB \oplus BA$ produces a **special** Jordan
#    quantale satisfying Pratt's pure induction criterion
#    $(a \multimap_\circ a)^2 \le a \multimap_\circ a$. The 4-element quantale $J_4$ satisfies it,
#    while the 5-element pentagon quantale $E_5$ violates it at $e = 2 \multimap_\circ 2 = 4$
#    ($e \circ e = 3 \not\le 4$)—making $E_5$ a 5-element subtraction-free Albert algebra.
# 3. **The 3-Tier Artin-Moufang Split ($A_5 \subsetneq F_5 \subsetneq M_7$)**: Without additive
#    inverses (`HasNeg`), Artin's theorem shatters into strictly separated tiers: left/right
#    alternative ($A_5$), flexible-alternative ($F_5$), and Moufang ($M_7$).
# 4. **Kleene-Hopf 2x2 Phase Diagram**: Replacing alternating Hopf antipodes with the convolution
#    Kleene star $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$ yields an exact
#    idempotent homomorphism on `ShuffleDeconcatBialgebra`, a strictly lax idempotent homomorphism
#    on `ConcatUnshuffleBialgebra`, and non-idempotent braided walks on `NonCommMatrixBialgebra`.
# 5. **Unital-Drift Differential Kleene Algebras ($D_3, DK_4$)**: Positive Leibniz derivations
#    allow $\partial(\mathbf{1}) > \mathbf{0}$, falsifying naive commutation
#    $\partial^*(a^*) = (\partial^*(a))^*$ in favor of the exact conservation law
#    $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$.

# %%
from algebrax.algebra import ActionAlgebra, JordanQuantale, UnitalQuantale
from algebrax.lattice import (
    ConcatUnshuffleBialgebra,
    FinitePoset,
    FiniteUnitalQuantale,
    NonCommMatrixBialgebra,
    ScottDomain,
    ShuffleDeconcatBialgebra,
    TropicalMatrixJordanQuantale,
    a5_alternative_non_flexible,
    d3_non_inner_drift,
    dk4_unital_drift_kleene,
    e5_exceptional_jordan_quantale,
    f5_flexible_non_moufang,
    j4_jordan_quantale,
    m7_moufang_quantale,
    rl6_n5_plus_1,
)
from algebrax.verification import (
    classify_kleene_hopf_phase,
    verify_alternative_quantale_laws,
    verify_artin_moufang_tier,
    verify_flexible_alternative_quantale_laws,
    verify_jordan_quantale_laws,
    verify_jordan_specialness_criterion,
    verify_kleene_hopf_laws,
    verify_moufang_quantale_laws,
    verify_unital_drift_star_law,
    verify_unital_quantale_laws,
)


def demo_quantale_and_scott_domain() -> None:
    """Bridge RL_6 into a FiniteUnitalQuantale and compute Kleene fixpoints on a top-free ScottDomain."""
    rl6 = rl6_n5_plus_1()
    mul_table = {(a, b): rl6.mul(a, b) for a in rl6.elements for b in rl6.elements}
    q = FiniteUnitalQuantale(rl6.lattice, mul_table, one=rl6.one)

    assert isinstance(q, UnitalQuantale)
    assert isinstance(q, ActionAlgebra)
    assert all(verify_unital_quantale_laws(q).values())

    print('=== 1. Associative Unital Quantale (RL_6) & Top-Free Scott Domain ===')
    print(f'  {q!r}: UnitalQuantale={isinstance(q, UnitalQuantale)}, ActionAlgebra={isinstance(q, ActionAlgebra)}')
    print(f"  Kleene star on 'a': a* = {q.star('a')!r}, residual a \\ b = {q.ldiv('a', 'b')!r}")

    # Flat domain {bot < 0, bot < 1, bot < 2}: bounded-complete dcpo with NO top element
    flat_poset = FinitePoset(('bot', 0, 1, 2), [('bot', 0), ('bot', 1), ('bot', 2)])
    dom = ScottDomain(flat_poset)

    def step(_x: object) -> object:
        # Constant map: monotone, so Scott-continuous on a finite domain; its least fixed point is 1.
        return 1

    lfp = dom.kleene_fixpoint(step)
    assert not dom.is_consistent([0, 1])
    assert dom.join_if_bounded(0, 1) is None
    assert dom.is_scott_continuous(step)
    assert lfp == 1
    print(f'  {dom!r}: consistent({{0, 1}})={dom.is_consistent([0, 1])}, kleene_fixpoint(step)={lfp!r}')


def demo_jordan_special_vs_exceptional() -> None:
    """Contrast special tropical matrix Jordan quantales & J_4 against exceptional E_5."""
    jq_mat = TropicalMatrixJordanQuantale(dim=2)
    u = {0: {1: 1.0}}
    v = {1: {0: 1.0}}
    w = {0: {0: 1.0}}
    samples = [jq_mat.zero, jq_mat.one, u, v, w]

    # Non-associative yet commutative Jordan anticommutator A o B = AB (+) BA
    lhs = jq_mat.mul(jq_mat.mul(u, v), w)
    rhs = jq_mat.mul(u, jq_mat.mul(v, w))
    assert lhs != rhs
    assert isinstance(jq_mat, JordanQuantale)
    assert not isinstance(jq_mat, ActionAlgebra)
    assert all(verify_jordan_quantale_laws(jq_mat, samples).values())
    assert verify_jordan_specialness_criterion(jq_mat, samples)['endomorphism_square_closed']

    j4 = j4_jordan_quantale()
    e5 = e5_exceptional_jordan_quantale()
    assert not isinstance(j4, ActionAlgebra)
    assert not isinstance(e5, ActionAlgebra)
    assert all(verify_jordan_quantale_laws(j4).values())
    assert all(verify_jordan_quantale_laws(e5).values())
    assert verify_jordan_specialness_criterion(j4)['endomorphism_square_closed']
    assert not verify_jordan_specialness_criterion(e5)['endomorphism_square_closed']
    assert (2, 4, 3) in e5.endomorphism_square_violations()

    print('\n=== 2. Special vs. Exceptional Jordan Quantales (M_2(T)^+, J_4, E_5) ===')
    print(f'  M_2(T)^+: (u o v) o w = {lhs} != {rhs} = u o (v o w) [non-associative, special]')
    print(
        f'  J_4 specialness criterion: {j4.is_special_jordan_compatible()} '
        f'(ActionAlgebra={isinstance(j4, ActionAlgebra)})'
    )
    print(
        f'  E_5 specialness criterion: {e5.is_special_jordan_compatible()} | '
        f'violations={e5.endomorphism_square_violations()}'
    )


def demo_artin_moufang_split() -> None:
    """Verify the strict 3-tier Artin-Moufang separation A_5 < F_5 < M_7."""
    a5 = a5_alternative_non_flexible()
    f5 = f5_flexible_non_moufang()
    m7 = m7_moufang_quantale()

    tier_a5 = verify_artin_moufang_tier(a5)
    tier_f5 = verify_artin_moufang_tier(f5)
    tier_m7 = verify_artin_moufang_tier(m7)

    assert tier_a5['tier'] == 'Alternative'
    assert all(verify_alternative_quantale_laws(a5).values())
    assert tier_f5['tier'] == 'Flexible'
    assert all(verify_flexible_alternative_quantale_laws(f5).values())
    assert tier_m7['tier'] == 'Moufang'
    assert all(verify_moufang_quantale_laws(m7).values())

    print('\n=== 3. Three-Tier Shattered Artin-Moufang Hierarchy (A_5 < F_5 < M_7) ===')
    for name, report in [('A_5', tier_a5), ('F_5', tier_f5), ('M_7', tier_m7)]:
        print(
            f"  {name}: tier={report['tier']:11s} | alt={report['alternative']} | "
            f"flex={report['flexible']} | moufang={report['moufang']} | assoc={report['associative']}"
        )


def demo_kleene_hopf_phase_diagram() -> None:
    """Explore the 2x2 Kleene-Hopf phase diagram across Shuffle, Concat-Unshuffle, and O_nc(M_2)."""
    shuf = ShuffleDeconcatBialgebra(max_conv_depth=4)
    conc = ConcatUnshuffleBialgebra(max_conv_depth=4)
    nc = NonCommMatrixBialgebra(dim=2, max_conv_depth=2)

    word_samples = [shuf.zero, shuf.one, frozenset({'a'}), frozenset({'b'}), frozenset({'ab'})]
    e01 = nc.basis_edge(0, 1)
    nc_samples = [nc.zero, nc.one, nc.basis_edge(0, 0), e01]

    p_shuf = classify_kleene_hopf_phase(shuf, word_samples)
    p_conc = classify_kleene_hopf_phase(conc, word_samples)
    p_nc = classify_kleene_hopf_phase(nc, nc_samples)

    assert all(verify_kleene_hopf_laws(shuf, word_samples).values())
    assert all(verify_kleene_hopf_laws(conc, word_samples).values())
    assert all(verify_kleene_hopf_laws(nc, nc_samples).values())
    assert p_shuf['conv_star_exact_homomorphism']
    assert p_shuf['conv_star_idempotent']
    assert p_conc['conv_star_idempotent']
    assert p_conc['conv_star_lax_homomorphism']
    assert not p_conc['conv_star_exact_homomorphism']
    assert not p_nc['conv_star_idempotent']

    walks = nc.conv_star(e01)
    braided = nc.conv_star(walks)
    assert len(walks) == 3
    assert len(braided) > len(walks)

    print('\n=== 4. Kleene-Hopf 2x2 Phase Diagram & Non-Commutative Braided Walks ===')
    print(f"  ShuffleDeconcat:  quadrant={p_shuf['quadrant']}, exact_hom={p_shuf['conv_star_exact_homomorphism']}")
    print(
        f"  ConcatUnshuffle:  quadrant={p_conc['quadrant']}, lax_hom={p_conc['conv_star_lax_homomorphism']}, "
        f"exact_hom={p_conc['conv_star_exact_homomorphism']}"
    )
    print(f"  O_nc(M_2):        quadrant={p_nc['quadrant']}, idempotent={p_nc['conv_star_idempotent']}")
    print(
        f'  O_nc(M_2) walks on e_01: |(*) e_01| = {len(walks)} -> '
        f'|(*)^2 e_01| = {len(braided)} (2-strand braided walks)'
    )


def demo_unital_drift_differential_kleene() -> None:
    """Verify non-inner unital drift (D_3) and the exact differential-Kleene star law (DK_4)."""
    d3 = d3_non_inner_drift()
    dk4 = dk4_unital_drift_kleene()

    assert d3.has_unital_drift()
    assert all(verify_unital_drift_star_law(d3).values())
    assert dk4.has_unital_drift()
    assert not dk4.satisfies_naive_star_commutation()
    assert dk4.satisfies_unital_drift_star_law()
    assert all(verify_unital_drift_star_law(dk4).values())

    print('\n=== 5. Unital-Drift Differential Kleene Conservation Law (D_3, DK_4) ===')
    print(f'  D_3:  d(1) = {d3.diff(d3.one)} > 0, unital_drift_star_law = {d3.satisfies_unital_drift_star_law()}')
    print(
        f'  DK_4: d(1) = {dk4.diff(dk4.one)} > 0 | naive d*(0*)={dk4.diff_star(dk4.star(0))} != '
        f'(d*(0))*={dk4.star(dk4.diff_star(0))} | drift law PASSED'
    )


# %%
if __name__ == '__main__':
    demo_quantale_and_scott_domain()
    demo_jordan_special_vs_exceptional()
    demo_artin_moufang_split()
    demo_kleene_hopf_phase_diagram()
    demo_unital_drift_differential_kleene()
