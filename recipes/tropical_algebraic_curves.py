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
# # Tropical Algebraic Curves, ReLU Decision Boundaries & Phylogenetic Trees
#
# ## Theoretical Foundations
# 1. **Tropical Hypersurfaces $\mathcal{T}(f) \subseteq \mathbb{R}^n$**: Over the idempotent
#    `TropicalSemiring` $(\mathbb{R} \cup \{+\infty\}, \min, +)$ or `ArcticSemiring`
#    $(\mathbb{R} \cup \{-\infty\}, \max, +)$, a multivariate polynomial $f(w) = \bigoplus_\alpha
#    (c_\alpha \odot w^{\odot \alpha})$ defines a piecewise-linear polyhedral complex whose corner
#    locus $\mathcal{T}(f)$ consists of all points where at least two monomials tie for the extremum.
# 2. **Newton Polytope Duality & Genus**: The lower/upper convex hull of the lifted support
#    $\{(\alpha, c_\alpha)\}$ induces a regular subdivision of the Newton polytope dual to
#    $\mathcal{T}(f)$, where interior lattice vertices equal the topological genus
#    $g = b_1(\mathcal{T}(f))$ computed via `SimplicialComplex.betti_numbers()`.
# 3. **Noether Zero-Tension Balancing & Cellular Sheaves**: Every tropical vertex satisfies static
#    force equilibrium $\sum_{e \ni v} m_e u_e = \mathbf{0}$, which lifts to a harmonic 1-cochain
#    $(\delta^T w)_v = \mathbf{0}$ on `algebrax.topology.CellularSheaf`.
# 4. **ReLU Networks & Phylogenetic Dressians**: Max-plus (`ArcticSemiring`) polynomials encode
#    piecewise-linear neural decision boundaries, while `tropical_plucker_relations(2, 4)` encodes
#    the four-point ultrametric tree condition of phylogenetics on $\operatorname{Trop}(\operatorname{Gr}(2, 4))$.

# %%
import algebrax as ax
from algebrax.semiring import ArcticSemiring
from algebrax.variety import (
    TropicalHypersurface,
    TropicalPolynomialAlgebra,
    newton_subdivision,
    tropical_eval,
    tropical_plucker_relations,
)
from algebrax.verification import verify_tropical_hypersurface_laws


def build_tropical_conic() -> TropicalHypersurface:
    """Construct a smooth 2D tropical conic with 4 vertices, 3 bounded edges, 6 rays, and genus 0."""
    conic = {
        (0, 0): 1.0,
        (1, 0): 0.0,
        (0, 1): 0.0,
        (2, 0): 1.0,
        (1, 1): 0.0,
        (0, 2): 1.0,
    }
    return TropicalHypersurface(conic, n_vars=2)


def build_tropical_elliptic_cubic() -> TropicalHypersurface:
    """Construct a smooth 2D tropical elliptic cubic curve (genus g = 1, single bounded cycle)."""
    cubic = {
        (0, 0): 3.0,
        (1, 0): 1.0,
        (2, 0): 1.0,
        (3, 0): 3.0,
        (0, 1): 1.0,
        (1, 1): 0.0,
        (2, 1): 1.0,
        (0, 2): 1.0,
        (1, 2): 1.0,
        (0, 3): 3.0,
    }
    return TropicalHypersurface(cubic, n_vars=2)


def audit_sheaf_harmonic_balancing(surface: TropicalHypersurface) -> float:
    """Lift a tropical hypersurface to a CellularSheaf and return max |(delta^T w)_v| at interior vertices."""
    skel = surface.skeleton()
    sheaf = surface.to_cellular_sheaf(include_rays=True)
    delta_t = ax.matrix.transpose(sheaf.coboundary_matrix())
    w_cochain = surface.balancing_cochain(include_rays=True)
    div = ax.matrix.mat_vec(delta_t, w_cochain)
    n_verts = len(skel.vertices)
    return max(
        (abs(div.get((v_idx, axis), 0.0)) for v_idx in range(n_verts) for axis in range(surface.n_vars)),
        default=0.0,
    )


def analyze_relu_decision_boundary() -> tuple[TropicalHypersurface, dict[str, bool]]:
    """Model a 2D piecewise-linear max-affine (ReLU-like) decision boundary via ArcticSemiring.

    The max-affine logit difference f(x, y) = max(0, x - 1, y - 1, x + y - 3) partitions R^2
    into 4 linear activation regions whose fold creases form an Arctic tropical hypersurface.
    """
    arctic = ArcticSemiring()
    poly_alg = TropicalPolynomialAlgebra(n_vars=2, semiring=arctic)
    x = poly_alg.gen(0)
    y = poly_alg.gen(1)
    logit_0 = poly_alg.const(0.0)
    logit_x = poly_alg.mul(poly_alg.const(-1.0), x)
    logit_y = poly_alg.mul(poly_alg.const(-1.0), y)
    logit_xy = poly_alg.mul(poly_alg.const(-3.0), poly_alg.mul(x, y))
    relu_poly = poly_alg.add(poly_alg.add(logit_0, logit_x), poly_alg.add(logit_y, logit_xy))
    boundary = TropicalHypersurface(relu_poly, n_vars=2, semiring=arctic)
    laws = verify_tropical_hypersurface_laws(boundary)
    return boundary, laws


def audit_phylogenetic_four_point_tree() -> tuple[bool, bool, float]:
    """Audit phylogenetic 4-taxa distances against the Dressian Trop(Gr(2, 4)) quadric.

    A pairwise distance vector w = (-d_01, -d_02, -d_03, -d_12, -d_13, -d_23) is realized by a
    4-leaf metric tree iff the minimum of (w_01 + w_23, w_02 + w_13, w_03 + w_12) is attained
    at least twice (the tropical Plucker relation).
    """
    plucker = tropical_plucker_relations(2, 4)[0]
    dressian = TropicalHypersurface(plucker, n_vars=6)
    quartet_tree = (-2.0, -4.0, -4.0, -4.0, -4.0, -2.0)
    non_tree = (-10.0, -1.0, -2.0, -3.0, -4.0, -10.0)
    return (
        dressian.contains_point(quartet_tree),
        dressian.contains_point(non_tree),
        tropical_eval(plucker, quartet_tree),
    )


# %% [markdown]
# ## Executing the Tropical Algebraic Geometry Pipeline


# %%
def run_demo() -> None:
    """Run tropical conic, elliptic cubic genus duality, ReLU boundary, and Dressian audits."""
    print('=== 1. Smooth Tropical Conic & Newton Polytope Duality ===')
    conic = build_tropical_conic()
    conic_skel = conic.skeleton()
    cells = newton_subdivision(conic.poly, n_vars=2)
    conic_laws = verify_tropical_hypersurface_laws(conic)
    conic_div = audit_sheaf_harmonic_balancing(conic)
    print(f'Vertices ({len(conic_skel.vertices)}): {conic_skel.vertices}')
    print(f'Bounded edges: {len(conic_skel.bounded_edges)}, Unbounded rays: {len(conic_skel.rays)}')
    print(f'Newton subdivision triangles: {len(cells)}')
    print(f'Noether balance residuals: {conic.balance_residuals()}')
    print(f'Cellular sheaf max |(delta^T w)_v|: {conic_div:.2e}')
    print(f'Verification laws passed: {all(conic_laws.values())}')
    assert all(conic_laws.values())
    assert conic_div < 1e-12

    print('\n=== 2. Tropical Elliptic Cubic: Topological Genus Duality (g == b_1 == 1) ===')
    cubic = build_tropical_elliptic_cubic()
    cubic_skel = cubic.skeleton()
    sc = cubic.to_simplicial_complex()
    betti = sc.betti_numbers(max_k=1)
    cubic_div = audit_sheaf_harmonic_balancing(cubic)
    print(
        f'Vertices: {len(cubic_skel.vertices)}, Bounded edges: {len(cubic_skel.bounded_edges)}, '
        f'Rays: {len(cubic_skel.rays)}'
    )
    print(f'Combinatorial genus g = {cubic.genus()}, Simplicial Betti numbers = {betti}')
    print(f'Cellular sheaf max |(delta^T w)_v|: {cubic_div:.2e}')
    assert cubic.genus() == betti[1] == 1
    assert cubic_div < 1e-12

    print('\n=== 3. ReLU / Max-Affine Neural Decision Boundary (ArcticSemiring) ===')
    relu_boundary, relu_laws = analyze_relu_decision_boundary()
    relu_skel = relu_boundary.skeleton()
    print(f'Decision fold vertices: {relu_skel.vertices}')
    print(f'Bounded crease edges: {len(relu_skel.bounded_edges)}, Rays: {len(relu_skel.rays)}')
    print(f'Zero-tension balancing & laws passed: {all(relu_laws.values())}')
    assert all(relu_laws.values())

    print('\n=== 4. Phylogenetic Four-Point Condition on Dressian Trop(Gr(2, 4)) ===')
    on_tree, on_non_tree, val = audit_phylogenetic_four_point_tree()
    print(f'Quartet tree vector lies on Trop(Gr(2, 4)): {on_tree} (eval = {val})')
    print(f'Non-tree distance vector lies on Trop(Gr(2, 4)): {on_non_tree}')
    assert on_tree
    assert not on_non_tree


if __name__ == '__main__':
    run_demo()
