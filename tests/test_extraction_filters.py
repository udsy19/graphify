"""Stage A — extraction granularity + label hygiene (bugs 3a–3d)."""
from pathlib import Path

from graphify.extract import extract
from graphify.label_hygiene import normalize_label


def _labels(r):
    return [n.get("label") for n in r["nodes"]]


# ---- 3d: normalize_label ----------------------------------------------------

def test_normalize_strips_unbalanced_trailing_paren():
    assert normalize_label("Slide Over)") == "Slide Over"


def test_normalize_cuts_dangling_open_paren():
    assert normalize_label("Email Backfill (Gmail Full") == "Email Backfill"
    assert normalize_label("Execution Core Research (Agentic") == "Execution Core Research"


def test_normalize_keeps_balanced_parens():
    assert normalize_label("Cold Start (Attack 1)", strict=False) == "Cold Start (Attack 1)"


def test_normalize_collapses_whitespace_and_trailing_comma():
    raw = "Exit when the Electron parent dies without delivering a signal (force     quit,"
    # strict (code): dropped as prose
    assert normalize_label(raw, strict=True) == ""
    # non-strict (rationale): repaired — no doubled spaces, no dangling paren/comma
    # (the malformed `(force     quit,` tail is stripped as an unbalanced paren).
    out = normalize_label(raw, strict=False)
    assert out and "  " not in out and not out.endswith((",", "("))
    assert out == "Exit when the Electron parent dies without delivering a signal"


def test_normalize_rejects_destructuring_pattern():
    assert normalize_label("{ sent, enqueueProposedActions, proposeAction, complete }") == ""


def test_normalize_caps_length():
    assert len(normalize_label("word " * 40, strict=False)) <= 80


def test_normalize_keeps_normal_symbol():
    assert normalize_label("finalizeMeetingTranscript()") == "finalizeMeetingTranscript()"


# ---- 3b: builtin / stdlib type refs (Swift) --------------------------------

def test_swift_builtin_type_refs_are_not_nodes(tmp_path):
    (tmp_path / "m.swift").write_text(
        "import AppKit\n"
        "class Widget {\n"
        "    let name: String = \"\"\n"
        "    let count: Int32 = 0\n"
        "    func fail() -> Never { fatalError() }\n"
        "}\n"
    )
    r = extract(sorted(tmp_path.glob("*.swift")), cache_root=tmp_path, parallel=False)
    labels = set(_labels(r))
    for builtin in ("String", "Int32", "Never"):
        assert builtin not in labels, f"{builtin!r} is a Swift builtin type, must not be a node"
    assert "Widget" in labels, "the user class must still be a node"
    # (AppKit stays as an import/module node — that's a real dependency edge;
    #  framework nodes are excluded from god-nodes/communities downstream.)


# ---- 3c: config JSON collapses ---------------------------------------------

def test_package_json_collapses_to_file_plus_deps(tmp_path):
    (tmp_path / "package.json").write_text(
        '{\n'
        '  "name": "demo",\n'
        '  "scripts": { "build": "tsc", "dev": "vite" },\n'
        '  "dependencies": { "react": "^19", "zod": "^3", "ws": "^8" }\n'
        '}\n'
    )
    r = extract([tmp_path / "package.json"], cache_root=tmp_path, parallel=False)
    labels = _labels(r)
    # per-key config nodes are gone
    for key in ("name", "scripts", "build", "dev", "$schema"):
        assert key not in labels, f"config key {key!r} must not be a node"
    # per-package nodes are gone
    for pkg in ("react", "zod", "ws"):
        assert pkg not in labels, f"npm package {pkg!r} must not be its own node"
    # one dependencies node with packages as an attribute
    dep_nodes = [n for n in r["nodes"] if n.get("label") == "dependencies"]
    assert len(dep_nodes) == 1
    assert set(dep_nodes[0].get("packages", [])) == {"react", "zod", "ws"}
