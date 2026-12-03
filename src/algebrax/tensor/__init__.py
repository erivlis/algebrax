"""
Tensor algebra, Einstein summation, multipartite tensor semirings, and angular momentum coupling.

Re-exports arbitrary-rank sparse tensor contractions (`einsum`, `outer_product`, `dot`,
`flatten_tensor`, `unflatten_tensor`, `permute_tensor`, `unpermute_tensor`), Strassen multipartite
tensor semiring operations and cut-flattening ranks (`diagonal_tensor`, `party_direct_sum`,
`party_kronecker`, `flattening_matrix`, `flattening_rank`), and sparse Clebsch-Gordan coupling
3-tensors (`clebsch_gordan_coefficient`, `clebsch_gordan_tensor`, `clebsch_gordan_matrix`).
"""

from algebrax.tensor import core, coupling, multipartite
from algebrax.tensor.core import (
    dot,
    einsum,
    flatten_tensor,
    outer_product,
    permute_tensor,
    unflatten_tensor,
    unpermute_tensor,
)
from algebrax.tensor.coupling import (
    clebsch_gordan_coefficient,
    clebsch_gordan_matrix,
    clebsch_gordan_tensor,
)
from algebrax.tensor.multipartite import (
    diagonal_tensor,
    flattening_matrix,
    flattening_rank,
    party_direct_sum,
    party_kronecker,
)

__all__ = [
    'clebsch_gordan_coefficient',
    'clebsch_gordan_matrix',
    'clebsch_gordan_tensor',
    'core',
    'coupling',
    'diagonal_tensor',
    'dot',
    'einsum',
    'flatten_tensor',
    'flattening_matrix',
    'flattening_rank',
    'multipartite',
    'outer_product',
    'party_direct_sum',
    'party_kronecker',
    'permute_tensor',
    'unflatten_tensor',
    'unpermute_tensor',
]
