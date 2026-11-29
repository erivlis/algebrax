"""Oracle Delta Code cartographic generator for EXP-0015 (v1.1 — Directed).

Audits live ``src/algebrax/**/*.py`` source files against the normative
mathematical ontology in ``math_oracle_ontology.json`` (v1.1) and emits:

1. ``oracle_vs_code_diff.json`` — machine-readable directed differential truth report.
2. ``diagrams/continent_atlas.svg`` — cartographic continent atlas with
   Lean-Blueprint status rings and directed Oracle-vs-Code overlays.
3. ``diagrams/subway_transit_map.svg`` — Harry Beck octilinear transit map of
   the 5 orthogonal algebraic computational engines.
4. ``diagrams/oracle_vs_code_matrix.svg`` — zero-crossing 12x12 directed
   differential Continent x Continent coupling matrix.
5. ``diagrams/noether_duality_compass.mmd`` — Zensical-ready Mermaid diagram
   of AlgebraX's 8 fundamental mathematical dualities.
6. ``overworld_atlas_prototype.html`` — self-contained, zero-CDN interactive
   HTML5/SVG prototype for EP-0120's Overworld Atlas -> Micro-Lab studio.

Zero third-party dependencies (Python 3.11+ standard library only).
"""

from __future__ import annotations

import ast
import itertools
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any

from overworld_html_builder import render_overworld_html

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
SRC_ROOT = REPO_ROOT / "src" / "algebrax"
ORACLE_PATH = HERE / "math_oracle_ontology.json"
DIFF_OUTPUT_PATH = HERE / "oracle_vs_code_diff.json"
DIAGRAMS_DIR = HERE / "diagrams"
OVERWORLD_HTML_PATH = HERE / "overworld_atlas_prototype.html"

FONT_SANS = "system-ui, -apple-system, Segoe UI, sans-serif"
FONT_MONO = "ui-monospace, Consolas, monospace"


@dataclass
class ContinentStats:
    """Empirical code statistics collected for a single mathematical continent."""

    continent_id: str
    files: list[str] = field(default_factory=list)
    loc: int = 0
    protocols: int = 0
    law_mixins: int = 0
    concrete_classes: int = 0
    functions: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "files_count": len(self.files),
            "files": sorted(self.files),
            "loc": self.loc,
            "protocols": self.protocols,
            "law_mixins": self.law_mixins,
            "concrete_classes": self.concrete_classes,
            "functions": self.functions,
        }


def _build_module_to_continent_map(oracle: dict[str, Any]) -> dict[str, str]:
    return {
        mod: continent["id"]
        for continent in oracle["continents"]
        for mod in continent["modules"]
    }


def _top_module_from_relpath(rel_path: Path) -> str:
    return rel_path.stem if len(rel_path.parts) == 1 else rel_path.parts[0]


def _resolve_relative_import(rel_path: Path, level: int, module: str | None) -> str | None:
    """Resolve a relative Python import inside ``src/algebrax`` to its top-level submodule."""
    pkg_parts = list(rel_path.parts[:-1])
    up = level - 1
    if up > len(pkg_parts):
        return None
    base_parts = pkg_parts[: len(pkg_parts) - up] if up > 0 else list(pkg_parts)
    if module:
        base_parts.extend(module.split("."))
    return base_parts[0] if base_parts else None


def _is_protocol_base(base: ast.expr) -> bool:
    if isinstance(base, ast.Name):
        return base.id == "Protocol"
    if isinstance(base, ast.Attribute):
        return base.attr == "Protocol"
    if isinstance(base, ast.Subscript):
        return _is_protocol_base(base.value)
    return False


def _is_type_checking_guard(test: ast.expr) -> bool:
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    if isinstance(test, ast.Attribute):
        return test.attr == "TYPE_CHECKING"
    return False


def _extract_import_from(
    node: ast.ImportFrom,
    rel_path: Path,
    in_tc: bool,
) -> list[tuple[str, bool]]:
    hits: list[tuple[str, bool]] = []
    if node.level == 0 and node.module:
        if node.module == "algebrax":
            hits.extend((alias.name, in_tc) for alias in node.names)
        elif node.module.startswith("algebrax."):
            parts = node.module.split(".")
            if len(parts) >= 2:
                hits.append((parts[1], in_tc))
    elif node.level >= 1:
        resolved = _resolve_relative_import(rel_path, node.level, node.module)
        if resolved is not None:
            hits.append((resolved, in_tc))
        elif node.module is None:
            for alias in node.names:
                resolved_alias = _resolve_relative_import(rel_path, node.level, alias.name)
                if resolved_alias is not None:
                    hits.append((resolved_alias, in_tc))
    return hits


def _extract_imports(tree: ast.Module, rel_path: Path) -> list[tuple[str, bool]]:
    """Return ``(top_algebrax_module, is_type_checking)`` pairs imported in ``tree``."""
    results: list[tuple[str, bool]] = []

    def visit(node: ast.AST, in_tc: bool) -> None:
        if isinstance(node, ast.If) and _is_type_checking_guard(node.test):
            for child in node.body:
                visit(child, True)
            for child in node.orelse:
                visit(child, in_tc)
            return

        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("algebrax."):
                    parts = alias.name.split(".")
                    if len(parts) >= 2:
                        results.append((parts[1], in_tc))
        elif isinstance(node, ast.ImportFrom):
            results.extend(_extract_import_from(node, rel_path, in_tc))

        for child in ast.iter_child_nodes(node):
            visit(child, in_tc)

    visit(tree, False)
    return results


def _record_ast_symbols(tree: ast.Module, cstats: ContinentStats) -> None:
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            if node.name.startswith("Law"):
                cstats.law_mixins += 1
            elif any(_is_protocol_base(b) for b in node.bases):
                cstats.protocols += 1
            else:
                cstats.concrete_classes += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            cstats.functions += 1


def _scan_source_files(
    oracle: dict[str, Any],
) -> tuple[dict[str, ContinentStats], dict[str, list[str]], dict[tuple[str, str], dict[str, Any]]]:
    mod_to_continent = _build_module_to_continent_map(oracle)
    stats_by_continent = {c["id"]: ContinentStats(c["id"]) for c in oracle["continents"]}
    unmapped_modules: dict[str, list[str]] = defaultdict(list)
    directed_edges: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"runtime_refs": 0, "type_checking_refs": 0, "files": set()}
    )

    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        if "__pycache__" in py_file.parts or ".agents" in py_file.parts:
            continue
        rel_path = py_file.relative_to(SRC_ROOT)
        top_mod = _top_module_from_relpath(rel_path)
        src_cid = mod_to_continent.get(top_mod)
        if src_cid is None:
            unmapped_modules[top_mod].append(rel_path.as_posix())
            continue

        source_text = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source_text, filename=str(py_file))
        cstats = stats_by_continent[src_cid]
        cstats.files.append(rel_path.as_posix())
        cstats.loc += sum(1 for line in source_text.splitlines() if line.strip())
        _record_ast_symbols(tree, cstats)

        for imported_mod, is_tc in _extract_imports(tree, rel_path):
            dst_cid = mod_to_continent.get(imported_mod)
            if dst_cid is None or dst_cid == src_cid:
                continue
            edge = directed_edges[(src_cid, dst_cid)]
            edge["type_checking_refs" if is_tc else "runtime_refs"] += 1
            edge["files"].add(rel_path.as_posix())

    return stats_by_continent, unmapped_modules, directed_edges


def _classify_directed_bridges(
    oracle: dict[str, Any],
    directed_edges: dict[tuple[str, str], dict[str, Any]],
) -> tuple[
    dict[tuple[str, str], dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """Perform directed Oracle Δ Code classification (v1.1).

    Distinguishes four exact categories:
    1. ``verified_bridges`` — code satisfies normative directed (or symmetric) Oracle bridge.
    2. ``missing_oracle_bridges`` — normative bridge absent in code (Roadmap Radar).
    3. ``layering_inversions`` — code imports opposite a non-symmetric normative bridge.
    4. ``unexpected_code_couplings`` — cross-continent leak absent from Oracle in either direction.
    """
    oracle_directed: dict[tuple[str, str], dict[str, Any]] = {}
    for bridge in oracle["oracle_bridges"]:
        oracle_directed[(bridge["source"], bridge["target"])] = bridge

    verified_bridges: list[dict[str, Any]] = []
    missing_oracle_bridges: list[dict[str, Any]] = []

    for bridge in oracle["oracle_bridges"]:
        s, t = bridge["source"], bridge["target"]
        sym = bool(bridge.get("symmetric", False))
        fwd = directed_edges.get((s, t))
        rev = directed_edges.get((t, s))
        fwd_total = (fwd["runtime_refs"] + fwd["type_checking_refs"]) if fwd else 0
        rev_total = (rev["runtime_refs"] + rev["type_checking_refs"]) if rev else 0

        if fwd_total > 0 or (sym and rev_total > 0):
            verified_bridges.append(
                {
                    "source": s,
                    "target": t,
                    "kind": bridge["kind"],
                    "symmetric": sym,
                    "label": bridge["label"],
                    "forward_refs": fwd_total,
                    "reverse_refs": rev_total,
                    "forward_files": sorted(fwd["files"]) if fwd else [],
                    "reverse_files": sorted(rev["files"]) if rev else [],
                }
            )
        else:
            missing_oracle_bridges.append(
                {
                    "source": s,
                    "target": t,
                    "kind": bridge["kind"],
                    "symmetric": sym,
                    "label": bridge["label"],
                }
            )

    layering_inversions: list[dict[str, Any]] = []
    unexpected_code_couplings: list[dict[str, Any]] = []

    for (s, t), meta in sorted(directed_edges.items()):
        if (s, t) in oracle_directed:
            continue
        rev_bridge = oracle_directed.get((t, s))
        if rev_bridge is not None:
            if rev_bridge.get("symmetric", False):
                continue
            layering_inversions.append(
                {
                    "source": s,
                    "target": t,
                    "runtime_refs": meta["runtime_refs"],
                    "type_checking_refs": meta["type_checking_refs"],
                    "total_refs": meta["runtime_refs"] + meta["type_checking_refs"],
                    "files": sorted(meta["files"]),
                    "normative_direction": f"{t} -> {s}",
                    "normative_label": rev_bridge["label"],
                }
            )
        else:
            unexpected_code_couplings.append(
                {
                    "source": s,
                    "target": t,
                    "runtime_refs": meta["runtime_refs"],
                    "type_checking_refs": meta["type_checking_refs"],
                    "total_refs": meta["runtime_refs"] + meta["type_checking_refs"],
                    "files": sorted(meta["files"]),
                }
            )

    return (
        oracle_directed,
        verified_bridges,
        missing_oracle_bridges,
        layering_inversions,
        unexpected_code_couplings,
    )


def audit_codebase(oracle: dict[str, Any]) -> dict[str, Any]:
    """Scan ``src/algebrax`` and compute the directed Oracle Δ Code report."""
    stats_by_continent, unmapped_modules, directed_edges = _scan_source_files(oracle)

    continent_reports: list[dict[str, Any]] = []
    state_counts: dict[str, int] = defaultdict(int)
    for c in oracle["continents"]:
        cid = c["id"]
        cstats = stats_by_continent[cid]
        target_status = c["target_status"]
        if len(cstats.files) == 0:
            empirical_state = "unimplemented"
        elif target_status.startswith("planned"):
            empirical_state = "protocol_shell"
        elif target_status == "partial":
            empirical_state = "partial"
        else:
            empirical_state = "implemented"

        state_counts[empirical_state] += 1
        continent_reports.append(
            {
                "id": cid,
                "name": c["name"],
                "msc2020": c["msc2020"],
                "tier": c["tier"],
                "color": c["color"],
                "atlas_pos": c["atlas_pos"],
                "target_status": target_status,
                "empirical_state": empirical_state,
                "stats": cstats.to_dict(),
            }
        )

    oracle_directed, verified, missing, inversions, unexpected = _classify_directed_bridges(
        oracle, directed_edges
    )

    def _edge_status(s: str, t: str) -> str:
        if (s, t) in oracle_directed:
            return "verified"
        rev = oracle_directed.get((t, s))
        if rev is not None:
            return "verified_symmetric" if rev.get("symmetric", False) else "layering_inversion"
        return "unexpected_leak"

    serializable_directed = [
        {
            "source": s,
            "target": t,
            "runtime_refs": meta["runtime_refs"],
            "type_checking_refs": meta["type_checking_refs"],
            "total_refs": meta["runtime_refs"] + meta["type_checking_refs"],
            "files": sorted(meta["files"]),
            "status": _edge_status(s, t),
        }
        for (s, t), meta in sorted(directed_edges.items())
    ]

    return {
        "schema_version": oracle["schema_version"],
        "oracle_title": oracle["title"],
        "summary": {
            "total_continents": len(continent_reports),
            "continent_states": dict(sorted(state_counts.items())),
            "total_oracle_bridges": len(oracle["oracle_bridges"]),
            "verified_bridges": len(verified),
            "missing_oracle_bridges": len(missing),
            "layering_inversions": len(inversions),
            "unexpected_code_couplings": len(unexpected),
            "total_directed_code_edges": len(serializable_directed),
            "total_mapped_files": sum(len(s.files) for s in stats_by_continent.values()),
            "total_mapped_loc": sum(s.loc for s in stats_by_continent.values()),
            "unmapped_infra_modules": {k: sorted(v) for k, v in sorted(unmapped_modules.items())},
        },
        "continents": continent_reports,
        "verified_bridges": verified,
        "missing_oracle_bridges": missing,
        "layering_inversions": inversions,
        "unexpected_code_couplings": unexpected,
        "directed_code_edges": serializable_directed,
    }


def _curved_path(x1: float, y1: float, x2: float, y2: float, bend: float = 0.16) -> str:
    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    dx, dy = x2 - x1, y2 - y1
    cx = mx - dy * bend
    cy = my + dx * bend
    return f"M {x1:.1f} {y1:.1f} Q {cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"


def _island_polygon(cx: float, cy: float, rx: float, ry: float, seed: int) -> str:
    """Generate a smooth deterministic organic landmass contour."""
    pts: list[tuple[float, float]] = []
    n = 16
    for i in range(n):
        angle = 2.0 * math.pi * i / n
        wobble = 1.0 + 0.08 * math.sin(3 * angle + seed) + 0.05 * math.cos(5 * angle - seed * 1.7)
        pts.append((cx + rx * wobble * math.cos(angle), cy + ry * wobble * math.sin(angle)))

    d_parts: list[str] = []
    for i in range(n):
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        mid_x = (p_curr[0] + p_next[0]) / 2.0
        mid_y = (p_curr[1] + p_next[1]) / 2.0
        if i == 0:
            p_prev = pts[-1]
            start_x = (p_prev[0] + p_curr[0]) / 2.0
            start_y = (p_prev[1] + p_curr[1]) / 2.0
            d_parts.append(f"M {start_x:.1f} {start_y:.1f}")
        d_parts.append(f"Q {p_curr[0]:.1f} {p_curr[1]:.1f} {mid_x:.1f} {mid_y:.1f}")
    d_parts.append("Z")
    return " ".join(d_parts)


def _svg_text(
    x: float,
    y: float,
    content: str,
    *,
    fill: str = "#f8fafc",
    size: float = 11.5,
    font: str = FONT_SANS,
    weight: str | None = None,
    anchor: str | None = None,
    extra: str = "",
) -> str:
    attrs = [
        f'x="{x:.1f}"',
        f'y="{y:.1f}"',
        f'fill="{fill}"',
        f'font-family="{font}"',
        f'font-size="{size}"',
    ]
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if extra:
        attrs.append(extra)
    return f"<text {' '.join(attrs)}>{escape(content)}</text>"


def render_continent_atlas_svg(diff: dict[str, Any]) -> str:
    """Render Paradigm 1: Dark Cartographic Continent Atlas with Directed Oracle Δ Code overlay."""
    width, height = 1140, 700
    c_map = {c["id"]: c for c in diff["continents"]}

    def pos(cid: str) -> tuple[float, float]:
        ox, oy = c_map[cid]["atlas_pos"]
        return (60.0 + ox * 1.12, 65.0 + oy * 1.02)

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
        f' width="{width}" height="{height}">',
        "  <defs>",
        '    <radialGradient id="ocean" cx="50%" cy="48%" r="65%">',
        '      <stop offset="0%" stop-color="#132038"/>',
        '      <stop offset="100%" stop-color="#090f1d"/>',
        "    </radialGradient>",
        '    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">',
        '      <feGaussianBlur stdDeviation="4" result="blur"/>',
        '      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "    </filter>",
        '    <marker id="arrow-verified" viewBox="0 0 10 10" refX="8" refY="5"'
        ' markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#7dd3fc" fill-opacity="0.82"/>',
        "    </marker>",
        '    <marker id="arrow-inversion" viewBox="0 0 10 10" refX="8" refY="5"'
        ' markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#e879f9"/>',
        "    </marker>",
        '    <marker id="arrow-anomaly" viewBox="0 0 10 10" refX="8" refY="5"'
        ' markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#fb7185"/>',
        "    </marker>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" fill="url(#ocean)"/>',
        '  <g stroke="#1e293b" stroke-width="0.8" stroke-dasharray="3 6">',
    ]
    for gx in range(80, width - 40, 120):
        lines.append(f'    <line x1="{gx}" y1="78" x2="{gx}" y2="625"/>')
    for gy in range(110, 625, 95):
        lines.append(f'    <line x1="40" y1="{gy}" x2="{width - 40}" y2="{gy}"/>')
    lines.append("  </g>")

    lines.append(
        "  "
        + _svg_text(
            42,
            40,
            "AlgebraX Cartographic Atlas — Directed Oracle Δ Code (v1.1)",
            size=22,
            weight="700",
        )
    )
    lines.append(
        "  "
        + _svg_text(
            42,
            62,
            "Normative MSC2020 / Mathlib Oracle diffed against directed AST imports in"
            " src/algebrax/ (click any continent in Overworld HTML)",
            fill="#94a3b8",
            size=12.5,
        )
    )

    lines.append('  <g id="missing-oracle-bridges" fill="none">')
    for idx, b in enumerate(diff["missing_oracle_bridges"]):
        x1, y1 = pos(b["source"])
        x2, y2 = pos(b["target"])
        path = _curved_path(x1, y1, x2, y2, 0.14 if idx % 2 == 0 else -0.14)
        lines.append(
            f'    <path d="{path}" stroke="#fbbf24" stroke-opacity="0.46"'
            ' stroke-width="1.5" stroke-dasharray="5 5"/>'
        )
    lines.append("  </g>")

    lines.append('  <g id="verified-bridges" fill="none">')
    for idx, b in enumerate(diff["verified_bridges"]):
        x1, y1 = pos(b["source"])
        x2, y2 = pos(b["target"])
        path = _curved_path(x1, y1, x2, y2, 0.11 if idx % 2 == 0 else -0.11)
        stroke_w = min(3.2, 1.45 + 0.24 * math.log1p(b["forward_refs"]))
        lines.append(
            f'    <path d="{path}" stroke="#38bdf8" stroke-opacity="0.58"'
            f' stroke-width="{stroke_w:.2f}" marker-end="url(#arrow-verified)"/>'
        )
    lines.append("  </g>")

    lines.append('  <g id="layering-inversions" fill="none">')
    for idx, inv in enumerate(diff["layering_inversions"]):
        x1, y1 = pos(inv["source"])
        x2, y2 = pos(inv["target"])
        path = _curved_path(x1, y1, x2, y2, 0.24 if idx % 2 == 0 else -0.24)
        lines.append(
            f'    <path d="{path}" stroke="#e879f9" stroke-opacity="0.88"'
            ' stroke-width="2.1" stroke-dasharray="6 3" marker-end="url(#arrow-inversion)"/>'
        )
    lines.append("  </g>")

    lines.append('  <g id="unexpected-couplings" fill="none">')
    for idx, u in enumerate(diff["unexpected_code_couplings"]):
        x1, y1 = pos(u["source"])
        x2, y2 = pos(u["target"])
        path = _curved_path(x1, y1, x2, y2, 0.26 if idx % 2 == 0 else -0.26)
        lines.append(
            f'    <path d="{path}" stroke="#fb7185" stroke-opacity="0.94"'
            ' stroke-width="2.4" stroke-dasharray="2 4" marker-end="url(#arrow-anomaly)"/>'
        )
    lines.append("  </g>")

    state_style = {
        "implemented": ("0.24", "2.4", ""),
        "partial": ("0.17", "2.0", "8 4"),
        "protocol_shell": ("0.11", "2.0", "3 4"),
        "unimplemented": ("0.06", "1.8", "2 5"),
    }
    state_badge = {
        "implemented": ("#10b981", "LIVE"),
        "partial": ("#38bdf8", "PARTIAL"),
        "protocol_shell": ("#f59e0b", "SHELL"),
        "unimplemented": ("#94a3b8", "PLANNED"),
    }

    lines.append('  <g id="continents">')
    for idx, c in enumerate(diff["continents"]):
        cx, cy = pos(c["id"])
        loc = c["stats"]["loc"]
        scale = 1.0 if loc == 0 else min(1.32, 0.88 + 0.06 * math.log10(max(loc, 10)))
        rx, ry = 74.0 * scale, 44.0 * scale
        fill_op, sw, dash = state_style[c["empirical_state"]]
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        island_d = _island_polygon(cx, cy, rx, ry, idx + 1)

        badge_color, badge_label = state_badge[c["empirical_state"]]
        msc = " · ".join(c["msc2020"][:2])
        stats_line = (
            f"{loc:,} LOC · {c['stats']['concrete_classes']} cls" if loc > 0 else "0 LOC (Roadmap)"
        )
        name_parts = c["name"].split(" & ")
        line1, line2 = (name_parts[0], f"& {name_parts[1]}") if len(name_parts) == 2 else (c["name"], "")

        lines.append(f'    <g data-continent-id="{c["id"]}">')
        lines.append(
            f'      <path d="{island_d}" fill="{c["color"]}" fill-opacity="{fill_op}"'
            f' stroke="{c["color"]}" stroke-width="{sw}"{dash_attr} filter="url(#glow)"/>'
        )
        lines.append(
            f'      <rect x="{cx - 32:.1f}" y="{cy - ry - 11:.1f}" width="64" height="16"'
            f' rx="8" fill="#0f172a" stroke="{badge_color}" stroke-width="1.1"/>'
        )
        lines.append(
            "      "
            + _svg_text(
                cx,
                cy - ry + 0.5,
                badge_label,
                fill=badge_color,
                size=8.5,
                weight="700",
                anchor="middle",
                extra='letter-spacing="0.6"',
            )
        )
        lines.append("      " + _svg_text(cx, cy - 9, line1, size=11.5, weight="700", anchor="middle"))
        if line2:
            lines.append(
                "      " + _svg_text(cx, cy + 6, line2, fill="#e2e8f0", size=10.8, weight="600", anchor="middle")
            )
        lines.append(
            "      "
            + _svg_text(cx, cy + 21, f"MSC {msc}", fill="#94a3b8", size=9.2, font=FONT_MONO, anchor="middle")
        )
        lines.append(
            "      "
            + _svg_text(cx, cy + 34, stats_line, fill="#cbd5e1", size=9.0, font=FONT_MONO, anchor="middle")
        )
        lines.append("    </g>")
    lines.append("  </g>")

    s = diff["summary"]
    lines.extend(
        [
            '  <rect x="36" y="636" width="1068" height="46" rx="10" fill="#0f172a"'
            ' fill-opacity="0.92" stroke="#334155" stroke-width="1"/>',
            '  <line x1="52" y1="659" x2="80" y2="659" stroke="#38bdf8" stroke-width="2.4"/>',
            "  "
            + _svg_text(
                88,
                663,
                f"Verified ({s['verified_bridges']}/{s['total_oracle_bridges']})",
                fill="#e2e8f0",
                size=11,
            ),
            '  <line x1="226" y1="659" x2="254" y2="659" stroke="#fbbf24"'
            ' stroke-width="1.8" stroke-dasharray="5 4"/>',
            "  " + _svg_text(262, 663, f"Missing Radar ({s['missing_oracle_bridges']})", fill="#fde68a", size=11),
            '  <line x1="406" y1="659" x2="434" y2="659" stroke="#e879f9"'
            ' stroke-width="2.1" stroke-dasharray="6 3"/>',
            "  "
            + _svg_text(
                442,
                663,
                f"Layering Inversions ({s['layering_inversions']})",
                fill="#f5d0fe",
                size=11,
            ),
            '  <line x1="628" y1="659" x2="656" y2="659" stroke="#fb7185"'
            ' stroke-width="2.3" stroke-dasharray="2 4"/>',
            "  "
            + _svg_text(
                664,
                663,
                f"Cross-Continent Leaks ({s['unexpected_code_couplings']})",
                fill="#fda4af",
                size=11,
            ),
            "  "
            + _svg_text(
                1086,
                663,
                f"{s['total_mapped_files']} files · {s['total_mapped_loc']:,} LOC",
                fill="#94a3b8",
                size=10.5,
                font=FONT_MONO,
                anchor="end",
            ),
            "</svg>",
        ]
    )
    return "\n".join(lines) + "\n"


def _octilinear_path(points: list[tuple[float, float]]) -> str:
    """Connect stations using Harry Beck octilinear (0/45/90-degree) segments."""
    if not points:
        return ""
    parts = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for (x1, y1), (x2, y2) in itertools.pairwise(points):
        dx, dy = x2 - x1, y2 - y1
        adx, ady = abs(dx), abs(dy)
        if adx < 1e-3 or ady < 1e-3 or abs(adx - ady) < 1e-3:
            parts.append(f"L {x2:.1f} {y2:.1f}")
        elif adx > ady:
            mid_x = x2 - math.copysign(ady, dx)
            parts.append(f"L {mid_x:.1f} {y1:.1f}")
            parts.append(f"L {x2:.1f} {y2:.1f}")
        else:
            mid_y = y2 - math.copysign(adx, dy)
            parts.append(f"L {x1:.1f} {mid_y:.1f}")
            parts.append(f"L {x2:.1f} {y2:.1f}")
    return " ".join(parts)


def render_subway_transit_svg(oracle: dict[str, Any], diff: dict[str, Any]) -> str:
    """Render Paradigm 2: Harry Beck Octilinear Transit Map of the 5 Computational Engines."""
    width, height = 1140, 660
    c_map = {c["id"]: c for c in diff["continents"]}

    station_coords: dict[str, tuple[float, float]] = {
        "order": (170, 150),
        "variety": (390, 130),
        "differential": (620, 130),
        "symmetry": (840, 160),
        "algebra_base": (390, 290),
        "core": (590, 310),
        "rep": (840, 310),
        "semiring": (150, 370),
        "topology": (690, 450),
        "harmonic": (960, 430),
        "probability": (290, 500),
        "category": (500, 530),
    }

    station_lines: dict[str, list[str]] = defaultdict(list)
    for tline in oracle["transit_lines"]:
        for st in tline["stations"]:
            station_lines[st].append(tline["id"])

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
        f' width="{width}" height="{height}">',
        f'  <rect width="{width}" height="{height}" fill="#0b1120"/>',
        "  "
        + _svg_text(
            40,
            40,
            "AlgebraX Schematic Transit Map — 5 Orthogonal Engine Lines",
            size=22,
            weight="700",
        ),
        "  "
        + _svg_text(
            40,
            62,
            "Harry Beck octilinear topology showing computational pipelines &"
            " Grand Central algebraic interchanges",
            fill="#94a3b8",
            size=12.5,
        ),
        '  <g id="transit-lines" fill="none" stroke-linecap="round" stroke-linejoin="round">',
    ]

    offsets = [-8, -4, 0, 4, 8]
    for idx, tline in enumerate(oracle["transit_lines"]):
        off = offsets[idx % len(offsets)]
        pts = [(station_coords[st][0] + off, station_coords[st][1] + off) for st in tline["stations"]]
        d = _octilinear_path(pts)
        lines.append(f'    <path d="{d}" stroke="#0b1120" stroke-width="10.5" stroke-opacity="0.85"/>')
        lines.append(f'    <path d="{d}" stroke="{tline["color"]}" stroke-width="6.0" stroke-opacity="0.92"/>')
    lines.append("  </g>")

    status_ring = {
        "implemented": "#10b981",
        "partial": "#38bdf8",
        "protocol_shell": "#f59e0b",
        "unimplemented": "#64748b",
    }
    label_offsets: dict[str, tuple[float, float, str]] = {
        "order": (0, -24, "middle"),
        "variety": (0, -24, "middle"),
        "differential": (0, -24, "middle"),
        "symmetry": (0, -24, "middle"),
        "algebra_base": (-24, -18, "end"),
        "core": (18, -22, "start"),
        "rep": (24, -14, "start"),
        "semiring": (0, 32, "middle"),
        "topology": (24, 24, "start"),
        "harmonic": (0, 34, "middle"),
        "probability": (-18, 30, "middle"),
        "category": (0, 34, "middle"),
    }

    lines.append('  <g id="stations">')
    for cid, (sx, sy) in station_coords.items():
        c = c_map[cid]
        n_lines = len(station_lines[cid])
        ring_color = status_ring[c["empirical_state"]]
        is_hub = n_lines >= 3

        lines.append(f'    <g data-continent-id="{cid}">')
        if is_hub:
            lines.append(
                f'      <rect x="{sx - 18:.1f}" y="{sy - 11:.1f}" width="36" height="22"'
                ' rx="11" fill="#f8fafc" stroke="#0f172a" stroke-width="3.5"/>'
            )
            lines.append(f'      <circle cx="{sx:.1f}" cy="{sy:.1f}" r="5.5" fill="{ring_color}"/>')
        else:
            lines.append(
                f'      <circle cx="{sx:.1f}" cy="{sy:.1f}" r="9.5"'
                ' fill="#f8fafc" stroke="#0f172a" stroke-width="3"/>'
            )
            lines.append(f'      <circle cx="{sx:.1f}" cy="{sy:.1f}" r="4.5" fill="{ring_color}"/>')

        dx, dy, anchor = label_offsets[cid]
        hub_tag = f" ★ ({n_lines} lines)" if is_hub else ""
        lines.append(
            "      " + _svg_text(sx + dx, sy + dy, c["name"], size=12, weight="700", anchor=anchor)
        )
        lines.append(
            "      "
            + _svg_text(
                sx + dx,
                sy + dy + 14,
                f"{c['empirical_state'].upper()}{hub_tag}",
                fill="#94a3b8",
                size=9.5,
                font=FONT_MONO,
                anchor=anchor,
            )
        )
        lines.append("    </g>")
    lines.append("  </g>")

    lines.append(
        '  <rect x="36" y="578" width="1068" height="62" rx="10"'
        ' fill="#111827" stroke="#334155" stroke-width="1"/>'
    )
    for idx, tline in enumerate(oracle["transit_lines"]):
        row, col = divmod(idx, 3)
        x = 54 + col * 355
        y = 600 + row * 24
        lines.append(
            f'  <line x1="{x}" y1="{y}" x2="{x + 28}" y2="{y}"'
            f' stroke="{tline["color"]}" stroke-width="5" stroke-linecap="round"/>'
        )
        lines.append("  " + _svg_text(x + 36, y + 4, tline["name"], fill="#e2e8f0"))
    lines.append(
        "  "
        + _svg_text(
            1084,
            628,
            "White pills = Grand Central Hubs (3+ lines)",
            fill="#94a3b8",
            size=10.5,
            font=FONT_MONO,
            anchor="end",
        )
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _matrix_cell_svg(
    rx: float,
    ry: float,
    cell: int,
    *,
    cell_kind: str,
    refs: int,
) -> list[str]:
    cx, cy = rx + cell / 2.0, ry + cell * 0.63
    w = cell - 4
    if cell_kind == "verified":
        return [
            f'  <rect x="{rx + 2}" y="{ry + 2}" width="{w}" height="{w}" rx="5"'
            ' fill="#0ea5e9" fill-opacity="0.38" stroke="#38bdf8" stroke-width="1.3"/>',
            "  " + _svg_text(cx, cy, str(refs), fill="#f0f9ff", size=11, font=FONT_MONO, weight="700", anchor="middle"),
        ]
    if cell_kind == "missing":
        return [
            f'  <rect x="{rx + 2}" y="{ry + 2}" width="{w}" height="{w}" rx="5"'
            ' fill="#78350f" fill-opacity="0.22" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="3 3"/>',
            "  " + _svg_text(cx, cy, "○", fill="#fde68a", size=11, font=FONT_MONO, anchor="middle"),
        ]
    if cell_kind == "layering_inversion":
        return [
            f'  <rect x="{rx + 2}" y="{ry + 2}" width="{w}" height="{w}" rx="5"'
            ' fill="#86198f" fill-opacity="0.45" stroke="#e879f9" stroke-width="1.5"/>',
            "  "
            + _svg_text(cx, cy, f"↺{refs}", fill="#fdf4ff", size=10.5, font=FONT_MONO, weight="700", anchor="middle"),
        ]
    if cell_kind == "unexpected_leak":
        return [
            f'  <rect x="{rx + 2}" y="{ry + 2}" width="{w}" height="{w}" rx="5"'
            ' fill="#be123c" fill-opacity="0.48" stroke="#fb7185" stroke-width="1.6"/>',
            "  "
            + _svg_text(cx, cy, f"!{refs}", fill="#fff1f2", size=11, font=FONT_MONO, weight="700", anchor="middle"),
        ]
    return [
        f'  <rect x="{rx + 2}" y="{ry + 2}" width="{w}" height="{w}" rx="4"'
        ' fill="#111827" stroke="#1e293b" stroke-width="0.8"/>'
    ]


def render_differential_matrix_svg(oracle: dict[str, Any], diff: dict[str, Any]) -> str:
    """Render Paradigm 3: Zero-crossing 12x12 Directed Oracle Δ Code Matrix (v1.1)."""
    continents = diff["continents"]
    n = len(continents)
    cids = [c["id"] for c in continents]

    oracle_directed = {(b["source"], b["target"]): b for b in oracle["oracle_bridges"]}
    directed_map = {(e["source"], e["target"]): e for e in diff["directed_code_edges"]}

    left_margin, top_margin, cell = 235, 195, 44
    width = left_margin + n * cell + 50
    height = top_margin + n * cell + 95

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
        f' width="{width}" height="{height}">',
        f'  <rect width="{width}" height="{height}" fill="#0b1120"/>',
        "  "
        + _svg_text(32, 38, "Directed Oracle Δ Code — 12×12 Coupling Matrix (v1.1)", size=20, weight="700"),
        "  "
        + _svg_text(
            32,
            59,
            "Zero-crossing directed audit: Row continent imports Column continent"
            " (separating Verified, Missing Radar, Layering Inversions & Leaks)",
            fill="#94a3b8",
            size=11.5,
        ),
    ]

    for j, c in enumerate(continents):
        cx = left_margin + j * cell + cell / 2.0
        cy = top_margin - 10
        lines.append(
            "  "
            + _svg_text(
                cx,
                cy,
                c["name"],
                fill="#e2e8f0",
                size=11,
                weight="600",
                extra=f'transform="rotate(-42 {cx:.1f} {cy:.1f})"',
            )
        )

    for i, rc in enumerate(continents):
        ry = top_margin + i * cell
        lines.append(f'  <g data-continent-id="{rc["id"]}">')
        lines.append(
            "    "
            + _svg_text(
                left_margin - 12,
                ry + cell * 0.62,
                rc["name"],
                fill="#e2e8f0",
                size=11,
                weight="600",
                anchor="end",
            )
        )
        for j in range(n):
            rx = left_margin + j * cell
            if i == j:
                fcount = rc["stats"]["files_count"]
                lines.append(
                    f'    <rect x="{rx + 2}" y="{ry + 2}" width="{cell - 4}" height="{cell - 4}" rx="5"'
                    f' fill="{rc["color"]}" fill-opacity="0.22" stroke="{rc["color"]}"'
                    ' stroke-opacity="0.55" stroke-width="1"/>'
                )
                lines.append(
                    "    "
                    + _svg_text(
                        rx + cell / 2.0,
                        ry + cell * 0.62,
                        f"{fcount}f",
                        fill="#cbd5e1",
                        size=10,
                        font=FONT_MONO,
                        anchor="middle",
                    )
                )
            else:
                s_id, t_id = cids[i], cids[j]
                edge = directed_map.get((s_id, t_id))
                if edge is not None:
                    kind = "verified" if edge["status"].startswith("verified") else edge["status"]
                    refs = edge["total_refs"]
                elif (s_id, t_id) in oracle_directed:
                    kind, refs = "missing", 0
                else:
                    kind, refs = "empty", 0
                lines.extend(_matrix_cell_svg(rx, ry, cell, cell_kind=kind, refs=refs))
        lines.append("  </g>")

    ly = top_margin + n * cell + 28
    s = diff["summary"]
    lines.extend(
        [
            f'  <rect x="32" y="{ly}" width="{width - 64}" height="46" rx="8"'
            ' fill="#111827" stroke="#334155" stroke-width="1"/>',
            f'  <rect x="46" y="{ly + 14}" width="16" height="16" rx="3"'
            ' fill="#0ea5e9" fill-opacity="0.38" stroke="#38bdf8"/>',
            "  " + _svg_text(68, ly + 26, f"Verified ({s['verified_bridges']})", fill="#e2e8f0", size=10.5),
            f'  <rect x="172" y="{ly + 14}" width="16" height="16" rx="3"'
            ' fill="#78350f" fill-opacity="0.22" stroke="#fbbf24" stroke-dasharray="3 2"/>',
            "  " + _svg_text(194, ly + 26, f"Missing ({s['missing_oracle_bridges']})", fill="#fde68a", size=10.5),
            f'  <rect x="304" y="{ly + 14}" width="16" height="16" rx="3"'
            ' fill="#86198f" fill-opacity="0.45" stroke="#e879f9"/>',
            "  " + _svg_text(326, ly + 26, f"Inversions ({s['layering_inversions']})", fill="#f5d0fe", size=10.5),
            f'  <rect x="464" y="{ly + 14}" width="16" height="16" rx="3"'
            ' fill="#be123c" fill-opacity="0.48" stroke="#fb7185"/>',
            "  "
            + _svg_text(486, ly + 26, f"Leaks ({s['unexpected_code_couplings']})", fill="#fda4af", size=10.5),
            "  "
            + _svg_text(
                width - 44,
                ly + 26,
                "Diagonal = internal file count",
                fill="#94a3b8",
                size=10.0,
                font=FONT_MONO,
                anchor="end",
            ),
            "</svg>",
        ]
    )
    return "\n".join(lines) + "\n"


def render_noether_duality_mermaid(oracle: dict[str, Any]) -> str:
    """Render Paradigm 4: Zensical-ready Mermaid diagram of Noether Duality Pairs."""
    lines: list[str] = [
        "%% Auto-generated by EXP-0015 atlas_generator.py from math_oracle_ontology.json",
        "flowchart LR",
        '    subgraph Algebra["Algebraic / Syntactic Continent"]',
    ]
    for i, pair in enumerate(oracle["duality_pairs"], start=1):
        cls = "verified" if pair["status"] == "verified" else "planned"
        lines.append(f'        L{i}["{pair["left"]}"]:::{cls}')
    lines.append("    end")
    lines.append('    subgraph Geometry["Geometric / Spectral / Semantic Dual"]')
    for i, pair in enumerate(oracle["duality_pairs"], start=1):
        cls = "verified" if pair["status"] == "verified" else "planned"
        lines.append(f'        R{i}["{pair["right"]}"]:::{cls}')
    lines.append("    end")
    lines.append("")
    for i, pair in enumerate(oracle["duality_pairs"], start=1):
        arrow = "<-->" if pair["status"] == "verified" else "<-.->"
        lines.append(f'    L{i} {arrow}|"{pair["bridge"]}"| R{i}')

    lines.extend(
        [
            "",
            "    classDef verified fill:#0f2942,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;",
            "    classDef planned fill:#271e0c,stroke:#f59e0b,stroke-width:1.5px,stroke-dasharray: 5 5,color:#fde68a;",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    oracle = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
    diff = audit_codebase(oracle)

    DIFF_OUTPUT_PATH.write_text(json.dumps(diff, indent=2) + "\n", encoding="utf-8")
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)

    atlas_svg = render_continent_atlas_svg(diff)
    transit_svg = render_subway_transit_svg(oracle, diff)
    matrix_svg = render_differential_matrix_svg(oracle, diff)
    duality_mmd = render_noether_duality_mermaid(oracle)

    (DIAGRAMS_DIR / "continent_atlas.svg").write_text(atlas_svg, encoding="utf-8")
    (DIAGRAMS_DIR / "subway_transit_map.svg").write_text(transit_svg, encoding="utf-8")
    (DIAGRAMS_DIR / "oracle_vs_code_matrix.svg").write_text(matrix_svg, encoding="utf-8")
    (DIAGRAMS_DIR / "noether_duality_compass.mmd").write_text(duality_mmd, encoding="utf-8")

    OVERWORLD_HTML_PATH.write_text(
        render_overworld_html(
            oracle,
            diff,
            atlas_svg=atlas_svg,
            transit_svg=transit_svg,
            matrix_svg=matrix_svg,
        ),
        encoding="utf-8",
    )

    s = diff["summary"]
    print(f"EXP-0015 Directed Oracle Delta Code Audit Complete (schema v{diff['schema_version']})")
    print(f"  Continents: {s['total_continents']} ({s['continent_states']})")
    print(f"  Mapped files: {s['total_mapped_files']} ({s['total_mapped_loc']:,} LOC)")
    print(
        f"  Oracle bridges: {s['verified_bridges']} verified / {s['missing_oracle_bridges']} missing "
        f"(of {s['total_oracle_bridges']} total)"
    )
    print(f"  Layering inversions (Class-A reverse): {s['layering_inversions']}")
    print(f"  Cross-continent leaks (Class-A unmapped): {s['unexpected_code_couplings']}")
    print(f"  Interactive Overworld prototype: {OVERWORLD_HTML_PATH.name}")


if __name__ == "__main__":
    main()
