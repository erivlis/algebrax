---
title: Probability & Information Theory
description: Markov chains, entropy, Kullback-Leibler divergence, mutual information, and PageRank.
---

# Probability & Information Theory (`algebrax.probability`)

`algebrax.probability` provides statistical physics and information-theoretic metrics:

1. **Stationary Distributions (`markov_steady_state`)**: Solves principal eigenvector equilibrium $\pi P = \pi$.
2. **Shannon Entropy (`entropy`)**: Measures state information content $H(P) = -\sum p_i \ln p_i$.
3. **Kullback-Leibler Divergence (`kl_divergence`)**: Relative entropy between distributions.
4. **Jensen-Shannon Divergence (`js_divergence`)**: Symmetric information distance.
5. **Mutual Information (`mutual_information`)**: Information leakage audit.

---

# PageRank (Algebraic)

**PageRank** is the stationary distribution of a random walk on a graph.
Algebraically, it is the principal eigenvector of the transition matrix.

We can compute it using **Power Iteration** (repeated matrix-vector multiplication).

$$v_{t+1} = \alpha M v_t + (1-\alpha) \frac{1}{N} \mathbf{1}$$

Where:
*   $M$ is the column-stochastic transition matrix.
*   $\alpha$ is the damping factor (usually 0.85).

<!-- name: test_pagerank -->

```python linenums="1"
import algebrax as ax


def pagerank(graph, alpha=0.85, iterations=20):
    # 1. Convert Adjacency to Stochastic Matrix M
    # Each column must sum to 1.
    # Since our matrix is row-based (dict[row][col]), we ax.probability.normalize rows
    # and then multiply v * M (row vector * matrix).

    M = {}
    nodes = set(graph.keys())
    for u, neighbors in graph.items():
        nodes.update(neighbors.keys())
        degree = len(neighbors)
        if degree > 0:
            M[u] = {v: 1.0 / degree for v in neighbors}
        else:
            # Dangling node (sink): distribute to everyone (or self)
            # Simplified: stay put
            M[u] = {u: 1.0}

    all_nodes = sorted(list(nodes))
    N = len(all_nodes)

    # 2. Initialize Rank Vector (Uniform)
    v = {node: 1.0 / N for node in all_nodes}

    # 3. Power Iteration
    semiring = ax.semiring.StandardSemiring()

    for _ in range(iterations):
        # v_new = v * M
        # We treat v as a 1xN matrix for the library
        v_matrix = {0: v}
        res_matrix = ax.matrix.dot(v_matrix, M, semiring=semiring)
        v_next_raw = res_matrix.get(0, {})

        # Apply Damping Factor
        # v = alpha * (v * M) + (1-alpha) / N
        v_next = {}
        teleport = (1 - alpha) / N

        for node in all_nodes:
            val = v_next_raw.get(node, 0.0)
            v_next[node] = alpha * val + teleport

        v = v_next

    return v


# Web Graph
# A -> B, C
# B -> C
# C -> A
web = {'A': {'B': 1, 'C': 1}, 'B': {'C': 1}, 'C': {'A': 1}}

ranks = pagerank(web)
# Sort by rank
sorted_ranks = sorted(ranks.items(), key=lambda x: x[1], reverse=True)

print('PageRank:')
for node, rank in sorted_ranks:
    print(f'{node}: {rank:.4f}')
```

---

## Boundary Preconditions & State Safety

To fail fast on invalid probabilistic inputs and prevent aliased state mutation:

- **Information-Theoretic Functions (`entropy`, `cross_entropy`, `kl_divergence`, `mutual_information`)**:
  - Require a finite logarithm base `base > 0` with `base != 1` (booleans, `NaN`, and `±inf` raise `ValueError`).
  - Reject negative, boolean, `NaN`, or non-finite probability entries with `ValueError`.
- **Bayesian Updates (`bayes_update`)**:
  - When `evidence` is supplied explicitly, it must be finite and strictly positive (`evidence <= 0`, `NaN`, or `bool`
    raises `ValueError` even if `prior` and `likelihood` have disjoint support).
  - When `evidence=None` and `prior` and `likelihood` have disjoint support, returns `{}`.
- **Markov Transitions (`markov_step`)**:
  - `steps` must be a non-negative integer (negative integers and booleans raise `ValueError`).
  - `steps=0` returns a fresh non-aliased shallow copy `dict(state)` so mutating the result never mutates the caller's
    state dictionary.

---

## Related Recipes & Applications

* [Post-Quantum Cryptography](../../recipes.md) — Zero leakage verification via `mutual_information`.
* [Supply Chain Logistics](../../recipes.md) — Demand distribution divergence via `kl_divergence`.
* [Natural Language Parsing](../../recipes.md) — Parse tree structural ambiguity via `entropy`.
