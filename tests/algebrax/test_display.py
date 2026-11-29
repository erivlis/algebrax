"""
Tests for algebrax.display HTML rendering utilities.
"""

from algebrax.display import display_matrix, display_trie, display_vector, semiring_card
from algebrax.semiring import TropicalSemiring
from algebrax.trie import AlgebraicTrie


def test_display_matrix_html_output():
    """Verify display_matrix produces valid HTML table tags for non-empty and empty matrices."""
    mat = {0: {1: 2.5}, 1: {0: 1.5, 2: 4.0}}
    html = display_matrix(mat, title='Sample Matrix')
    assert 'Sample Matrix' in html
    assert '<table' in html
    assert '2.5' in html

    empty_html = display_matrix({}, title='Empty')
    assert 'empty matrix' in empty_html


def test_display_vector_html_output():
    """Verify display_vector produces HTML table markup for non-empty and empty vectors."""
    vec = {'a': 1.0, 'b': 2.0}
    html = display_vector(vec, title='Vector A')
    assert 'Vector A' in html
    assert '1.0' in html

    empty_html = display_vector({}, title='Empty Vector')
    assert 'empty vector' in empty_html


def test_display_trie_html_output():
    """Verify display_trie produces HTML tree representation for AlgebraicTrie."""
    trie = AlgebraicTrie()
    trie[('a', 'b')] = 10
    html = display_trie(trie)
    assert 'AlgebraicTrie' in html
    assert '10' in html

    empty_trie = AlgebraicTrie()
    empty_html = display_trie(empty_trie)
    assert 'empty AlgebraicTrie' in empty_html


def test_semiring_card_html_output():
    """Verify semiring_card produces HTML summary card with zero and one identities."""
    sem = TropicalSemiring()
    html = semiring_card(sem)
    assert 'TropicalSemiring' in html
    assert 'inf' in html
    assert '0.0' in html
    assert 'Identity' in html


def test_display_escapes_html_payloads():
    """Verify display utilities escape script/HTML payloads in titles, keys, and values."""
    payload = '<script>alert(1)</script>'
    escaped = '&lt;script&gt;alert(1)&lt;/script&gt;'

    mat_html = display_matrix({payload: {payload: payload}}, title=payload)
    assert payload not in mat_html
    assert escaped in mat_html

    empty_mat_html = display_matrix({}, title=payload)
    assert payload not in empty_mat_html
    assert escaped in empty_mat_html

    vec_html = display_vector({payload: payload}, title=payload)
    assert payload not in vec_html
    assert escaped in vec_html

    trie = AlgebraicTrie()
    trie[(payload,)] = payload
    trie_html = display_trie(trie)
    assert payload not in trie_html
    assert escaped in trie_html

    class MaliciousSemiring:
        zero = payload
        one = payload

    card_html = semiring_card(MaliciousSemiring())
    assert payload not in card_html
    assert escaped in card_html


def test_display_matrix_distinguishes_empty_string_from_missing():
    """Verify genuine empty-string entries render distinctly from absent cells."""
    mat = {0: {0: '', 1: 'x'}, 1: {1: 'y'}}
    html = display_matrix(mat)
    # Row 0, col 0 has genuine '' (not missing dot), while row 1, col 0 is absent (&middot;)
    assert "''" in html or '""' in html or '&middot;' in html
    # Specifically, only ONE cell out of 4 is missing (row 1, col 0), not two
    assert html.count('&middot;') == 1


def test_rich_displayable_protocol():
    """Verify RichDisplayable is runtime-checkable and requires _repr_html_ and _repr_latex_."""
    from algebrax.display import RichDisplayable

    class CustomDisplay:
        def _repr_html_(self) -> str:
            return '<div>ok</div>'

        def _repr_latex_(self) -> str:
            return r'$$\text{ok}$$'

    class PartialDisplay:
        def _repr_html_(self) -> str:
            return '<div>partial</div>'

    class PlainObject:
        pass

    assert isinstance(CustomDisplay(), RichDisplayable)
    assert not isinstance(PartialDisplay(), RichDisplayable)
    assert not isinstance(PlainObject(), RichDisplayable)

