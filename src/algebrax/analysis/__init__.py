"""
Discrete exterior calculus, spectral graph theory, metric geometry, normed spaces, and functional analysis.

Submodules:
    - `calculus`: Discrete gradient, divergence, Laplacian diffusion, and curvature operators.
    - `metric_geometry`: Alexandrov CAT(0) four-point comparison, nonlinear Poincaré ratios, and mean width.
    - `normed`: Vector p-norms, matrix norms, inner products, Gram-Schmidt, and EuclideanSpace.
    - `rkhs`: Reproducing Kernel Hilbert Spaces, Mercer kernels, and kernel ridge regression.
    - `contraction`: Certified Banach fixed-point contraction solvers.
"""

from algebrax.algebra._normed import InnerProductSpace, NormedSpace
from algebrax.analysis.calculus import (
    algebraic_connectivity,
    divergence,
    eigen_centrality,
    fiedler_vector,
    forman_ricci_curvature,
    gaussian_kernel,
    gradient,
    laplacian,
    laplacian_matrix,
    laplacian_smoothing,
    laplacian_spectrum,
    pagerank,
    spectral_bipartition,
)
from algebrax.analysis.contraction import (
    BanachContractionVerifier,
    contractive_fixed_point,
)
from algebrax.analysis.metric_geometry import (
    is_cat0_four_point,
    nonlinear_poincare_ratio,
    planar_mean_width,
    support_function,
)
from algebrax.analysis.normed import (
    EuclideanSpace,
    cosine_similarity,
    gram_schmidt,
    inner_euclidean,
    norm_frobenius,
    norm_operator_1,
    norm_operator_inf,
    norm_p,
)
from algebrax.analysis.rkhs import (
    ReproducingKernelHilbertSpace,
    cosine_kernel,
    linear_kernel,
    polynomial_kernel,
    rbf_kernel,
)
from algebrax.analysis.spectral import (
    adjacency_spectrum,
    hecke_graph_operator,
    is_ramanujan_graph,
)
from algebrax.topology import (
    CellularSheaf,
    Cochain,
    DiscreteForm,
    EdgeStalkCoord,
    HodgeDecomposition,
    RestrictionMap,
    StalkCoord,
    canonicalize_form,
    cochain_to_flow,
    codifferential,
    exterior_derivative,
    flow_to_cochain,
    helmholtz_hodge_decomposition,
    hodge_laplacian,
    hodge_star,
    sheaf_diffusion,
    sheaf_harmonic_extension,
    sheaf_laplacian,
)

__all__ = [
    'BanachContractionVerifier',
    'CellularSheaf',
    'Cochain',
    'DiscreteForm',
    'EdgeStalkCoord',
    'EuclideanSpace',
    'HodgeDecomposition',
    'InnerProductSpace',
    'NormedSpace',
    'ReproducingKernelHilbertSpace',
    'RestrictionMap',
    'StalkCoord',
    'adjacency_spectrum',
    'algebraic_connectivity',
    'canonicalize_form',
    'cochain_to_flow',
    'codifferential',
    'contractive_fixed_point',
    'cosine_kernel',
    'cosine_similarity',
    'divergence',
    'eigen_centrality',
    'exterior_derivative',
    'fiedler_vector',
    'flow_to_cochain',
    'forman_ricci_curvature',
    'gaussian_kernel',
    'gradient',
    'gram_schmidt',
    'hecke_graph_operator',
    'helmholtz_hodge_decomposition',
    'hodge_laplacian',
    'hodge_star',
    'inner_euclidean',
    'is_cat0_four_point',
    'is_ramanujan_graph',
    'laplacian',
    'laplacian_matrix',
    'laplacian_smoothing',
    'laplacian_spectrum',
    'linear_kernel',
    'nonlinear_poincare_ratio',
    'norm_frobenius',
    'norm_operator_1',
    'norm_operator_inf',
    'norm_p',
    'pagerank',
    'planar_mean_width',
    'polynomial_kernel',
    'rbf_kernel',
    'sheaf_diffusion',
    'sheaf_harmonic_extension',
    'sheaf_laplacian',
    'spectral_bipartition',
    'support_function',
]
