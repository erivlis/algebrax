---
title: Recipes & Applications
description: Practical use-case recipes and interactive laboratory applications for algebrax.
icon: lucide/chef-hat
---

# Recipes & Applications

The [`../recipes/`](https://github.com/erivlis/algebrax/tree/main/recipes) folder contains runnable use-case scripts,
Jupyter Notebooks (`.ipynb`), and an interactive graphical laboratory demonstrating `algebrax` in real-world scenarios.

---

## Use Cases

### 2D Image Processing
* **Files**: [`image_processing.py`](https://github.com/erivlis/algebrax/blob/main/recipes/image_processing.py) | [`image_processing.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/image_processing.ipynb)
* **Run**: `uv run recipes/image_processing.py`
* **Components**: `harmonic.convolve`, `StandardSemiring`, `ArcticSemiring`, `TropicalSemiring`
* **Summary**: Applies 2D spatial convolution (`key_op = add_2d`) for linear image filtering (Sobel edge detection, sharpening) and non-linear mathematical morphology (Dilation via Max-Plus, Erosion via Min-Plus). Includes PIL Image support.

---

### Urban Traffic Resilience
* **Files**: [`traffic_network_resilience.py`](https://github.com/erivlis/algebrax/blob/main/recipes/traffic_network_resilience.py) | [`traffic_network_resilience.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/traffic_network_resilience.ipynb)
* **Run**: `uv run recipes/traffic_network_resilience.py`
* **Components**: `semiring.TropicalSemiring`, `matrix.core.power`, `analysis.forman_ricci_curvature`, `probability.markov_steady_state`
* **Summary**: Combines Tropical matrix powers ($M^k$) for shortest-path travel latency, Forman-Ricci edge curvature ($K < 0$) to identify highway choke points, and Markov steady-state analysis for equilibrium traffic distribution.

---

### Natural Language Parsing
* **Files**: [`nlp_provenance_parser.py`](https://github.com/erivlis/algebrax/blob/main/recipes/nlp_provenance_parser.py) | [`nlp_provenance_parser.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/nlp_provenance_parser.ipynb)
* **Run**: `uv run recipes/nlp_provenance_parser.py`
* **Components**: `matrix.core.dot`, `semiring.ProvenanceSemiring`, `probability.entropy`
* **Summary**: Executes CYK Context-Free Grammar parsing via matrix multiplication (`dot`), tracks symbolic rule derivation polynomials with `ProvenanceSemiring`, and audits syntactic ambiguity using Shannon entropy $H(\text{Trees})$.

---

### Post-Quantum Cryptography
* **Files**: [`post_quantum_crypto_exchange.py`](https://github.com/erivlis/algebrax/blob/main/recipes/post_quantum_crypto_exchange.py) | [`post_quantum_crypto_exchange.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/post_quantum_crypto_exchange.ipynb)
* **Run**: `uv run recipes/post_quantum_crypto_exchange.py`
* **Components**: `semiring.DigitalSemiring`, `matrix.core.dot`, `harmonic.z_transform`, `probability.mutual_information`
* **Summary**: Demonstrates non-commutative matrix key exchange ($U = A M A, V = B M B$) over `DigitalSemiring`, complex Z-transform modulation $X(z)$ at shared key coordinates, and mutual information verification ($I(X; Y) = 0$).

---

### Supply Chain Logistics
* **Files**: [`supply_chain_optimal_transport.py`](https://github.com/erivlis/algebrax/blob/main/recipes/supply_chain_optimal_transport.py) | [`supply_chain_optimal_transport.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/supply_chain_optimal_transport.ipynb)
* **Run**: `uv run recipes/supply_chain_optimal_transport.py`
* **Components**: `trie.AlgebraicTrie`, `lattice.join`, `lattice.meet`, `probability.kl_divergence`
* **Summary**: Stores 3D demand tensors `(Warehouse, Region, Season)` with subtree contraction via `AlgebraicTrie`, calculates peak ($\vee$) and baseline ($\wedge$) capacity bounds with lattice join/meet, and audits allocation mismatch using KL divergence.

---

### Financial Risk & Portfolio
* **Files**: [`financial_risk_portfolio.py`](https://github.com/erivlis/algebrax/blob/main/recipes/financial_risk_portfolio.py) | [`financial_risk_portfolio.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/financial_risk_portfolio.ipynb)
* **Run**: `uv run recipes/financial_risk_portfolio.py`
* **Components**: `automata.simulate_dfa`, `analysis.eigen_centrality`, `semiring.VarianceSemiring`, `matrix.core.power`
* **Summary**: Simulates automated trade execution state machines (`simulate_dfa`), computes dominant eigenvector asset centrality (`eigen_centrality`) on cross-asset correlation matrices, and calculates expected return $E[X]$ and variance $\text{Var}(X)$ over multi-step market transition paths.

---

### Extreme Tail Risk & Multivariate Moments
* **Files**: [`extreme_risk_tail_moments.py`](https://github.com/erivlis/algebrax/blob/main/recipes/extreme_risk_tail_moments.py) | [`extreme_risk_tail_moments.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/extreme_risk_tail_moments.ipynb)
* **Run**: `uv run recipes/extreme_risk_tail_moments.py`
* **Components**: `semiring.KurtosisSemiring`, `semiring.StatisticalMomentSemiring`, `semiring.MultivariateMomentSemiring`, `matrix.core.power`
* **Summary**: Evaluates 4th-order Kurtosis ($\beta_2$) and Skewness ($\gamma_1$) to identify black-swan jump risks under identical Mean/Variance conditions, evaluates 5th-order Hyperskewness ($\tilde{\mu}_5$) across 3-hop network cascades, and extracts full $2 \times 2$ Covariance Matrices $\boldsymbol{\Sigma}$ and correlation coefficients $\rho(X_1, X_2)$ via `MultivariateMomentSemiring`.

---

### Vibration & Structural Analysis
* **Files**: [`vibration_structural_analysis.py`](https://github.com/erivlis/algebrax/blob/main/recipes/vibration_structural_analysis.py) | [`vibration_structural_analysis.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/vibration_structural_analysis.ipynb)
* **Run**: `uv run recipes/vibration_structural_analysis.py`
* **Components**: `group.compose`, `group.signature`, `matrix.academic.determinant`, `harmonic.hilbert`
* **Summary**: Models rotational and reflectional permutation symmetries (`compose`, `signature`) across turbine assemblies, evaluates mechanical stiffness determinants (`determinant`), and extracts instantaneous vibration amplitude envelopes (`hilbert`) for fatigue detection.

---

### Telecommunications & Fractal Dynamics
* **Files**: [`telecom_fractal_network.py`](https://github.com/erivlis/algebrax/blob/main/recipes/telecom_fractal_network.py) | [`telecom_fractal_network.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/telecom_fractal_network.ipynb)
* **Run**: `uv run recipes/telecom_fractal_network.py`
* **Components**: `harmonic.walsh_hadamard`, `analysis.laplacian`, `analysis.divergence`, `metrics.box_counting_dimension`
* **Summary**: Encodes telemetry streams into orthogonal Hadamard spectra (`walsh_hadamard`) with dual self-inverse reconstruction, evaluates graph Laplacian signal diffusion (`laplacian`) and net flow divergence (`divergence`), and measures spatial cell tower coverage dimension (`box_counting_dimension`).

---

### Quantum Spin-Chain & Convex Optimization
* **Files**: [`quantum_convex_optimization.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_convex_optimization.py) | [`quantum_convex_optimization.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_convex_optimization.ipynb)
* **Run**: `uv run recipes/quantum_convex_optimization.py`
* **Components**: `harmonic.legendre_fenchel`, `matrix.core.block_diag`, `matrix.core.trace`, `automata.simulate_nfa`
* **Summary**: Computes dual Fenchel-Legendre convex conjugate values (`legendre_fenchel`) for primal loss functions, constructs block diagonal quantum Hamiltonians (`block_diag`) with matrix trace invariants (`trace`), and simulates probabilistic superposition decay (`simulate_nfa`).

---

### Sensor Network Reliability & Heat Gradient Analysis
* **Files**: [`sensor_network_reliability.py`](https://github.com/erivlis/algebrax/blob/main/recipes/sensor_network_reliability.py) | [`sensor_network_reliability.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/sensor_network_reliability.ipynb)
* **Run**: `uv run recipes/sensor_network_reliability.py`
* **Components**: `semiring.ViterbiSemiring`, `matrix.core.power`, `analysis.gaussian_kernel`, `analysis.gradient`, `metrics.sparsity`
* **Summary**: Calculates multi-hop maximum transmission success probabilities ($P_{\max}$) across lossy wireless links using `ViterbiSemiring` $(\max, \times)$, computes spatial Gaussian RBF similarity matrices (`gaussian_kernel`) with sparsity audits, and isolates thermal flux boundaries via discrete scalar field gradients (`gradient`).

---

### Holographic Bulk-Boundary Duality & Entanglement Entropy
* **Files**: [`holographic_bulk_boundary.py`](https://github.com/erivlis/algebrax/blob/main/recipes/holographic_bulk_boundary.py) | [`holographic_bulk_boundary.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/holographic_bulk_boundary.ipynb)
* **Run**: `uv run recipes/holographic_bulk_boundary.py`
* **Components**: `analysis.forman_ricci_curvature`, `analysis.divergence`, `trie.AlgebraicTrie`, `probability.entropy`, `probability.mutual_information`
* **Summary**: Evaluates discrete negative Forman-Ricci curvature ($K < 0$) on hyperbolic bulk graphs ($\text{AdS}_3$), proves the discrete Holographic Gauss-Stokes divergence theorem ($\int_{\text{Bulk}} \text{div}(F) = \oint_{\partial} F$), contracts MERA tensor network scale trees (`AlgebraicTrie`), and calculates Ryu-Takayanagi boundary entanglement entropy $S(A) = \frac{\text{Area}(\gamma_A)}{4 G_N}$.

---

### Optical Holography Simulation & Wavefront Reconstruction
* **Files**: [`optical_holography_simulation.py`](https://github.com/erivlis/algebrax/blob/main/recipes/optical_holography_simulation.py) | [`optical_holography_simulation.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/optical_holography_simulation.ipynb)
* **Run**: `uv run recipes/optical_holography_simulation.py`
* **Components**: `harmonic.dft`, `harmonic.idft`, `probability.entropy`
* **Summary**: Simulates physical optical interference patterns $I(x) = |O(x) + R(x)|^2$ between object and reference plane waves, reconstructs virtual object wavefronts via reference illumination ($R \cdot I$), evaluates angular frequency diffraction spectra using `dft` and `idft`, and audits Michelson fringe visibility ($V = 98\%$) and Shannon entropy.

---

### Topological Data Analysis (TDA) & Persistent Homology
* **Files**: [`topological_data_analysis.py`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_data_analysis.py) | [`topological_data_analysis.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_data_analysis.ipynb)
* **Run**: `uv run recipes/topological_data_analysis.py`
* **Components**: `semiring.BooleanSemiring`, `matrix.power`, `analysis.forman_ricci_curvature`, `matrix.academic.determinant`
* **Summary**: Evaluates transitive closure matrices over `BooleanSemiring` $(\lor, \land)$ to extract connected component equivalence classes and zeroth Betti numbers $b_0(\epsilon)$ across Vietoris-Rips point-cloud filtrations, isolates topological inter-cluster bridges via negative Forman-Ricci edge curvature ($K < 0$), and audits boundary operator Laplacians via determinant singularities.

---

### Control Theory & State-Space Systems
* **Files**: [`control_theory_state_space.py`](https://github.com/erivlis/algebrax/blob/main/recipes/control_theory_state_space.py) | [`control_theory_state_space.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/control_theory_state_space.ipynb)
* **Run**: `uv run recipes/control_theory_state_space.py`
* **Components**: `matrix.core.power`, `harmonic.z_transform`, `matrix.academic.determinant`
* **Summary**: Computes multi-step discrete state transition trajectories $x[k] = A^k x[0]$, evaluates Z-domain transfer functions $H(z) = \sum h[n] z^{-n}$ for impulse response sequences, and audits system asymptotic stability via characteristic matrix determinants $\det(I - A)$.

---

### Algebraic Knot Theory & Topological Invariants
* **Files**: [`algebraic_knot_theory.py`](https://github.com/erivlis/algebrax/blob/main/recipes/algebraic_knot_theory.py) | [`algebraic_knot_theory.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/algebraic_knot_theory.ipynb)
* **Run**: `uv run recipes/algebraic_knot_theory.py`
* **Components**: `semiring.KnotSemiring`, `semiring.MonoidAlgebraSemiring`, `group.compose`, `group.signature`
* **Summary**: Multiplies formal Skein module knot states over the connected sum monoid ($\#$), composes Artin braid group strand crossings $B_n$ with parity signature invariants ($\pm 1$), and evaluates Laurent Jones polynomial multiplications $V(K_1 \# K_2) = V(K_1) \cdot V(K_2)$.

---

### Sheaf Cohomology & Multi-Agent Network Consensus
* **Files**: [`sheaf_cohomology_consensus.py`](https://github.com/erivlis/algebrax/blob/main/recipes/sheaf_cohomology_consensus.py) | [`sheaf_cohomology_consensus.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/sheaf_cohomology_consensus.ipynb)
* **Run**: `uv run recipes/sheaf_cohomology_consensus.py`
* **Components**: `analysis.gradient`, `analysis.laplacian`, `semiring.MonoidAlgebraSemiring`
* **Summary**: Measures edge channel state inconsistencies via coboundary gradients $\delta_0(f)$, diffuses multi-robot state estimates toward global mean consensus via Sheaf Laplacian iterations ($L_\mathcal{F} = \text{div}(\text{grad} f)$), and aggregates localized agent observation sections in formal monoid linear combinations.

---

### Trajectoid Rolling Kinematics & SO(3) Path Tracing
* **Files**: [`trajectoid_rolling_kinematics.py`](https://github.com/erivlis/algebrax/blob/main/recipes/trajectoid_rolling_kinematics.py) | [`trajectoid_rolling_kinematics.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/trajectoid_rolling_kinematics.ipynb)
* **Run**: `uv run recipes/trajectoid_rolling_kinematics.py`
* **Components**: `analysis.gradient`, `matrix.core.dot`, `metrics.sparsity`
* **Summary**: Evaluates discrete velocity vectors along periodic 2D figure-eight lemniscate curves via `gradient`, integrates 3D non-holonomic spatial orientation matrix steps $R_{k+1} = R_k \cdot dR_k$ in $SO(3)$, and audits contact matrix sparsity and closed-loop trajectory tracking precision.

---

### Sparse Tensor Einstein Summation & Multimodal Fusion
* **Files**: [`sparse_tensor_einsum.py`](https://github.com/erivlis/algebrax/blob/main/recipes/sparse_tensor_einsum.py) | [`sparse_tensor_einsum.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/sparse_tensor_einsum.ipynb)
* **Run**: `uv run recipes/sparse_tensor_einsum.py`
* **Components**: `tensor.einsum`, `tensor.outer_product`, `tensor.tensordot`, `tensor.flatten_tensor`
* **Summary**: Evaluates arbitrary-rank sparse tensor contractions $C_{i, l} = \bigoplus_{j, k} A_{i, j, k} \otimes B_{j, k, l}$ over polymorphic semirings (Standard and Tropical Min-Plus), computes rank-expanding tensor outer products $A \otimes B$, and handles bidirectional nested dict conversions.

---

### Schwarzschild Black Hole Spacetime & Gravitational Lensing
* **Files**: [`blackhole_spacetime_simulation.py`](https://github.com/erivlis/algebrax/blob/main/recipes/blackhole_spacetime_simulation.py) | [`blackhole_spacetime_simulation.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/blackhole_spacetime_simulation.ipynb)
* **Run**: `uv run recipes/blackhole_spacetime_simulation.py`
* **Components**: `tensor.einsum`, `harmonic.z_transform`, `analysis.gradient`, `analysis.forman_ricci_curvature`, `probability.entropy`, `probability.kl_divergence`
* **Summary**: Constructs Schwarzschild spacetime metric tensors $g_{\mu \nu}$ around event horizon $r_s$, contracts inverse metrics $g^{\mu \alpha} g_{\alpha \nu} = \delta^\mu_\nu$ via `tensor.einsum`, models gravitational redshift spectral modulation via `z_transform`, evaluates photon deflection angles $\Delta \phi = \frac{4GM}{c^2 b}$ and spatial curvature near the photon sphere, and audits Bekenstein-Hawking entropy $S_{\text{BH}} = \frac{A}{4 \ell_P^2}$ and Hawking radiation quantum information scrambling.

---

### 3D Gaussian Splatting & Projective Screen Rendering
* **Files**: [`gaussian_splatting_rendering.py`](https://github.com/erivlis/algebrax/blob/main/recipes/gaussian_splatting_rendering.py) | [`gaussian_splatting_rendering.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/gaussian_splatting_rendering.ipynb)
* **Run**: `uv run recipes/gaussian_splatting_rendering.py`
* **Components**: `matrix.core.dot`, `matrix.core.transpose`, `analysis.gaussian_kernel`
* **Summary**: Constructs 3D spatial Gaussian covariance matrices $\Sigma = R S S^T R^T$ via $SO(3)$ Euler rotation matrix compositions, projects 3D spatial ellipsoids into 2D screen coordinate covariance matrices $\Sigma' = J W \Sigma W^T J^T$ using perspective Jacobian transformations, and performs depth-sorted volumetric $\alpha$-compositing ray-marching.

---

### Simplicial Homology & Topological Betti Barcodes
* **Files**: [`topological_homology_betti.py`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_homology_betti.py) | [`topological_homology_betti.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_homology_betti.ipynb)
* **Run**: `uv run recipes/topological_homology_betti.py`
* **Components**: `topology.SimplicialComplex`, `topology.betti_numbers`, `analysis.SparseChainComplex`
* **Summary**: Constructs $k$-simplices $(v_0, \dots, v_k)$, evaluates sparse boundary matrices $D_k$, verifies homological nilpotency $D_{k-1} \circ D_k = \mathbf{0}$, and computes Betti number invariants $\beta_k = \dim(\ker D_k) - \text{rank}(D_{k+1})$.

---

### Clifford Geometric Algebra & 3D Rotor Rotations
* **Files**: [`clifford_rotor_kinematics.py`](https://github.com/erivlis/algebrax/blob/main/recipes/clifford_rotor_kinematics.py) | [`clifford_rotor_kinematics.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/clifford_rotor_kinematics.ipynb)
* **Run**: `uv run recipes/clifford_rotor_kinematics.py`
* **Components**: `clifford.CliffordAlgebra`, `clifford.rotor_rotation`, `semiring.QuotientMonoidAlgebraSemiring`
* **Summary**: Implements multivector geometric product $A B = A \cdot B + A \wedge B$ over $Cl(p,q,r)$ blade keys and performs 3D spatial rotor rotations $v' = R v R^\dagger$ without gimbal lock.

---

### Galois Finite Fields & Cryptographic Arithmetic
* **Files**: [`galois_field_cryptography.py`](https://github.com/erivlis/algebrax/blob/main/recipes/galois_field_cryptography.py) | [`galois_field_cryptography.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/galois_field_cryptography.ipynb)
* **Run**: `uv run recipes/galois_field_cryptography.py`
* **Components**: `algebra.GaloisField`, `galois.gf_matrix_mul`, `semiring.QuotientMonoidAlgebraSemiring`
* **Summary**: Evaluates finite field arithmetic $\text{GF}(p^m)$ over polynomial modulo quotient semirings $P(x) = x^8 + x^4 + x^3 + x + 1$ and computes AES MixColumns matrix products.

---

### Categorical Morphisms & Kleisli Monadic Composition
* **Files**: [`categorical_kleisli_monads.py`](https://github.com/erivlis/algebrax/blob/main/recipes/categorical_kleisli_monads.py) | [`categorical_kleisli_monads.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/categorical_kleisli_monads.ipynb)
* **Run**: `uv run recipes/categorical_kleisli_monads.py`
* **Components**: `category.kleisli_compose`, `semiring.ViterbiSemiring`, `semiring.TropicalSemiring`
* **Summary**: Formalizes effectful monadic morphisms $f: A \to T(B)$ via Kleisli matrix composition $g \circ_T f = \text{dot}(f, g, \text{semiring})$ across probabilistic, cost-metric, and reachability monads.

---

### Forward-Mode Automatic Differentiation
* **Files**: [`forward_mode_autodiff.py`](https://github.com/erivlis/algebrax/blob/main/recipes/forward_mode_autodiff.py) | [`forward_mode_autodiff.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/forward_mode_autodiff.ipynb)
* **Run**: `uv run recipes/forward_mode_autodiff.py`
* **Components**: `semiring.StandardSemiring`, `matrix.core.dot`, `typing.SparseVector`
* **Summary**: Executes exact machine-precision Forward-Mode AD via quotient polynomial rings $\mathbb{R}[\epsilon]/(\epsilon^2)$ with custom carrier types `DualNumber` and `GradientDualNumber` plugged into `StandardSemiring(dtype=DualNumber)` with zero library core modifications.

---

### Reverse-Mode Backpropagation & Sparse Neural Networks
* **Files**: [`sparse_neural_backprop.py`](https://github.com/erivlis/algebrax/blob/main/recipes/sparse_neural_backprop.py) | [`sparse_neural_backprop.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/sparse_neural_backprop.ipynb)
* **Run**: `uv run recipes/sparse_neural_backprop.py`
* **Components**: `matrix.core.transpose`, `matrix.core.dot`, `typing.SparseMatrix`
* **Summary**: Demonstrates the linear algebraic foundation of Deep Learning backpropagation: adjoint pullback via transposed sparse matrix multiplication ($W^T \cdot \bar{z}$) and outer product weight gradients ($\bar{z} \otimes x^T$). Trains a multi-layer sparse neural network (`SparseMLP`) on XOR.

---

### Functional Reverse-Mode Autograd Engine
* **Files**: [`functional_autograd_engine.py`](https://github.com/erivlis/algebrax/blob/main/recipes/functional_autograd_engine.py) | [`functional_autograd_engine.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/functional_autograd_engine.ipynb)
* **Run**: `uv run recipes/functional_autograd_engine.py`
* **Components**: `matrix.core.dot`, `typing.SparseMatrix`
* **Summary**: Implements a pure functional Reverse-Mode Automatic Differentiation DAG engine in under 100 lines of Python. Features dynamic computation graphs, Vector-Jacobian Product (VJP) closures, reverse topological sort traversal, and parameter optimization.

---

### Quantum Feynman Path Integrals & Interference
* **Files**: [`quantum_feynman_path_integral.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_feynman_path_integral.py) | [`quantum_feynman_path_integral.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_feynman_path_integral.ipynb)
* **Run**: `uv run recipes/quantum_feynman_path_integral.py`
* **Components**: `semiring.StandardSemiring(dtype=complex)`, `matrix.core.dot`, `typing.SparseMatrix`
* **Summary**: Simulates Richard Feynman's discrete sum-over-histories formulation of quantum mechanics using standard Python `complex` numbers and `StandardSemiring(dtype=complex)`. Evaluates multi-path wave interference, double-slit diffraction, topological Aharonov-Bohm phase shifts ($\Delta \phi = \frac{q\Phi}{\hbar}$), and Born's rule probabilities ($P = |K|^2$) with zero custom physics classes.

---

### Relativistic Dirac Spinors & Spacetime Algebra
* **Files**: [`relativistic_dirac_spinor.py`](https://github.com/erivlis/algebrax/blob/main/recipes/relativistic_dirac_spinor.py) | [`relativistic_dirac_spinor.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/relativistic_dirac_spinor.ipynb)
* **Run**: `uv run recipes/relativistic_dirac_spinor.py`
* **Components**: `clifford.CliffordAlgebra(p=1, q=3)`, `matrix.core.dot`, `typing.SparseVector`
* **Summary**: Implements relativistic spin-$\frac{1}{2}$ Dirac fermions in Hestenes' Spacetime Algebra (STA) over Minkowski spacetime $\mathbb{R}^{1,3}$. Represents 4-spinors $\Psi$ as even multivectors $\psi \in Cl^+(1, 3)$, proves the $4\pi$ rotation periodicity ($\psi(2\pi) = -\psi(0), \psi(4\pi) = +\psi(0)$), evaluates hyperbolic Lorentz boosts ($L = \exp(-\frac{\xi}{2}\gamma_0\gamma_k)$), computes conserved future-directed timelike probability 4-currents ($J = \psi \gamma_0 \psi^\dagger$), and routes spinor wavepackets through causal Minkowski diamond lattices.

---

### Distributed Vector Clocks & Causal Semilattices
* **Files**: [`distributed_vector_clocks.py`](https://github.com/erivlis/algebrax/blob/main/recipes/distributed_vector_clocks.py) | [`distributed_vector_clocks.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/distributed_vector_clocks.ipynb)
* **Run**: `uv run recipes/distributed_vector_clocks.py`
* **Components**: `lattice.combine`, `semiring.ArcticSemiring`, `semiring.BooleanSemiring`, `matrix.core.dot`
* **Summary**: Models asynchronous multi-process distributed systems, Lamport's Happened-Before relation ($\to$), and Mattern/Fidge Vector Clock timestamps over coordinate Join-Semilattices $(\mathbb{N}^k, \le, \vee)$. Evaluates pairwise event causality matrices ($a \to b$ vs $a \parallel b$), contracts multi-hop message DAGs via Boolean reachability and Arctic $(\max, +)$ critical path latency, and demonstrates state-based CRDT replica synchronization.

---

### Matrix Fiber Bundles & Parallel Transport
* **Files**: [`matrix_bundle_parallel_transport.py`](https://github.com/erivlis/algebrax/blob/main/recipes/matrix_bundle_parallel_transport.py) | [`matrix_bundle_parallel_transport.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/matrix_bundle_parallel_transport.ipynb)
* **Run**: `uv run recipes/matrix_bundle_parallel_transport.py`
* **Components**: `semiring.Semiring[np.ndarray]`, `matrix.core.dot`, `matrix.core.power`
* **Summary**: Models non-commutative matrix-valued semirings where elements are linear maps / rotation matrices ($\mathbb{R}^{d \times d}$). Evaluates sequential parallel transport across robot arm kinematic linkages, calculates closed-loop gauge field Wilson loop holonomy curvature $W = \operatorname{Tr}(U_{\partial \Sigma})$, and audits multi-currency foreign exchange arbitrage cycles using tropical matrix Kleene star closure.

---

### Convex Hull Semiring & Pareto Uncertainty
* **Files**: [`convex_hull_pareto_intervals.py`](https://github.com/erivlis/algebrax/blob/main/recipes/convex_hull_pareto_intervals.py) | [`convex_hull_pareto_intervals.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/convex_hull_pareto_intervals.ipynb)
* **Run**: `uv run recipes/convex_hull_pareto_intervals.py`
* **Components**: `semiring.Semiring[tuple[float, float]]`, `matrix.core.power`
* **Summary**: Implements Dyer's Convex Hull Semiring over bounding intervals $[\underline{x}, \overline{x}]$ under convex hull union ($\oplus$) and Minkowski addition ($\otimes$). Solves multi-objective Pareto routing, propagating guaranteed worst-case and best-case delay envelopes across uncertain communication networks.

---

### Combinatorial Dyck Paths & Catalan Numbers
* **Files**: [`combinatorial_dyck_paths.py`](https://github.com/erivlis/algebrax/blob/main/recipes/combinatorial_dyck_paths.py) | [`combinatorial_dyck_paths.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/combinatorial_dyck_paths.ipynb)
* **Run**: `uv run recipes/combinatorial_dyck_paths.py`
* **Components**: `semiring.StandardSemiring`, `matrix.core.power`
* **Summary**: Formulates enumerative combinatorics and lattice Dyck paths as walks on 1D height graphs. Evaluates exact Catalan numbers $C_n = \frac{1}{n+1}\binom{2n}{n}$ via binary matrix exponentiation $(A^{2n})_{0,0}$ in $\mathcal{O}(n^3 \log n)$ time, and calculates height-constrained path invariants.

---

### Spectral Graph Clustering & Manifold Smoothing
* **Files**: [`spectral_graph_clustering.py`](https://github.com/erivlis/algebrax/blob/main/recipes/spectral_graph_clustering.py) | [`spectral_graph_clustering.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/spectral_graph_clustering.ipynb)
* **Run**: `uv run recipes/spectral_graph_clustering.py`
* **Components**: `matrix.core.laplacian_matrix`, `analysis.fiedler_vector`, `analysis.spectral_bipartition`, `analysis.laplacian_smoothing`, `analysis.laplacian_spectrum`
* **Summary**: Formulates graph manifold clustering and diffusion smoothing via Spectral Graph Theory. Computes discrete combinatorial Laplacians ($L = D - W$), solves algebraic connectivity $\lambda_2$ and the Fiedler eigenvector $\mathbf{v}_2$ via Rayleigh-Quotient CG, partitions communities bounding Cheeger conductance, low-pass filters spatial node noise via Dirichlet energy minimization, and audits semiring factory ergonomics (`Semiring.default()`, `Semiring.normalize()`, `Semiring.create()`).

### Rubik's Cube Permutation Group & Commutator Solver
* **Files**: [`rubiks_cube_group_solver.py`](https://github.com/erivlis/algebrax/blob/main/recipes/rubiks_cube_group_solver.py) | [`rubiks_cube_group_solver.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/rubiks_cube_group_solver.ipynb)
* **Run**: `uv run recipes/rubiks_cube_group_solver.py`
* **Components**: `group.compose`, `group.invert`, `group.signature`
* **Summary**: Models the Rubik's cube permutation group $\mathcal{G} \le S_{48}$, verifies the three fundamental solvability conservation laws (corner twist sum $\equiv 0 \pmod 3$, edge flip sum $\equiv 0 \pmod 2$, and parity conservation $\operatorname{sgn}(\sigma_{\text{corners}}) \cdot \operatorname{sgn}(\sigma_{\text{edges}}) = 1$), demonstrates non-abelian commutator surgery ($[A, B] = A B A^{-1} B^{-1}$ for pure 3-cycles and twists), and solves cube states via Cayley graph shortest-path BFS and group word inversion.

---

### Topological Neural Networks & Hodge Flow Denoising
* **Files**: [`topological_neural_network.py`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_neural_network.py) | [`topological_neural_network.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_neural_network.ipynb)
* **Run**: `uv run recipes/topological_neural_network.py`
* **Components**: `topology.SimplicialComplex`, `topology.helmholtz_hodge_decomposition`, `matrix.core.dot`, `matrix.core.mat_vec`, `matrix.core.transpose`
* **Summary**: Generalizes graph neural networks to cellular domains through a Simplicial Convolutional Network (SCNN). Computes lower ($L_1^{\text{down}} = B_1^T B_1$) and upper ($L_1^{\text{up}} = B_2 B_2^T$) Hodge 1-Laplacians across a triangulated annulus with non-trivial homology ($\beta_1 = 1$), trains filter weights via gradient descent to denoise missing/corrupted physical edge flows, and audits harmonic loop preservation vs. divergence suppression using Helmholtz-Hodge decomposition.

---

### Coalgebras, Bialgebras & Hopf Algebras
* **Files**: [`coalgebras_and_hopf_symmetries.py`](https://github.com/erivlis/algebrax/blob/main/recipes/coalgebras_and_hopf_symmetries.py) | [`coalgebras_and_hopf_symmetries.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/coalgebras_and_hopf_symmetries.ipynb)
* **Run**: `uv run recipes/coalgebras_and_hopf_symmetries.py`
* **Components**: `algebra.Coalgebra`, `algebra.Bialgebra`, `algebra.HopfAlgebra`, `algebra.GroupHopfAlgebra`, `algebra.DividedPowerCoalgebra`, `topology.SimplicialChainCoalgebra`, `topology.cup_product`
* **Summary**: Explores arrow-reversal categorical duality, quantum antipodes ($S(g) = g^{-1}$), divided power moment decompositions, and Alexander-Whitney simplicial comultiplication establishing exact linear duality with the cohomology cup product $\langle \alpha \smile \beta, \sigma \rangle = \langle \alpha \otimes \beta, \Delta(\sigma) \rangle$.

---

### Functional Analysis, Gram-Schmidt & RKHS Kernel Methods
* **Files**: [`rkhs_kernel_methods.py`](https://github.com/erivlis/algebrax/blob/main/recipes/rkhs_kernel_methods.py) | [`rkhs_kernel_methods.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/rkhs_kernel_methods.ipynb)
* **Run**: `uv run recipes/rkhs_kernel_methods.py`
* **Components**: `analysis.EuclideanSpace`, `analysis.gram_schmidt`, `analysis.ReproducingKernelHilbertSpace`, `analysis.rbf_kernel`, `analysis.polynomial_kernel`, `analysis.cosine_kernel`
* **Summary**: Orthonormalizes sparse dict bases via Gram-Schmidt, audits `InnerProductSpace` Cauchy-Schwarz & parallelogram axioms, evaluates induced Mercer feature-space distances $d_{\mathcal{H}}(u, v)$, and solves sparse non-linear kernel ridge regression $(K + \alpha I)w = y$ on XOR.

---

### Topological K-Theory & Quantized Chern Classes
* **Files**: [`topological_k_theory_chern_classes.py`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_k_theory_chern_classes.py) | [`topological_k_theory_chern_classes.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/topological_k_theory_chern_classes.ipynb)
* **Run**: `uv run recipes/topological_k_theory_chern_classes.py`
* **Components**: `topology.TopologicalKTheoryRing`, `topology.DiscreteOrthogonalConnection`, `topology.bundle_direct_sum`, `topology.bundle_tensor_product`, `topology.chern_character`, `topology.first_chern_number`
* **Summary**: Constructs quantized discrete $SO(2) \cong U(1)$ Dirac monopole and anti-monopole line bundles over an oriented closed $S^2$ tetrahedron, verifies integer Chern number quantization $\int_{S^2} c_1(E) \in \mathbb{Z}$, demonstrates Whitney sum Chern character additivity, and computes virtual bundle arithmetic $[E] - [F]$ inside $K^0(S^2)$.

---

### Cartesian Closed Categories, Coeffects & Path Groupoids
* **Files**: [`ccc_coeffects_and_path_groupoids.py`](https://github.com/erivlis/algebrax/blob/main/recipes/ccc_coeffects_and_path_groupoids.py) | [`ccc_coeffects_and_path_groupoids.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/ccc_coeffects_and_path_groupoids.ipynb)
* **Run**: `uv run recipes/ccc_coeffects_and_path_groupoids.py`
* **Components**: `category.FiniteSetCCC`, `category.CoeffectContext`, `category.SemiringCoeffectTracker`, `topology.SimplicialPathGroupoid`
* **Summary**: Demonstrates the Curry-Howard-Lambek exponential adjunction ($\beta/\eta$ currying) in $\mathbf{FinSet}$, executes semiring-graded static resource & Tropical latency coeffect analysis, and distinguishes filled vs. punctured simplicial spaces via homotopy equivalence in $\Pi_1(K)$.

---

### Langlands Duality, Iwahori-Hecke Algebras, Ramanujan Expanders & $p$-Adic Valuations
* **Files**: [`langlands_ramanujan_and_padic.py`](https://github.com/erivlis/algebrax/blob/main/recipes/langlands_ramanujan_and_padic.py) | [`langlands_ramanujan_and_padic.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/langlands_ramanujan_and_padic.ipynb)
* **Run**: `uv run recipes/langlands_ramanujan_and_padic.py`
* **Components**: `lie.RootSystem.langlands_dual`, `lie.coroot_in_dual`, `lie.IwahoriHeckeAlgebra`, `analysis.is_ramanujan_graph`, `analysis.hecke_graph_operator`, `algebra.PAdicField`
* **Summary**: Transposes Cartan matrices for $B_3 \leftrightarrow C_3$ Langlands duality and coroot inversion, verifies quadratic and braid relations in $\mathcal{H}_q(A_2)$, certifies optimal Ramanujan spectral expansion and commutative Hecke walk operators $T_k$ on the Petersen graph, and bridges $\mathbb{Q}_5$ Hensel arithmetic directly to `TropicalSemiring` valuations.

---

### Topological ML Pipeline: Persistent Homology to RKHS Shape Classification
* **Files**: [`tda_rkhs_shape_classifier.py`](https://github.com/erivlis/algebrax/blob/main/recipes/tda_rkhs_shape_classifier.py) | [`tda_rkhs_shape_classifier.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/tda_rkhs_shape_classifier.ipynb)
* **Run**: `uv run recipes/tda_rkhs_shape_classifier.py`
* **Components**: `topology.FilteredSimplicialComplex`, `topology.persistent_homology`, `topology.betti_curve`, `analysis.EuclideanSpace`, `analysis.ReproducingKernelHilbertSpace`, `analysis.rbf_kernel`
* **Summary**: End-to-end pure-Python topological machine learning pipeline bridging Phase 4 TDA and Phase 7 Hilbert kernel methods: extracts Vietoris-Rips persistence Betti curves ($\beta_0, \beta_1$) from noisy 2D point clouds into sparse dicts and trains one-vs-rest RBF kernel ridge classifiers to achieve 100% separation across clusters, single rings, and figure-eight double loops.

---

### Multi-Robot Pose Synchronization & Loop-Closure Fault Detection (SLAM)
* **Files**: [`slam_pose_sync_holonomy.py`](https://github.com/erivlis/algebrax/blob/main/recipes/slam_pose_sync_holonomy.py) | [`slam_pose_sync_holonomy.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/slam_pose_sync_holonomy.ipynb)
* **Run**: `uv run recipes/slam_pose_sync_holonomy.py`
* **Components**: `topology.DiscreteOrthogonalConnection`, `topology.build_connection_laplacian`, `topology.apply_gauge_transformation`, `topology.compute_face_holonomy`, `topology.compute_face_curvature_angle`, `matrix.solve`
* **Summary**: Applies Phase 7 discrete gauge connections with Phase 1 sparse linear solvers to solve multi-robot $SO(2)$ pose synchronization ($L_\nabla x = 0$), verifies reference-frame gauge invariance, and automatically isolates $+90^\circ$ corrupted loop-closure edges via non-zero triangle Wilson loop holonomy.

---

### Zero-Drift Computing: Shamir Secret Sharing, Exact Rationals & Taylor Quotients
* **Files**: [`zero_drift_crypto_and_quotients.py`](https://github.com/erivlis/algebrax/blob/main/recipes/zero_drift_crypto_and_quotients.py) | [`zero_drift_crypto_and_quotients.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/zero_drift_crypto_and_quotients.ipynb)
* **Run**: `uv run recipes/zero_drift_crypto_and_quotients.py`
* **Components**: `algebra.StandardField`, `algebra.ModularField`, `algebra.PolynomialAlgebra`, `algebra.PolynomialTruncationIdeal`, `algebra.QuotientRing`, `matrix.solve`, `matrix.det`
* **Summary**: Combines Phase 1 sparse matrix solvers with Phase 6 exact fields, ideals, and quotient rings to eliminate IEEE-754 ill-conditioning on a $6 \times 6$ Hilbert matrix over $\mathbb{Q}$, implement Shamir $(3, 5)$ threshold secret sharing over $\mathbb{F}_{65521}$, and compute exact truncated Taylor power series inverses modulo $(x^6)$.

---

### Symmetry-Reduced Structural Vibrations & Equivariant ML Descriptors
* **Files**: [`symmetry_vibrations_and_invariant_ml.py`](https://github.com/erivlis/algebrax/blob/main/recipes/symmetry_vibrations_and_invariant_ml.py) | [`symmetry_vibrations_and_invariant_ml.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/symmetry_vibrations_and_invariant_ml.ipynb)
* **Run**: `uv run recipes/symmetry_vibrations_and_invariant_ml.py`
* **Components**: `rep.reynolds_average`, `rep.isotypic_projector`, `rep.s3_character_table`, `rep.induced_representation`, `rep.mackey_intertwining_number`, `rep.compute_molien_series`, `rep.invariant_basis_at_degree`
* **Summary**: Repairs noisy asymmetric stiffness estimates into exact $S_3$-equivariant operators, decouples triangular truss normal modes into breathing ($A_1$) and shear ($E$) subspaces via Schur-Maschke projectors, lifts local single-vertex modes via Frobenius induction, and extracts exact $D_8$-invariant polynomial ML features ($x^2 + y^2$, $x^4 + y^4$, $x^2 y^2$) from the Molien series.

---

### Quantum Spin Coupling, Anyon Braiding & Knotted Polymer Fingerprinting
* **Files**: [`quantum_spin_braiding_and_polymer_knots.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_spin_braiding_and_polymer_knots.py) | [`quantum_spin_braiding_and_polymer_knots.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_spin_braiding_and_polymer_knots.ipynb)
* **Run**: `uv run recipes/quantum_spin_braiding_and_polymer_knots.py`
* **Components**: `rep.spin_representation`, `rep.clebsch_gordan_matrix`, `rep.quadratic_casimir`, `rep.cubic_casimir_operator`, `rep.QuantumSL2`, `rep.universal_r_matrix_sl2_fundamental`, `rep.jones_polynomial_eval`
* **Summary**: Diagonalizes the two-electron Heisenberg spin-exchange Hamiltonian into singlet ($J=0$) and triplet ($J=1$) multiplets via Clebsch-Gordan intertwiners, separates conjugate $\mathfrak{sl}_3$ quark ($\mathbf{3}$) vs. antiquark ($\bar{\mathbf{3}}$) sectors with opposite $\pm \frac{5}{243}$ cubic Casimir eigenvalues, and fingerprints circular DNA/polymer knot chirality ($3_1$ vs. $\overline{3_1}$) and figure-eight amphicheirality ($4_1$) using $U_q(\mathfrak{sl}_2)$ Jones evaluations.

---

### Heterogeneous Multi-Sensor Calibration & Quiver-Sheaf Diagnostics
* **Files**: [`quiver_sensor_calibration_and_sheaf_tda.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quiver_sensor_calibration_and_sheaf_tda.py) | [`quiver_sensor_calibration_and_sheaf_tda.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quiver_sensor_calibration_and_sheaf_tda.ipynb)
* **Run**: `uv run recipes/quiver_sensor_calibration_and_sheaf_tda.py`
* **Components**: `category.FiniteQuiver`, `rep.QuiverRepresentation`, `rep.path_algebra`, `rep.classify_representation_type`, `rep.tits_quadratic_form`, `rep.gabriel_positive_roots`, `rep.bgp_reflect_dimension`, `rep.to_cellular_sheaf`, `topology.CellularSheaf`
* **Summary**: Models a heterogeneous drone calibration pipeline (3D LiDAR, 2D stereo cameras, 1D altimeter) as a quiver representation, composes multi-hop coordinate transforms in the path algebra $\mathbb{R}Q$, diagnoses finite/tame/wild sensor-network calibration solvability via Gabriel's ADE theorem and BGP reflections, and audits real-time camera drift via cellular sheaf Dirichlet energy.

---

### Robot Kinematics via Affine Algebraic Varieties
* **Files**: [`robot_kinematics_algebraic_variety.py`](https://github.com/erivlis/algebrax/blob/main/recipes/robot_kinematics_algebraic_variety.py) | [`robot_kinematics_algebraic_variety.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/robot_kinematics_algebraic_variety.ipynb)
* **Run**: `uv run recipes/robot_kinematics_algebraic_variety.py`
* **Components**: `variety.AffineVariety`, `variety.companion_matrix`, `variety.solve_zero_dimensional`, `variety.solve_exact_rational`, `verification.verify_stickelberger_laws`
* **Summary**: Encodes 2R planar manipulator inverse kinematics as an exact affine variety over $\mathbb{Q}$, extracts all elbow-up and elbow-down joint poses simultaneously via Stickelberger commuting companion matrices, detects outstretched boundary singularities via `is_smooth_at` and Seidenberg radicalization (`radical_zero_dim`), and identifies unreachable targets via complex root filtering.

---

### Quantum Segre Entanglement and Algebraic Statistics
* **Files**: [`quantum_segre_entanglement_and_algebraic_stats.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_segre_entanglement_and_algebraic_stats.py) | [`quantum_segre_entanglement_and_algebraic_stats.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quantum_segre_entanglement_and_algebraic_stats.ipynb)
* **Run**: `uv run recipes/quantum_segre_entanglement_and_algebraic_stats.py`
* **Components**: `variety.AffineVariety`, `variety.PolynomialMap`, `variety.syzygy_variety`, `tensor.einsum`, `probability.mutual_information`, `verification.verify_polynomial_map_laws`
* **Summary**: Uses the quadratic Segre determinantal variety $V(z_{00}z_{11} - z_{01}z_{10})$ as an exact algebraic detector separating 2-qubit product states from entangled Bell states, recovers the Segre ideal automatically via `syzygy_variety` implicitization and contravariant `PolynomialMap` pullback, and intersects Segre with the probability simplex to certify zero-mutual-information statistical independence models.

---

### Tropical Algebraic Curves, ReLU Decision Boundaries and Phylogenetic Trees
* **Files**: [`tropical_algebraic_curves.py`](https://github.com/erivlis/algebrax/blob/main/recipes/tropical_algebraic_curves.py) | [`tropical_algebraic_curves.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/tropical_algebraic_curves.ipynb)
* **Run**: `uv run recipes/tropical_algebraic_curves.py`
* **Components**: `variety.TropicalHypersurface`, `variety.TropicalPolynomialAlgebra`, `variety.newton_subdivision`, `variety.tropical_plucker_relations`, `semiring.ArcticSemiring`, `topology.build_sheaf_coboundary_matrix`, `verification.verify_tropical_hypersurface_laws`
* **Summary**: Constructs smooth 2D tropical conics and genus-1 elliptic cubics via Legendre–Fenchel Newton polytope duality, proves Euler–Poincaré genus equality $g = b_1(\mathcal{T}(f))$ through `to_simplicial_complex()` and Noether zero-tension equilibrium $\delta^T w = \mathbf{0}$ through `to_cellular_sheaf()`, models piecewise-linear ReLU activation creases over `ArcticSemiring`, and audits phylogenetic four-point tree metrics on the Dressian $\operatorname{Trop}(\operatorname{Gr}(2, 4))$.

---

### Matroids, Geometric Lattices, Chromatic & Tutte Polynomials
* **Files**: [`matroids_geometric_lattices_and_tutte.py`](https://github.com/erivlis/algebrax/blob/main/recipes/matroids_geometric_lattices_and_tutte.py) | [`matroids_geometric_lattices_and_tutte.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/matroids_geometric_lattices_and_tutte.ipynb)
* **Run**: `uv run recipes/matroids_geometric_lattices_and_tutte.py`
* **Components**: `lattice.graphic_matroid`, `lattice.linear_matroid`, `lattice.fano_matroid`, `lattice.non_fano_matroid`, `lattice.matroid_from_geometric_lattice`, `lattice.partition_lattice`, `lattice.subspace_lattice_fq`, `verification.verify_tutte_identities`
* **Summary**: Analyzes the complete network $K_4$ via `graphic_matroid`, its 15-element geometric flat lattice $\mathcal{L}(M(K_4)) \cong \Pi_4$, exact Rota Möbius characteristic polynomial $\chi_{K_4}(t) = (t-1)(t-2)(t-3)$, Cayley's 16 spanning trees, and exact rational all-terminal network reliability via `evaluate_tutte`; then separates the Fano ($F_7$) and Non-Fano ($F_7^-$) matroids across `ModularField(2)` vs. `ModularField(3)` and `StandardField(Fraction)`.

---

### Euclidean Geometry in the Asymptotic Spectrum of Tensors
* **Files**: [`asymptotic_tensor_geometry.py`](https://github.com/erivlis/algebrax/blob/main/recipes/asymptotic_tensor_geometry.py) | [`asymptotic_tensor_geometry.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/asymptotic_tensor_geometry.ipynb)
* **Run**: `uv run recipes/asymptotic_tensor_geometry.py`
* **Components**: `tensor.diagonal_tensor`, `tensor.party_direct_sum`, `tensor.party_kronecker`, `tensor.flattening_rank`, `clifford.exterior_wedge`, `clifford.interior_contraction`, `analysis.is_cat0_four_point`, `analysis.nonlinear_poincare_ratio`, `analysis.planar_mean_width`, `verification.verify_flattening_spectral_point_laws`, `verification.verify_exterior_car_laws`
* **Summary**: Demonstrates Strassen's multipartite tensor semiring ($\oplus_J, \otimes_J$) and exact cut-flattening spectral points across `StandardField(Fraction)` and `ModularField(2)`, exposes the square-midline geometric-mean additivity failure ($\sqrt{9} = 3 > 2\sqrt{2}$), proves the exterior canonical anticommutation relation $D_j L_i + L_i D_j = \delta_{ij} I$ over $\mathbb{Z}$ alongside a normal-ordered fermionic shifted crossing factorization $E_X(4) \otimes_J E_Y(3) = T_+ + T_-$, and audits Alexandrov $\mathrm{CAT}(0)$ four-point curvature, Grassmannian $\operatorname{Gr}(2, \mathbb{F}_2^4)$ nonlinear Poincaré gaps, and Cauchy–Crofton planar mean width $W(S) = \frac{1}{2}\operatorname{per}(\operatorname{conv}(S))$.

---

### Quantales, Scott Domains & Subtraction-Free Non-Associative Algebras
* **Files**: [`quantales_and_subtraction_free_algebras.py`](https://github.com/erivlis/algebrax/blob/main/recipes/quantales_and_subtraction_free_algebras.py) | [`quantales_and_subtraction_free_algebras.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/quantales_and_subtraction_free_algebras.ipynb)
* **Run**: `uv run recipes/quantales_and_subtraction_free_algebras.py`
* **Components**: `lattice.FiniteUnitalQuantale`, `lattice.ScottDomain`, `lattice.TropicalMatrixJordanQuantale`, `lattice.j4_jordan_quantale`, `lattice.e5_exceptional_jordan_quantale`, `lattice.a5_alternative_non_flexible`, `lattice.f5_flexible_non_moufang`, `lattice.m7_moufang_quantale`, `lattice.ShuffleDeconcatBialgebra`, `lattice.ConcatUnshuffleBialgebra`, `lattice.NonCommMatrixBialgebra`, `lattice.d3_non_inner_drift`, `lattice.dk4_unital_drift_kleene`, `verification.verify_unital_quantale_laws`, `verification.verify_jordan_specialness_criterion`, `verification.verify_artin_moufang_tier`, `verification.classify_kleene_hopf_phase`, `verification.verify_unital_drift_star_law`
* **Summary**: Bridges `RL_6` into a complete unital `FiniteUnitalQuantale` (`ActionAlgebra`) and evaluates Kleene ascending-chain fixed points on a top-free flat `ScottDomain`, separates special Jordan quantales (`TropicalMatrixJordanQuantale`, $J_4$) from the exceptional 5-element Albert analogue $E_5$ via Pratt's endomorphism-square criterion, audits the 3-tier shattered Artin–Moufang hierarchy ($A_5 \subsetneq F_5 \subsetneq M_7$), maps the 2×2 Kleene–Hopf convolution-star phase diagram across shuffle, concat-unshuffle, and $\mathcal{O}_{\mathrm{nc}}(M_2)$ braided walks, and verifies the unital-drift differential–Kleene star conservation law on $D_3$ and $DK_4$.

---

### Non-Abelian Card Shuffling & Peter–Weyl Harmonic Analysis
* **Files**: [`diaconis_card_shuffling_fourier.py`](https://github.com/erivlis/algebrax/blob/main/recipes/diaconis_card_shuffling_fourier.py) | [`diaconis_card_shuffling_fourier.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/diaconis_card_shuffling_fourier.ipynb)
* **Run**: `uv run recipes/diaconis_card_shuffling_fourier.py`
* **Components**: `rep.unitarize_representation`, `rep.is_unitary_representation`, `harmonic.group_fourier_transform`, `harmonic.inverse_group_fourier_transform`, `harmonic.group_spectral_convolve`, `harmonic.plancherel_energy`, `harmonic.plancherel_inner_product`, `harmonic.group_power_spectrum`, `harmonic.spectral_markov_walk`, `harmonic.diaconis_upper_bound`, `verification.verify_peter_weyl_laws`
* **Summary**: Applies Weyl's unitarian trick to unitarize the 2D standard irrep of $S_3$, certifies all eight Peter–Weyl and Plancherel duality laws, demonstrates non-commutative spectral convolution ($f * h \ne h * f$) and bi-translation invariance of the Frobenius power spectrum, and contrasts a parity-trapped strict transposition shuffle against the Diaconis–Shahshahani random transposition walk ($P(e)=1/3, P(\tau)=2/9$) tracking exact total variation distance against the Diaconis upper bound.

---

### Supercharging NetworkX with AlgebraX (Semirings, Hodge Flows & Curvature)
* **Files**: [`networkx_algebraic_supercharge.py`](https://github.com/erivlis/algebrax/blob/main/recipes/networkx_algebraic_supercharge.py) | [`networkx_algebraic_supercharge.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/networkx_algebraic_supercharge.ipynb)
* **Run**: `uv run recipes/networkx_algebraic_supercharge.py`
* **Components**: `semiring.TropicalSemiring`, `semiring.ViterbiSemiring`, `semiring.BottleneckSemiring`, `semiring.ProvenanceSemiring`, `matrix.matrix_star`, `topology.SimplicialComplex`, `topology.helmholtz_hodge_decomposition`, `analysis.forman_ricci_curvature`, `analysis.fiedler_vector`, `lattice.graphic_matroid`
* **Summary**: Demonstrates end-to-end NetworkX $\leftrightarrow$ AlgebraX interoperability via semiring-aware boundary helpers (preserving `0.0`-latency Tropical links, isolated vertices, and `MultiDiGraph` $\oplus$-aggregation), evaluates four semiring lenses over a single multi-attribute `nx.DiGraph`, lifts its 1-skeleton via `nx.find_cliques` into a 2D flag `SimplicialComplex` for exact $\mathbb{Q}$-Betti numbers and $L^2$-orthogonal Helmholtz–Hodge edge-flow decomposition, verifies Forman–Ricci bridge choke points, Fiedler bipartition, and graphic-matroid Tutte spanning trees $T_G(1, 1)$ against `nx.number_of_spanning_trees`, and projects all invariants immutably back onto a fresh `nx.Graph` copy.

---

### NetworkX over Exotic Algebraic Carriers ($\mathrm{GF}(2^8)$, $\mathbb{C}$ & Dual Numbers)
* **Files**: [`networkx_exotic_carriers.py`](https://github.com/erivlis/algebrax/blob/main/recipes/networkx_exotic_carriers.py) | [`networkx_exotic_carriers.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/networkx_exotic_carriers.ipynb)
* **Run**: `uv run recipes/networkx_exotic_carriers.py`
* **Components**: `algebra.GaloisField`, `algebra.StandardField`, `semiring.StandardSemiring`, `semiring.ExpectationSemiring`, `matrix.dot`, `matrix.power`, `matrix.matrix_star`, `matrix.rank`, `matrix.solve`, `verification.verify_semiring_laws`
* **Summary**: Stores non-scalar algebraic carriers directly inside NetworkX nodes and edges: executes Random Linear Network Coding (RLNC) on the Butterfly multicast `nx.DiGraph` over AES $\mathrm{GF}(2^8)$ with exact finite-field decoding via `solve(..., field=gf256)`, simulates Mach–Zehnder destructive quantum path interference and AC RLC complex nodal impedance circuits over $\mathbb{C}$, computes exact expected microservice path latency and forward-mode 3-hop graph autodiff via `ExpectationSemiring` ($\mathbb{R}[\varepsilon]/(\varepsilon^2)$), and defines and certifies (9/9 axioms) a custom lexicographic `TropicalDualSemiring` for parametric shortest-path sensitivity across routing phase transitions.

---

### Exact NTT, Ring-LWE & Algebraic Signal Models
* **Files**: [`exact_ntt_and_algebraic_signal_models.py`](https://github.com/erivlis/algebrax/blob/main/recipes/exact_ntt_and_algebraic_signal_models.py) | [`exact_ntt_and_algebraic_signal_models.ipynb`](https://github.com/erivlis/algebrax/blob/main/recipes/exact_ntt_and_algebraic_signal_models.ipynb)
* **Run**: `uv run recipes/exact_ntt_and_algebraic_signal_models.py`
* **Components**: `harmonic.ntt`, `harmonic.intt`, `harmonic.ntt_convolve`, `harmonic.AlgebraicSignalModel`, `harmonic.dct`, `harmonic.idct`, `harmonic.fast_zeta_transform`, `harmonic.fast_mobius_transform`, `harmonic.lattice_join_convolve`, `harmonic.lattice_meet_convolve`, `lattice.divisor_lattice`, `verification.verify_ntt_laws`, `verification.verify_algebraic_signal_laws`, `verification.verify_boolean_mobius_laws`
* **Summary**: Contrasts floating-point `float64` FFT corruption on 9-digit modular convolution against bit-exact $O(n \log n)$ radix-2 `ntt_convolve` over $p = 998244353$ and the 64-bit Goldilocks prime $2^{64} - 2^{32} + 1$; executes a full **Ring-LWE** post-quantum key-agreement / encryption polynomial multiplication walkthrough in $\mathbb{F}_{7681}[x]/\langle x^{16} + 1 \rangle$ using negacyclic NTT (`negacyclic=True`); builds exact rational Chebyshev $T_4(x)$ Püschel–Moura signal models bridged into `algebrax.variety.AffineVariety` alongside orthonormal `dct`/`idct`; and demonstrates $O(n 2^n)$ Boolean-lattice subset union/intersection convolutions, subtraction-free Tropical FZT, and exact LCM/GCD convolutions on `divisor_lattice(12)`.

---

## Graphical Laboratory

### DearPyGui Interactive Lab
* **File**: [`lab.py`](https://github.com/erivlis/algebrax/blob/main/recipes/lab.py)
* **Run**: `uv run recipes/lab.py`
* **Summary**: Desktop GUI built with DearPyGui featuring 12 interactive modules: real image file convolution with side-by-side texture preview, force-directed graph curvature visualization, semiring matrix powers, CYK parsing, DFA/NFA simulators, signal transforms, and information theory tools.

---

## Development & Golden Source Sync

### Authoring Recipes

All recipes in `recipes/` are authored as Python scripts (`.py`) using **Jupytext Percent format** (`# %%` cell markers)
as the canonical **Golden Source**. Jupyter Notebooks (`.ipynb`) are auto-generated from these scripts.

### Pre-Commit Hook Setup
Install the `pre-commit` Git hook to automatically sync `.ipynb` notebooks whenever you edit `.py` recipe scripts:

```bash
# Ensure local repository hooks directory is active
git config --local core.hooksPath .git/hooks

# Install pre-commit hook
uvx pre-commit install
```

### Manual Synchronization & Testing

```bash
# Refresh all Jupyter notebooks from Golden Source scripts
uvx jupytext --to notebook recipes/*.py

# Run automated nbmake tests on all notebooks
uv run pytest --nbmake recipes/
```
