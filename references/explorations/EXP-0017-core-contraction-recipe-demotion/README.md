# EXP-0017: Core Scope — Pro-Contraction and Pro-Atlas Plans

| Field           | Value                                                                 |
|:----------------|:----------------------------------------------------------------------|
| **EXP**         | 0017                                                                  |
| **Title**       | Core Scope — Pro-Contraction and Pro-Atlas Plans                     |
| **Author**      | Eran Rivlis & The Grand Council (The Steward & Russell)               |
| **Status**      | Draft                                                                 |
| **Type**        | Architectural & Research Exploration                                  |
| **Created**     | 2026-12-03                                                            |
| **Updated**     | 2026-12-05                                                            |
| **Related EPs** | EP-0099, EP-0130, EP-0131, EP-0141, EP-0193, EP-0196, EP-0254, EP-0255 |

---

## Purpose

This README is the entry point to two competing architectural plans for AlgebraX. It summarizes their different premises and trade-offs; it does not select either plan, approve a refactor, or authorize public API changes.

- [Plan A — Pro-Contraction: Core Contraction & Recipe Demotion](plan-pro-contraction.md) preserves the structure and recommendations of the original committed proposal as closely as possible.
- [Plan B — Pro-Atlas: Preserve the Mathematical Atlas](plan-pro-atlas.md) argues for retaining broad mathematical package scope while separating it from kernel centrality and support maturity.

Both plans should be read as proposals for evaluation, not settled project policy. In particular, the original contraction plan's selected option is a position within that plan, not an EXP-level decision.

## High-Level Comparison

| Question | Plan A — Pro-Contraction | Plan B — Pro-Atlas |
|:---|:---|:---|
| **Project identity** | Define the package primarily as a zero-dependency sparse exact algebra engine; treat some applied or standalone areas as recipes. | Define the project as an executable mathematical atlas and research workbench; regard sparse algebra as a shared mechanism, not the boundary of the subject. |
| **Meaning of “core”** | Keep modules that satisfy a foundational, algebraic-identity, and not-applied test. | Distinguish shared kernel, package scope, and project scope; a domain need not be a kernel dependency to belong in the atlas or package. |
| **Candidate domains** | Demote Tier 1 and Tier 2 candidates, split signal-processing work from algebraic transforms, and resolve borderline areas through dependency tests. | Retain mathematical domains by default, then consider specific consolidation, extraction, or support limits only when domain-level evidence supports them. |
| **Role of recipes** | Use recipes as the primary home for selected specialized or applied functionality, with a staged compatibility path for moved APIs. | Use recipes to teach and compose capabilities, not as a proxy for mathematical importance or a blanket substitute for reusable package APIs. |
| **Main benefit** | A narrower public surface could make the package identity, onboarding, and support obligations clearer. | Breadth can make mathematical relationships discoverable and executable together, while maturity labels clarify reliability without erasing scope. |
| **Main risk** | Contraction may confuse “not shared infrastructure” with “does not belong,” breaking useful imports or relocating rather than reducing maintenance. | Retained breadth may continue to burden navigation, verification, documentation, and release support if boundaries remain unclear. |
| **Decision standard** | Apply the contraction test and phase demotions, with alternatives and backward-compatibility measures. | Establish reproducible evidence and support contracts, then decide case by case while presuming no mass migration. |

## Shared Ground and Open Decision

The plans agree that AlgebraX needs a legible architecture, credible verification, and clear expectations for public APIs. They differ over whether broad package scope is itself part of that legibility or a source of avoidable support cost. The decision therefore depends on more than code size or import centrality: it requires evidence about user needs, domain-specific value, maintenance cost, API stability, dependencies, and whether recipes or optional packages actually meet the same use cases.

No module move, deprecation, export change, or migration is approved by this comparison. Any eventual implementation should be proposed and reviewed separately, with compatibility consequences and alternatives made explicit.

## Related Enhancement Proposals & Artifacts

- [EP-0099: Master Expansion Roadmap](../../../docs/proposals/EP-0099-expansion-roadmap.md)
- [EP-0130: API Consistency & Public Export Audit](../../../docs/proposals/EP-0130-api-consistency-audit.md)
- [EP-0131: Algebraic Law Verification Engine](../../../docs/proposals/EP-0131-algebraic-law-verification.md)
- [EP-0141: Structural Taxonomy Cleanup](../../../docs/proposals/EP-0141-taxonomy-cleanup.md)
- [EP-0193: Documentation Architecture Realignment](../../../docs/proposals/EP-0193-documentation-architecture-realignment.md)
- [EP-0196: Peripheral Ecosystem Realignment](../../../docs/proposals/EP-0196-peripheral-ecosystem-realignment.md)
- [EP-0254: Ergonomics, State Safety & Codebase Hygiene](../../../docs/proposals/EP-0254-ergonomics-state-safety-ecosystem-bridges-and-hygiene.md)
- [EP-0255: Unified Algebraic Structure Registry & CLI](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md)
- [EXP-0014: Uncharted Continents & Protocol Shells](../EXP-0014-uncharted-continents-and-protocol-shells/README.md)
- [EXP-0015: Visual Cartography of Mathematical Continents](../EXP-0015-visual-cartography-of-mathematical-continents/README.md)