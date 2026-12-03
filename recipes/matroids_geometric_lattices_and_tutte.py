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
# # Matroids, Geometric Lattices, Chromatic & Tutte Polynomials
#
# ## Theoretical Foundations
# 1. **Whitney-Rota Cryptomorphism**: The lattice of flats $\mathcal{L}(M)$ of any finite matroid
#    $M = (E, r)$ is a **geometric lattice** (atomistic and upper semimodular). Conversely,
#    `matroid_from_geometric_lattice(L)` recovers the unique simple matroid on the atoms of $L$.
# 2. **Rota Möbius Characteristic Polynomial vs. Tutte Specialization**: For any loopless matroid,
#    Rota Möbius inversion on $\mathcal{L}(M)$ computes
#    $\chi_M(t) = \sum_{F \in \mathcal{L}(M)} \mu(\bot, F)\, t^{r(M) - r(F)}$, which satisfies the
#    exact cross-theorem identity $\chi_M(t) = (-1)^{r(M)} T_M(1 - t, 0)$.
# 3. **Network Reliability & Spanning-Tree Counting**: On the graphic matroid $M(K_4)$, $T_{K_4}(1, 1) = 16$
#    recovers Cayley's spanning-tree count $4^{4-2}$, $T_{K_4}(2, 1) = 38$ counts spanning forests,
#    and $P_{K_4}(t) = t \cdot \chi_{K_4}(t) = t(t - 1)(t - 2)(t - 3)$ gives the exact graph chromatic polynomial.
# 4. **Characteristic-2 Representability Split ($F_7$ vs. $F_7^-$)**: Evaluating the exact same 7 binary
#    $\{0, 1\}$-columns over `ModularField(2)` vs. `ModularField(3)` (and `StandardField(Fraction)`)
#    separates the modular Fano matroid $F_7$ from the non-modular non-Fano matroid $F_7^-$.

# %%
from fractions import Fraction

from algebrax.algebra import StandardField
from algebrax.lattice import (
    fano_matroid,
    graphic_matroid,
    linear_matroid,
    matroid_from_geometric_lattice,
    non_fano_matroid,
    partition_lattice,
    subspace_lattice_fq,
)
from algebrax.verification import (
    verify_matroid_cryptomorphism,
    verify_matroid_rank_axioms,
    verify_tutte_identities,
)


def analyze_k4_network() -> None:
    """Analyze the complete network K_4 via graphic_matroid, flat_lattice, and tutte_polynomial."""
    k4_edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    m_k4 = graphic_matroid(k4_edges)
    flats_k4 = m_k4.flat_lattice()
    chi_k4 = m_k4.characteristic_polynomial()
    tutte_k4 = m_k4.tutte_polynomial()

    print('=== 1. Graphic Matroid M(K_4) & Whitney-Rota Geometric Lattice ===')
    print(f'  |E| = {len(m_k4)}, rank = {m_k4.rank()}, |Flats| = {len(flats_k4)} (Bell B_4 = 15)')
    print(f'  Geometric flat lattice: {flats_k4.is_geometric()}, Modular: {flats_k4.is_modular()}')
    print(f'  Characteristic polynomial chi_K4(t): {chi_k4}')
    print(f'  Spanning trees T_K4(1, 1) = {m_k4.evaluate_tutte(1, 1)} (Cayley 4^2 = 16)')
    print(f'  Spanning forests T_K4(2, 1) = {m_k4.evaluate_tutte(2, 1)}')
    print(f'  Exact rational evaluation T_K4(1/2, 1/2) = {m_k4.evaluate_tutte(Fraction(1, 2), Fraction(1, 2))}')

    # Exact all-terminal network reliability for edge survival probability p = 2/3:
    # R(K_4; p) = p^r (1 - p)^(|E| - r) T_{K_4}(1, 1 / (1 - p))
    p = Fraction(2, 3)
    q = 1 - p
    reliability = (p ** m_k4.rank()) * (q ** (len(m_k4) - m_k4.rank())) * m_k4.evaluate_tutte(1, Fraction(1, 1) / q)
    print(f'  Exact all-terminal reliability R(K_4; p=2/3) = {reliability} ({float(reliability):.4f})')

    # Whitney-Rota inverse from the partition lattice Pi_4
    m_from_pi4 = matroid_from_geometric_lattice(partition_lattice(4))
    assert m_from_pi4.tutte_polynomial() == tutte_k4
    assert all(verify_matroid_rank_axioms(m_k4).values())
    assert all(verify_matroid_cryptomorphism(m_k4).values())
    assert all(verify_tutte_identities(m_k4).values())
    print('  Whitney-Rota Pi_4 round-trip & Tutte cross-theorem audit: PASSED')


def analyze_fano_representability_split() -> None:
    """Demonstrate the Fano (F_7) vs. Non-Fano (F_7^-) characteristic-2 split over exact fields."""
    f7 = fano_matroid()
    f7_minus = non_fano_matroid()

    print('\n=== 2. Fano (F_7) vs. Non-Fano (F_7^-) Over ModularField(2) vs. ModularField(3) ===')
    print(
        f'  F_7   (char = 2): |bases| = {len(f7.bases())}, |flats| = {len(f7.flat_lattice())}, '
        f'modular = {f7.flat_lattice().is_modular()}, chi = {f7.characteristic_polynomial()}'
    )
    print(
        f'  F_7^- (char != 2): |bases| = {len(f7_minus.bases())}, |flats| = {len(f7_minus.flat_lattice())}, '
        f'modular = {f7_minus.flat_lattice().is_modular()}, chi = {f7_minus.characteristic_polynomial()}'
    )
    print(
        f'  Triple {{3, 4, 5}} independent in F_7? {f7.is_independent([3, 4, 5])} | '
        f'in F_7^-? {f7_minus.is_independent([3, 4, 5])}'
    )

    # Confirm Sub(F_2^3) recovers F_7 and Q (char 0) reproduces F_7^-
    m_proj = matroid_from_geometric_lattice(subspace_lattice_fq(3, 2))
    assert m_proj.tutte_polynomial() == f7.tutte_polynomial()

    cols_q = [
        {0: Fraction(1)},
        {1: Fraction(1)},
        {2: Fraction(1)},
        {0: Fraction(1), 1: Fraction(1)},
        {0: Fraction(1), 2: Fraction(1)},
        {1: Fraction(1), 2: Fraction(1)},
        {0: Fraction(1), 1: Fraction(1), 2: Fraction(1)},
    ]
    m_q = linear_matroid(cols_q, StandardField(Fraction))
    assert m_q.bases() == f7_minus.bases()
    assert all(verify_tutte_identities(f7).values())
    assert all(verify_tutte_identities(f7_minus).values())

    # Sparse adjacency matrix interoperability
    adj_c4 = {0: {1: 1, 3: 1}, 1: {0: 1, 2: 1}, 2: {1: 1, 3: 1}, 3: {2: 1, 0: 1}}
    m_c4 = graphic_matroid(adj_c4)
    assert m_c4.evaluate_tutte(1, 1) == 4  # 4 spanning trees in 4-cycle C_4
    assert all(verify_tutte_identities(m_c4).values())
    print('  ModularField(2) vs. Sub(F_2^3) & Q representability + C_4 adjacency audit: PASSED (T_C4(1,1)=4)')


# %%
if __name__ == '__main__':
    analyze_k4_network()
    analyze_fano_representability_split()
