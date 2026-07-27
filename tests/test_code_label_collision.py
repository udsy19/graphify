"""Stage D — colliding code-symbol labels get qualified on display (bug 4)."""
from pathlib import Path

from graphify.build import build_from_json, _code_label_reassignments
from graphify.extract import extract


def test_colliding_helper_labels_are_qualified(tmp_path):
    for sub in ("aa", "bb", "cc"):
        d = tmp_path / sub
        d.mkdir()
        (d / "helpers.ts").write_text("export function freshDb(): number { return 1; }\n")
    r = extract(sorted(tmp_path.rglob("*.ts")), cache_root=tmp_path, parallel=False)
    G = build_from_json(r, root=tmp_path)
    labels = [d.get("label") for _, d in G.nodes(data=True) if str(d.get("label", "")).startswith("freshDb()")]
    # Three distinct freshDb symbols → three DISTINCT display labels (qualified),
    # never the same bare "freshDb()" printed thrice.
    assert len(labels) == 3
    assert len(set(labels)) == 3, f"collision not disambiguated: {labels}"
    assert all("(" in l for l in labels), f"labels not qualified: {labels}"


def test_unique_label_stays_bare():
    items = [("n1", "solo()", "a/x.ts"), ("n2", "other()", "b/y.ts")]
    assert _code_label_reassignments(items) == {}


def test_file_node_labels_are_not_touched():
    # only code symbols get the treatment; file nodes are handled separately
    items = [("f1", "index.ts", "a/index.ts"), ("f2", "index.ts", "b/index.ts")]
    assert _code_label_reassignments(items) == {}
