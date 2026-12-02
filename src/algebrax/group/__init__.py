"""
Group Theory, Finite Groups, Coset Decompositions, and Permutation Symmetries.

Modules:
    - finite: `FiniteGroup`, `FiniteCommGroup`, `conjugacy_classes`, subgroups, cosets,
      double cosets, quotients.
    - pointed: `ZeroAdjoinedGroup`, `ZeroAdjoinedCommGroup` (general pointed $G^0$ groups with zero).
    - canonical: Concrete finite groups (`cyclic_group`, `dihedral_group`, `quaternion_group`,
      `symmetric_group`, `alternating_group`, `direct_product`).
    - permutation: Sparse mapping permutation utilities (`compose`, `invert`, `signature`).
"""

from algebrax.algebra._group import (
    AddCommGroup,
    AddGroup,
    CommGroup,
    CommGroupWithZero,
    Group,
    GroupAction,
    GroupWithZero,
)
from algebrax.group.canonical import (
    alternating_elements,
    alternating_group,
    cyclic_group,
    dihedral_elements,
    dihedral_group,
    dihedral_inv,
    dihedral_mul,
    direct_product,
    quaternion_elements,
    quaternion_group,
    quaternion_inv,
    quaternion_mul,
    symmetric_elements,
    symmetric_group,
    symmetric_inv,
    symmetric_mul,
)
from algebrax.group.finite import (
    FiniteCommGroup,
    FiniteGroup,
    conjugacy_classes,
)
from algebrax.group.permutation import compose, invert, signature
from algebrax.group.pointed import (
    ZeroAdjoinedCommGroup,
    ZeroAdjoinedGroup,
)

__all__ = [
    'AddCommGroup',
    'AddGroup',
    'CommGroup',
    'CommGroupWithZero',
    'FiniteCommGroup',
    'FiniteGroup',
    'Group',
    'GroupAction',
    'GroupWithZero',
    'ZeroAdjoinedCommGroup',
    'ZeroAdjoinedGroup',
    'alternating_elements',
    'alternating_group',
    'compose',
    'conjugacy_classes',
    'cyclic_group',
    'dihedral_elements',
    'dihedral_group',
    'dihedral_inv',
    'dihedral_mul',
    'direct_product',
    'invert',
    'quaternion_elements',
    'quaternion_group',
    'quaternion_inv',
    'quaternion_mul',
    'signature',
    'symmetric_elements',
    'symmetric_group',
    'symmetric_inv',
    'symmetric_mul',
]
