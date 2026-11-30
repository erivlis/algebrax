---
title: Contributing & Quality Gates
description: Contributor workflow for adding new algebraic structures, writing AMDS docstrings, syncing Jupytext recipes, and running AlgebraX quality gates.
icon: lucide/git-pull-request
---

# Contributing & Quality Gates

This guide covers the practical workflow for extending AlgebraX, maintaining Golden Source recipes, and passing every CI gate locally.

---

## 1. Environment Setup

AlgebraX uses [`uv`](https://github.com/astral-sh/uv) for dependency management and [`ruff`](https://github.com/astral-sh/ruff), `pyrefly`, `pytest`, and [`zensical`](https://zensical.org/) for verification and documentation.

```bash
# Sync runtime, dev, test, and docs dependency groups
uv sync --all-groups

# Install pre-commit hooks (auto-syncs Jupytext .py -> .ipynb recipes)
git config --local core.hooksPath .git/hooks
uvx pre-commit install
```

---

## 2. Adding a New Algebraic Structure (4-Step Checklist)

Whenever you introduce a new concrete **0-cell algebraic structure** (class or canonical factory family), complete all four steps enforced by `tests/algebrax/test_registry_invariants.py`:

1. **AMDS Docstring ([`EP-0002`](../proposals/EP-0002-mathematical-docstring-standards-and-algebraic-signatures.md))**:
   - Use a raw triple-quoted docstring (`r"""..."""`) whenever LaTeX math appears.
   - Include `Algebraic Signature:`, `Carrier:`, `Operations:`, `Properties:`, and `Applications:` sections (`I-3`).
   - Never reference internal `EP-XXXX` identifiers inside `src/algebrax/` or `docs/guide/`.
2. **Registry Entry (`src/algebrax/registry.py`)**:
   - Register a `StructureEntry` via `_make_entry(...)` with reified `protocols=` and `laws=` types (`I-1`, `I-4`).
   - If the constructor requires arguments (`zero_arg=False`), provide a canonical `example=` factory (`I-5`).
3. **Verification Fixture (`src/algebrax/verification/_registry_bridge.py`)**:
   - Add a `StructureFixture` and, if introducing a new protocol family, a verifier + negative Popper falsification test so `python -m algebrax verify <Name>` empirically tests every declared protocol and `Law*` witness (`I-2`).
   - Add a traceability row in [`docs/verification.md`](../verification.md) referencing live `*.py::test_*` functions.
4. **Non-0-Cell Exports**:
   - If an exported class is a carrier, 1-cell morphism/functor/sheaf, ideal, or solver rather than a 0-cell structure provider, classify it explicitly in `EXPLICIT_EXCLUSIONS` in `tests/algebrax/test_registry_invariants.py`.

---

## 3. Golden Source Recipes & Jupytext Sync

All recipes in `recipes/` are authored as Python scripts (`.py`) using **Jupytext Percent format** (`# %%` cell markers) with PEP 723 inline script metadata as the canonical **Golden Source**. Corresponding Jupyter Notebooks (`.ipynb`) are generated from those scripts — never edit `.ipynb` files by hand.

```bash
# Sync a single recipe script to its notebook
uvx jupytext --to notebook recipes/tropical_algebraic_curves.py

# Sync all recipes
uvx jupytext --to notebook recipes/*.py

# Execute a notebook as a test via nbmake
uv run --group test pytest --nbmake recipes/tropical_algebraic_curves.ipynb -v
```

---

## 4. Coding & Documentation Style

- **Python Style**: Max line length `120`, single quotes for strings, double quotes for docstrings and f-strings (enforced by `ruff`).
- **Immutability & Safety ([`EP-0254`](../proposals/EP-0254-ergonomics-state-safety-ecosystem-bridges-and-hygiene.md))**:
  - Return defensive copies for exposed mutable dictionaries (e.g., `.poly`, sparse carriers).
  - Expose structural parameters (`n_vars`, `semiring`, `tol`, `field`) as read-only `@property` accessors.
  - Validate `NaN`, non-finite bounds, `bool` passed as `int`, and dimension/arity mismatches eagerly.
  - Escape all dynamic values in `_repr_html_()` via `html.escape()`.
- **User Guide vs. Development Docs**:
  - Keep [`docs/guide/`](../guide/index.md) strictly user-facing — zero `EP-XXXX` IDs or roadmap phase labels.
  - Author architectural proposals under `docs/proposals/EP-XXXX-*.md`, register them in [`docs/eps.md`](../eps.md), and validate frontmatter/structure before promotion to `Final`.

---

## 5. Local Quality Gates

Run all gates before opening a PR or cutting a release:

```bash
# 1. Lint & formatting
ruff check src/ tests/ recipes/
ruff format --check src/ tests/ recipes/

# 2. Static type checking
pyrefly check src/algebrax/

# 3. Architecture, hygiene & registry invariants (fast)
pytest tests/algebrax/test_hygiene.py tests/algebrax/test_registry_invariants.py -v

# 4. Full unit, property & differential test suite
pytest tests/ -q

# 5. Recipe notebook execution
pytest --nbmake recipes/ -q

# 6. CLI structure verification across all 100 registered structures
python -m algebrax verify --all

# 7. Static documentation site build (must report "No issues found")
zensical build
```

---

## 6. Commit & Release Workflow

AlgebraX uses [Conventional Commits](https://www.conventionalcommits.org/) with [`commitizen`](https://commitizen-tools.github.io/commitizen/) (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).

```bash
# Cut a release (updates pyproject.toml, CHANGELOG.md, and git tag)
cz bump --changelog
```
