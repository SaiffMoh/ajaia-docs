"""Server-side HTML allowlist. Every save, import, restore and AI result goes through here.

The allowlist mirrors what the editor can produce (Tiptap StarterKit + the formatting pack).
Inline styles are allowed only for three properties, and each value is checked against a
fixed list, so `style` can't be used for overlays, url() loads or layout tricks.
"""
import re

import nh3

ALLOWED_TAGS = {
    # text + structure
    "p", "br", "strong", "b", "em", "i", "u", "s", "span", "mark",
    "h1", "h2", "h3", "ul", "ol", "li",
    "blockquote", "code", "pre", "hr", "a",
    # task lists (Tiptap renders a label + checkbox + div per item)
    "label", "input", "div",
    # tables
    "table", "thead", "tbody", "tr", "th", "td", "colgroup", "col",
}
# "*": set() disables nh3's default generic attributes (title, lang, ...).
ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "*": set(),
    "a": {"href"},
    "p": {"style"},
    "h1": {"style"},
    "h2": {"style"},
    "h3": {"style"},
    "span": {"style"},
    "ul": {"data-type"},
    "li": {"data-type", "data-checked"},
    # `type` is not allowed through: it is forced to checkbox below, so a stored
    # <input> can never become a text/password field (fake login form).
    "input": {"checked"},
    "th": {"colspan", "rowspan", "colwidth"},
    "td": {"colspan", "rowspan", "colwidth"},
}
ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}

# Removed together with their content (not just unwrapped).
DROP_WITH_CONTENT = {"script", "style", "iframe", "object", "embed", "template", "noscript"}

FONT_FAMILIES = {"source serif 4", "inter", "jetbrains mono", "caveat", "serif", "sans-serif", "monospace"}
TEXT_ALIGN = {"left", "center", "right", "justify"}
FONT_SIZE = re.compile(r"^(1[0-9]|[2-6][0-9]|72|[89])px$")  # 8px–72px
INT_ATTR = re.compile(r"^\d{1,2}$")  # colspan/rowspan 0-99
COLWIDTH = re.compile(r"^\d{1,4}(,\d{1,4}){0,19}$")  # Tiptap: "100" or "100,150" for merged cells


def _font_families(value: str) -> list[str] | None:
    """Parse a font-family list; None if any family is outside the allowlist."""
    families = [f.strip().strip("'\"").strip() for f in value.split(",")]
    if not families or not all(f.lower() in FONT_FAMILIES for f in families):
        return None
    return families


def _clean_style(value: str) -> str | None:
    kept: list[str] = []
    for declaration in value.split(";"):
        if ":" not in declaration:
            continue
        prop, _, val = declaration.partition(":")
        prop, val = prop.strip().lower(), val.strip()
        lowered = val.lower()
        if prop == "text-align" and lowered in TEXT_ALIGN:
            kept.append(f"text-align: {lowered}")
        elif prop == "font-size" and FONT_SIZE.match(lowered):
            kept.append(f"font-size: {lowered}")
        elif prop == "font-family" and (families := _font_families(val)):
            # Rebuilt from parsed names, so stray quotes or junk never reach the output.
            kept.append("font-family: " + ", ".join(f'"{f}"' if " " in f else f for f in families))
    return "; ".join(kept) or None


def _attribute_filter(tag: str, attr: str, value: str) -> str | None:
    if attr == "style":
        return _clean_style(value)
    if attr == "data-type":
        return value if value in {"taskList", "taskItem"} else None
    if attr == "data-checked":
        return value if value in {"true", "false"} else None
    if attr in {"colspan", "rowspan"}:
        return value if INT_ATTR.match(value) else None
    if attr == "colwidth":
        return value if COLWIDTH.match(value) else None
    return value


def sanitize_html(html: str) -> str:
    """Strip everything outside the allowlist."""
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        clean_content_tags=DROP_WITH_CONTENT,
        attributes=ALLOWED_ATTRIBUTES,
        attribute_filter=_attribute_filter,
        set_tag_attribute_values={"input": {"type": "checkbox", "disabled": ""}},
        url_schemes=ALLOWED_URL_SCHEMES,
        link_rel="noopener noreferrer",
        strip_comments=True,
    )
