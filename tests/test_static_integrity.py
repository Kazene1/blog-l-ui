"""Static repository integrity checks: assets, HTML IDs, routes, Py3.9 syntax, SharedWindow hygiene."""
from __future__ import annotations

import ast
import importlib.util
import re
from collections import Counter
from pathlib import Path

from app import main

REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC_ROOT = REPO_ROOT / "server" / "static"
HTML_FILES = (
    STATIC_ROOT / "blog" / "index.html",
    STATIC_ROOT / "blog" / "gate.html",
    STATIC_ROOT / "admin" / "index.html",
)


def test_html_local_assets_exist():
    attr_re = re.compile(r"""(?:src|href)=["'](/[^"'#?]+)["']""")
    missing: list[str] = []
    for html_path in HTML_FILES:
        text = html_path.read_text(encoding="utf-8")
        for ref in attr_re.findall(text):
            if ref.startswith("/static/"):
                target = STATIC_ROOT / ref[len("/static/"):]
            elif ref in ("/", "/admin", "/favicon.ico", "/robots.txt"):
                continue
            elif ref.startswith("/api/"):
                continue
            else:
                target = html_path.parent / ref.lstrip("/")
            if not target.is_file():
                missing.append(f"{html_path.relative_to(REPO_ROOT)} -> {ref}")
    assert missing == []


def test_html_has_no_duplicate_ids():
    id_re = re.compile(r"""\bid=["']([^"']+)["']""")
    for html_path in HTML_FILES:
        # Strip inline <script> blocks so JS template strings aren't miscounted as DOM IDs.
        text = re.sub(r"<script\b[^>]*>.*?</script>", "", html_path.read_text(encoding="utf-8"), flags=re.S | re.I)
        counts = Counter(id_re.findall(text))
        dups = {k: v for k, v in counts.items() if v > 1}
        assert dups == {}, f"Duplicate IDs in {html_path.name}: {dups}"


def test_python_39_compatibility():
    py_files = [
        p for folder in (REPO_ROOT / "server" / "app", REPO_ROOT / "scripts")
        for p in sorted(folder.rglob("*.py"))
        if p.is_file()
    ]
    assert py_files
    issues: list[str] = []
    for path in py_files:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(path))
        has_future_annotations = any(
            isinstance(n, ast.ImportFrom) and n.module == "__future__"
            and any(a.name == "annotations" for a in n.names)
            for n in tree.body
        )
        for node in ast.walk(tree):
            if hasattr(ast, "Match") and isinstance(node, ast.Match):
                issues.append(f"{path.name}:{node.lineno} uses match/case (Py3.10+)")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "zip":
                if any(kw.arg == "strict" for kw in node.keywords):
                    issues.append(f"{path.name}:{node.lineno} uses zip(strict=) (Py3.10+)")
            if not has_future_annotations and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                anns = [a.annotation for a in node.args.args + node.args.kwonlyargs if a.annotation is not None]
                if node.returns is not None:
                    anns.append(node.returns)
                for ann in anns:
                    if any(isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr) for sub in ast.walk(ann)):
                        issues.append(f"{path.name}:{node.lineno} uses X | Y annotation without future annotations")
    assert issues == []


def test_no_duplicate_api_routes():
    def walk(routes, prefix=""):
        for r in routes:
            if hasattr(r, "original_router"):
                p = prefix + (getattr(getattr(r, "include_context", None), "prefix", "") or "")
                yield from walk(r.original_router.routes, p)
            elif hasattr(r, "methods") and hasattr(r, "path"):
                for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
                    yield (m, prefix + r.path)

    seen = Counter(walk(main.app.routes))
    dups = {k: v for k, v in seen.items() if v > 1}
    assert dups == {}, f"Duplicate routes: {dups}"
    # Sanity floor: catches a broken include_router() that silently drops routes.
    assert sum(seen.values()) >= 120


def test_shared_window_callers_use_unique_namespaces():
    callers: list[tuple[str, str]] = []
    for path in sorted((REPO_ROOT / "server" / "app").glob("*.py")):
        if path.name == "shared_limits.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "SharedWindow":
                ns = ""
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    ns = node.args[0].value
                for kw in node.keywords:
                    if kw.arg == "namespace" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        ns = kw.value.value
                assert ns, f"{path.name}:{node.lineno} calls SharedWindow() without a namespace"
                callers.append((path.name, ns))
    namespaces = [ns for _, ns in callers]
    assert len(namespaces) == len(set(namespaces)), f"Duplicate SharedWindow namespaces: {callers}"


def test_single_theme_layer_per_surface():
    """每个界面只允许一套主题：旧主题覆盖层 / 配色块不得再出现在其它 CSS 文件里。"""
    css_files = sorted(STATIC_ROOT.rglob("*.css"))
    offenders: list[str] = []
    for path in css_files:
        text = path.read_text(encoding="utf-8")
        if ".flat-admin" in text:
            offenders.append(f"{path.name}: 已删除的 .flat-admin 皮肤类")
        if "body.blog-body" in text and path.name != "blog.css":
            offenders.append(f"{path.name}: 博客主题规则出现在 blog.css 之外")
        if "body.admin-body" in text and path.name not in ("admin.css", "admin-ux.css", "admin-a11y.css"):
            offenders.append(f"{path.name}: 后台主题规则出现在 admin*.css 之外")
        if 'data-palette="' in text and path.name != "m3.css":
            offenders.append(f"{path.name}: 配色表重复定义（只在 shared/m3.css）")
    assert offenders == [], "; ".join(offenders)

    blog = (STATIC_ROOT / "blog" / "blog.css").read_text(encoding="utf-8")
    admin = (STATIC_ROOT / "admin" / "admin.css").read_text(encoding="utf-8")
    assert blog.count("纸页 · 秋叶（视觉语言参考") == 1
    assert admin.count("Admin Flat 主题（后台唯一视觉皮肤") == 1
    assert blog.count('[data-theme="dark"] body.blog-body {') == 1
    assert admin.count('html[data-theme="dark"] body.admin-body {') == 1


def _route_paths() -> list[str]:
    def walk(routes, prefix=""):
        for r in routes:
            if hasattr(r, "original_router"):
                p = prefix + (getattr(getattr(r, "include_context", None), "prefix", "") or "")
                yield from walk(r.original_router.routes, p)
            elif hasattr(r, "methods") and hasattr(r, "path"):
                yield prefix + r.path

    return sorted(set(walk(main.app.routes)))


def _path_matches(pattern: str, concrete: str) -> bool:
    pat = pattern.strip("/").split("/")
    con = concrete.strip("/").split("/")
    if len(pat) != len(con):
        return False
    return all((p.startswith("{") and p.endswith("}")) or p == c for p, c in zip(pat, con))


def test_page_render_hooks_exist_in_templates():
    """改博客 / 后台 HTML 布局时，服务端首屏注入点必须仍然找得到模板标记。"""
    from app import page_hooks

    blog_tpl = (STATIC_ROOT / "blog" / "index.html").read_text(encoding="utf-8")
    admin_tpl = (STATIC_ROOT / "admin" / "index.html").read_text(encoding="utf-8")
    missing = page_hooks.check_targets(page_hooks.BLOG_HOOKS, blog_tpl)
    missing += page_hooks.check_targets(page_hooks.ADMIN_HOOKS, admin_tpl)
    assert missing == [], "首屏注入点找不到模板标记：" + "；".join(missing)
    names = [h.name for h in page_hooks.BLOG_HOOKS + page_hooks.ADMIN_HOOKS]
    assert len(names) == len(set(names)), "page_hooks 里有重名 hook"
    blog_js = (STATIC_ROOT / "blog" / "blog.js").read_text(encoding="utf-8")
    assert "window.__SITE_BOOT__" in blog_js, "blog.js 必须读取首帧数据 window.__SITE_BOOT__"


def test_static_js_api_calls_exist():
    """前端脚本里写死的 /api/... 必须都能在 FastAPI 路由里找到。"""
    paths = _route_paths()
    literal_re = re.compile(r"/api/[A-Za-z0-9_\-./]*(?:\$\{[^}]*\}[A-Za-z0-9_\-./]*)*")
    script_re = re.compile(r"<script\b[^>]*>(.*?)</script>", re.S | re.I)
    bad: list[str] = []
    for path in sorted(STATIC_ROOT.rglob("*")):
        if path.suffix == ".js":
            sources = [path.read_text(encoding="utf-8", errors="ignore")]
        elif path.suffix == ".html":
            text = path.read_text(encoding="utf-8", errors="ignore")
            sources = script_re.findall(text)
        else:
            continue
        for src in sources:
            for m in literal_re.finditer(src):
                literal = m.group(0)
                concrete = re.sub(r"\$\{[^}]*\}", "x", literal) if "${" in literal else literal
                concrete = concrete.split("?")[0]
                if concrete.endswith("/"):
                    concrete += "x"
                if not any(_path_matches(p, concrete) for p in paths):
                    bad.append(f"{path.name}: {literal}")
    assert bad == [], "前端调用了不存在的 API：" + "；".join(bad[:10])


def test_api_map_up_to_date():
    """docs/API_MAP.md 由 scripts/api_map.py 生成，改完前端 / 后端后要重新生成。"""
    spec = importlib.util.spec_from_file_location("api_map", REPO_ROOT / "scripts" / "api_map.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    current = (REPO_ROOT / "docs" / "API_MAP.md").read_text(encoding="utf-8")
    assert current == module.build_markdown(), "docs/API_MAP.md 已过期：python3 scripts/api_map.py"


def test_frontend_id_references_exist():
    """blog.js / admin.js 按 id 找的元素必须仍在对应 index.html 里（或由脚本自己创建）。"""
    pairs = (("blog/blog.js", "blog/index.html"), ("admin/admin.js", "admin/index.html"))
    ref_re = re.compile(
        r"""\$\('#([A-Za-z0-9_-]+)'\)|getElementById\('([A-Za-z0-9_-]+)'\)|querySelector\(\'#([A-Za-z0-9_-]+)"""
    )
    created_re = re.compile(
        r"""\.id\s*=\s*['"]([A-Za-z0-9_-]+)['"]|\bid="([A-Za-z0-9_-]+)"|id:\s*['"]([A-Za-z0-9_-]+)['"]"""
    )
    bad: list[str] = []
    for js_rel, tpl_rel in pairs:
        js = (STATIC_ROOT / js_rel).read_text(encoding="utf-8")
        tpl_ids = set(re.findall(r'id="([A-Za-z0-9_-]+)"', (STATIC_ROOT / tpl_rel).read_text(encoding="utf-8")))
        created = {m for tup in created_re.findall(js) for m in tup if m}
        for tup in ref_re.findall(js):
            el = next((m for m in tup if m), "")
            if el and el not in tpl_ids and el not in created:
                bad.append(f"{js_rel}: #{el}")
    assert bad == [], "前端脚本引用的 id 在模板里找不到：" + "；".join(sorted(set(bad))[:10])
