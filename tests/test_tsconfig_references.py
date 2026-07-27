"""Stage B — import resolution (bug 2).

The headline fix: a solution-style tsconfig (root has only `references`, the
aliases live in the referenced sub-project configs) must still resolve
`~alias/*` imports. This is the erys layout — tsconfig.node.json / tsconfig.web.json.
"""
import json
from pathlib import Path

from graphify.extract import extract
from graphify.extractors.resolution import _TSCONFIG_ALIAS_CACHE


def _imports(r):
    return [e for e in r["edges"] if e["relation"] in ("imports", "imports_from")]


def test_solution_style_tsconfig_references_resolve_aliases(tmp_path):
    _TSCONFIG_ALIAS_CACHE.clear()
    (tmp_path / "tsconfig.json").write_text(json.dumps(
        {"files": [], "references": [{"path": "./tsconfig.node.json"},
                                     {"path": "./tsconfig.web.json"}]}))
    (tmp_path / "tsconfig.node.json").write_text(json.dumps(
        {"compilerOptions": {"baseUrl": ".",
                             "paths": {"~main/*": ["src/main/*"], "~shared/*": ["src/shared/*"]}}}))
    (tmp_path / "tsconfig.web.json").write_text(json.dumps(
        {"compilerOptions": {"baseUrl": ".", "paths": {"~renderer/*": ["src/renderer/*"]}}}))
    (tmp_path / "src" / "main").mkdir(parents=True)
    (tmp_path / "src" / "shared").mkdir(parents=True)
    (tmp_path / "src" / "shared" / "types.ts").write_text("export type Foo = { a: number };\n")
    (tmp_path / "src" / "main" / "b.ts").write_text("export function bee(): number { return 1; }\n")
    (tmp_path / "src" / "main" / "a.ts").write_text(
        'import { bee } from "~main/b";\n'
        'import type { Foo } from "~shared/types";\n'
        'export function ay(): number { return bee(); }\n')

    r = extract(sorted(tmp_path.rglob("*.ts")), cache_root=tmp_path, parallel=False)
    targets = {e["target"] for e in _imports(r)}
    # Both `~main/*` and `~shared/*` aliases (defined only in the referenced
    # config) resolved to real file/symbol nodes instead of dangling.
    assert "src_main_b" in targets
    assert "src_shared_types" in targets
    assert any(t.endswith("_bee") for t in targets)


def test_swift_scoped_import_resolves_top_module(tmp_path):
    (tmp_path / "m.swift").write_text(
        "import struct MyModule.Widget\n"
        "import AppKit\n"
        "class C {}\n")
    r = extract([tmp_path / "m.swift"], cache_root=tmp_path, parallel=False)
    imports = {e["target"] for e in r["edges"] if e["relation"] == "imports"}
    labels = {n["id"]: n["label"] for n in r["nodes"]}
    # `import struct MyModule.Widget` binds the TOP module, not the kind keyword.
    assert any(labels.get(t) == "MyModule" for t in imports), \
        f"scoped import top module not captured: {[labels.get(t) for t in imports]}"
