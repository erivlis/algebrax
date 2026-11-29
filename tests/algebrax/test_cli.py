"""
Unit tests for the AlgebraX Command-Line Interface (python -m algebrax).

Covers all 4 subcommands (`catalog`, `describe`, `inspect`, `verify`), JSON/HTML/text
output formats, registry-driven filtering, hardened input/error boundaries, and version
delegation.
"""

from __future__ import annotations

import io
import json

import algebrax as ax
from algebrax.__main__ import get_version, main


def test_version_attribute_and_cli() -> None:
    """Verify algebrax exposes semantic version and get_version() delegates directly to ax.__version__."""
    assert hasattr(ax, '__version__')
    assert isinstance(ax.__version__, str)
    assert get_version() == ax.__version__


def test_cli_help_when_no_args(capsys) -> None:
    """Verify `algebrax` with no arguments prints help and returns 0."""
    assert main([]) == 0
    captured = capsys.readouterr()
    assert 'usage: algebrax' in captured.out
    assert 'describe' in captured.out


def test_cli_catalog_all_and_filters(capsys) -> None:
    """Verify `algebrax catalog` lists all structures and filters by domain, kind, protocol, law, and verifiable."""
    assert main(['catalog']) == 0
    captured = capsys.readouterr()
    assert 'AlgebraX Structure Catalog' in captured.out
    assert 'Tropical' in captured.out
    assert 'GaloisField' in captured.out
    assert 'so_n' in captured.out

    # Kind = semiring shows Zero/One and explicit <requires: ...> for parameterized semirings
    assert main(['catalog', '--kind', 'semiring']) == 0
    captured = capsys.readouterr()
    assert 'AlgebraX Semiring Catalog' in captured.out
    assert 'Tropical' in captured.out
    assert 'coeff_semiring' in captured.out

    # Domain filter
    assert main(['catalog', '--domain', 'optimization']) == 0
    captured = capsys.readouterr()
    assert 'Tropical' in captured.out
    assert 'Viterbi' in captured.out
    assert 'so_n' not in captured.out

    # Protocol & Law filters (case-insensitive)
    assert main(['catalog', '--protocol', 'field', '--law', 'lawcommutative', '--verifiable']) == 0
    captured = capsys.readouterr()
    assert 'GaloisField' in captured.out
    assert 'StandardField' in captured.out
    assert 'Tropical' not in captured.out

    # Invalid protocol / law exit 1 cleanly
    assert main(['catalog', '--protocol', 'NotARealProtocol']) == 1
    captured = capsys.readouterr()
    assert 'Unknown protocol' in captured.err

    assert main(['catalog', '--law', 'NotARealLaw']) == 1
    captured = capsys.readouterr()
    assert 'Unknown law witness' in captured.err


def test_cli_catalog_format_json(capsys) -> None:
    """Verify `algebrax catalog --format json` outputs valid JSON matching ax.registry.catalog()."""
    assert main(['catalog', '--format', 'json']) == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert isinstance(parsed, list)
    expected_keys = list(ax.registry.catalog().keys())
    assert [row['key'] for row in parsed] == expected_keys
    gf_row = next(row for row in parsed if row['key'] == 'GaloisField')
    assert gf_row['domain'] == 'algebraic'
    assert gf_row['kind'] == 'field'
    assert 'Field' in gf_row['protocols']


def test_cli_describe_text_json_html_and_errors(capsys) -> None:
    """Verify `algebrax describe` in text, json, and html formats plus unknown-structure errors."""
    assert main(['describe', 'GaloisField']) == 0
    captured = capsys.readouterr()
    assert 'GaloisField' in captured.out
    assert 'Signature:' in captured.out
    assert 'Field' in captured.out
    assert 'Constructor: zero-arg' in captured.out

    assert main(['describe', 'Polynomial']) == 0
    captured = capsys.readouterr()
    assert 'coeff_semiring' in captured.out

    assert main(['describe', 'so_n', '--format', 'json']) == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed['key'] == 'so_n'
    assert parsed['is_factory'] is True
    assert parsed['required_params'] == ['n']

    assert main(['describe', 'Tropical', '--format', 'html']) == 0
    captured = capsys.readouterr()
    assert 'TropicalSemiring' in captured.out
    assert '<div' in captured.out

    assert main(['describe', 'NonExistentStructureXYZ']) == 1
    captured = capsys.readouterr()
    assert 'Error:' in captured.err


def test_cli_inspect_operations_and_formats(tmp_path, capsys, monkeypatch) -> None:
    """Verify `algebrax inspect` supports file/stdin, power, dot, text/json/html, and ASCII/Unicode keys."""
    mat_file = tmp_path / 'matrix.json'
    mat_file.write_text(json.dumps({'0': {'1': 2.0}, '1': {'2': 3.0}}), encoding='utf-8')

    assert main(['inspect', str(mat_file), '--semiring', 'tropical', '--power', '2']) == 0
    captured = capsys.readouterr()
    assert 'Sparse Matrix Inspector' in captured.out
    assert 'Row 0: {2: 5.0}' in captured.out

    # JSON output
    mat_simple = tmp_path / 'simple.json'
    mat_simple.write_text(json.dumps({'0': {'1': 4.0}}), encoding='utf-8')
    assert main(['inspect', str(mat_simple), '--format', 'json']) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {'0': {'1': 4.0}}

    # HTML output
    assert main(['inspect', str(mat_simple), '--format', 'html']) == 0
    captured = capsys.readouterr()
    assert '<table' in captured.out
    assert '4.0' in captured.out

    # --dot multiplication
    m1_file = tmp_path / 'm1.json'
    m2_file = tmp_path / 'm2.json'
    m1_file.write_text(json.dumps({'0': {'0': 2.0}}), encoding='utf-8')
    m2_file.write_text(json.dumps({'0': {'0': 3.0}}), encoding='utf-8')
    assert main(['inspect', str(m1_file), '--dot', str(m2_file)]) == 0
    captured = capsys.readouterr()
    assert 'Row 0: {0: 6.0}' in captured.out

    # Stdin with negative ASCII integer keys, leading-zero string key '00', and Unicode superscript '²'
    stdin_json = json.dumps({'-1': {'0': 5.0, '00': 7.0}, '²': {'1': 2.0}})
    monkeypatch.setattr('sys.stdin', io.StringIO(stdin_json))
    assert main(['inspect', '-']) == 0
    captured = capsys.readouterr()
    assert 'Row -1:' in captured.out
    assert 'Row ²: {1: 2.0}' in captured.out
    assert '00: 7.0' in captured.out


def test_cli_inspect_hardened_error_handling(tmp_path, capsys) -> None:
    """Verify inspect exits 1 cleanly with stderr diagnostics and zero tracebacks on all error modes."""
    good_file = tmp_path / 'good.json'
    good_file.write_text(json.dumps({'0': {'1': 1.0}}), encoding='utf-8')

    # 1. Parameterized semiring rejected with required param names (never falls back to StandardSemiring)
    assert main(['inspect', str(good_file), '--semiring', 'Polynomial', '--power', '2']) == 1
    captured = capsys.readouterr()
    assert 'coeff_semiring' in captured.err

    # 2. Non-semiring structure rejected
    assert main(['inspect', str(good_file), '--semiring', 'FiniteGroup']) == 1
    captured = capsys.readouterr()
    assert 'not a Semiring' in captured.err

    # 3. Unknown semiring rejected
    assert main(['inspect', str(good_file), '--semiring', 'NoSuchSemiring']) == 1
    captured = capsys.readouterr()
    assert 'Unknown semiring' in captured.err

    # 4. Missing file
    assert main(['inspect', str(tmp_path / 'does_not_exist.json')]) == 1
    captured = capsys.readouterr()
    assert 'Error:' in captured.err

    # 5. Malformed JSON
    malformed = tmp_path / 'malformed.json'
    malformed.write_text('{bad json', encoding='utf-8')
    assert main(['inspect', str(malformed)]) == 1
    captured = capsys.readouterr()
    assert 'Error:' in captured.err

    # 6. Non-dict root
    bad_root = tmp_path / 'bad_root.json'
    bad_root.write_text('[1, 2, 3]', encoding='utf-8')
    assert main(['inspect', str(bad_root)]) == 1
    captured = capsys.readouterr()
    assert 'must contain a JSON object' in captured.err

    # 7. Non-dict row value
    bad_row = tmp_path / 'bad_row.json'
    bad_row.write_text(json.dumps({'0': 9.0}), encoding='utf-8')
    assert main(['inspect', str(bad_row)]) == 1
    captured = capsys.readouterr()
    assert 'must be a JSON object' in captured.err

    # 8. Non-dict --dot root
    assert main(['inspect', str(good_file), '--dot', str(bad_root)]) == 1
    captured = capsys.readouterr()
    assert "'--dot'" in captured.err

    # 9. Non-finite JSON output (NaN / Infinity) exits 1 cleanly when --format json
    inf_file = tmp_path / 'inf.json'
    inf_file.write_text('{"0": {"0": Infinity}}', encoding='utf-8')
    assert main(['inspect', str(inf_file), '--format', 'json']) == 1
    captured = capsys.readouterr()
    assert 'Error:' in captured.err

    # 10. Non-JSON-serializable carrier output (StringSemiring produces Python set values) exits 1 cleanly
    str_file = tmp_path / 'str_mat.json'
    str_file.write_text(json.dumps({'0': {'0': 'a'}}), encoding='utf-8')
    assert main(['inspect', str(str_file), '--semiring', 'String', '--power', '0', '--format', 'json']) == 1
    captured = capsys.readouterr()
    assert 'Error:' in captured.err


def test_cli_verify_single_bulk_and_json(capsys) -> None:
    """Verify `algebrax verify` supports positional name, --semiring, --kind/--domain, accurate names, and JSON."""
    # Single semiring via --semiring
    assert main(['verify', '--semiring', 'Tropical']) == 0
    captured = capsys.readouterr()
    assert 'TropicalSemiring' in captured.out
    assert '[PASS]' in captured.out

    # Accurate class names: CliffordAlgebra (never CliffordSemiring) and GaloisField (never GaloisFieldSemiring)
    assert main(['verify', 'Clifford']) == 0
    captured = capsys.readouterr()
    assert 'CliffordAlgebra' in captured.out
    assert 'CliffordSemiring' not in captured.out

    assert main(['verify', 'GaloisField']) == 0
    captured = capsys.readouterr()
    assert 'GaloisField' in captured.out
    assert 'GaloisFieldSemiring' not in captured.out

    # Non-semiring structure via positional name + JSON output
    assert main(['verify', 'so_n', '--format', 'json']) == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed['so_n']['target'] == 'so_n'
    assert parsed['so_n']['passed'] is True
    assert parsed['so_n']['results']

    # Filtered bulk verification across all fields
    assert main(['verify', '--kind', 'field', '--format', 'json']) == 0
    captured = capsys.readouterr()
    parsed_fields = json.loads(captured.out)
    assert set(parsed_fields.keys()) == {'StandardField', 'ModularField', 'GaloisField', 'PAdicField'}
    assert all(item['passed'] for item in parsed_fields.values())

    # Both positional name and --semiring rejected
    assert main(['verify', 'Tropical', '--semiring', 'Boolean']) == 1
    captured = capsys.readouterr()
    assert 'not both' in captured.err

    # Unknown structure exits 1 cleanly
    assert main(['verify', '--semiring', 'UnknownSemiringXYZ']) == 1
    captured = capsys.readouterr()
    assert 'Error loading structure' in captured.err


def test_cli_verify_all_covers_full_registry(capsys) -> None:
    """Verify `verify --all --format json` dynamically covers all 33 semirings and non-semiring structures."""
    assert main(['verify', '--all', '--format', 'json']) == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    expected_keys = set(ax.registry.catalog().keys())
    assert set(parsed.keys()) == expected_keys
    assert all(item['passed'] is True for item in parsed.values())
    assert parsed['Clifford']['target'] == 'CliffordAlgebra'
    assert parsed['GaloisField']['target'] == 'GaloisField'


def test_cli_verify_reports_axiom_failure_and_exits_nonzero(capsys, monkeypatch) -> None:
    """Verify `algebrax verify` exits 1 and prints failing (key, section, axiom) triples on axiom failure."""
    import algebrax.verification as ver_mod

    monkeypatch.setattr(
        ver_mod,
        'verify_structure',
        lambda key, **_kw: {'Semiring': {'add_identity': False, 'mul_identity': True}},
    )

    assert main(['verify', 'Tropical']) == 1
    captured = capsys.readouterr()
    assert '[FAIL]' in captured.out
    assert 'Semiring.add_identity' in captured.out

    assert main(['verify', '--kind', 'field', '--format', 'json']) == 1
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed['GaloisField']['passed'] is False
    assert parsed['GaloisField']['results']['Semiring']['add_identity'] is False

