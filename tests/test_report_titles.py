"""Stage H — report + HTML titles use the corpus name, not the raw arg/path (bug 8)."""
import networkx as nx

from graphify.report import generate


def test_report_title_resolves_dot_to_corpus_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    G = nx.Graph()
    G.add_node("n0", label="alpha", source_file="a.ts", file_type="code")
    G.add_node("n1", label="beta", source_file="b.ts", file_type="code")
    G.add_edge("n0", "n1")
    detection = {"total_files": 2, "total_words": 10, "files": {}}
    md = generate(G, {0: ["n0", "n1"]}, {0: 1.0}, {0: "core"},
                  [], [], detection, {"input": 0, "output": 0}, ".")
    first = md.splitlines()[0]
    assert first.startswith("# Graph Report - ")
    assert " - .  (" not in first, "raw '.' arg leaked into the title"
    assert tmp_path.name in first
