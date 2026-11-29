Created At: 2026-11-29T08:04:33+02:00
Completed At: 2026-11-29T08:06:05+02:00
The search for ""Penrose" mathematical diagramming CMU OR "D2" diagramming language OR "Cytoscape.js" interactive ontology visualization" returned the following summary:
The following overview covers the three diagramming and visualization technologies queried: **Penrose**, **D2**, and **Cytoscape.js**.

---

### 1. Penrose (CMU Mathematical Diagramming)
**Penrose** is an open-source, constraint-based diagramming system developed by researchers at Carnegie Mellon University (with collaboration from the Technion) and introduced at SIGGRAPH 2020[1][2][3]. Named after mathematician and physicist Roger Penrose, it automatically translates abstract plain-text mathematical notation into visual diagrams via constrained numerical optimization[1][4].

* **Architecture (Three DSLs):** Penrose separates content from visual presentation using three domain-specific languages[5]:
  * **Domain (`.domain`):** Defines the abstract vocabulary—types of mathematical objects and predicates/relationships (e.g., `Set`, `Subset`, `Disjoint`)—without specifying visual appearance[6][7][5].
  * **Substance (`.substance`):** Declares the specific objects and relationships to be drawn in a given diagram using math-like notation[8].
  * **Style (`.style`):** A constraint-based specification language that defines visual semantics (shapes, colors, spatial constraints, and optimization objectives) to map abstract concepts to rendered geometry[1][9][8].
* **Key Characteristics:** Rather than requiring manual coordinate placement (like TikZ) or direct graphical manipulation, Penrose solves geometric constraints automatically and can generate multiple valid visual variations of the same mathematical statement[1][9][5]. It is MIT-licensed and provides JavaScript/web integrations (Vanilla JS, React, SolidJS)[2][8].

---

### 2. D2 (Declarative Diagramming Language)
**D2** (short for *Declarative Diagramming*, developed by Terrastruct and open-sourced in 2022 under MPL 2.0) is a modern text-to-diagram scripting language built primarily in Go[10]. It occupies the "diagram-as-code" space alongside Mermaid, PlantUML, and Graphviz DOT, with a primary focus on software architecture and technical documentation[10][11].

* **Syntax & Features:** Designed to prioritize readability and consistent auto-formatting over terse syntax[12]. It supports first-class nested containers (via dotted paths or braces), connections (`->`, `--`, `<->`), variables, reusable style classes, `@`-imports, and glob wildcards[10].
* **Specialized Constructs:** Built-in support for UML class diagrams, SQL tables, sequence diagrams, grids, and embedded Markdown, LaTeX, or code blocks[13][10].
* **Pluggable Layout Engines & Output:** Separates diagram structure from geometry, supporting multiple layout engines including **dagre**, **ELK** (orthogonal routing), and Terrastruct's proprietary **TALA** engine[10]. Diagrams compile to SVG, PNG, and PDF, with built-in themes, adaptive dark mode, interactive tooltips/links, a hand-drawn "sketch" mode, and multi-board animations[13][10]. It is available as a CLI (with live watch mode), a Go API, and an online playground[10].

---

### 3. Cytoscape.js (Interactive Graph & Ontology Visualization)
**Cytoscape.js** is an open-source JavaScript graph theory and network visualization library that runs natively in desktop and mobile web browsers[14][15]. Originating from the broader Cytoscape bioinformatics ecosystem, it is widely used for visualizing knowledge graphs, semantic web ontologies, biological networks, and social networks[15][16][17].

* **Interactive Ontology & Graph Capabilities:**
  * **Rendering & Interaction:** Uses an HTML5 2D Canvas backend with out-of-the-box support for panning, pinch-to-zoom, box selection, draggable nodes, and custom event hooks for building interactive interfaces (such as search/filter menus or database-backed exploration)[14][18][19][20].
  * **Compound Nodes:** Supports nested parent-child container nodes, allowing hierarchical taxonomies, subsystems, and ontology clusters to be represented naturally[18].
  * **Styling:** Uses CSS-like declarative selectors to dynamically bind visual attributes (colors, shapes, sizes, labels) to node/edge data properties and user states[18].
* **Layout Plugins & Graph Analytics:** Supports physics-based layouts (CoSE, CoSE-Bilkent), hierarchical DAG layouts (Dagre), concentric rings, and circular layouts[18]. It also includes native client-side graph algorithms—such as Dijkstra, A*, Floyd-Warshall, PageRank, and centrality measures—and performs optimally for structured ontologies and graphs in the range of roughly 100 to 2,000 nodes[18].

---

### Summary Comparison

| Tool | Primary Use Case | Input / Paradigm | Layout & Rendering |
| :--- | :--- | :--- | :--- |
| **Penrose** | Mathematical & scientific diagrams[1][21] | 3-language DSL (`Domain`, `Substance`, `Style`)[5] | Constrained numerical optimization; SVG output[1][8] |
| **D2** | Software architecture & technical diagrams-as-code[10][11] | Declarative text scripting (`.d2`)[10] | Pluggable engines (`dagre`, `ELK`, `TALA`); SVG, PNG, PDF[10] |
| **Cytoscape.js** | Interactive web graphs, ontologies & knowledge graphs[18][17] | JavaScript API & JSON graph data + CSS-like stylesheets[18][20] | Interactive HTML5 Canvas; force-directed, hierarchical, & concentric solvers + native graph algorithms[18] |

Sources:
[1] [cmu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHGKe9NCqSKDJVUhK_FbJ5lRJFe3xjgFcC-jpLO8jsK38vmjivyfAZAQNwM4HIle49VPQ-LBnCStVPFTVfl0Mw5f2E6xOkUbpI7f74oMTslgL71f-6ZMP61yYQv)
[2] [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHa2QeTwC-p1EkA2coTFWXaTJHjBknj5kqxzxs4o7_3SiYKuibAjOpJDP2iim21IRFpQ2jRI00LtljLZhUdVEqeseLx7BtzBrqwMrU8G6HvWG_VhDZK-Jb6)
[3] [medium.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHpBUT2HuK9Kn2cJgy4bSJk5T9S40R3yYCxUFQm_fUOKEHUnKdOdtKsRy3gkW9uPofl4nYcvAUxwG6MfkVdhv_9X3JQ8kXyIak3hFfZDdcLbCjS1kcG7aI506kVrm2HKKHncIXUW89yAihvLjvscg9OhK3HGJPyIhy_HeYdt8nrfEd-7Jb8j2V8woBNU_TF2LQbZ3Y2nKbBtT7kupMYHU3zX-Tormj1_w==)
[4] [syncedreview.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGhgoJZf4rK2GJQvaJW4G0eUQosyzeJv5piqKQjjJp3khtujX2lWj0rRSqUqFUba8iHI356MtbyIjcMuvdl6YkRAivmkgb4bSivqu6eJk-PkqNXhkje5XDukTlTYk1h4wHl6ZII04uLksyh3vaXBw4iwRFh_2hWoSciQKynLWdFnl3hVwhGmAFx7rXGb9uCAl6QhvGUD0iMiZe-RU3L8vI=)
[5] [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHMzV7dekLHdOiW9x7thZIanUKOjF4lgjo4sfEe1I_rTfeh8At1pB3UK9F4fVHf0lHG_nm1RgXzgmcJ3UXwGgZYOEDhyWDEWZY05Vt1aKYGFS1hY1qEySD4)
[6] [penrose.ink](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEB8g5MVhFPPON_xAMPoIqbsoR_5GJ3CYCj2lh31D3re-mYAIgOcIu-tEYuTwm5QXmxZ1ss7RqBU7aDdSQ1ENcl5iOD0CezF-byLtmHT6ucihGuG2TgcUTsmtQ=)
[7] [cmu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGRQB4jLhpCox89EOmQzy9JpipSjfThBItbsBlvcVi7fjDEhYXeFCvE0oEkfXu_IN3lGeFdvtPzO34-qAEyLqnpzEr1Is-pJ7FanUh6_NsOSd2j1V_yY-5lJ9nYk2ztZTaszlKFdg==)
[8] [cmu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFOp8-ZlPv86cSTv0qt9XRvB6Y07V8mYi3vKrmtA8T9ymxqgZcXNU5NZp7pWKcl1gRYxRsqNW3p3YflANqsKtB7rDurhg0BMMbGKMO6xdIyI_26Hw4YC394kVJ3iqYwWSL1dxRvyrH4X6bsHHg=)
[9] [cmu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHCF3hhkr9PVxmfC1Biysc4u_0g-dN6oBgLEAkjlGpbUlBgATuxRjpMHz7gSa4aHYHedyq_eJ3hfYNnJa5iAIfwUWZMAfj7O1W7L3uxPH3B6wBKdRJo8JWJIIIHFX_VGgstF0zk8Xd0j7vH-3FEopKQum5zqJxze5X2-yrZzmsm6mac)
[10] [graphinout.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFeMXc-YPZxhkIsBkM4NkC2j_wVRiciDIkRojQPfOHS4XmJV3cTZRI9TCmYJzkFjHICBjL2broz_Niaf-I6X5gxskGvRt1NrryC8rIoYvDXkLKfI16gHLkiBSJYhRZ6C_xsfzWSrArI2P74c6ZeBw==)
[11] [youtube.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFviFkBt425Zd7qbyncofrA-MhGk4fbnBZA1SQcj9XNWMFmhTZup3KG9N4Ycs6rNUFZGrvPbEh53e_6JZPiBdVBxn1nkEr4UNeEij883nv4ZKMP423FfHa2EZrnKLLj5Yg-)
[12] [d2lang.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFxxdCf90ct6wY7Z1zOeC4Ees5veEygogqLQtiWVJbANyHsbaO4cshm5QHdvVIlkATJJIR9REuiro0Ol7ikQlgR4ivcB9xP4TIciwqXd8Nw28Jt6-t6)
[13] [d2lang.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGatCEngWyyzizLow9nwMx83gWmFa0fnwiJfIAFGMeEFhXdBwSxCSIAeRzF_p2aNbYDl4aW_gp0TU_pEvAjVA-quIub7cnTzN9Z)
[14] [cytoscape.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEyXyZV5FZMAkfX8ATNXmg-r4xj2T79RFTi1-TcfOdgXdoo6AFBgygEcIbAvHffSZQ78JAkC6GSigS6To0f4vP3l69qZCCQRxRDUC3x05Ji)
[15] [cytoscape.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGULZBqiZhybIgpO7cB3oGf5wIoMiwuLRqm9z1NJmisEfNUSJRk_RqdiYdYucIXJM73S83NpjT7sgAiXMo7KgnO0n72EbyWnXv5T86RP9AIaRnX7rILyDRLHDuNUZT38TWRxHHFKZWQ)
[16] [cytoscape.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGxHuK-eFZ5-Xf8OZ5dagIKW85NMbNx24gukd_qMw_EgDUuiWY57xMVjlh78bf-PdA6S-0baWejMTUKRovZ3gOU3esEO96fzDrhLUcV)
[17] [medium.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXWiJivoWEN_DSebFT9OVkFILLtOhF0MCL5iiOZ-iJHK51py1ho2xA8pnyZMCSWhbTMdwOtf_tcRZwI5BgdsU9nBNmBFfWaaK9YcWNZiZBMadNpu37AyqJWY4briiZk_P9Z9IIe3Ffwp4JdFWAQeKSANG5MMAFipnE2aHYxishq53SEGllSSBWrRsIzZwT6dTE)
[18] [hackenberg.tech](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE7MlDeM4Ykm4JzsimZArZmW6Iy8lsz_CYTQEFkhveNgKN5Y9dfOWSe5RfVNQSQ-6yxzrRAXr792qQjwyZkqUGqATiwlE893m6amdOtPUmvPiQsBYFhPpkAEueFVplktg_hp_98fbhv)
[19] [stackoverflow.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGbYXfS6wq8F3Qr60x_5yQN7Xgh54WmdFsU8qQk03PnFDu4TuS3d7ZSuHGtwAmkrmysV6uqVHSMTbjG5Uvk4fEcMxV553q6NnHz5iVdRKD4EqxNwHC5R0j-WBIm4GYQ67gGkT3It83ijmoIrsKhXw_sFYcXPJhhajI_1vHAPjqpIcusfG8ce0mcb2BrQBw=)
[20] [youtube.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGMmEcTB4oWNrmNO5N4W9x1WkCFKT4ZGQxvNbPQmiRmq4yd6NUe1jP8K9NNs-Lb3ZvSGr8qMHVZzy_uiISMP4y5ZP8x7qFscqhbw0dm-_iXoR2GsZ1NaisBY9urlc2pRrmT)
[21] [github.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHoESd1LGlqOl3pFZ64HDtUYIM4Oyl7aD5p8On_0gpKmpxWrRf5iZyfVjYZOYjiuqZ02LdjS4RgI0l7RarOPQkWaMi0mQnokEvvdHbsqMP_zg==)

Note: Source URLs are HTTP redirects; check where they resolve if you need the direct link.