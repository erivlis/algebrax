#!/usr/bin/env python3
"""
EP Validation Script for Tur Enhancement Proposals.
Validates EP markdown files against frontmatter, metadata header, section requirements,
status state machine, and zensical.toml navigation registration.

Usage:
    uv run python .agents/skills/enhancement-proposals/scripts/validate_ep.py docs/proposals/EP-0000-process.md
    uv run python .agents/skills/enhancement-proposals/scripts/validate_ep.py --all
"""

import sys
import re
import argparse
from pathlib import Path
from typing import List, Dict, Tuple, Optional

VALID_STATUSES = {
    "draft", "review", "accepted", "rejected", "deferred",
    "withdrawn", "implemented", "final", "superseded", "active"
}

VALID_TYPES = {
    "Standards Track", "Process", "Informational"
}

REQUIRED_SECTIONS = [
    "Abstract",
    "Motivation",
    "Rationale",
    "Specification",
    "Backwards Compatibility",
    "Reference Implementation",
    "Change Log"
]

RECOMMENDED_SECTIONS = [
    "How to Teach This / Documentation Plan",
    "Rejected Ideas",
    "Open Questions"
]


def parse_frontmatter(content: str) -> Tuple[Optional[Dict[str, str]], str]:
    """Extract YAML frontmatter and remaining body text."""
    if not content.startswith("---"):
        return None, content
    
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content
    
    yaml_text = parts[1]
    body = parts[2]
    
    frontmatter = {}
    for line in yaml_text.strip().splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            frontmatter[k.strip().lower()] = v.strip().strip('"').strip("'")
            
    return frontmatter, body


def normalize_status(raw_status: str) -> str:
    """Extract primary status word, ignoring parenthetical details like (by EP-0120)."""
    clean = re.sub(r"\(.*?\)", "", raw_status).strip().lower()
    return clean


def strip_code_blocks(text: str) -> str:
    """Remove fenced code blocks (```...```) to avoid false matches inside templates/examples."""
    return re.sub(r"```[\s\S]*?```", "", text)


def parse_metadata_table(body: str) -> Dict[str, str]:
    """Parse the Markdown metadata table (e.g. | **Status** | Active |)."""
    clean_body = strip_code_blocks(body)
    table = {}
    table_pattern = re.compile(r"\|\s*\*\*([^\*]+)\*\*\s*\|\s*([^\|]+)\|")
    for match in table_pattern.finditer(clean_body):
        key = match.group(1).strip().lower()
        val = match.group(2).strip()
        if key not in table:
            table[key] = val
    return table


def parse_sections(body: str) -> List[str]:
    """Extract section titles (e.g. ## Abstract -> 'Abstract')."""
    clean_body = strip_code_blocks(body)
    heading_pattern = re.compile(r"^##\s+(.+)$", re.MULTILINE)
    return [match.group(1).strip() for match in heading_pattern.finditer(clean_body)]



def check_zensical_nav(ep_path: Path, repo_root: Path) -> bool:
    """Check if EP path is registered in zensical.toml nav list."""
    zensical = repo_root / "zensical.toml"
    if not zensical.exists():
        return True # Skip if no zensical.toml
    
    abs_ep = ep_path.resolve()
    abs_docs = (repo_root / "docs").resolve()
    try:
        rel_path = abs_ep.relative_to(abs_docs).as_posix()
    except ValueError:
        return True
    content = zensical.read_text(encoding="utf-8")
    return rel_path in content



def validate_ep(file_path: Path, repo_root: Path) -> List[str]:
    """Validate a single EP file. Returns list of error/warning strings."""
    errors = []
    
    if not file_path.exists():
        return [f"File not found: {file_path}"]
    
    content = file_path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(content)
    
    # 1. Frontmatter Checks
    if not frontmatter:
        errors.append("ERROR: Missing or malformed YAML frontmatter (--- header).")
    else:
        for field in ["title", "description", "icon", "status"]:
            if field not in frontmatter or not frontmatter[field]:
                errors.append(f"ERROR: Frontmatter missing required field: '{field}'")
        
        status = normalize_status(frontmatter.get("status", ""))
        if status and status not in VALID_STATUSES:
            errors.append(f"ERROR: Invalid frontmatter status '{status}'. Must be one of: {sorted(VALID_STATUSES)}")

    # 2. Metadata Table Checks
    table = parse_metadata_table(body)
    if not table:
        errors.append("ERROR: Missing metadata table (| Field | Value |).")
    else:
        if "status" in table:
            table_status = normalize_status(table["status"])
            if table_status not in VALID_STATUSES:
                errors.append(f"ERROR: Invalid metadata table status '{table['status']}'.")
            if frontmatter and "status" in frontmatter:
                fm_status = normalize_status(frontmatter["status"])
                if fm_status != table_status:
                    errors.append(f"WARN: Mismatch between frontmatter status '{fm_status}' and table status '{table_status}'.")

        
        if "type" in table:
            ep_type = table["type"]
            if ep_type not in VALID_TYPES:
                errors.append(f"WARN: Non-standard EP type '{ep_type}'. Recommended: {sorted(VALID_TYPES)}")

    # 3. Section Checks
    sections = parse_sections(body)
    sections_clean = [re.sub(r"\s*/\s*", "/", s).strip().lower() for s in sections]
    
    # Informational and Process EPs have tailored section requirements
    ep_type = table.get("type", "Standards Track")
    if ep_type == "Informational":
        required = ["Abstract", "Change Log"]
    elif ep_type == "Process":
        required = ["Abstract", "Motivation", "Rationale", "Specification", "Change Log"]
    else:
        required = REQUIRED_SECTIONS
    
    for req in required:
        req_clean = re.sub(r"\s*/\s*", "/", req).strip().lower()
        if not any(req_clean in s for s in sections_clean):
            errors.append(f"ERROR: Missing required section '## {req}'")

    if ep_type == "Standards Track":
        for rec in RECOMMENDED_SECTIONS:
            rec_clean = re.sub(r"\s*/\s*", "/", rec).strip().lower()
            if not any(rec_clean in s for s in sections_clean):
                errors.append(f"WARN: Missing recommended PEP section '## {rec}'")

    # 4. Navigation Check
    if not check_zensical_nav(file_path, repo_root):
        errors.append(f"WARN: Proposal file not found in zensical.toml nav section.")

    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate Tur Enhancement Proposal (EP) markdown files.")
    parser.add_argument("ep_files", nargs="*", help="Path to EP markdown file(s)")
    parser.add_argument("--all", action="store_true", help="Validate all EPs in docs/proposals/")
    
    args = parser.parse_args()
    
    repo_root = Path.cwd()
    proposals_dir = repo_root / "docs" / "proposals"
    
    files_to_validate: List[Path] = []
    
    if args.all:
        if proposals_dir.exists():
            files_to_validate = sorted(proposals_dir.glob("EP-*.md"))
        else:
            print(f"Directory not found: {proposals_dir}")
            sys.exit(1)
    elif args.ep_files:
        files_to_validate = [Path(p) for p in args.ep_files]
    else:
        parser.print_help()
        sys.exit(1)

    total_files = len(files_to_validate)
    failed_files = 0
    
    print(f"\n🔍 Validating {total_files} EP file(s)...\n")
    
    for ep_file in files_to_validate:
        results = validate_ep(ep_file, repo_root)
        
        has_errors = any(r.startswith("ERROR") for r in results)
        if has_errors:
            failed_files += 1
            print(f"❌ [FAIL] {ep_file.name}")
        elif results:
            print(f"⚠️  [WARN] {ep_file.name}")
        else:
            print(f"✅ [PASS] {ep_file.name}")
            
        for msg in results:
            print(f"   └── {msg}")
            
    print("\n" + "="*50)
    if failed_files > 0:
        print(f"❌ Validation failed for {failed_files}/{total_files} file(s).")
        sys.exit(1)
    else:
        print(f"✨ All {total_files} EP file(s) passed validation!")
        sys.exit(0)


if __name__ == "__main__":
    main()
