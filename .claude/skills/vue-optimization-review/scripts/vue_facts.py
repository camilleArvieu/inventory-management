#!/usr/bin/env python3
"""Deterministic facts about a Vue 3 source tree, for the vue-optimization-review skill.

Why this exists: a model reading dozens of files will skim some and misremember counts.
This script does the countable part (sizes, key usage, duplicated CSS, duplicated helper
names, unreferenced components, CLAUDE.md rule candidates) so two runs agree on the facts
and the model spends its effort on interpretation.

Usage:  python3 vue_facts.py <src_dir> [--format json|md]
Stdlib only, read-only, no network.

Limitation: it assumes the SFC convention that top-level <template>/<script>/<style> tags
start at column 0 (true for this repo). Findings are *candidates* for the model to verify
by reading the cited lines; they are not conclusions.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕]")
INDEX_KEYS = {"index", "idx", "i"}
# Names too generic to count as "duplicated logic".
TRIVIAL_NAMES = {
    "props", "emit", "emits", "data", "loading", "error", "setup", "router", "route",
    "response", "result", "params", "filters", "close", "open", "i", "e", "t", "k", "v",
}


def split_blocks(lines):
    """Return {'template': (start, end), 'script': (...), 'style': [(...), ...]} using 1-based
    inclusive line numbers of the *content* between column-0 tags."""
    blocks = {"template": None, "script": None, "style": []}
    open_tag, start = None, 0
    for n, line in enumerate(lines, 1):
        if open_tag is None:
            m = re.match(r"<(template|script|style)\b", line)
            if m and not line.rstrip().endswith(f"</{m.group(1)}>"):
                open_tag, start = m.group(1), n + 1
        elif re.match(rf"</{open_tag}>", line):
            span = (start, n - 1)
            if open_tag == "style":
                blocks["style"].append(span)
            else:
                blocks[open_tag] = span
            open_tag = None
    return blocks


def slice_lines(lines, span):
    return lines[span[0] - 1 : span[1]] if span else []


def api_style(script_header, script_text):
    if script_header and "setup" in script_header:
        return "script-setup"
    if re.search(r"export default\s*{[\s\S]*?\bsetup\s*\(", script_text):
        return "options+setup()"
    if "export default" in script_text:
        return "options-api"
    return "none"


def analyze_vue(path, rel):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    blocks = split_blocks(lines)
    tpl_lines = slice_lines(lines, blocks["template"])
    script_lines = slice_lines(lines, blocks["script"])
    style_text = "\n".join("\n".join(slice_lines(lines, s)) for s in blocks["style"])
    script_header = next((l for l in lines if l.startswith("<script")), "")
    info = {
        "file": rel,
        "lines_total": len(lines),
        "lines_template": len(tpl_lines),
        "lines_script": len(script_lines),
        "lines_style": sum(s[1] - s[0] + 1 for s in blocks["style"]),
        "api_style": api_style(script_header, "\n".join(script_lines)),
        "index_or_missing_keys": [],
        "template_formatting_calls": [],
        "getmonth_without_validation": [],
        "emoji_lines": [],
    }
    t0 = blocks["template"][0] if blocks["template"] else 1

    # v-for keys: look at the element's opening tag (this line plus the next 3).
    for off, line in enumerate(tpl_lines):
        m = re.search(r'v-for="\s*\(?\s*([^")]*?)\s*\)?\s+(?:in|of)\s+', line)
        if not m:
            continue
        n = t0 + off
        window = " ".join(tpl_lines[off : off + 4])
        km = re.search(r':key="([^"]+)"', window)
        vars_ = [v.strip() for v in m.group(1).split(",")]
        idx_var = vars_[1] if len(vars_) > 1 else None
        if not km:
            info["index_or_missing_keys"].append({"line": n, "issue": "missing :key"})
        else:
            key = km.group(1).strip()
            if key in INDEX_KEYS or (idx_var and key == idx_var):
                info["index_or_missing_keys"].append({"line": n, "issue": f":key={key} (index)"})

    # Work done on every render: formatting / Date construction / function calls in templates.
    for off, line in enumerate(tpl_lines):
        if re.search(r"toLocale(?:Date|Time)?String\(|new Date\(|Intl\.", line):
            info["template_formatting_calls"].append({"line": t0 + off, "text": line.strip()[:120]})

    # CLAUDE.md rule: validate dates before .getMonth().
    s0 = blocks["script"][0] if blocks["script"] else 1
    for off, line in enumerate(script_lines):
        if ".getMonth(" in line:
            # Look on both sides: validation often follows the date construction
            # (e.g. `const d = new Date(x)` / `getMonth()` / `if (isNaN(d))` guard
            # a few lines later). A backward-only window gave a false positive.
            context = "\n".join(script_lines[max(0, off - 6) : off + 7])
            if not re.search(r"isNaN|isValid|Number\.isNaN", context):
                info["getmonth_without_validation"].append(s0 + off)

    for n, line in enumerate(lines, 1):
        if EMOJI_RE.search(line):
            info["emoji_lines"].append(n)

    info["_style_text"] = style_text
    info["_script_text"] = "\n".join(script_lines)
    return info


def css_rules(style_text):
    rules = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", style_text):
        sel = " ".join(sel.split())
        body = " ".join(body.split())
        if sel and body and not sel.startswith("@"):
            rules.append((sel, body))
    return rules


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src_dir")
    ap.add_argument("--format", choices=["json", "md"], default="json")
    args = ap.parse_args()

    root = Path(args.src_dir).resolve()
    if not root.is_dir():
        sys.exit(f"error: {root} is not a directory. Pass the Vue source folder, e.g. client/src")
    vue_files = sorted(p for p in root.rglob("*.vue") if "node_modules" not in p.parts)
    js_files = sorted(p for p in root.rglob("*.js") if "node_modules" not in p.parts)
    if not vue_files:
        sys.exit(f"error: no .vue files under {root}")

    files = [analyze_vue(p, str(p.relative_to(root))) for p in vue_files]

    # Duplicated CSS rules (identical selector + body in 2+ files).
    css_index = defaultdict(set)
    for f in files:
        for sel, body in css_rules(f["_style_text"]):
            if len(body) > 40:
                css_index[(sel, body)].add(f["file"])
    dup_css = sorted(
        ({"selector": s, "declarations_chars": len(b), "files": sorted(fs)}
         for (s, b), fs in css_index.items() if len(fs) >= 2),
        key=lambda d: -(len(d["files"]) * d["declarations_chars"]),
    )[:25]

    # Helper names defined in 2+ files (candidates for a shared composable/util).
    name_index = defaultdict(set)
    name_re = re.compile(r"(?:const|let|function)\s+([A-Za-z_]\w*)\s*(?:=|\()")
    for f in files:
        for name in set(name_re.findall(f["_script_text"])):
            name_index[name].add(f["file"])
    for p in js_files:
        for name in set(name_re.findall(p.read_text(encoding="utf-8"))):
            name_index[name].add(str(p.relative_to(root)))
    dup_names = sorted(
        ({"name": n, "files": sorted(fs)} for n, fs in name_index.items()
         if len(fs) >= 2 and n not in TRIVIAL_NAMES),
        key=lambda d: -len(d["files"]),
    )[:30]

    # Which .vue files are imported anywhere, and how (static vs dynamic import).
    all_text = {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in vue_files + js_files}
    unreferenced, static_route_views = [], []
    for f in files:
        base = Path(f["file"]).name
        pat = re.compile(r"""['"][^'"]*/""" + re.escape(base) + r"""['"]""")
        refs = [k for k, t in all_text.items() if k != f["file"] and pat.search(t)]
        if not refs and base != "App.vue":
            unreferenced.append(f["file"])
        for k in refs:
            t = all_text[k]
            if k.endswith(".js") and re.search(r"import\s+\w+\s+from\s+['\"][^'\"]*/" + re.escape(base), t):
                static_route_views.append({"component": f["file"], "imported_statically_in": k})

    emoji_js = []
    for p in js_files:
        if "locales" in p.parts:
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if EMOJI_RE.search(line):
                    emoji_js.append({"file": str(p.relative_to(root)), "line": n})

    for f in files:
        f.pop("_style_text"), f.pop("_script_text")

    out = {
        "src_dir": str(root),
        "vue_file_count": len(files),
        "files": sorted(files, key=lambda f: -f["lines_total"]),
        "api_style_counts": {s: sum(1 for f in files if f["api_style"] == s)
                             for s in sorted({f["api_style"] for f in files})},
        "duplicated_css_rules": dup_css,
        "helper_names_defined_in_multiple_files": dup_names,
        "vue_files_not_imported_anywhere": unreferenced,
        "static_imports_of_vue_files_in_js": static_route_views,
        "emoji_in_locale_files": emoji_js,
        "note": "All entries are candidates. Open each cited file:line and verify before reporting.",
    }

    if args.format == "json":
        json.dump(out, sys.stdout, indent=2)
        print()
        return

    print(f"# Vue facts for {root} ({len(files)} .vue files)\n")
    print("| File | Lines | tpl | script | style | API style |\n|---|---|---|---|---|---|")
    for f in out["files"]:
        print(f"| {f['file']} | {f['lines_total']} | {f['lines_template']} | {f['lines_script']} | {f['lines_style']} | {f['api_style']} |")
    print(f"\nAPI styles: {out['api_style_counts']}")
    print("\n## Duplicated CSS rules (selector: files)")
    for d in out["duplicated_css_rules"]:
        print(f"- {d['selector']}: {', '.join(d['files'])}")
    print("\n## Helper names defined in 2+ files")
    for d in out["helper_names_defined_in_multiple_files"]:
        print(f"- {d['name']}: {', '.join(d['files'])}")
    print("\n## Static imports of .vue files in JS (candidates for lazy loading)")
    for d in out["static_imports_of_vue_files_in_js"]:
        print(f"- {d['component']} <- {d['imported_statically_in']}")
    print(f"\n## Not imported anywhere: {out['vue_files_not_imported_anywhere']}")
    print("\n## Per-file candidates")
    for f in out["files"]:
        for k, label in [("index_or_missing_keys", "v-for key"), ("template_formatting_calls", "template formatting"),
                         ("getmonth_without_validation", "getMonth w/o validation"), ("emoji_lines", "emoji")]:
            if f[k]:
                print(f"- {f['file']}: {label}: {f[k]}")


if __name__ == "__main__":
    main()
