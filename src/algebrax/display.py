"""
Jupyter Notebook Rich Display utilities for algebrax structures.
"""

import html
import inspect
import re
from collections.abc import Mapping
from typing import Any, NamedTuple, Protocol, runtime_checkable

from algebrax.converters import canonical_sort_keys
from algebrax.typing import SparseMatrix, SparseVector

__all__ = [
    'AlgebraicMeta',
    'RichDisplayable',
    'display_matrix',
    'display_trie',
    'display_vector',
    'extract_algebraic_signature',
    'get_algebraic_metadata',
    'semiring_card',
    'structure_card',
]

_MISSING = object()


@runtime_checkable
class RichDisplayable(Protocol):
    """Structural protocol for objects supporting Jupyter HTML and LaTeX display."""

    def _repr_html_(self) -> str: ...

    def _repr_latex_(self) -> str: ...


def display_matrix(matrix: SparseMatrix[Any, Any], title: str = '') -> str:
    """
    Return HTML table representation of a sparse matrix for Jupyter Notebooks.

    Args:
        matrix: Sparse matrix (nested dict).
        title: Optional table caption/header title.

    Returns:
        HTML string containing standard table elements.
    """
    safe_title = html.escape(str(title)) if title else ''
    if not matrix:
        caption = f'<caption><b>{safe_title}</b> (empty)</caption>' if title else ''
        return f'<table>{caption}<tbody><tr><td><i>empty matrix</i></td></tr></tbody></table>'

    col_keys = canonical_sort_keys({c for row in matrix.values() for c in row})
    row_keys = canonical_sort_keys(matrix.keys())

    html_parts = ["<table border='1' style='border-collapse: collapse; font-family: monospace;'>"]
    if title:
        html_parts.append(f'<caption><b>{safe_title}</b></caption>')

    # Header row
    html_parts.append("<tr style='background-color: #f2f2f2;'><th>r \\ c</th>")
    for c in col_keys:
        html_parts.append(f'<th>{html.escape(str(c))}</th>')
    html_parts.append('</tr>')

    # Data rows
    for r in row_keys:
        html_parts.append(f"<tr><th style='background-color: #f2f2f2;'>{html.escape(str(r))}</th>")
        row = matrix.get(r, {})
        for c in col_keys:
            val = row.get(c, _MISSING)
            is_present = val is not _MISSING
            cell_str = html.escape(str(val)) if is_present else '&middot;'
            style = 'padding: 4px 8px; text-align: center;'
            if is_present:
                style += ' font-weight: bold; background-color: #e6f2ff;'
            html_parts.append(f"<td style='{style}'>{cell_str}</td>")
        html_parts.append('</tr>')

    html_parts.append('</table>')
    return ''.join(html_parts)


def display_vector(vector: SparseVector[Any, Any], title: str = '') -> str:
    """
    Return HTML representation of a sparse vector for Jupyter Notebooks.

    Args:
        vector: Sparse vector (dict).
        title: Optional title string.

    Returns:
        HTML string.
    """
    safe_title = html.escape(str(title)) if title else ''
    if not vector:
        caption = f'<b>{safe_title}: </b>' if title else ''
        return f'<div>{caption}<i>empty vector</i></div>'

    keys = canonical_sort_keys(vector.keys())
    html_parts = ["<table border='1' style='border-collapse: collapse; font-family: monospace;'>"]
    if title:
        html_parts.append(f'<caption><b>{safe_title}</b></caption>')

    html_parts.append("<tr style='background-color: #f2f2f2;'><th>Key</th><th>Value</th></tr>")
    for k in keys:
        cell_val = vector[k]
        html_parts.append(
            f"<tr><td style='padding: 4px 8px;'>{html.escape(str(k))}</td>"
            f"<td style='padding: 4px 8px; font-weight: bold;'>{html.escape(str(cell_val))}</td></tr>"
        )
    html_parts.append('</table>')
    return ''.join(html_parts)


def display_trie(trie: Any, max_depth: int = 4) -> str:
    """
    Return HTML tree representation of an AlgebraicTrie.

    Args:
        trie: AlgebraicTrie instance.
        max_depth: Maximum recursion depth.

    Returns:
        HTML string representation.
    """
    items = list(trie.items()) if hasattr(trie, 'items') else []
    if not items:
        return '<div><i>empty AlgebraicTrie</i></div>'

    html_parts = ["<div style='font-family: monospace;'><b>AlgebraicTrie</b><ul>"]
    count = 0
    for path, val in items:
        if len(path) > max_depth:
            continue
        path_str = ' &rarr; '.join(html.escape(str(p)) for p in path)
        html_parts.append(f'<li><code>({path_str})</code> &rArr; <b>{html.escape(str(val))}</b></li>')
        count += 1
        if count >= 50:
            break
    html_parts.append('</ul></div>')
    return ''.join(html_parts)


_SIG_RE = re.compile(r'Algebraic Signature:\s*\$([^$]+)\$')


class AlgebraicMeta(NamedTuple):
    """Structured algebraic metadata extracted from a mathematical class or factory docstring."""

    name: str
    target_class: Any
    signature: str
    summary: str
    docstring: str


def _is_entry_like(obj: Any) -> bool:
    """Duck-type check for StructureEntry-like records without importing algebrax.registry."""
    return (
        not isinstance(obj, type)
        and hasattr(obj, 'key')
        and hasattr(obj, 'target')
        and hasattr(obj, 'product_type')
        and hasattr(obj, 'protocols')
    )


def _resolve_doc_target(cls_or_inst: Any) -> Any:
    """Resolve an entry duck, class, routine, or instance to the docstring-bearing symbol."""
    if _is_entry_like(cls_or_inst):
        return cls_or_inst.target
    if isinstance(cls_or_inst, type) or inspect.isroutine(cls_or_inst):
        return cls_or_inst
    return type(cls_or_inst)


def extract_algebraic_signature(cls_or_inst: Any) -> str | None:
    """
    Extract raw LaTeX algebraic signature from an object's docstring.

    Args:
        cls_or_inst: A class, factory function, instance, or StructureEntry following AMDS.

    Returns:
        The raw LaTeX formula string (without enclosing $), or None if not found.
    """
    target = _resolve_doc_target(cls_or_inst)
    doc = inspect.getdoc(target) or ''
    match = _SIG_RE.search(doc)
    if match:
        return match.group(1).strip()
    if _is_entry_like(cls_or_inst) and cls_or_inst.product_type is not target:
        prod_doc = inspect.getdoc(cls_or_inst.product_type) or ''
        prod_match = _SIG_RE.search(prod_doc)
        if prod_match:
            return prod_match.group(1).strip()
    return None


def get_algebraic_metadata(cls_or_inst: Any) -> AlgebraicMeta:
    """
    Return structured metadata extracted directly from a class or factory docstring.

    Args:
        cls_or_inst: A class, factory function, instance, or StructureEntry following AMDS.

    Returns:
        An AlgebraicMeta namedtuple.
    """
    target = _resolve_doc_target(cls_or_inst)
    doc = inspect.getdoc(target) or ''
    sig = extract_algebraic_signature(cls_or_inst) or r'\text{N/A}'
    name = getattr(target, '__name__', type(target).__name__)
    summary = doc.split('\n')[0].strip() if doc else name
    return AlgebraicMeta(
        name=name,
        target_class=target,
        signature=sig,
        summary=summary,
        docstring=doc,
    )


def _extract_required_params(callable_obj: Any) -> tuple[str, ...]:
    """Derive mandatory parameter names from a class or factory signature."""
    try:
        sig = inspect.signature(callable_obj)
    except (TypeError, ValueError):
        return ()
    required: list[str] = []
    for param in sig.parameters.values():
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if param.default is inspect.Parameter.empty:
            required.append(param.name)
    return tuple(required)


def _collect_mro_badges(cls: type[Any]) -> tuple[list[str], list[str]]:
    """Collect runtime-checkable protocol and Law* badge names from a class MRO."""
    protocols: list[str] = []
    laws: list[str] = []
    seen: set[str] = set()
    for base in cls.__mro__:
        if (
            base is cls
            or base is object
            or not getattr(base, '_is_protocol', False)
            or not getattr(base, '_is_runtime_protocol', False)
        ):
            continue
        bname = base.__name__
        if bname in seen or bname.startswith('Has'):
            continue
        seen.add(bname)
        if bname.startswith('Law'):
            laws.append(bname)
        else:
            protocols.append(bname)
    return protocols, laws


def _render_badge(text: str, bg: str, fg: str) -> str:
    return (
        f"<span style='display: inline-block; padding: 1px 7px; margin: 2px 4px 2px 0; "
        f'border-radius: 999px; font-size: 11px; font-weight: 600; '
        f"background: {bg}; color: {fg};'>{html.escape(text)}</span>"
    )


def _append_mro_badges(cls: type[Any], badge_parts: list[str]) -> None:
    """Append protocol and Law* HTML badges collected from a class MRO."""
    proto_names, law_names = _collect_mro_badges(cls)
    for pname in proto_names:
        badge_parts.append(_render_badge(pname, '#dcfce7', '#166534'))
    for lname in law_names:
        badge_parts.append(_render_badge(lname, '#fef3c7', '#92400e'))


def _collect_entry_card_data(obj: Any) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Collect HTML badges and table rows for a duck-typed StructureEntry."""
    badge_parts: list[str] = []
    rows: list[tuple[str, str, str]] = []
    domain = getattr(obj, 'domain', '')
    kind = getattr(obj, 'kind', '')
    if domain:
        badge_parts.append(_render_badge(str(domain), '#dbeafe', '#1e40af'))
    if kind:
        badge_parts.append(_render_badge(str(kind), '#ede9fe', '#5b21b6'))
    for proto in getattr(obj, 'protocols', ()):
        badge_parts.append(_render_badge(getattr(proto, '__name__', str(proto)), '#dcfce7', '#166534'))
    for law in getattr(obj, 'laws', ()):
        badge_parts.append(_render_badge(getattr(law, '__name__', str(law)), '#fef3c7', '#92400e'))
    req_params = tuple(getattr(obj, 'required_params', ()))
    if req_params:
        rows.append(('Required params:', html.escape(', '.join(req_params)), '#7c2d12'))
    else:
        rows.append(('Constructor:', 'zero-arg', '#15803d'))
    return badge_parts, rows


def _noncallable_attr(obj: Any, attr: str) -> tuple[bool, Any]:
    """Return (True, value) if obj has a non-callable attribute named attr, else (False, None)."""
    val = getattr(obj, attr, _MISSING)
    if val is _MISSING or callable(val):
        return False, None
    return True, val


def _collect_instance_card_data(obj: Any) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Collect HTML badges and identity rows for a concrete structure instance."""
    badge_parts: list[str] = []
    rows: list[tuple[str, str, str]] = []
    _append_mro_badges(type(obj), badge_parts)

    has_zero, zero_val = _noncallable_attr(obj, 'zero')
    if has_zero:
        rows.append(('Identity &oplus; (zero):', html.escape(str(zero_val)), '#0369a1'))
    has_one, one_val = _noncallable_attr(obj, 'one')
    if has_one:
        rows.append(('Identity &otimes; (one):', html.escape(str(one_val)), '#15803d'))
    has_id, id_val = _noncallable_attr(obj, 'identity')
    if has_id and not has_zero:
        rows.append(('Identity:', html.escape(str(id_val)), '#0369a1'))
    has_bot, bot_val = _noncallable_attr(obj, 'bottom')
    if not has_bot:
        has_bot, bot_val = _noncallable_attr(obj, 'bot')
    if has_bot:
        rows.append(('Bottom (&perp;):', html.escape(str(bot_val)), '#475569'))
    has_top, top_val = _noncallable_attr(obj, 'top')
    if has_top:
        rows.append(('Top (&top;):', html.escape(str(top_val)), '#475569'))
    return badge_parts, rows


def structure_card(obj: Any, *, extra_rows: Mapping[str, Any] | None = None) -> str:
    """
    Return an HTML summary card for any algebraic structure instance, class, factory, or entry.

    Uses pure AMDS docstring reflection and lightweight attribute/MRO inspection without
    importing `algebrax.registry` or domain-specific modules.

    Args:
        obj: A structure instance, class, factory callable, or `StructureEntry`.
        extra_rows: Optional mapping of additional `label -> value` rows to append.

    Returns:
        HTML string representation of the structure card (all user values HTML-escaped).
    """
    meta = get_algebraic_metadata(obj)
    safe_name = html.escape(meta.name)
    safe_summary = html.escape(meta.summary)

    if _is_entry_like(obj):
        badge_parts, rows = _collect_entry_card_data(obj)
    elif isinstance(obj, type) or inspect.isroutine(obj):
        badge_parts, rows = [], []
        if isinstance(obj, type):
            _append_mro_badges(obj, badge_parts)
        req_params = _extract_required_params(obj)
        if req_params:
            rows.append(('Required params:', html.escape(', '.join(req_params)), '#7c2d12'))
    else:
        badge_parts, rows = _collect_instance_card_data(obj)

    if extra_rows:
        for label, value in extra_rows.items():
            rows.append((f'{html.escape(str(label))}:', html.escape(str(value)), '#0f172a'))

    badges_block = f"<div style='margin-top: 6px;'>{''.join(badge_parts)}</div>" if badge_parts else ''

    math_block = ''
    if meta.signature != r'\text{N/A}':
        safe_sig = html.escape(meta.signature, quote=False)
        math_block = (
            f"<div style='margin: 8px 0 12px 0; padding: 6px 12px; background: #e2e8f0; "
            f'border-radius: 6px; font-size: 15px; text-align: center; color: #0f172a; '
            f"box-shadow: inset 0 1px 2px rgba(0,0,0,0.05);'>"
            f'$${safe_sig}$$'
            f'</div>'
        )

    rows_html = ''
    if rows:
        row_items = ''.join(
            f"<tr><td style='color: #64748b; padding: 3px 8px 3px 0;'>{lbl}</td>"
            f"<td style='font-weight: bold; color: {color};'><code>{val}</code></td></tr>"
            for lbl, val, color in rows
        )
        rows_html = (
            f"<table style='width: 100%; border-collapse: collapse; font-family: monospace; font-size: 13px;'>"
            f'{row_items}'
            f'</table>'
        )

    return (
        f"<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 14px; "
        f'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
        f"background-color: #f8fafc; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>"
        f"<div style='font-size: 16px; font-weight: bold; color: #0f172a;'>{safe_name}</div>"
        f"<div style='font-size: 13px; color: #475569; margin-top: 2px;'>{safe_summary}</div>"
        f'{badges_block}'
        f'{math_block}'
        f'{rows_html}'
        f'</div>'
    )


def semiring_card(semiring: Any) -> str:
    """
    Return HTML card summarizing a semiring's properties for Jupyter Notebooks.

    Delegates directly to `structure_card(semiring)`.

    Args:
        semiring: An instance of a Semiring.

    Returns:
        HTML string representation of the semiring card.
    """
    return structure_card(semiring)
