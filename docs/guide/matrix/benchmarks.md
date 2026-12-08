---
title: Performance & Sparsity Benchmarks
description: Sparsity crossover benchmarks and algorithmic speedups of sparse dictionary matrices in AlgebraX.
---

# Performance & Sparsity Benchmarks

The `algebrax` library is engineered specifically for **Sparse Data** and polymorphic semiring algebras.
While pure Python dictionaries incur memory and hashing overhead compared to contiguous C-arrays, the algorithmic advantage
of sparsity ($\mathcal{O}(\text{nnz})$ vs $\mathcal{O}(N^3)$) yields dramatic speedups on sparse structures.

---

### The Sparsity Crossover Point

Below is a benchmark comparing `algebrax.matrix.core.dot` against naive $\mathcal{O}(N^3)$ list-of-lists multiplication
across varying sparsity densities and matrix sizes.

**Scenario:** Matrix Multiplication ($N \times N$).

| Density | Speedup ($N=50$) | Speedup ($N=100$) | Speedup ($N=200$) | Speedup ($N=500$) | Speedup ($N=1000$) |
|:--------|:-----------------|:------------------|:------------------|:------------------|:-------------------|
| **1%**  | 502x             | 970x              | 1294x             | 1649x             | 1742x              |
| **5%**  | 53x              | 60x               | 72x               | 85x               | 122x               |
| **10%** | 18x              | 19x               | 25x               | 34x               | 36x                |
| **20%** | 6x               | 7x                | 7.5x              | 6.8x              | 10x                |
| **50%** | 1.25x            | 1.5x              | 1.35x             | 1.13x             | 2.2x               |
| **60%** | 0.93x            | 0.8x              | 0.98x             | 1.06x             | 1.35x              |

!!! tip "Key Takeaway"
    Use `algebrax` when your data density is **below 50%** or when operating over non-field algebraic structures (tropical,
    arctic, boolean, fuzzy, path provenance, or Clifford multivectors) where hardware BLAS is inapplicable.

### Output-Sensitive Sparse Hot Paths

Beyond sparse matrix multiplication (`dot`), core linear algebra and topological kernels maintain output-sensitive
complexity without dense allocations:

- **`inner` & `mat_vec`**: Iterates over the smaller operand in $O(\min(\text{nnz}(u), \text{nnz}(v)))$ with zero intermediate `set` allocations and a native Python fast path when `semiring is None`.
- **`inv`**: Factors $PA = LU$ **once** and reuses triangular solves across columns in $O(N^3)$ total time.
- **`rank`**: Executes forward-only sparse elimination in `algebrax.matrix.eliminate`, skipping RREF back-substitution fill-in.
- **`SimplicialComplex`**: Lazily constructs exact integer-signed `boundary_matrices` once on first access rather than rebuilding per face insertion.

---

### Benchmark Reproduction Script

```python linenums="1"
import random
import timeit
import algebrax as ax


def generate_sparse_matrix(rows, cols, density=0.1):
    """Generate a sparse dict-of-dicts matrix."""
    matrix = {}
    for r in range(rows):
        row_data = {}
        for c in range(cols):
            if random.random() < density:
                row_data[c] = 1.0
        if row_data:
            matrix[r] = row_data
    return matrix


# Benchmark algebrax.matrix.core.dot vs naive multiplication
A = generate_sparse_matrix(100, 100, density=0.05)
B = generate_sparse_matrix(100, 100, density=0.05)

t_algebrax = timeit.timeit(lambda: ax.matrix.dot(A, B), number=50)
print(f'AlgebraX sparse dot execution time (50 runs): {t_algebrax:.4f} s')
```

---

### Sparse Semiring Scaling vs. SuiteSparse:GraphBLAS

For workloads over GraphBLAS-native semirings (`TropicalSemiring`, `ArcticSemiring`, `BottleneckSemiring`,
`MinTimesSemiring`, `ViterbiSemiring`, `BooleanSemiring`, `StandardSemiring`), `algebrax.converters` provides lazy
bridges (`to_graphblas`, `from_graphblas`) to the compiled C **SuiteSparse:GraphBLAS** engine.

Measured on Python 3.14 (`python-graphblas 2026.11.0`, `suitesparse-graphblas 10.5.2.0`) via the repository benchmark
suite:

| Workload | Density | AlgebraX Mean | GraphBLAS Mean | Compute Ratio |
|:---------|:-------:|--------------:|---------------:|--------------:|
| **Tropical (`60 × 60`, `min_plus`)** | 5% | 206 µs | 86 µs | 2.4× |
| **Tropical (`60 × 60`, `min_plus`)** | 25% | 3.47 ms | 211 µs | 16.5× |
| **Tropical (`60 × 60`, `min_plus`)** | 50% | 12.79 ms | 1.56 ms | 8.2× |
| **Boolean (`100 × 100`, `lor_land`)** | 2% | 178 µs | 92 µs | 1.9× |
| **Boolean (`100 × 100`, `lor_land`)** | 10% | 2.29 ms | 247 µs | 9.3× |
| **Boolean (`100 × 100`, `lor_land`)** | 25% | 11.46 ms | 398 µs | 28.8× |

**Bridge Round-Trip Overhead (`100 × 100`, 5% density):** `to_graphblas` **282 µs** mean · `from_graphblas` **408 µs**
mean (**~690 µs** combined round-trip).

!!! tip "Amortization Crossover"
    At ultra-low density ($\le 5\%$) for single-shot multiplies, pure-Python `algebrax.matrix.dot` is **faster
    end-to-end** than paying the ~690 µs round-trip bridge cost. Offload via `to_graphblas` / `from_graphblas` when
    density exceeds ~10% or when running multi-step iterative powers and closures inside GraphBLAS.

Reproduce locally with the optional `benchmark` dependency group:

```bash
uv run --group benchmark pytest benchmarks/test_benchmarks.py -k graphblas --benchmark-only
```

---

## Related Recipes & Applications

* [Sparse Tensor Einstein Summation](../../recipes.md) — Multi-index sparsity benchmarks.
