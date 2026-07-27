"""The extractor-version salt must namespace AND sweep the AST cache, so a
semantics change re-extracts instead of replaying stale cached results (process
req: extractor_version). The cache-dir contract is the deterministic proof; the
real-world end-to-end proof is the erys cache, where the fixed run left only
`cache/ast/v0.9.28+resolution-extraction-fixes-1` and swept the old `v0.9.28`."""
import graphify.cache as C


def test_version_namespaces_and_sweeps_ast_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "_EXTRACTOR_VERSION", "verA")
    dA = C.cache_dir(root=tmp_path, kind="ast")
    (dA / "entry.json").write_text("{}")  # a cached entry under version A
    assert dA.name == "vverA"

    # Bump the version → a DIFFERENT namespace, and the stale vA is swept so its
    # entries can never mask a re-extraction under the new semantics.
    monkeypatch.setattr(C, "_EXTRACTOR_VERSION", "verB")
    dB = C.cache_dir(root=tmp_path, kind="ast")
    assert dB.name == "vverB" and dB != dA
    assert not dA.exists(), "stale-version AST cache must be swept on a version bump"


def test_semantic_cache_is_not_version_swept(tmp_path, monkeypatch):
    # Semantic entries are deliberately NOT version-namespaced (re-billing LLM
    # extraction on every release is wrong) — a version bump must leave them.
    monkeypatch.setattr(C, "_EXTRACTOR_VERSION", "verA")
    ds = C.cache_dir(root=tmp_path, kind="semantic")
    (ds / "entry.json").write_text("{}")
    monkeypatch.setattr(C, "_EXTRACTOR_VERSION", "verB")
    assert C.cache_dir(root=tmp_path, kind="semantic") == ds
    assert (ds / "entry.json").exists()
