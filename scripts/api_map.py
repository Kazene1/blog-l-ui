#!/usr/bin/env python3
"""生成 docs/API_MAP.md：前端 UI ↔ 后端路由 / 首屏注入点的唯一接线图。

用法：
    python3 scripts/api_map.py          # 重新生成 docs/API_MAP.md
    python3 scripts/api_map.py --check  # 文档过期时退出码 1（CI / 测试用）

改前端（blog.js / admin.js / index.html）或后端路由后重新生成，
`tests/test_static_integrity.py::test_api_map_up_to_date` 会检查文档是否最新。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "server") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "server"))

STATIC_ROOT = REPO_ROOT / "server" / "static"
DOC_PATH = REPO_ROOT / "docs" / "API_MAP.md"

_API_LITERAL = re.compile(r"/api/[A-Za-z0-9_\-./]*(?:\$\{[^}]*\}[A-Za-z0-9_\-./]*)*")
_SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>(.*?)</script>", re.S | re.I)


def _iter_routes():
    from app import main  # 延迟导入，便于脚本单独运行

    def walk(routes, prefix=""):
        for route in routes:
            if hasattr(route, "original_router"):
                sub_prefix = getattr(getattr(route, "include_context", None), "prefix", "") or ""
                yield from walk(route.original_router.routes, prefix + sub_prefix)
            elif hasattr(route, "methods") and hasattr(route, "path"):
                module = getattr(getattr(route, "endpoint", None), "__module__", "?")
                yield (prefix + route.path, tuple(sorted(route.methods - {"HEAD", "OPTIONS"})), module)

    return sorted(walk(main.app.routes))


def _script_sources():
    """返回 (相对路径, 脚本文本) 列表：.js 整文件，.html 只取 <script> 块。"""
    for path in sorted(STATIC_ROOT.rglob("*")):
        if path.suffix == ".js":
            yield path.relative_to(STATIC_ROOT).as_posix(), path.read_text(encoding="utf-8", errors="ignore")
        elif path.suffix == ".html":
            text = path.read_text(encoding="utf-8", errors="ignore")
            for block in _SCRIPT_BLOCK.findall(text):
                yield path.relative_to(STATIC_ROOT).as_posix(), block


def _path_matches(pattern: str, concrete: str) -> bool:
    pat_segs = pattern.strip("/").split("/")
    con_segs = concrete.strip("/").split("/")
    if len(pat_segs) != len(con_segs):
        return False
    for p, c in zip(pat_segs, con_segs):
        if p.startswith("{") and p.endswith("}"):
            continue
        if p != c:
            return False
    return True


def _js_api_references(routes: list[tuple[str, tuple[str, ...], str]]):
    patterns = {p for p, _, _ in routes}
    refs: dict[str, set[str]] = {}
    for rel, src in _script_sources():
        for match in _API_LITERAL.finditer(src):
            literal = match.group(0)
            concrete = re.sub(r"\$\{[^}]*\}", "x", literal) if "${" in literal else literal
            concrete = concrete.split("?")[0]
            if concrete.endswith("/"):
                concrete += "x"
            best = None
            best_wildcards = None
            for pattern in patterns:
                if _path_matches(pattern, concrete):
                    wildcards = sum(1 for seg in pattern.split("/") if seg.startswith("{") and seg.endswith("}"))
                    if best_wildcards is None or wildcards < best_wildcards:
                        best, best_wildcards = pattern, wildcards
            if best:
                refs.setdefault(best, set()).add(rel)
    return refs


def _merge_by_path(entries):
    """同一路径的多个方法合并成一行：(path, methods, module)。"""
    merged: dict[str, tuple[set[str], str]] = {}
    for path, methods, module in entries:
        slot = merged.setdefault(path, (set(), module))
        slot[0].update(methods)
    return [(path, tuple(sorted(methods)), module) for path, (methods, module) in sorted(merged.items())]


def _md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def build_markdown() -> str:
    from app import page_hooks

    routes = _iter_routes()
    refs = _js_api_references(routes)

    lines: list[str] = [
        "# 前端 ↔ 后端接线图",
        "",
        "> 本文件由 `python3 scripts/api_map.py` 自动生成，不要手改；",
        "> 改完前端 / 后端后重新生成（`tests/test_static_integrity.py::test_api_map_up_to_date` 会检查）。",
        "",
        "## 1. 博客前台首屏注入（server/app/page_hooks.py）",
        "",
        "改 `server/static/blog/index.html` 的布局时，先看这一节：每个 hook 的标记必须在模板里存在，",
        "否则首屏数据会静默变成默认值。",
        "",
        "| Hook | 模板里必须存在的标记 | 说明 |",
        "| --- | --- | --- |",
    ]
    for hook in page_hooks.BLOG_HOOKS:
        targets = "<br>".join(f"`{_md_cell(t)}`" for t in hook.targets)
        lines.append(f"| `{hook.name}` | {targets} | {_md_cell(hook.note)} |")

    lines += [
        "",
        "## 2. 管理后台首屏注入（server/app/page_hooks.py）",
        "",
        "| Hook | 模板里必须存在的标记 | 说明 |",
        "| --- | --- | --- |",
    ]
    for hook in page_hooks.ADMIN_HOOKS:
        targets = "<br>".join(f"`{_md_cell(t)}`" for t in hook.targets)
        lines.append(f"| `{hook.name}` | {targets} | {_md_cell(hook.note)} |")

    lines += [
        "",
        "## 3. 博客前台调用的 API（server/static/blog）",
        "",
        "| API | 方法 | 后端模块 | 前端调用位置 |",
        "| --- | --- | --- | --- |",
    ]
    blog_routes = _merge_by_path([r for r in routes if r[0].startswith("/api/") and not r[0].startswith("/api/admin/")])
    for pattern, methods, module in blog_routes:
        files = sorted(f for f in refs.get(pattern, ()) if f.startswith("blog/") or f.startswith("shared/"))
        files_txt = "、".join(f"`{f}`" for f in files) or "（无直接调用，由首帧数据或其它入口使用）"
        lines.append(f"| `{pattern}` | {', '.join(methods)} | `{module}` | {files_txt} |")

    lines += [
        "",
        "## 4. 管理后台调用的 API（server/static/admin）",
        "",
        "| API | 方法 | 后端模块 | 前端调用位置 |",
        "| --- | --- | --- | --- |",
    ]
    admin_routes = _merge_by_path([r for r in routes if r[0].startswith("/api/admin/")])
    for pattern, methods, module in admin_routes:
        files = sorted(f for f in refs.get(pattern, ()) if f.startswith("admin/"))
        files_txt = "、".join(f"`{f}`" for f in files) or "（无直接调用）"
        lines.append(f"| `{pattern}` | {', '.join(methods)} | `{module}` | {files_txt} |")

    lines += [
        "",
        "## 5. 其它后端路由（静态资源 / 媒体 / 健康检查等）",
        "",
        "| 路径 | 方法 | 后端模块 |",
        "| --- | --- | --- |",
    ]
    other_routes = _merge_by_path([r for r in routes if not r[0].startswith("/api/")])
    for pattern, methods, module in other_routes:
        lines.append(f"| `{pattern}` | {', '.join(methods)} | `{module}` |")

    return "\n".join(lines) + "\n"


def main() -> int:
    text = build_markdown()
    if "--check" in sys.argv:
        current = DOC_PATH.read_text(encoding="utf-8") if DOC_PATH.is_file() else ""
        if current != text:
            print("docs/API_MAP.md 已过期，请运行：python3 scripts/api_map.py", file=sys.stderr)
            return 1
        return 0
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(text, encoding="utf-8")
    print(f"已写入 {DOC_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
