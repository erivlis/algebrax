"""Illustrative Escape-Hatch adapter sketch for ``erivlis/graphinate`` (EXP-0015).

Demonstrates how ``graphinate`` (LGPL-3.0, optional ``[dependency-groups] viz``
or standalone ``recipes/`` tooling — never a core MIT runtime dependency of
``algebrax``) maps directly onto AlgebraX's **Dual-Source Oracle Delta Code**
cartography:

    unified_model = oracle_model + code_model

From one composed ``GraphModel``, Graphinate's builders emit:
- ``NetworkxBuilder``  -> graph-theoretic analytics (centrality, cycles, cuts)
- ``D3Builder``        -> JSON payload consumable by EP-0120 Web Explorer
- ``MermaidBuilder``   -> Zensical-native documentation diagrams
- ``GraphQLBuilder``   -> 100% offline 3D WebGL force-directed explorer + API

Usage (requires ``pip install "graphinate[server]"``)::

    python graphinate_adapter_sketch.py --export-d3 atlas_d3.json
    python graphinate_adapter_sketch.py --serve
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DIFF_PATH = HERE / "oracle_vs_code_diff.json"


def build_unified_graph_model(diff: dict[str, Any]) -> Any:
    """Compose ``oracle_model + code_model`` using ``graphinate.GraphModel``."""
    try:
        import graphinate
    except ImportError as exc:  # pragma: no cover - optional escape hatch
        msg = (
            "Optional visualization escape hatch 'graphinate' is not installed. "
            'Install it in a viz environment with: pip install "graphinate[server]"'
        )
        raise RuntimeError(msg) from exc

    # Layer 1: Normative Mathematical Oracle Model (MSC2020 + theoretical bridges)
    oracle_model = graphinate.model(name="AlgebraX Mathematical Oracle")

    @oracle_model.node(type_="continent")
    def continents() -> Iterator[dict[str, Any]]:
        for c in diff["continents"]:
            yield {
                "id": c["id"],
                "label": c["name"],
                "msc2020": ", ".join(c["msc2020"]),
                "tier": c["tier"],
                "state": c["empirical_state"],
                "loc": c["stats"]["loc"],
                "classes": c["stats"]["concrete_classes"],
                "color": c["color"],
            }

    @oracle_model.edge(type_="verified_bridge")
    def verified_bridges() -> Iterator[dict[str, Any]]:
        for b in diff["verified_bridges"]:
            yield {
                "source": b["source"],
                "target": b["target"],
                "kind": b["kind"],
                "label": b["label"],
                "flow": b["flow"],
                "status": "verified",
            }

    @oracle_model.edge(type_="missing_oracle_bridge")
    def missing_bridges() -> Iterator[dict[str, Any]]:
        for b in diff["missing_oracle_bridges"]:
            yield {
                "source": b["source"],
                "target": b["target"],
                "kind": b["kind"],
                "label": b["label"],
                "status": "missing_in_code",
            }

    # Layer 2: Empirical Codebase Delta Model (unexpected code-only couplings)
    code_delta_model = graphinate.model(name="AlgebraX Codebase Delta")

    @code_delta_model.edge(type_="code_only_anomaly")
    def unexpected_couplings() -> Iterator[dict[str, Any]]:
        for u in diff["unexpected_code_couplings"]:
            yield {
                "source": u["source"],
                "target": u["target"],
                "runtime_refs": u["runtime_refs"],
                "type_checking_refs": u["type_checking_refs"],
                "status": "unexpected_code_coupling",
            }

    # GraphModel composition via ``+`` (alias for ``GraphModel.merge()``)
    return oracle_model + code_delta_model


def main() -> None:
    parser = argparse.ArgumentParser(description="AlgebraX x Graphinate Escape-Hatch Sketch")
    parser.add_argument(
        "--diff-json",
        type=Path,
        default=DIFF_PATH,
        help="Path to oracle_vs_code_diff.json produced by atlas_generator.py",
    )
    parser.add_argument(
        "--export-d3",
        type=Path,
        default=None,
        help="Write D3Builder JSON payload for EP-0120 Web Explorer consumption",
    )
    parser.add_argument(
        "--export-mermaid",
        type=Path,
        default=None,
        help="Write MermaidBuilder diagram for Zensical documentation",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Launch Graphinate's offline 3D WebGL viewer & GraphQL API",
    )
    args = parser.parse_args()

    diff = json.loads(args.diff_json.read_text(encoding="utf-8"))
    unified_model = build_unified_graph_model(diff)

    import graphinate

    if args.export_d3 is not None:
        d3_payload = graphinate.builders.D3Builder(unified_model).build()
        args.export_d3.write_text(json.dumps(d3_payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote D3 JSON payload to {args.export_d3}")

    if args.export_mermaid is not None:
        diagram = graphinate.builders.MermaidBuilder(unified_model).build()
        args.export_mermaid.write_text(
            graphinate.mermaid.markdown(diagram) + "\n", encoding="utf-8"
        )
        print(f"Wrote Mermaid markdown to {args.export_mermaid}")

    if args.serve:
        schema = graphinate.builders.GraphQLBuilder(unified_model).build()
        graphinate.graphql.server(schema)
    elif args.export_d3 is None and args.export_mermaid is None:
        nx_graph = graphinate.builders.NetworkxBuilder(unified_model).build()
        print(
            f"Built NetworkX graph: {nx_graph.number_of_nodes()} nodes, "
            f"{nx_graph.number_of_edges()} edges"
        )


if __name__ == "__main__":
    main()
