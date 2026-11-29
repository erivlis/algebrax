"""
AlgebraX Command-Line Interface (CLI).

Entry point for ``python -m algebrax``.
Provides four subcommands:
- ``catalog``: Browse and filter the unified algebraic structure catalog (text or JSON)
- ``describe``: Display detailed structure cards, signatures, protocols, and constructor requirements
- ``inspect``: Inspect and operate on sparse matrices from JSON files or stdin
- ``verify``: Run protocol-aware algebraic axiom verification on registered structures
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

import algebrax as ax

_INT_KEY_RE = re.compile(r'-?(?:0|[1-9][0-9]*)')


def get_version() -> str:
    """Return the AlgebraX package version."""
    return ax.__version__


def _resolve_protocol_filter(name: str) -> type[Any] | None:
    """Resolve a protocol name case-insensitively against ``algebrax.registry.protocols()``."""
    needle = name.strip().lower()
    for proto_name, proto in ax.registry.protocols().items():
        if proto_name.lower() == needle:
            return proto
    return None


def _resolve_law_filter(name: str) -> type[Any] | None:
    """Resolve a law witness name case-insensitively against ``algebrax.registry.laws()``."""
    needle = name.strip().lower()
    for law_name, law in ax.registry.laws().items():
        if law_name.lower() == needle:
            return law
    return None


def _format_constructor(entry: ax.registry.StructureEntry) -> str:
    """Format constructor requirements concisely for catalog tables."""
    prefix = 'factory: ' if entry.is_factory else ''
    if entry.zero_arg:
        return f'{prefix}zero-arg'
    return f'{prefix}<requires: {", ".join(entry.required_params)}>'


def cmd_catalog(args: argparse.Namespace) -> int:
    """List algebraic structures from ``algebrax.registry`` with optional filters."""
    domain_filter = (args.domain or 'all').lower()
    kind_filter = (args.kind or 'all').lower()

    proto_cls: type[Any] | None = None
    if args.protocol:
        proto_cls = _resolve_protocol_filter(args.protocol)
        if proto_cls is None:
            available = ', '.join(sorted(ax.registry.protocols()))
            print(f"Error: Unknown protocol '{args.protocol}'. Available: {available}", file=sys.stderr)
            return 1

    law_cls: type[Any] | None = None
    if args.law:
        law_cls = _resolve_law_filter(args.law)
        if law_cls is None:
            available = ', '.join(sorted(ax.registry.laws()))
            print(f"Error: Unknown law witness '{args.law}'. Available: {available}", file=sys.stderr)
            return 1

    verifiable_set: frozenset[str] | None = None
    if args.verifiable:
        from algebrax.verification import verifiable_keys

        verifiable_set = frozenset(verifiable_keys())

    filtered = ax.registry.catalog(
        domain=None if domain_filter == 'all' else domain_filter,
        kind=None if kind_filter == 'all' else kind_filter,
        protocol=proto_cls,
        law=law_cls,
    )
    entries = [
        entry
        for entry in filtered.values()
        if verifiable_set is None or entry.key in verifiable_set
    ]

    if args.format == 'json':
        print(json.dumps([entry.to_dict() for entry in entries], indent=2, allow_nan=False))
        return 0

    if kind_filter == 'semiring':
        print(f'\n{"=" * 106}')
        print(f' AlgebraX Semiring Catalog (v{get_version()})')
        print(f'{"=" * 106}')
        print(f' {"Name":<32} | {"Domain":<14} | {"Zero (⊕)":<14} | {"One (⊗)":<34}')
        print(f'{"-" * 106}')
        for entry in entries:
            if entry.zero_arg:
                inst = entry.target()
                zero_s = str(getattr(inst, 'zero', 'N/A'))[:14]
                one_s = str(getattr(inst, 'one', 'N/A'))[:34]
            else:
                zero_s = '-'
                one_s = f'<requires: {", ".join(entry.required_params)}>'[:34]
            print(f' {entry.key:<32} | {entry.domain.capitalize():<14} | {zero_s:<14} | {one_s:<34}')
        print(f'{"-" * 106}')
        print(f' Total: {len(entries)} semiring(s)')
        print(f'{"=" * 106}\n')
        return 0

    print(f'\n{"=" * 96}')
    print(f' AlgebraX Structure Catalog (v{get_version()})')
    print(f'{"=" * 96}')
    print(f' {"Name":<32} | {"Domain":<14} | {"Kind":<10} | {"Constructor":<30}')
    print(f'{"-" * 96}')
    for entry in entries:
        ctor = _format_constructor(entry)[:30]
        print(f' {entry.key:<32} | {entry.domain:<14} | {entry.kind:<10} | {ctor:<30}')
    domains_shown = len({e.domain for e in entries})
    print(f'{"-" * 96}')
    print(f' Total: {len(entries)} structure(s) across {domains_shown} domain(s)')
    print(f'{"=" * 96}\n')
    return 0


def cmd_describe(args: argparse.Namespace) -> int:
    """Display detailed metadata, AMDS signature, protocols, laws, and constructor info for a structure."""
    try:
        entry = ax.registry.get(args.name)
    except KeyError as exc:
        print(f'Error: {exc.args[0]}', file=sys.stderr)
        return 1

    if args.format == 'json':
        print(json.dumps(entry.to_dict(), indent=2, allow_nan=False))
        return 0

    if args.format == 'html':
        print(ax.display.structure_card(entry))
        return 0

    target_mod = getattr(entry.target, '__module__', '')
    target_name = getattr(entry.target, '__name__', str(entry.target))
    protocols_str = ', '.join(p.__name__ for p in entry.protocols) or 'None'
    laws_str = ', '.join(law.__name__ for law in entry.laws) or 'None'
    ctor_str = 'zero-arg' if entry.zero_arg else f'requires: {", ".join(entry.required_params)}'

    print(f'\n{"=" * 80}')
    print(f' {entry.key} ({target_mod}.{target_name})')
    print(f'{"=" * 80}')
    print(f'  Domain:      {entry.domain}')
    print(f'  Kind:        {entry.kind} ({"factory" if entry.is_factory else "class"})')
    print(f'  Summary:     {entry.summary}')
    print(f'  Signature:   {entry.signature}')
    print(f'  Protocols:   {protocols_str}')
    print(f'  Laws:        {laws_str}')
    print(f'  Constructor: {ctor_str}')
    if entry.aliases:
        print(f'  Aliases:     {", ".join(entry.aliases)}')

    if entry.zero_arg:
        inst = entry.target()
        for attr_name, label in (
            ('zero', 'Zero (⊕)'),
            ('one', 'One (⊗)'),
            ('identity', 'Identity'),
            ('bottom', 'Bottom (⊥)'),
            ('top', 'Top (⊤)'),
        ):
            if hasattr(inst, attr_name):
                print(f'  {label + ":":<12} {getattr(inst, attr_name)}')

    print(f'{"=" * 80}\n')
    return 0


def _parse_int_or_str(key: str) -> int | str:
    """Restore strict ASCII base-10 canonical integers while preserving all other string keys."""
    if _INT_KEY_RE.fullmatch(key):
        return int(key)
    return key


def _parse_matrix_dict(raw: dict[str, Any]) -> dict[Any, dict[Any, Any]]:
    """Convert a JSON object to a typed sparse matrix, validating row objects and restoring ASCII int keys."""
    mat: dict[Any, dict[Any, Any]] = {}
    for r_k, row in raw.items():
        if not isinstance(row, dict):
            raise TypeError(f"Row '{r_k}' must be a JSON object mapping column keys to values.")
        row_key = _parse_int_or_str(r_k)
        parsed_row: dict[Any, Any] = {}
        for c_k, v in row.items():
            col_key = _parse_int_or_str(c_k)
            parsed_row[col_key] = v
        mat[row_key] = parsed_row
    return mat


def _resolve_cli_semiring(name: str) -> Any:
    """Resolve a zero-arg semiring for CLI matrix operations, raising ValueError/TypeError on invalid choices."""
    try:
        entry = ax.registry.get(name)
    except KeyError as exc:
        raise ValueError(
            f"Unknown semiring '{name}'. Run 'python -m algebrax catalog --protocol Semiring'."
        ) from exc

    if ax.semiring.Semiring not in entry.protocols:
        raise ValueError(
            f"Structure '{entry.key}' (kind='{entry.kind}') is not a Semiring and cannot be used with --semiring."
        )
    if not entry.zero_arg:
        params = ', '.join(entry.required_params)
        raise TypeError(
            f"Semiring '{entry.key}' requires constructor parameters ({params}) and cannot be instantiated "
            'with zero arguments from the CLI.'
        )
    return entry.target()


def _load_json_matrix(path: str, *, label: str) -> dict[Any, dict[Any, Any]]:
    """Load and validate a sparse matrix JSON object from a file path or stdin ('-')."""
    if path == '-':
        data = json.load(sys.stdin)
    else:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)

    if not isinstance(data, dict):
        raise TypeError(f'{label} must contain a JSON object representing a SparseMatrix.')
    return _parse_matrix_dict(data)


def cmd_inspect(args: argparse.Namespace) -> int:
    """Inspect and operate on sparse matrices from JSON files or stdin."""
    try:
        matrix = _load_json_matrix(args.file, label='Input file')

        sem = _resolve_cli_semiring(args.semiring) if args.semiring else None

        if args.power is not None:
            matrix = ax.matrix.power(matrix, args.power, semiring=sem)

        if args.dot is not None:
            mat2 = _load_json_matrix(args.dot, label="Matrix file for '--dot'")
            matrix = ax.matrix.dot(matrix, mat2, semiring=sem)

        rows = len(matrix)
        cols = len({c for r in matrix.values() for c in r})
        nnz = sum(len(r) for r in matrix.values())

        if args.format == 'json':
            output = json.dumps(matrix, indent=2, allow_nan=False)
            print(output)
        elif args.format == 'html':
            print(ax.display.display_matrix(matrix, title=f'Matrix ({rows}x{cols}, nnz={nnz})'))
        else:
            print(f'\nSparse Matrix Inspector ({rows} rows, {cols} cols, {nnz} non-zero entries)')
            print(f'{"-" * 60}')
            for r in ax.converters.canonical_sort_keys(matrix.keys()):
                row_entries = matrix[r]
                col_keys = ax.converters.canonical_sort_keys(row_entries.keys())
                entries_str = ', '.join(f'{c}: {row_entries[c]}' for c in col_keys)
                print(f'  Row {r}: {{{entries_str}}}')
            print()
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1

    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Verify protocol and law axioms for one or all verifiable registered structures."""
    from algebrax.verification import verifiable_keys, verify_structure

    if args.name and args.semiring:
        print("Error: Specify either positional 'name' or '--semiring', not both.", file=sys.stderr)
        return 1

    domain_filter = (args.domain or 'all').lower()
    kind_filter = (args.kind or 'all').lower()
    entries: list[ax.registry.StructureEntry] = []

    if args.all or (not args.name and not args.semiring and (domain_filter != 'all' or kind_filter != 'all')):
        verifiable = frozenset(verifiable_keys())
        filtered = ax.registry.catalog(
            domain=None if domain_filter == 'all' else domain_filter,
            kind=None if kind_filter == 'all' else kind_filter,
        )
        entries = [entry for entry in filtered.values() if entry.key in verifiable]
        if not entries:
            print('Error: No verifiable structures matched the requested filters.', file=sys.stderr)
            return 1
    else:
        target_name = args.name or args.semiring or 'Standard'
        try:
            entries = [ax.registry.get(target_name)]
        except KeyError as exc:
            print(f"Error loading structure '{target_name}': {exc.args[0]}", file=sys.stderr)
            return 1

    overall_pass = True
    json_payload: dict[str, Any] = {}
    failures: list[tuple[str, str, str]] = []

    for entry in entries:
        target_label = getattr(entry.target, '__name__', entry.key)
        try:
            report = verify_structure(entry.key)
        except Exception as exc:
            print(f"Error verifying structure '{entry.key}' ({target_label}): {exc}", file=sys.stderr)
            overall_pass = False
            json_payload[entry.key] = {
                'target': target_label,
                'passed': False,
                'error': str(exc),
                'results': {},
            }
            continue

        entry_passed = bool(report) and all(all(checks.values()) for checks in report.values())
        if not entry_passed:
            overall_pass = False

        json_payload[entry.key] = {
            'target': target_label,
            'passed': entry_passed,
            'results': report,
        }

        if args.format == 'text':
            print(f'\n{"=" * 74}')
            print(f' Algebraic Axiom Verification: {target_label} [{entry.key}]')
            print(f'{"=" * 74}')
            passed_count = 0
            total_count = 0
            for section, checks in report.items():
                for axiom, status in checks.items():
                    total_count += 1
                    icon = '[PASS]' if status else '[FAIL]'
                    label = f'{section}.{axiom}'
                    print(f'  {icon} {label:<48}: {"PASSED" if status else "FAILED"}')
                    if status:
                        passed_count += 1
                    else:
                        failures.append((entry.key, section, axiom))
            print(f'{"-" * 74}')
            print(f' Result: {passed_count}/{total_count} Axioms Verified')
        else:
            for section, checks in report.items():
                for axiom, status in checks.items():
                    if not status:
                        failures.append((entry.key, section, axiom))

    if args.format == 'json':
        print(json.dumps(json_payload, indent=2, allow_nan=False))
    else:
        if len(entries) > 1:
            passed_entries = sum(1 for v in json_payload.values() if v['passed'])
            print(f'\n{"=" * 74}')
            print(f' Overall Verification Summary: {passed_entries}/{len(entries)} Structures Passed')
            if failures:
                print(' Failing Checks:')
                for key, section, axiom in failures:
                    print(f'   - ({key}, {section}, {axiom})')
            print(f'{"=" * 74}')
        print()

    return 0 if overall_pass else 1


def main(argv: list[str] | None = None) -> int:
    """Main entrypoint for the AlgebraX CLI."""
    parser = argparse.ArgumentParser(
        prog='algebrax',
        description='AlgebraX Command-Line Interface (CLI)',
    )
    parser.add_argument(
        '--version',
        action='version',
        version=f'AlgebraX {get_version()}',
    )

    domain_choices = ['all', *ax.registry.domains()]
    kind_choices = ['all', *ax.registry.kinds()]

    subparsers = parser.add_subparsers(dest='command', help='Available subcommands')

    # Subcommand: catalog
    cat_parser = subparsers.add_parser('catalog', help='List registered algebraic structures')
    cat_parser.add_argument(
        '--domain',
        choices=domain_choices,
        default='all',
        help='Filter structures by mathematical domain',
    )
    cat_parser.add_argument(
        '--kind',
        choices=kind_choices,
        default='all',
        help='Filter structures by algebraic kind',
    )
    cat_parser.add_argument(
        '--protocol',
        default=None,
        help='Filter structures satisfying a Layer-2 protocol (e.g. StarSemiring, Field)',
    )
    cat_parser.add_argument(
        '--law',
        default=None,
        help='Filter structures declaring a Layer-1 Law* witness (e.g. LawCommutative)',
    )
    cat_parser.add_argument(
        '--verifiable',
        action='store_true',
        help='Show only structures with verification fixtures',
    )
    cat_parser.add_argument(
        '--format',
        choices=['text', 'json'],
        default='text',
        help='Output format (default: text)',
    )
    cat_parser.set_defaults(func=cmd_catalog)

    # Subcommand: describe
    desc_parser = subparsers.add_parser(
        'describe',
        help='Display structure metadata, AMDS signature, protocols, and constructor requirements',
    )
    desc_parser.add_argument('name', help='Registered structure key, class name, or alias (e.g. GaloisField, so_n)')
    desc_parser.add_argument(
        '--format',
        choices=['text', 'json', 'html'],
        default='text',
        help='Output format (default: text)',
    )
    desc_parser.set_defaults(func=cmd_describe)

    # Subcommand: inspect
    ins_parser = subparsers.add_parser('inspect', help='Inspect a sparse matrix file or compute operations')
    ins_parser.add_argument('file', help="Path to JSON matrix file, or '-' for stdin")
    ins_parser.add_argument(
        '--semiring',
        default=None,
        help='Zero-arg semiring to use for operations (e.g. tropical, boolean)',
    )
    ins_parser.add_argument('--power', type=int, default=None, help='Raise matrix to integer power n')
    ins_parser.add_argument('--dot', default=None, help='Multiply with a second JSON matrix file')
    ins_parser.add_argument(
        '--format',
        choices=['text', 'json', 'html'],
        default='text',
        help='Output format (default: text)',
    )
    ins_parser.set_defaults(func=cmd_inspect)

    # Subcommand: verify
    ver_parser = subparsers.add_parser('verify', help='Verify algebraic axioms for registered structures')
    ver_parser.add_argument(
        'name',
        nargs='?',
        default=None,
        help='Optional structure key, class name, or alias to verify (default: Standard)',
    )
    ver_parser.add_argument(
        '--semiring',
        default=None,
        help='Semiring or structure name to verify (backwards-compatible alias for positional name)',
    )
    ver_parser.add_argument(
        '--all',
        action='store_true',
        help='Verify all verifiable registered structures',
    )
    ver_parser.add_argument(
        '--domain',
        choices=domain_choices,
        default='all',
        help='Filter structures by mathematical domain when running bulk verification',
    )
    ver_parser.add_argument(
        '--kind',
        choices=kind_choices,
        default='all',
        help='Filter structures by algebraic kind when running bulk verification',
    )
    ver_parser.add_argument(
        '--format',
        choices=['text', 'json'],
        default='text',
        help='Output format (default: text)',
    )
    ver_parser.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
