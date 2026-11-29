Created At: 2026-11-29T08:04:30+02:00
Completed At: 2026-11-29T08:04:58+02:00
The search for ""Map of Mathematics" OR "Mathematical Atlas" OR "Lean Blueprint" OR "Mathlib" dependency graph visualization academic educational" returned the following summary:
Below is a curated overview of academic and educational visualizations, interactive atlases, and formal dependency graph tools mapping the structure of mathematics.

---

### 1. Academic & Educational Maps of Mathematics
* **OpenMathMap & Dave Rusin’s *The Mathematical Atlas***
  * **Dave Rusin’s *Mathematical Atlas*** pioneered mapping the Mathematics Subject Classification (MSC) as bubbles sized by publication volume and positioned by co-classification frequency[1][2].
  * **OpenMathMap (and OpenMathMap 2)** builds on this work using `zbMATH` publication co-classification data, rendering the first two levels of the MSC hierarchy as geographical landmasses, countries, and provinces via OpenStreetMap and Voronoi tessellations[1].
* **Digital Interactive Mathematical Maps (DIMM) — University of Passau**
  * An academic didactics project visualizing mathematical concepts across Algebra, Geometry, Calculus, and Stochastics as a 3D graph[3]. One axis represents historical chronology while the other two map inner-mathematical dependencies and conceptual relationships[3].
* **Quanta Magazine — *The Map of Mathematics***
  * Designed by Kim Albrecht and Jonas Parnow, this interactive map charts modern research mathematics across four territories—*Numbers*, *Shapes*, *Change*, and *Passages*—highlighting connections between open problems, subfields, and cross-disciplinary bridges[4][5].
* **Math Education Atlas (MathEdAtlas)**
  * Provides static and interactive citation network maps specifically for the field of mathematics education research (covering journals such as *JRME*, *ESM*, and *FLM*)[6].
* **Popular & Student-Oriented Visual Guides**
  * **Domain of Science (*The Map of Mathematics*)**: A widely circulated educational poster and video overview connecting historical foundations to modern pure and applied branches[7][8].
  * **Interactive Learning Dependency Maps**: Community-built educational explorers (such as `mathgraph.site` and Three.js projects like `math-map`) visualize prerequisite graphs from high school through research topics[9][10].

---

### 2. Lean Blueprint & LaTeX Dependency Graph Tools
* **Lean Blueprint (`PatrickMassot/leanblueprint`)**
  * A `plasTeX` plugin widely adopted in large-scale Lean formalization projects (originally developed for the Sphere Eversion project)[11][12]. It compiles annotated LaTeX documents into interactive, color-coded dependency graphs where nodes represent definitions (boxes) and theorems/lemmas (ellipses), visually tracking which statements and proofs are ready to formalize, formalized, or integrated into Mathlib[13][11].
  * Its graph-drawing core is decoupled in **`plastexdepgraph`**, allowing dependency graph generation for non-Lean mathematical texts[14][15].
* **LeanArchitect**
  * A Lean package that manages and exports blueprint metadata directly from Lean code via declarative annotations, automatically inferring dependencies to keep LaTeX blueprints and visual graphs synchronized with formal proofs[16].
* **KnowTeX**
  * A standalone Python tool that extracts and visualizes mathematical dependency graphs directly from LaTeX textbooks or lecture notes—supporting either `leanblueprint`-compatible manual annotations or automated heuristic inference—and exports to DOT, TikZ, PNG, and interactive previews without requiring a proof assistant[17].

---

### 3. Mathlib Dependency Visualizations & Graph Datasets
* **Official Mathlib Statistics & Topic Dependency Graph (`leanprover-community`)**
  * Tracks the scale of Lean's Mathlib library (over 142,000 definitions and 296,000 theorems) and provides an official dependency graph visualizing how major mathematical topics interact and compare in size[18]. A separate PR dependency graph is also maintained on the Mathlib review dashboard[19].
* **MathlibExplorer (`Crispher/MathlibExplorer`)**
  * An interactive graphical explorer for Mathlib's import graph[20]. It maps modules left-to-right so that dependent theories always appear to the right of their prerequisites, allowing users to click nodes or topic labels to inspect direct and transitive dependencies[20].
* **TheoremGraph (`TheoremSearch`)**
  * A unified, searchable statement-level dependency graph connecting over 11.7 million informal theorem statements parsed from arXiv (with 18.3 million directed edges) to roughly 388,000 formal Lean declarations across Mathlib4 and open-source Lean projects[21].
* **Mathlib4 Graph Analysis Datasets**
  * **Mathlib Initiative Dependency Graph (Scigantic)**: Extracted via `lean_scout` in Parquet format, covering direct statement and proof constant dependencies across ~807,000 Lean 4 declarations[22].
  * **Mathlib4 Theorem Dependency Graph (Mendeley Data / LeanDojo Benchmark 4)**: Exports a directed acyclic graph (DAG) of over 137,000 Mathlib4 theorems and 304,000 tactic-level dependency edges in GraphML and GEXF formats for network analysis and graph visualization tools[23].

Sources:
[1] [kwarc.info](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-tSnMEJYj79kj2162w41b9nLk91K9KVfk1Vbw8zjnZPTzh4f9DSRjLDEfjzI-R3OudJ5o8I3GcxvZIlK5sAhMptmZ2St9-sDGIXxP4sCcVdgZ79ueEKNNEYVDkyBlme4DymPkY9PBwsgu2AfCbr-m)
[2] [emis.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGu_7edXM6f3mlPIviYcl2GtmI9T3WmoRuJOdbgH27bP8ZcXZQ5fcBBTstIaSYgI0eb90WQqhu6rPSSjUgR-a9wBjtRkE18Os7mEPaMc8bPaGGIAnCJMoF4xZ2xIJ0vXZvUkv-Dmi3aor9sDgZw)
[3] [uni-passau.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGm-aL_Mt5_Fstk6OYarN1_VswZuV2-zfsBn0maZMzflJNxzOiXEphCGXvXdVZbibdYWMIM9d3alQxRH-efxjW_DHoVNLpFf-uIqos7RLgzpG3eCtqtxqm8JA==)
[4] [quantamagazine.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE_napfHZznvy7o8piquJ1--RiNTp12qHuF_Js-ntTLm6slW4lBhLTfsP_fQnSWl9N7fKb8lTTm5ZJee3QF_oH2do4VZqS2b57wYAMa_gzKnDqN8HRl24BtpPntdFG1qJoUvJCAVMDP7TMWmVdBIMEx8fkcMLc=)
[5] [abakcus.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH3iByKDbQqcwQEXV21lEFF4qsuiTv6V12qB16ezez9zvv7V4f9vnIye0JxY4WIgKk9vUUoEZtvqG1P_7UKJs1db13xHHM9tYEgDZuLSrOvT8ggBGCpw9TiJTmD-Qa7opohmg==)
[6] [mathedatlas.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGmDQbWaKtiDUV8r1tS5AOw6gEx7YRYPl0GjhtJvLIFSzmF9XnJ8DpOvBulvJgfHuIo0MGdhQLm8OBPCa52Aw7QwnbAzW4BIz71AO8TDHMUR-VL)
[7] [reddit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE3VO3J8LkAfU_yKoDZ7IMEpli4n10YKeQjYJhiDtXM8dnx6mJdxbjS2QiB0f8xKhFoWOhllxe6Ggnhke34HFxOoVqI2_pq6TtA9ijAcNahq3ZvRUjJ-llCBdKBOTKSyz-3wtjtQkY-_32qvKZF67QnsQMnTXVE_tEjH0I56F9D_miTuIQVFJBxPNfbCA7r1GEWVA==)
[8] [scribd.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHr3D5GHMci6w4kSXmzixoP0cnpj6Mt4r13CeOPFhpUEpNI3k-Q2fN7YA7o1Bxx8N9pmA5Jzada-T2h7kWJY_nuKu2shQwSfmj6KWBhoRZPaRvDFu01rq1OUCYkI5Iu4QQsIV-z-OLtFl25F6DY38dPnuWsHI8H)
[9] [reddit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGdb7Tqj9CCTacYfx_FfMRkdFds4rE7HsTzg54KNO_a9KRA2M8zQPK5d85EhNv_diMdkphmVzAYr_JLGPlMi-FnfOjo4LdkKQz0vSjfZPxbATISCizkpKQnlWNH3qNDGNEUXAms_nwlIp8OJsbcvWsH5mkFxDZl89pHKciZ_eLbJlMVgPMJeFz7luK86NkB7aUh-qTO)
[10] [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEw6_DmMrymZ2qmulHBG7Sh0qjYm_cFFQmddkt2LuAQakHmhlHdwDdRkL4F3w8xjZkLf1KiHObFisC6pTwO2T8ShtgGy-dQYCFBqiKpr_4dV49Ts-zNI9b6KWY=)
[11] [arxiv.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHF_295q36zjjsIdK7ECfKAQGXam9VUiyxiKN7qUQRq6QFOhkUf5OWUHtqIpuj0baSLe2xyv8y5NFAp2E2VB5xhAdguYRkNrB-O0qw9QETobzhWwY8PdCVKKw==)
[12] [gitlab.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGR3gENeJ0l3DkPZdgZnuZhkRdm67Z_-NvCHKKNADKCZrdbucaqrLLZH9vINfYoIWuiPqt__xQuRsu-8s_OmwI-xFadWr6ayu1hyRu9a8HynPYX6i8U5znT77whKuu_wJpIR--JfIqe)
[13] [github.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGjoVSsBboeFoJb4uvkYvEGJkE_ajC-_AM3v52DUwSkhF7nrXW-R1tfAyRa-lmnjHF57V1c6YomjBafAvHmiw0q7szYphZgGeMUxPBOBbeOZSsvsMHBuUxbPuU6IaqcKzQrMr44EzmPr9pF_BUJFDem0pz6NSUegYmfdtgjlzhpsb3Kjgk5Gr551oBRnb6m)
[14] [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH96YnovvBbkMw1RcfTWsLEY17wv_A5uumxVAsNbgsiEBBqVp1wWLcRywXu5yR17sZvNYGmo-hHs5yqZCOkMUMKKlBD6KPkMoKXNphrJyZh7qeceuyGjonD1wYxzkCzIUCc3y8Kv7s=)
[15] [stackexchange.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEHQOp17B9PLtJtW57R6MeXEl1RDQY2bgA_9BH-0wi9_6vpvFgFA6SfRv-FnqRiqSczzUK5ccjzCX7epf2Gc_u0k4fYoX7jcP7_Lao8AuNmBJXy6Zmp-9QAVJHj2hOVHH_n6KyGAbJZ1-5PrSJc91PU2x40fQL0K9jdRPc78SxB01N492tgEmpnx9YQw7HC9vGliLtwGiToPzp5oFqn79Lu5fcMVdrFfnvNrg-DRe5RkLA=)
[16] [arxiv.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH3P1q3A38KD6DNd6ZSAkFJ3w6Rdq6mi6-mZkHSLZxbU9QcP2WXRGqa-lKMhlkpIbJdnr6uUvtCA26v7nH7SHbKZhxhbZ_Hgu-kVSwl8Wgq33h3_S8JHTzqtA==)
[17] [arxiv.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEqy17lOdnPgVygDsSLUzwfAgPH0PP-KNVpGb0SLt8GfR_FQLN-w8iokewUUiesWwIBkXNIIhEzU9kWppdqsisCEOThOhDN0BcnGOuHu-VkC1jK9YUdqjt5Dw==)
[18] [mathlib.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHo6ykV5MmhfJEU2Jxk5Rw1pQoqFjM7ReOBBnEmlwgzXWsifCE9PaZs3c666IuSqvSKfo2VMaCtcaFbpNnRqwHaBRS2X0fgahWRpLiMhHzGXisU6Cj1UL62LhwhCQ==)
[19] [github.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF5oFGiR1S6-sAvBxz6OgzUU_l8teyHa-ERLR-1qzzGy-IfRTeK6hXpVwKwo4PNSfRJoQc9dYUsYd9wNWj8bJvsxHH0pKLENpUwwBL72WmAwmBJxCTCdLevxuWmsh5qE5AMdF_alMVYQA==)
[20] [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEgPyr1VmqSeJKjjpb7A0l_NLq0-I7GjcI8pGQfwXOSS1DPwq7A1wp-TXDB6VLwNTee_4YnSOOoUnQ37Yzn3ecLH5eKs2FubfyKpR3iPvq25jhjvEYsPGU0yvEzMKERhx9P)
[21] [theoremsearch.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF_pTWo31xNdWNuC3GFagRNU9ucoiTE6jHHg-8Gy6Aa4QVsT0JK3Dxta5aEAlImlfWauP6rqDVIX_uChKJQsMrGqEM0LrxHEsjt8GZMdO1jyE3dgDVDhmGmNgGOIbCiyK9p)
[22] [scigantic.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG017F5lYhCWxLdx6ABMatafOhEyodRocIpfWf_F7ztSY-qg6bRtYwjaBoswJchrw52oBLZE_u_JzMFybdstFeV73E-8j25vTlPM7wWsz60xXm6bW7voRderHNtyJGinT8T-NMdiNLWQM01Xkx3fEQaGJvffWIzA00=)
[23] [mendeley.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEP9LRyPztCXC-BThJPuh4Tb9hAH1FXNs2gmJothLvzyWilQ2vrwaNndTtU-HIKNIMIlQp_w_WWBLjaC4-L3e27UHKOoUf2K8fcuhPdlr0gaNyLovp74tO_cgyp2yPnsW6XnZ4=)

Note: Source URLs are HTTP redirects; check where they resolve if you need the direct link.