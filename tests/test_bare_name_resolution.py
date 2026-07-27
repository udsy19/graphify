"""Stage C — cross-file resolution must be callable/import aware, not bare-name (bug 1)."""
from pathlib import Path

from graphify.extract import extract


def _calls(r):
    return [(e["source"], e["target"]) for e in r["edges"]
            if e["relation"] in ("calls", "indirect_call")]


def test_single_char_callee_makes_no_cross_file_bridge(tmp_path):
    # `e` defined in one file must not become the target of every other file's `e(...)`.
    (tmp_path / "err.ts").write_text("export function e(): number { return 1; }\n")
    (tmp_path / "a.ts").write_text("export function a(): number { return e(); }\n")
    (tmp_path / "b.ts").write_text("export function b(): number { return e(); }\n")
    r = extract(sorted(tmp_path.glob("*.ts")), cache_root=tmp_path, parallel=False)
    e_ids = {n["id"] for n in r["nodes"] if n["label"] == "e()"}
    cross = [(s, t) for s, t in _calls(r) if t in e_ids and not s.startswith("err")]
    assert cross == [], f"single-char callee bridged cross-file: {cross}"


def test_data_const_is_never_a_call_target(tmp_path):
    # A `const buffer = …` data node must not be a cross-file call target even if
    # another file writes `buffer(...)`.
    (tmp_path / "store.ts").write_text('export const buffer = new Uint8Array(0);\n')
    (tmp_path / "user.ts").write_text(
        'import { buffer } from "./store";\n'
        'export function use(): unknown { return (buffer as any)(); }\n')
    r = extract(sorted(tmp_path.glob("*.ts")), cache_root=tmp_path, parallel=False)
    buf_ids = {n["id"] for n in r["nodes"] if n["label"] == "buffer"}
    call_targets = {t for _, t in _calls(r)}
    assert not (buf_ids & call_targets), "a data const must not be a call target"


def test_python_data_global_is_never_a_call_target(tmp_path):
    # The callable guard applies to Python too: a module-level data global must
    # not be a cross-file call target, even though Python keeps the #1553 lenient
    # single-candidate resolution for real functions.
    (tmp_path / "conf.py").write_text("settings = {}\n")
    (tmp_path / "user.py").write_text("def run():\n    return settings()\n")
    r = extract(sorted(tmp_path.glob("*.py")), cache_root=tmp_path, parallel=False)
    data_ids = {n["id"] for n in r["nodes"] if n["label"] == "settings"}
    call_targets = {t for _, t in _calls(r)}
    assert not (data_ids & call_targets), "a Python data global must not be a call target"


def test_legit_imported_call_still_resolves(tmp_path):
    # Guard: a normal named function imported and called still resolves EXTRACTED.
    (tmp_path / "svc.ts").write_text("export function chargeCard(n: number): boolean { return true; }\n")
    (tmp_path / "order.ts").write_text(
        'import { chargeCard } from "./svc";\n'
        'export function pay(): boolean { return chargeCard(1); }\n')
    r = extract(sorted(tmp_path.glob("*.ts")), cache_root=tmp_path, parallel=False)
    tgt = next(n["id"] for n in r["nodes"] if n["label"] == "chargeCard()")
    assert any(t == tgt and s.startswith("order") for s, t in _calls(r)), \
        "a legitimately-imported call must still resolve"
