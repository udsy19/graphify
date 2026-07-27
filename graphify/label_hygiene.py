"""Display-label hygiene.

Both extraction paths (the Gemini/library LLM and the orchestrating agent that
writes chunk JSONs) can emit malformed node labels: prose fragments, truncated
parentheticals, destructuring patterns, doubled whitespace, trailing commas.
``normalize_label`` is the single pure normalizer applied at build time so the
graph never carries them, regardless of who produced the label. See bug 3d/6.
"""
from __future__ import annotations

import re

_WS = re.compile(r"\s+")
_MAX_LABEL_LEN = 80


def _balance_parens(s: str) -> str:
    """Strip an unbalanced parenthetical: a dangling ``(tail`` is cut at the
    ``(``; an unmatched ``)`` is cut at the ``)``. Balanced parens are kept."""
    depth = 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                return s[:i].rstrip()
            depth -= 1
    if depth > 0:  # unmatched '(' remains — cut at the last unmatched open
        d = 0
        pos = None
        for i, ch in enumerate(s):
            if ch == "(":
                if d == 0:
                    pos = i
                d += 1
            elif ch == ")":
                d -= 1
        if pos is not None:
            return s[:pos].rstrip()
    return s


def normalize_label(label: str, *, strict: bool = True) -> str:
    """Return a cleaned display label, or ``""`` if it's unsalvageable.

    ``strict`` (code/document nodes): reject destructuring patterns and prose.
    Non-strict (rationale/concept nodes): keep phrasing, just clean + cap length.
    """
    if not label or not isinstance(label, str):
        return ""
    s = label.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    s = "".join(ch for ch in s if ch >= " ")  # drop remaining control chars
    s = _WS.sub(" ", s).strip()
    if not s:
        return ""
    # A `{ a, b, c }` destructuring dump is not an entity.
    if s.startswith("{") and s.endswith("}"):
        return ""
    s = s.strip("{}").strip()
    s = _balance_parens(s)
    s = s.rstrip(" ,.;:-")
    if not s:
        return ""
    if len(s) > _MAX_LABEL_LEN:
        s = s[:_MAX_LABEL_LEN].rsplit(" ", 1)[0].rstrip(" ,.;:-")
    if strict and len(s.split()) >= 8:
        # A code symbol's display label is an identifier, never an 8+-word phrase.
        # At that length it's prose the extractor mislabeled — drop it.
        return ""
    return s.strip()
