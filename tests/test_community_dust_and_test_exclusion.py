"""Stage E — dust-merge, honest singleton cohesion, test-node exclusion (bug 5)."""
import networkx as nx

from graphify.build import build_from_json
from graphify.cluster import cluster, cohesion_score, _merge_dust
from graphify.analyze import god_nodes, _is_test_node
from graphify.extract import extract


def test_singleton_cohesion_is_zero_not_one():
    G = nx.Graph()
    G.add_node("solo")
    assert cohesion_score(G, ["solo"]) == 0.0


def test_dust_merges_into_strongest_neighbor():
    G = nx.Graph()
    # a big community {a,b,c,d} and a dust node e attached to it
    for u, v in [("a", "b"), ("b", "c"), ("c", "d"), ("a", "c"), ("d", "e")]:
        G.add_edge(u, v)
    merged = _merge_dust(G, [["a", "b", "c", "d"], ["e"]])
    # e folds into the neighbor community; no sub-3 community remains
    assert all(len(c) >= 3 for c in merged)
    assert any("e" in c for c in merged)


def test_cluster_produces_no_dust_when_connected():
    G = nx.Graph()
    for i in range(6):
        G.add_edge(f"n{i}", f"n{(i + 1) % 6}")  # a ring
    G.add_edge("n0", "n3")
    communities = cluster(G)
    tiny = [c for c in communities.values() if 0 < len(c) < 3]
    assert tiny == [], f"dust communities survived: {tiny}"


def test_test_nodes_excluded_from_god_nodes(tmp_path):
    # A widely-called test helper vs a prod function called from several places.
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "pay.ts").write_text("export function chargeCard(n: number): boolean { return true; }\n")
    (tmp_path / "tests" / "helpers.test.ts").write_text("export function freshDb(): number { return 1; }\n")
    callers = ""
    for i in range(6):
        (tmp_path / "tests" / f"case{i}.test.ts").write_text(
            'import { freshDb } from "./helpers.test";\n'
            'import { chargeCard } from "../src/pay";\n'
            f'export function c{i}(): number {{ freshDb(); chargeCard(1); return {i}; }}\n')
    r = extract(sorted(tmp_path.rglob("*.ts")), cache_root=tmp_path, parallel=False)
    G = build_from_json(r, root=tmp_path)
    fresh = next(n for n, a in G.nodes(data=True) if a.get("label") == "freshDb()")
    assert _is_test_node(G, fresh) is True
    labels = [g["label"] for g in god_nodes(G)]
    assert "freshDb()" not in labels, f"test scaffolding must not rank as a god node: {labels}"
