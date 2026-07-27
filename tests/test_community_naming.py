"""Stage F — community naming: no mangled/truncated names, no duplicates (bug 6)."""
import networkx as nx

from graphify.cluster import label_communities_by_hub
from graphify.report import generate
from graphify.label_hygiene import normalize_label


def test_normalize_fixes_the_reported_broken_names():
    assert normalize_label("Slide Over)", strict=False) == "Slide Over"
    assert normalize_label("Email Backfill (Gmail Full", strict=False) == "Email Backfill"
    assert normalize_label("Execution Core Research (Agentic", strict=False) == "Execution Core Research"


def test_hub_labeler_dedupes_colliding_names():
    G = nx.Graph()
    # two communities whose hubs both label "Server", in different dirs
    G.add_node("a_server", label="Server", source_file="api/a/server.ts")
    G.add_node("a_x", label="x")
    G.add_edge("a_server", "a_x")
    G.add_node("b_server", label="Server", source_file="worker/b/server.ts")
    G.add_node("b_y", label="y")
    G.add_edge("b_server", "b_y")
    labels = label_communities_by_hub(G, {0: ["a_server", "a_x"], 1: ["b_server", "b_y"]})
    assert len(set(labels.values())) == 2, f"community names collided: {labels}"


def test_report_dedupes_agent_supplied_labels():
    G = nx.Graph()
    G.add_node("n0", label="alpha", source_file="a.ts", file_type="code")
    G.add_node("n1", label="beta", source_file="b.ts", file_type="code")
    G.add_edge("n0", "n1")
    detection = {"total_files": 2, "total_words": 10, "files": {}}
    # agent handed in a mangled + duplicated label set
    labels = {0: "Slide Over)", 1: "Slide Over)"}
    md = generate(G, {0: ["n0"], 1: ["n1"]}, {0: 0.0, 1: 0.0}, labels,
                  [], [], detection, {"input": 0, "output": 0}, ".")
    assert "Slide Over)" not in md  # mangled trailing paren gone
    # the duplicate was disambiguated — "Slide Over" appears, "Slide Over (2)" too
    assert "Slide Over (2)" in md
