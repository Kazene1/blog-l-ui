"""仓库维护卫生：防止 AI 写出史代码、半成品或丢失交接上下文。"""
from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_APP = REPO_ROOT / "server" / "app"
STATIC_ROOT = REPO_ROOT / "server" / "static"
SCRIPTS_ROOT = REPO_ROOT / "scripts"
DOCS_ROOT = REPO_ROOT / "docs"

_SOURCE_SUFFIXES = {".py", ".js", ".html", ".css", ".sh"}


def _iter_source_files():
    self_path = Path(__file__).resolve()
    for folder in (SERVER_APP, STATIC_ROOT, SCRIPTS_ROOT, REPO_ROOT / "tests"):
        for path in sorted(folder.rglob("*")):
            if path.resolve() == self_path:
                continue  # 本文件自己就是这些标记的定义处
            if path.is_file() and path.suffix in _SOURCE_SUFFIXES and "__pycache__" not in path.parts:
                yield path
    for path in (REPO_ROOT / "install.sh",):
        if path.is_file():
            yield path


def test_maintenance_docs_exist():
    """接手仓库时先读的几份文件必须在，避免上下文丢失后无从恢复。"""
    required = (
        REPO_ROOT / "AGENTS.md",
        DOCS_ROOT / "AI_MAINTENANCE.md",
        DOCS_ROOT / "STATE.md",
        DOCS_ROOT / "REPO_MAP.md",
        DOCS_ROOT / "API_MAP.md",
        SCRIPTS_ROOT / "check_all.sh",
        SCRIPTS_ROOT / "api_map.py",
        SCRIPTS_ROOT / "repo_map.py",
        SERVER_APP / "page_hooks.py",
    )
    missing = [str(p.relative_to(REPO_ROOT)) for p in required if not p.is_file() or p.stat().st_size < 200]
    assert missing == [], f"缺少维护文档 / 脚本：{missing}"


def test_no_todo_fixme_markers():
    """代码里不允许留 TODO / FIXME / HACK：没做完的事写进 docs/STATE.md。"""
    pattern = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
    hits: list[str] = []
    for path in _iter_source_files():
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if pattern.search(line):
                hits.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {line.strip()[:100]}")
    assert hits == [], "源码里出现未完成标记，请删掉或写进 docs/STATE.md：\n" + "\n".join(hits[:20])


def test_no_debug_statements():
    """不留 console.log / debugger / print 调试代码（CLI 入口里的 print 除外）。"""
    bad: list[str] = []
    for path in sorted(STATIC_ROOT.rglob("*.js")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if re.search(r"\bconsole\.log\s*\(|\bdebugger\b", line):
                bad.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {line.strip()[:100]}")
    for path in sorted(SERVER_APP.glob("*.py")):
        source = path.read_text(encoding="utf-8")
        if "def _main(" in source or "__main__" in source:
            continue  # CLI 入口允许 print 到终端
        for lineno, line in enumerate(source.splitlines(), 1):
            if re.search(r"(?<![\w.])print\s*\(", line):
                bad.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {line.strip()[:100]}")
    assert bad == [], "发现调试输出，请删除：\n" + "\n".join(bad[:20])


def test_python_modules_have_docstrings():
    """每个后端 / 测试模块都要有模块级说明，换会话时不用逐个读代码才知道它是干嘛的。"""
    missing: list[str] = []
    for folder in (SERVER_APP, REPO_ROOT / "tests"):
        for path in sorted(folder.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            if not ast.get_docstring(tree):
                missing.append(path.relative_to(REPO_ROOT).as_posix())
    assert missing == [], f"这些 Python 模块缺少模块级 docstring：{missing}"


def test_repo_map_up_to_date():
    """docs/REPO_MAP.md 由 scripts/repo_map.py 生成，结构变化后要重新生成。"""
    spec = importlib.util.spec_from_file_location("repo_map", SCRIPTS_ROOT / "repo_map.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    current = (DOCS_ROOT / "REPO_MAP.md").read_text(encoding="utf-8")
    assert current == module.build_markdown(), "docs/REPO_MAP.md 已过期：python3 scripts/repo_map.py"


def test_check_all_script_covers_required_checks():
    """scripts/check_all.sh 必须包含全部必需检查，改完跑它就等于跑完所有检查。"""
    script = (SCRIPTS_ROOT / "check_all.sh").read_text(encoding="utf-8")
    assert script.startswith("#!/usr/bin/env bash"), "check_all.sh 需要 bash shebang"
    required = (
        "ruff check",
        "compileall",
        "pytest",
        "node --check",
        "bash -n",
        "api_map.py --check",
        "repo_map.py --check",
        "audit_repo.py --check",
        "git diff --check",
    )
    missing = [item for item in required if item not in script]
    assert missing == [], f"scripts/check_all.sh 缺少检查项：{missing}"
