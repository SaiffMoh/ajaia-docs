"""Unit tests for the HTML allowlist (no DB). Formatting the editor produces must survive;
anything that could run script, load resources or restyle the page must not."""
import pytest

from app.core.sanitize import sanitize_html


@pytest.mark.parametrize(
    "html",
    [
        '<p style="text-align: center">Centered</p>',
        '<h2 style="text-align: right">Right</h2>',
        '<p><span style="font-family: Inter">Sans</span></p>',
        '<p><span style="font-family: &quot;Source Serif 4&quot;">Serif</span></p>',
        '<p><span style="font-size: 24px">Big</span></p>',
        "<p><mark>Highlighted</mark></p>",
        '<ul data-type="taskList"><li data-type="taskItem" data-checked="true"><label><input type="checkbox" checked=""></label><div><p>Done</p></div></li></ul>',
        '<table><tbody><tr><th colspan="1" rowspan="1"><p>H</p></th></tr><tr><td colspan="2" rowspan="1"><p>C</p></td></tr></tbody></table>',
        "<pre><code>print(1)</code></pre>",
        "<blockquote><p>Quote</p></blockquote>",
        "<hr>",
    ],
)
def test_editor_formatting_survives(html):
    cleaned = sanitize_html(html)
    # Every distinctive token of the input is still there.
    for token in ("text-align", "font-family", "font-size", "mark", "taskItem", "data-checked", "colspan", "pre", "blockquote", "hr"):
        if token in html:
            assert token in cleaned, (token, cleaned)


def test_font_family_outside_allowlist_is_dropped():
    assert "font-family" not in sanitize_html('<p><span style="font-family: Comic Sans MS">x</span></p>')


@pytest.mark.parametrize(
    "style",
    [
        "position: fixed; inset: 0",
        "background-image: url(https://evil.test/x.png)",
        "font-size: 9999px",
        "text-align: expression(alert(1))",
        "font-family: x; behavior: url(x.htc)",
    ],
)
def test_dangerous_or_unknown_styles_are_dropped(style):
    cleaned = sanitize_html(f'<p style="{style}">x</p>')
    assert "style" not in cleaned
    assert "url(" not in cleaned


def test_mixed_style_keeps_only_allowed_declarations():
    cleaned = sanitize_html('<p style="text-align: center; position: absolute; color: red">x</p>')
    assert 'style="text-align: center"' in cleaned
    assert "position" not in cleaned and "color" not in cleaned


@pytest.mark.parametrize(
    "html, forbidden",
    [
        ("<script>alert(1)</script><p>ok</p>", "alert"),
        ("<style>body{display:none}</style><p>ok</p>", "display"),
        ('<iframe src="https://evil.test"></iframe><p>ok</p>', "iframe"),
        ('<input type="text" value="phish">', 'type="text"'),
        ('<li data-type="evil" data-checked="maybe">x</li>', "evil"),
        ('<td colspan="1;x">x</td>', "1;x"),
        ('<p onclick="alert(1)">x</p>', "onclick"),
        ('<a href="javascript:alert(1)">x</a>', "javascript"),
    ],
)
def test_attack_vectors_are_removed(html, forbidden):
    assert forbidden not in sanitize_html(html)


@pytest.mark.parametrize(
    "html",
    ['<input type="text" placeholder="Password">', '<input TYPE="PASSWORD" name="p">', "<input>"],
)
def test_any_input_becomes_a_disabled_checkbox(html):
    cleaned = sanitize_html(html)
    assert 'type="checkbox"' in cleaned
    assert "disabled" in cleaned
    assert "text" not in cleaned and "password" not in cleaned.lower() and "placeholder" not in cleaned


def test_font_family_is_rebuilt_from_parsed_names():
    cleaned = sanitize_html("<p><span style=\"font-family: inter'\">x</span></p>")
    assert "inter'" not in cleaned
    assert "font-family: inter" in cleaned


def test_merged_cell_colwidth_survives_but_junk_does_not():
    assert 'colwidth="100,150"' in sanitize_html('<table><tr><td colwidth="100,150">x</td></tr></table>')
    assert "colwidth" not in sanitize_html('<table><tr><td colwidth="100;x">x</td></tr></table>')
