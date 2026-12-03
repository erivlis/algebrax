# EXP-0016: Asymptotic Tensor Geometry & Hadamard Spectral Spaces — Multipartite Tensor Semirings, Exterior Contractions, and $\mathrm{CAT}(0)$ Wire Metrics

| Field           | Value                                                                                                                                                                                                                                                           |
|:----------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **EXP**         | 0016                                                                                                                                                                                                                                                            |
| **Title**       | Asymptotic Tensor Geometry & Hadamard Spectral Spaces — Multipartite Tensor Semirings, Exterior Contractions, and $\mathrm{CAT}(0)$ Wire Metrics                                                                                                                |
| **Author**      | Eran Rivlis, Antigravity AI, Grand Council                                                                                                                                                                                                                      |
| **Status**      | Concluded                                                                                                                                                                                                                                                       |
| **Type**        | Architectural & Research Exploration                                                                                                                                                                                                                            |
| **Created**     | 2026-12-03                                                                                                                                                                                                                                                      |
| **Updated**     | 2026-12-03                                                                                                                                                                                                                                                      |
| **Related EPs** | [EP-0160](../../../docs/proposals/EP-0160-clifford-geometric-algebra.md), [EP-0190](../../../docs/proposals/EP-0190-pure-algebraic-hierarchy-groups-rings-fields-modules.md), [EP-0200](../../../docs/proposals/EP-0200-categorical-foundations-functors-natural-transformations-and-enriched-matrices.md), [EP-0266](../../../docs/proposals/EP-0266-multipartite-tensor-calculus-exterior-contractions-and-cat0-metrics.md) |

---

## 1. Abstract & Context

### 1.1 The Research Question
> *How much of the 2026 OpenAI monograph ["Euclidean geometry in the asymptotic spectrum of tensors"](./papers/euclidean_geometry_in_the_asymptotic_spectrum_of_tensors_2026.pdf) (86 pp., November 24, 2026) represents universal, exact algebraic mechanisms that belong natively in `AlgebraX`, and where must we draw a strict architectural boundary against problem-specific complexity-theory scaffolding?*

### 1.2 Mathematical Premise of the Source Paper
Over **any ground field** $k$ (including finite fields $\mathbb{F}_p$ and $\mathbb{Q}$) and any real Hilbert space $K$, Strassen's asymptotic spectrum assigns invariants $F(T) \ge 0$ to multipartite tensors on a finite party set $J$ ($|J| \ge 2$) that are monotone under local linear restrictions and form homomorphisms of the **multipartite tensor semiring**:

$$F(X \oplus_J Y) = F(X) + F(Y), \qquad F(X \otimes_J Y) = F(X)\,F(Y), \qquad F(\Delta_J(r)) = r.$$

Passing to logarithmic **prices** $H(T) = \log_2 F(T)$ converts tensor products into addition, turns binary wire prices $d(a, b) = H(E_{ab}(2))$ into a pseudometric on the parties, and raises two structural questions:
1. **Algebra $\implies$ Geometry (Part I, §§1–6):** Why does pure multilinear algebra force spectral wire metrics to satisfy nonpositive Alexandrov curvature ($\mathrm{CAT}(0)$), force normed spectral planes to satisfy the parallelogram law (inner-product rigidity), and force the price of a $q$-valued shared-label diagonal tensor $\Delta_S(q)$ on a Euclidean flat to equal $(\log_2 q)\,W(\operatorname{conv}(S))$, where $W$ is the Cauchy–Crofton / Gaussian mean width?
2. **Existence of Arbitrarily High-Dimensional Spectral Flats (Parts II–III, §§7–16):** Why must every field $k$ admit isometric spectral flats $\mathbb{R}^d$ of every finite dimension $d \ge 1$? (Proved by contradiction assuming a maximal flat dimension $k$ over $\mathbb{F}_p$, excluding $(k+1)$-cubes, building Grassmannian port expanders via nonlinear Poincaré inequalities, compressing trivalent wire networks with tagged-permutation gates, and diagonalizing a universal weighted RAM evaluator on an external catalyst grid.)

---

## 2. Exploration, Options Analysis & Empirical Findings

All algebraic mechanisms from Part I (§§1–5) and §11.1 were implemented and machine-verified in [`sources/part1_algebraic_verification.py`](./sources/part1_algebraic_verification.py), producing archived exact outputs in [`sources/part1_findings.json`](./sources/part1_findings.json).

### 2.1 Multipartite Tensor Semiring & The Square-Cut Obstruction (§§1.1, 2.1–2.2)
- **Mechanism:** Unlike coordinate-wise matrix addition, Strassen's party-wise direct sum $X \oplus_J Y$ places $X$ and $Y$ into disjoint block coordinates `(0, i_p)` and `(1, j_p)` at every active party $p \in S \subseteq J$ (retaining trivial `0` slots on inactive axes), while $X \otimes_J Y$ pairs party coordinates `(i_p, j_p)`. In `AlgebraX`, hashable composite tuple keys inside `AlgebraicTrie` represent both operations **without dense padding, dimension metadata, or integer mixed-radix flattening**.
- **Field-Polymorphic Cut Rank:** Reshaping a tensor across any nontrivial bipartition $A \sqcup B = J$ into a `RectSparseMatrix` and calling `algebrax.matrix.rank(..., field=...)` produces an exact Strassen spectral point over both `StandardField(Fraction)` and `ModularField(2)`.
- **Empirical Counterexample (`part1_findings.json`):**
  - On a 4-party square $\{0, 1, 2, 3\}$ split by vertical $\{0, 3\} \mid \{1, 2\}$ and horizontal $\{0, 1\} \mid \{2, 3\}$ midlines, a horizontal wire $U = E_{01}(2)$ has cut ranks $(2, 1)$ and a vertical wire $V = E_{03}(2)$ has cut ranks $(1, 2)$ (geometric mean $\sqrt{2} \approx 1.4142$ each).
  - Their party-wise direct sum $U \oplus_J V$ has cut ranks $(3, 3)$ over both $\mathbb{Q}$ and $\mathbb{F}_2$, giving geometric mean $\sqrt{9} = 3.0 > 2\sqrt{2} \approx 2.8284$—proving that naive geometric means of cut ranks **violate direct-sum additivity**.
  - Furthermore, the wire pseudometric obtained by averaging those two cuts has side length $\frac{1}{2}$ and diagonal $1$, violating Alexandrov's four-point $\mathrm{CAT}(0)$ inequality (Eq. 4.5) by $1^2 + 1^2 - 4(\frac{1}{2})^2 = +1.0 > 0$.
  - On a 3-party triangle (Figure 1), the shared-bit GHZ diagonal $\Delta_{\{0,1,2\}}(2)$ has single-party cut ranks $(2, 2, 2)$ (Euclidean price $\frac{1}{2}P$), whereas the 3-wire $2 \times 2$ matrix-multiplication triangle $E_{01}(2) \otimes_J E_{12}(2) \otimes_J E_{20}(2)$ has cut ranks $(4, 4, 4)$ (Euclidean price $P$).

### 2.2 Exterior CAR & The Integral Shifted Crossing Factorization (§§3.2, 4.1)
- **Canonical Anticommutation Relation (CAR) over $\mathbb{Z}$:** On the exterior algebra $\bigwedge \mathbb{Z}^Q$, left exterior multiplication $L_i(v) = e_i \wedge v$ and signed dual interior contraction $D_j(v_1 \wedge \dots \wedge v_b) = \sum_{a=1}^b (-1)^{a-1} (v_a)_j v_1 \wedge \dots \wedge \widehat{v_a} \wedge \dots \wedge v_b$ satisfy
  $$D_j L_i + L_i D_j = \delta_{ij} I, \qquad L_i L_j + L_j L_i = 0, \qquad D_i D_j + D_j D_i = 0$$
  with pure integer signs (`car_blades_checked = 32` on $\bigwedge \mathbb{Z}^5$), so the identity survives reduction modulo every prime $p$ (including $\mathbb{F}_2$).
- **Theorem 4.1 Finite-Energy Verification (`part1_findings.json`):** Using normal-ordered divided-derivative free-fermion fields $Y_I(z) = :\prod_{i \in I} \partial_z^{(i)}\psi(z):$ at cutoffs $2H = 5$ ($d_X = 4$ nonempty states), $2E = 3$ ($d_Y = 3$ states), and shift $s = +1$:
  - The binomial-minor pairing matrix $C_{IJ} = (-1)^{\binom{m}{2} + \sum_{i \in I} i}\det[\binom{i+j}{i}]$ has exact determinant $\det(C) = -1$ (`GL_4(Z)` unimodular!).
  - Applying $C^{-1} \in \mathbb{Z}^{4 \times 4}$ to the $X_+$ index decomposes the unsplit two-wire tensor $E_{X_+X_-}(4) \otimes_J E_{Y_+Y_-}(3)$ (whose crossing rank is $4 \times 3 = 12$ across both cuts) into an exact integer sum $T_+ + T_-$ where:
    - Across $(X_+Y_+ \mid X_-Y_-)$: $\operatorname{rank}_{\mathbb{Q}}(T_+) = 9 < 12$ and $\operatorname{rank}_{\mathbb{F}_2}(T_+) = 8 < 12$.
    - Across $(X_+Y_- \mid X_-Y_+)$: $\operatorname{rank}_{\mathbb{Q}}(T_-) = 5 < 12$ and $\operatorname{rank}_{\mathbb{F}_2}(T_-) = 4 < 12$.
  - This single integer identity is the algebraic engine that forces norm parallelogram rigidity (Lemma 4.2) and Alexandrov $\mathrm{CAT}(0)$ nonpositive curvature (Theorem 4.3) over every field.

### 2.3 Nonlinear Poincaré Inequalities & Hadamard $\mathrm{CAT}(0)$ Spaces (§§4.3, 5.2, 11.1)
- **Grassmannian Curvature Separation (Lemma 11.3):** On $\mathrm{Gr}(2, \mathbb{F}_2^4)$ ($35$ subspaces, $630$ ordered adjacent pairs with $\dim(U+V)=3$, $560$ ordered complementary pairs with $\dim(U+V)=4$):
  - Under a Euclidean ($\mathrm{CAT}(0)$) indicator embedding in $\mathbb{R}^{15}$, $B_1 = 4.0$ and $B_2 = 6.0$, giving $B_2 / B_1 = 1.5 < 2$ (strict $\eta = 0.5$ curvature gain).
  - Under the shortest-path metric of the Grassmann graph (which embeds isometrically in non-$\mathrm{CAT}(0)$ $\ell_\infty^{35}$), $B_1 = 1.0$ and $B_2 = 4.0$, giving $B_2 / B_1 = 4.0 > 2$—violating the $\mathrm{CAT}(0)$ complementary bound!
- **Planar Mean Width & Zero-Cost Hull Copying (Proposition 5.2, Theorem 5.3):** For a $3$-$4$-$5$ triangle, exact half-perimeter $W(T) = 6.0$ matches 4096-node Cauchy–Crofton angular quadrature ($5.99999971$), and appending an interior copy at $(1, 1) \in \operatorname{conv}(T)$ leaves $W(T \cup \{(1, 1)\}) = 6.0$ strictly unchanged.

### 2.4 Comparative Evaluation of Adoption Options

| Option | Scope | Pros | Cons / Risks | Verdict |
|:-------|:------|:-----|:-------------|:--------|
| **Option A: Full Monograph Simulation (Parts I–III)** | Include routing protocols, AKS/Batcher trace checkers, 6-party lane compressors, and RAM diagonalizers in `src/algebrax/`. | Covers 100% of the paper's narrative. | Violates **Policy vs. Mechanism** and **Simplicity (`PRINCIPLES.md`)**: Parts II–III are ephemeral proof-by-contradiction scaffolding for a non-existent maximal flat $k$, with zero reusable API value. | **Rejected (Dennis Point)** |
| **Option B: Pure Exploration + Showcase Recipe Only** | Document in `EXP-0016` and `recipes/asymptotic_tensor_geometry.py` without touching `src/algebrax/`. | Zero core maintenance surface. | Leaves genuine missing primitives (party-wise $\oplus_J, \otimes_J$, cut rank, Grassmann interior contraction $D_j$, $\mathrm{CAT}(0)$ four-point & nonlinear Poincaré diagnostics) buried in ad-hoc recipe helpers. | **Insufficient Alone** |
| **Option C: Phased Synthesis (`EXP-0016` $\to$ Recipe $\to$ `EP-0266` Core Primitives)** | Archive provenance in `EXP-0016`, build the flagship recipe, then extract only orthogonal, zero-dependency Part I / §11.1 mechanisms into `tensor`, `clifford`, `analysis`, and `verification`. | Preserves zero-dependency purity, `O(nnz)` tuple-trie sparsity, field polymorphism (`Fraction`, `GF(p)`), and Popperian law verification. | Requires careful API design so multipartite keys, 1-based Clifford blades, and metric diagnostics compose seamlessly. | **Selected** |

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 The Dennis Point: Rejecting Complexity-Theoretic Proof Scaffolding
Per `AGENTS.md` Protocol 2 (*Critical Dissent*), we explicitly draw two bright lines:
1. **No Asymptotic Spectrum Oracle Claims:** Computing Strassen's full asymptotic spectrum $\Delta(\mathcal{S}_J)$ or asymptotic rank $\underset{\sim}{R}(T)$ for arbitrary tensors is computationally intractable (even tensor rank is NP-hard over every field). `AlgebraX` must expose **exact computable spectral points** (`flattening_rank` over arbitrary `Field[V]`) and **exact algebraic constructions** ($\oplus_J$, $\otimes_J$, $\Delta_S(q)$, exterior CAR, $\mathrm{CAT}(0)$ & mean-width functionals), never heuristic approximations masquerading as universal spectral solvers.
2. **Zero Proof-By-Contradiction Bloat in Core:** Sections 7–10 and 12–16 (catalyst altimeters, advised RAM selectors, Leighton column-sorting, universal tick diagonalization) exist solely to derive $Z(a) - \widehat{Z}(a) = I$ under a false finite-dimensionality assumption. None of that belongs in `src/algebrax/`.

### 3.2 Alignment with `AlgebraX` Core Invariants
- **Sparse-First Representation (`AlgebraicTrie` & `Mapping`):** Party-wise direct sum `party_direct_sum` and party-wise Kronecker product `party_kronecker` use unboxed composite tuple coordinates `(block_id, coord)` and `(coord_a, coord_b)`, preserving `O(nnz)` storage without dense array allocation or shape-tuple bookkeeping.
- **Ring & Field Polymorphism:**
  - `flattening_rank` delegates directly to `algebrax.matrix.eliminate.rank(..., field=...)`, inheriting exact elimination over `StandardField(Fraction)`, `ModularField(p)`, and `GaloisField(p, m)`.
  - `exterior_wedge` ($L_i$) and `interior_contraction` ($D_j$) in `algebrax.clifford` accept any `Ring[V]` (defaulting to `StandardRing(int)` or `StandardField(float)` as appropriate), enabling exact integer and finite-field CAR verification alongside `CliffordAlgebra(0, 0, r)`.
- **Metric & Convex Analysis (`algebrax.analysis`):**
  - `is_cat0_four_point` and `nonlinear_poincare_ratio` operate directly on `SparseMatrix[K, float]` distance/adjacency mappings, complementing `LawvereMetricCategory` and `algebrax.analysis.spectral` (linear Cheeger/Fiedler Laplacians generalized to Mendel–Naor nonlinear metric targets).
  - `support_function` and `planar_mean_width` provide exact zero-dependency convex geometry primitives for Theorem 5.3's shared-label price formula.

---

## 4. The Verdict / Actionable Phased Rollout

Following the Architect's explicit execution sequence (`3 -> 1 -> 2`):

1. **Phase 1 — Research Compendium (`EXP-0016`, Completed):**
   - Archive the 86-page paper, empirical verification suite (`part1_algebraic_verification.py`), machine-verified JSON results (`part1_findings.json`), and architectural boundary in this compendium.
2. **Phase 2 — Flagship Executable Recipe (`recipes/asymptotic_tensor_geometry.py` + `.ipynb`):**
   - Author a narrative, executable Jupytext recipe walking end-to-end through multipartite tensor semirings, the square-midline geometric-mean failure, Figure 1's shared-bit vs. matrix-multiplication triangle, exterior CAR & Theorem 4.1's integral shifted crossing factorization over $\mathbb{Q}$ and $\mathbb{F}_2$, $\mathrm{CAT}(0)$ Grassmannian curvature vs. $\ell_\infty$ counterexamples, and planar mean width.
3. **Phase 3 — Standards-Track Enhancement Proposal (`EP-0267`) & Core Promotion:**
   - Formalize and implement orthogonal primitives in:
     - `algebrax.tensor`: `diagonal_tensor`, `party_direct_sum`, `party_kronecker`, `flattening_matrix`, `flattening_rank`.
     - `algebrax.clifford`: `exterior_wedge`, `interior_contraction`, and `CliffordAlgebra.interior_contraction`.
     - `algebrax.analysis`: `is_cat0_four_point`, `nonlinear_poincare_ratio`, `support_function`, `planar_mean_width`.
     - `algebrax.verification`: `verify_flattening_spectral_point_laws`, `verify_exterior_car_laws`.
   - Refactor `recipes/asymptotic_tensor_geometry.py` (and re-sync `.ipynb`) to consume the new `algebrax` core primitives directly, backed by unit/negative-control tests and Zensical documentation updates.

---

## 5. Related Enhancement Proposals & Artifacts

### Standards-Track Proposals
- **[EP-0267: Multipartite Tensor Calculus, Exterior Contractions & CAT(0) Metric Geometry](../../../docs/proposals/EP-0267-multipartite-tensor-calculus-exterior-contractions-and-cat0-metrics.md)** — Resulting Standards-Track specification promoting the Part I & §11.1 primitives into `algebrax.tensor`, `algebrax.clifford`, `algebrax.analysis`, and `algebrax.verification`.
- **[EP-0160: Clifford Geometric Algebra](../../../docs/proposals/EP-0160-clifford-geometric-algebra.md)** — Base $\mathcal{C}\ell(p, q, r)$ multivector blade representation extended with polymorphic Grassmann wedge/contraction operators.
- **[EP-0190: Pure Algebraic Hierarchy](../../../docs/proposals/EP-0190-pure-algebraic-hierarchy-groups-rings-fields-modules.md)** — Supplies `Ring`, `Field`, `StandardField(Fraction)`, and `ModularField(p)` for characteristic-independent rank and CAR verification.

### Bundled Compendium Artifacts
- [`papers/euclidean_geometry_in_the_asymptotic_spectrum_of_tensors_2026.pdf`](./papers/euclidean_geometry_in_the_asymptotic_spectrum_of_tensors_2026.pdf) — Preserved copy of OpenAI's *"Euclidean geometry in the asymptotic spectrum of tensors"* (November 24, 2026, 86 pp.).
- [`sources/part1_algebraic_verification.py`](./sources/part1_algebraic_verification.py) — Self-contained pure-Python + `AlgebraX` verification script testing §§1–5 and §11.1 over $\mathbb{Z}$, $\mathbb{Q}$, and $\mathbb{F}_2$.
- [`sources/part1_findings.json`](./sources/part1_findings.json) — Archived machine-verified outputs (cut ranks, Theorem 4.1 unimodular $\det(C) = -1$ and shifted crossing ranks, Grassmannian $\mathrm{Gr}(2, \mathbb{F}_2^4)$ $\mathrm{CAT}(0)$ ratios, and planar mean widths).
