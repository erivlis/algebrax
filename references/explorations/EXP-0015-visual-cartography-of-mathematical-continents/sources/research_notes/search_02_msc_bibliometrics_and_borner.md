Created At: 2026-11-29T08:04:31+02:00
Completed At: 2026-11-29T08:05:43+02:00
The search for ""Mathematics Subject Classification" network map visualization Katy Borner OR bibliometric map of mathematics" returned the following summary:
Visualizations mapping the **Mathematics Subject Classification (MSC)** and the broader bibliometric landscape of mathematics fall into two closely connected bodies of work: dedicated MSC co-classification/network maps of mathematics, and Katy Börner’s broader science-mapping frameworks (where mathematics is mapped as a domain within global science basemaps)[1][2][3].

---

### 1. Bibliometric & Network Maps Based on the MSC

* **OpenMathMap & OpenMathMap 2 (*The Shape of Mathematics*)**[4][2]
  * **Creators:** Jan Wilken Dörrie, Michael Kohlhase, Lars Linsen, and colleagues (KWARC / FIZ Karlsruhe)[2][5].
  * **Method:** Uses co-classification metadata from over 3.3 million articles indexed in **zbMATH** (Zentralblatt MATH) across the 63 top-level and 528+ second-level MSC classes[4][2]. Dimensionality reduction and Voronoi tessellations convert co-occurrence distances into an interactive geographic landmass rendered via **OpenStreetMap / Leaflet** (`map.mathweb.org`), where top-level MSC areas appear as countries and subfields as provinces/cities[2][6]. The project also generated longitudinal MSC evolution snapshots (1986–2010)[7].
* **Dave Rusin’s *Mathematical Atlas* (Clickable Index Map of Mathematics)**[4][8]
  * **Creator:** Dave Rusin (Northern Illinois University, 1998–2001)[4][8].
  * **Method:** A pioneering bibliometric visualization of the MSC that directly inspired OpenMathMap[4][2]. It displays MSC subjects as bubbles whose areas are proportional to publication volume and whose spatial proximity reflects the frequency of paper cross-listings between categories[7].
* **Panorama of Mathematics – *Map of Maths* (DMV, 2015)**[1]
  * **Creator:** Andreas Loos (Deutsche Mathematiker-Vereinigung)[1].
  * **Method:** Builds two explicit co-classification network graphs[1]:
    1. An **MSC network** derived from zbMATH statistics, where edges connect two-digit MSC categories sharing joint classifications (weighted by shared paper count, e.g., filtering edges below 2,000 co-classified papers)[1].
    2. An **arXiv network** (1992–2014) linking primary and secondary subject tags to visualize how branches of mathematics bridge into computer science, physics, statistics, and biology[1].
* **Related MSC & Mathematical Knowledge Mapping Projects**
  * **Bibliometric Snapshots via MathSciNet:** Studies such as Serge Richard’s *Bibliometric analysis on mathematics: 3 snapshots (2005, 2010, 2015)* analyze primary and secondary MSC assignments in MathSciNet to track structural shifts across subdisciplines[9].
  * **MSC2010 / MSC2020 Linked Open Data (SKOS):** Machine-readable RDF/SKOS reimplementations of the MSC capture hierarchical links and co-classification policies for semantic network analysis and integration with projects like the Open Research Knowledge Graph (ORKG) and `coli-conc`[10][11][12].
  * **Alternative Conceptual Maps:** Projects such as **Digital Interactive Mathematical Maps (DIMM)** (Universität Passau, 3D graphs combining time and conceptual dependency)[13], **PINAX**[14], and Stack Exchange tag-network maps (by Piotr Migdał and Marta Czarnocka-Cieciura) visualize mathematics outside strict journal citation matrices[15].

---

### 2. Katy Börner’s Work on Science Mapping & Network Visualization

While Katy Börner (Indiana University, Cyberinfrastructure for Network Science Center) has not published a standalone MSC-only map, her research defines many of the foundational bibliometric mapping techniques, base maps, and visual metaphors used to map mathematics and other disciplines[16][17][3]:

* **The UCSD Map of Science & Classification System** (Börner, Klavans, Patek, Zoss, Boyack et al., *PLOS ONE*, 2012)[18]
  * Constructed from citation relationships across millions of Scopus and Web of Science publications, placing journal clusters on a 3D sphere flattened via a Mercator projection[19][18]. Mathematics appears as one of the core disciplinary regions ("continents"), allowing researchers to overlay institutional, author, or funding portfolios onto a standardized global science basemap[3][20].
* ***Places & Spaces: Mapping Science* (`scimaps.org`) & the *Atlas* Series**[17][21]
  * Curated by Börner, this exhibition and its companion books—*Atlas of Science* (2010), *Atlas of Knowledge* (2015), and *Atlas of Macroscopes* (2025)—showcase over 100 large-scale science maps and interactive "macroscopes," including the Boyack/Klavans/Paley *Illuminated Diagram* map of scientific paradigms[17][22][23].
* **Multi-Level Graph & Map-Like Metaphors (Börner & Stephen Kobourov)**[24]
  * Börner’s collaborations on node-link-group diagrams, hexmaps vs. network visualizations, and multi-level science mapping (e.g., Dagstuhl Seminar 21152) examine how geographic map metaphors improve memorability and navigation of massive scholarly graphs—directly informing geographic research maps like **GRAM** (*Global Research Activity Map*), which integrates MSC2010 data[25][26][24].

---

### 3. Underlying Data & Tools for Creating MSC Bibliometric Maps

* **Current Taxonomy (MSC2020):** Jointly maintained by Mathematical Reviews (AMS) and zbMATH, comprising **63** two-digit top-level areas, **529** three-digit subfields, and **6,022** five-digit leaf topics (available in PDF, TeX, CSV, and SKOS formats via `msc2020.org`, MathSciNet, and `zbmath.org/classification/`)[27][28][12].
* **Mapping Software:** Studies in this space commonly pair zbMATH, MathSciNet, arXiv, or Scopus exports with **VOSviewer**[29][30], **Network Workbench (NWB)** / CNS tools (developed by Börner’s lab)[16], or geographic tile renderers like **Leaflet/OpenStreetMap**[6].

Sources:
[1] [mathematik.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG2Ik7rcKXKiJyzWF29ib72xT47O0kFOBx7O1RIsOHFMGLWkjBUwX-uHwGBADikXp-Ksi6egfViM95ZM2xszRoTsMGlV-IOPW9c9XvJ3QHGSWYduay3vW4L8EaLpR_BParhTxYwE3PLr-s=)
[2] [kwarc.info](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGWBLs0n8snwJyMfVgOs6-Nb8PJcaOnRyMeJ13YP0g9VekltgkP_mRugbOdobRN2HndhE5i2IpFk5R2THyfnMLVa_dYf3SUnlauhteX_4WZB09EsrlbA9UnXEnMZvngCFFPl5pzmM8UD7hwa1bSbPpO)
[3] [dagstuhl.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXTrPdMvPNoiwdG5V5o_wntMyhVuZnZdMUlJmO0GYKrjRwACEaw9xS5zBmNMOxzge0dSTsyBc5vA8nyamanv1TjjfniMlJraddG51b0csoUk701Q==)
[4] [cermat.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHDKZScV79OCGDmnO7uRkywElgst1zQDX0Oy1w8kjNMP64mQp17APzm8FSCqRA-fDL3u3ScxENZYzX6AH6IFgOFPYktLvq_h1Yg2rpx7b5K-_yUCa9kNsBFklDSTbWELRG09RbhiRVrkiH6isOB362HpuRflnZWmSCdAe8I)
[5] [ceur-ws.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE13w4FkbgDD8VevT54giQzTIxGiKya_FMns0GJCRGY_SWDU65dXj8HFjZsDxu1oyQIhOviExIpNvDnySODqg6jnwxXl42xycduOOR06mD2ixGhejIe7dXKSH1x5fmICg==)
[6] [emis.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG_NiO8e9YCnqDGR2gkGtsd0rc8f21ozQhQkyJJ_vl8flJ6DaBelZuTb4i0HzxThkzlVbyk1EGI30OXyxfECL4zd8c6AOF-cqzmGRtFwSfyUpjosAPx4iTz6v8bK9CfsKew6jekrOYUdP6rc2GW)
[7] [emis.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG2Sa5UqIxaG_rMAf3meJtg0Md8U2idZNPSZsLWl8dwurQaOJqCqlpsq9CmnRVDVS5SEfb3Z2mKRTAKL1QrRgoPagvcetvOloeCrx9Aheqpd-y0S61lDeDN4gzi922QDmDTHWDL7-ATIviOOSc=)
[8] [emerald.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHpg6S-n12xjgXBB2WIIJMHidyvfReLXfwhsmTTLlfpFxpHTpGjxmBpwDqarP8v-5JHiNlLKp4o0Kuj8-3UgEXqSwcqKEkF4D-zcNymHLs5ZTB71uQ07kHERZlFwoRS8kZdo913kqzD3RB8OfBaeJ8MEBAZgzFM1Y-yNdW_1G2ZrPM6G2OweSNQhJCF527GnWlg)
[9] [arxiv.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGpRA311i10JXLPdRh8xrmUG6WiW07yhuts3sm9R6gtSWOd2FPWFFxJLKuuV-UqHZUx6HjvJjHo_VDqkK_zu57_VUvSEmtT3RSPs7qy1tIHjbj-3-KLyluHUg==)
[10] [arxiv.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHxQ_Vbn4YjJdSWdyOO6ptVTPSFRvD8Nw9yoIlbb0DpOBkTBhj6zx6mn5U-tZrGbJh_-Jx8B_KuHXRLjWFCK-GBtecbcNqK_sueWygqu86vTl5LKHswJw==)
[11] [researchgate.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHoDl4eHjjiZ8WeRHFLVKmI-SgvUiBwOzWRvFl9bUCNdBgqZHZ0OpZSCwj4SVEJD_jMYSmVJ2sBhGioQtD4dSfh8_R2f4SOOzO3aRy3mAGERUA7wqaVsAgo03MbJoqch0EcL3C9YULTgeMWfFGP_st1QLYabuKjh56gXYfVavp3uWhOlUykPi_A0zLZ2MoKFmxgMESIgEKKo1oEc5Pj99ivvYWqQ_2VUez_qhnHK_Vt27FGjU2McCv2o_GjcKEDtKXldpc=)
[12] [researchgate.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbYN-0uP-9Reaadb4bJKKnwt2uwjFVYq3HSFG8Yjj3-7wUnJtKTNXF3LlH_0cl6rkYbSqE8piJDQ9e4CMSpZohOG6Q8VnBaja9cqkwv2YnLenxLSGNSUiP26IuF1954C2TqebxnHvPVjDj6KTrToywDPLEVRxOqvzUqNdhMSb0kcvY1HdESt-wr7aXpuh0gZ07K0aOFxGE-XYrdX0OAAuA9qPIeV3Cp0VuhwwTMNV_pbac1kz6ntEZsMgA)
[13] [uni-passau.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGHtLtGPsLX5EPI4RUsksXqRcICrSJoEXQ7V584LaUWJQqiz4gjyuNobQCYanSUz_nVSUxXNPAGJ2PMRiAgjCSyNmHuDsNAlYNs9CmJLBuefTPpGaIwmlVKDA==)
[14] [murariambati.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF_hJBmQiqTplZxT-hrF_BnMlbWcwqqVb-3EAZDRWu0qeIUIrCA_j7-3cLs9MKibTYE7AQLlQRkXkcz3DtD2fsmWwFei7YJNhKPobGZU5pD4yG1QQt_31OlcBB7gzRdueZOEMFGvB8=)
[15] [quora.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQECK3kQKZ_nQr9UPwKjp3MrgxVMhqu7utlORxEoUgsrf5paBv9o_r5ubvfFM90pNlEv3_hIhOiyNfjk4UMVhlQ1q7HGfR9R583QcZpkYb5OGiKVpvSDhRsQ-lJzLGLzmK8Owd0oZkLF5ce0ixwMm91qtziAUlVvGjrk1Du6buPxh3533becKGCrRUSeyRm1Q_iMizReVn5X0WqHyBrbsg==)
[16] [semanticscholar.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXh7V-nr6Dwi92P0LW0pzi_KO_bBdkrSDJpsoJFdMs_gP_ASYsk9kPNzUVqo_pPYH60p3d1wNso_NSye0Q8oIfsimRN_wpvSF7HnmmzeEU9F4AtExN6MFIy3Ok-MHa7s_r7vupsoQLIt_qVoTM75zU5086EVnSWdISh1Fo0q27buAEO6zXev3yDja-X862bNKldx7aSN_u3sf6YvV3rydRgOJjk6mGslHn3_zV1J9OmrJb--X5-Jw83G3d_GETUNyhwuBxqdvX7xLuqA4e)
[17] [github.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPH2QxB1P0LXn-sSHCHPZ1xgJN91yio-NrrfKS-YKPKVJtG_UOyWxyTmacxPl9Nk_miKi4TVEWASZmz49fwfMMqSpyWgV_QMtC05wxdJZl1NiPkJA=)
[18] [plos.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGAkVEdAESzZqGbTTKlnOpgzopfUeTLkEFN8HyLnXD4eHTHtfgSbMHIO2qx1u9zDErdUbhg5KfcQWexL7onWi_EPlhXnfGKawhtjwzAJPgFXzxhDslBoIT-UYMLAFF7W1672WMKYJ5GIXbvBISZrM0Rmlw5ttsvEeMRymKx52Qs)
[19] [scimaps.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEArtRR9RGEbinDNNBdVZTX_-BTDq3xKiRosmlKxUlpJSNCTge2czTf3ooO8mwzZU8cJpPRDI_w8ve_TWjfmaW1-I82_oFA4j5A71lnVSM_mJ1P2czyRcI2cWSBfs4nKKGuTAWsTnrgYeaT_DX66ZxZL73pEn_bwiwvuCYiiv3WMrxdzVTxRS0q20QQpT52BYaYu3t7FwL0MlkTW7I=)
[20] [iu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHkqWTxpJMH_2ykeAZKWXTX7ZNkhuEeVTi-FLyNdYWlyOQJpDYUfybltTbdAdyOYfPX_JsGeAymr_VhMkxfSnRwi7c_XN3z4AckG5dYv5dlFmNKEgZLfdjKSa1PWCRde7BB0V3LOwl-mxBCRLgi9hJ6hg==)
[21] [iu.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFmsDjnpcBRzbqiMrCiXeoykcFICIALCyd7XdNQthGrzoUX6K4uGOi7sUj5MhtwtnzfpgkLi5GC-xlanptA5r3u1QTllHwsiRwdZ7GVrbGZ0-kQ9pAo98o_8a5IWS0Pl9yzWLlj2hNr4xj_c7Hw6rT2ABLJ5uU=)
[22] [scimaps.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFrDixmLSgSBVdvJ4d13lauTv7faW5iKEAjdkiLXOOHM4uagib3dF6lM8r9CTkzb5DziTPL_dftDvICmI3OOaU4vczZSvigC8CV9zVehIRcJQFg7yX6XBm51neu8Ex0FAD-iaFW7CGEVPPBIP_jeA2IgS2JfUMptrJ299vZj9iE86RT-7oihTIDDGHWRpSjYyG1g4h17JaNRnikGcY=)
[23] [pnas.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFDLd5h4LazooTkQvU-NPzf_b2Tg15Q8FCE2ELO68-694yIt_7Yi1Wh2ufksGBzY8Mk50YZnGcpzikGLKFUJznCUPwJR-6wZd37EaIwYX_nPz7y_3f71qxx2ZwjmZduRdMu2cdHAQ==)
[24] [dagstuhl.de](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXTrPdMvPNoiwdG5V5o_wntMyhVuZnZdMUlJmO0GYKrjRwACEaw9xS5zBmNMOxzge0dSTsyBc5vA8nyamanv1TjjfniMlJraddG51b0csoUk701Q==)
[25] [researchgate.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGpEFHb6qtaDwrLA_hgNPWKbnxgeHvSmLAKzk4ACDh7e-dYx8czuBH3pq8tVLZfFf_3JUtGqo6U_L7EFBvIVSC3jZUJV2uI0P-mrN2IJ9B11Aaukd1Aj_9_qUmfWB5hhR047WYn0sH2GoyiCwiR4aRL_crXVgRdQ_KZuhqY7GENxh31Tg4nJh4hMpEBT3wpKeFqFi9xH0DNrOzvN1oiYQ8gr2IGgiDmuamdX9fghgoG0j_FikF-T9bG0wc=)
[26] [arizona.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFBQ4H7NtLuM9Vdv29Or-Ejsb3uIxXiimlRWL-ovoRByltCy_dwiJ987YOohr8yXx8eCGc3zSz2FMd0MDVbRsVltiFzyNOX7gbsWg-3NXjpPTAM3K6p0aCNMmbwlusgqF9bwBLzl1xNwA==)
[27] [casrai.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFv8u_RPCzehjfyV7Kcwh0kP-D4G9W68tCUub93ZtdG11-oQFR3swvVdSaYTluRnzjJM5BHEZAYCq7eLGFemprvkFEHVUdf5UYJ5dqA9vYYoUjfl7QFphTiyl_ZQc-wuL0cCF8NcA4Au0bynd-GxKtbpNc=)
[28] [msc2020.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGU69FSrGjpNEzRtlNJ6nZoS5cEKKbQOX6ALCmuyrwGKWmJVHHNm1LOaMizNaBx6100LcVdLBnxcmnikvSKVDG1ckCPxSDeFcZQ4w==)
[29] [researchgate.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFoyVggREPhObh2dqieoVrzP-AxlC6D6t_yKZ1jkb37SjR3LqgZqkr_om6NJPLSUUSTsxi1EE1Hd-DvaXealNHsk8BhfMRqr7sHiBIu2ut0yuarfTivGN0aQ9OBX32XOnZ3oJ7r4oJdojk_yn_LGiI1aacmX7sTnX3dzie-jdfRJPckHprTORonbBobr9S2VVHHdc0g5_yDisg2TdQ4jyGf4fmMZIXKdp6PUvu5YxuYPcJkWkkudlh1DE4=)
[30] [nih.gov](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEMO8SJ3GOBpM39ep7iiTPbOId54_wGsGfqhBRnOAeHvBysxkSvgzbSsVryhReiiIZ9-8LDKA0FA4Bylcu77gQ2nuPJhQSsYBnzyyslXd_w6hbr6epOUBqgd2HFfWdbRPsED5GnETIu)

Note: Source URLs are HTTP redirects; check where they resolve if you need the direct link.