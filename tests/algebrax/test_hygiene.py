"""Fast CI architecture and codebase hygiene invariants."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import algebrax.analysis as analysis_mod
import algebrax.display as display_mod
import algebrax.matrix as matrix_mod
import algebrax.matrix.core as matrix_core_mod
import algebrax.verification as verification_mod

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / 'src' / 'algebrax'
GUIDE_DIR = REPO_ROOT / 'docs' / 'guide'
TESTS_DIR = REPO_ROOT / 'tests'
VERIFICATION_DOC = REPO_ROOT / 'docs' / 'verification.md'


def test_no_ep_references_in_src() -> None:
    """Assert zero internal EP-XXXX / EXP-XXXX proposal identifiers leak into production src/algebrax/."""
    pattern = re.compile(r'\b(?:EP|EXP)-\d{4}\b')
    offenders: list[str] = []
    for py_file in sorted(SRC_DIR.rglob('*.py')):
        text = py_file.read_text(encoding='utf-8')
        for lineno, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                rel = py_file.relative_to(REPO_ROOT)
                offenders.append(f'{rel}:{lineno}: {line.strip()}')
    assert not offenders, 'Found EP-XXXX references in src/:\n' + '\n'.join(offenders)


def test_no_ep_references_in_user_guide() -> None:
    """Assert zero internal EP-XXXX / EXP-XXXX identifiers leak into end-user docs/guide/."""
    pattern = re.compile(r'\b(?:EP|EXP)-\d{4}\b')
    offenders: list[str] = []
    for md_file in sorted(GUIDE_DIR.rglob('*.md')):
        text = md_file.read_text(encoding='utf-8')
        for lineno, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                rel = md_file.relative_to(REPO_ROOT)
                offenders.append(f'{rel}:{lineno}: {line.strip()}')
    assert not offenders, 'Found EP/EXP references in docs/guide/:\n' + '\n'.join(offenders)


def test_rep_has_zero_verification_imports() -> None:
    """Assert src/algebrax/rep/ has zero imports from algebrax.verification (strict layer direction)."""
    rep_dir = SRC_DIR / 'rep'
    offenders: list[str] = []
    for py_file in sorted(rep_dir.rglob('*.py')):
        tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == 'algebrax.verification' or alias.name.startswith('algebrax.verification.'):
                        offenders.append(f'{py_file.relative_to(REPO_ROOT)}:{node.lineno}: import {alias.name}')
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module
                and (node.module == 'algebrax.verification' or node.module.startswith('algebrax.verification.'))
            ):
                offenders.append(f'{py_file.relative_to(REPO_ROOT)}:{node.lineno}: from {node.module} import ...')
    assert not offenders, 'Found forbidden rep -> verification imports:\n' + '\n'.join(offenders)


def test_verification_doc_traceability_paths_resolve() -> None:
    """Assert 100% of *.py::test_* traceability links in docs/verification.md resolve to live test functions."""
    doc_text = VERIFICATION_DOC.read_text(encoding='utf-8')
    matches = re.findall(r'([a-zA-Z0-9_/]+\.py)::(test_[a-zA-Z0-9_]+)', doc_text)
    assert matches, 'Expected test traceability references in docs/verification.md'

    defined_funcs_cache: dict[Path, set[str]] = {}

    def _get_test_funcs(path: Path) -> set[str]:
        if path not in defined_funcs_cache:
            tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
            funcs: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                    funcs.add(node.name)
            defined_funcs_cache[path] = funcs
        return defined_funcs_cache[path]

    missing: list[str] = []
    for raw_file, func_name in sorted(set(matches)):
        # docs/verification.md cites both tests/verifications/ and tests/algebrax/ law tests
        candidates = [
            REPO_ROOT / raw_file,
            TESTS_DIR / 'verifications' / raw_file,
            TESTS_DIR / 'algebrax' / raw_file,
        ]
        resolved = next((p for p in candidates if p.is_file()), None)
        if resolved is None:
            missing.append(f'{raw_file}::{func_name} (file not found)')
            continue
        if func_name not in _get_test_funcs(resolved):
            missing.append(f'{raw_file}::{func_name} (function not found in {resolved.relative_to(REPO_ROOT)})')

    assert not missing, 'Unresolved verification traceability references:\n' + '\n'.join(missing)


def test_harmonic_never_imports_verification() -> None:
    """Assert src/algebrax/harmonic/ has zero imports from algebrax.verification (strict layer direction)."""
    harmonic_dir = SRC_DIR / 'harmonic'
    offenders: list[str] = []
    for py_file in sorted(harmonic_dir.rglob('*.py')):
        tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == 'algebrax.verification' or alias.name.startswith('algebrax.verification.'):
                        offenders.append(f'{py_file.relative_to(REPO_ROOT)}:{node.lineno}: import {alias.name}')
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module
                and (node.module == 'algebrax.verification' or node.module.startswith('algebrax.verification.'))
            ):
                offenders.append(f'{py_file.relative_to(REPO_ROOT)}:{node.lineno}: from {node.module} import ...')
    assert not offenders, 'Found forbidden harmonic -> verification imports:\n' + '\n'.join(offenders)


def test_public_exports_and_clean_cuts() -> None:
    """Assert public __all__ hygiene, matrix re-export parity, RichDisplayable, and clean-cut removals."""
    import algebrax as ax

    # No private leading-underscore helpers in analysis.__all__
    private_analysis = [name for name in analysis_mod.__all__ if name.startswith('_')]
    assert not private_analysis, f'Private names leaked in algebrax.analysis.__all__: {private_analysis}'

    # Matrix re-export parity
    expected_matrix_exports = {
        'block',
        'hstack',
        'vstack',
        'slice_matrix',
        'element_wise_binary_op',
        'cg_solve',
        'conjugate_transpose',
    }
    assert expected_matrix_exports.issubset(set(matrix_mod.__all__))
    assert expected_matrix_exports.issubset(set(matrix_core_mod.__all__))

    # Clean-cut removal of redundant verify_padic_ultrametric alias
    assert not hasattr(verification_mod, 'verify_padic_ultrametric')
    assert 'verify_padic_ultrametric' not in verification_mod.__all__

    # Clean-cut rename transforms -> harmonic and lorentz_boost -> clifford
    assert 'harmonic' in ax.__all__
    assert 'transforms' not in ax.__all__
    assert not hasattr(ax, 'transforms')
    assert 'lorentz_boost' in ax.clifford.__all__

    # RichDisplayable exported from algebrax.display
    assert 'RichDisplayable' in display_mod.__all__
