#!/usr/bin/env python3
"""生成 docs/REPO_MAP.md：整仓速览（模块 / 行数 / 路由数 / 静态资源 / 测试 / 脚本）。

上下文被压缩或换会话时，先读这份文件就能知道每个文件是干什么的。
用法：
    python3 scripts/repo_map.py          # 重新生成
    python3 scripts/repo_map.py --check  # 文档过期时退出码 1
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOC_PATH = REPO_ROOT / "docs" / "REPO_MAP.md"
SERVER_APP = REPO_ROOT / "server" / "app"
STATIC_ROOT = REPO_ROOT / "server" / "static"
TESTS_ROOT = REPO_ROOT / "tests"
SCRIPTS_ROOT = REPO_ROOT / "scripts"
DOCS_ROOT = REPO_ROOT / "docs"

HTTP_METHODS = {"get", "post", "put", "delete", "patch"}


def _first_line(text: str | None) -> str:
    if not text:
        return ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped:
            return stripped
    return ""


def _module_summary(path: Path) -> tuple[str, int, int]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    doc = _first_line(ast.get_docstring(tree))
    routes = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                target = dec.func if isinstance(dec, ast.Call) else dec
                if isinstance(target, ast.Attribute) and target.attr in HTTP_METHODS:
                    routes += 1
    return doc, len(source.splitlines()), routes


def _test_count(path: Path) -> int:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return sum(
        1
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
    )


def _human_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / 1024 / 1024:.1f} MB"


def _md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def build_markdown() -> str:
    lines: list[str] = [
        "# 仓库地图（自动生成）",
        "",
        "> 由 `python3 scripts/repo_map.py` 生成，不要手改；目录结构变化后重新生成。",
        "> 上下文丢失 / 换会话时先读这里，再看 `docs/AI_MAINTENANCE.md`。",
        "",
        "## 顶层文件",
        "",
        "| 文件 | 说明 |",
        "| --- | --- |",
    ]
    top = [
        ("install.sh", "安装、依赖与部署流程"),
        ("AGENTS.md", "给 AI 维护者的约定（每次开工先读）"),
        ("README.md", "项目说明与目录结构"),
        ("pyproject.toml", "Ruff（兼容 Python 3.9）与 Pytest 配置"),
    ]
    for name, note in top:
        if (REPO_ROOT / name).exists():
            lines.append(f"| `{name}` | {_md_cell(note)} |")

    lines += [
        "",
        "## 后端模块（server/app）",
        "",
        "| 模块 | 说明 | 行数 | 路由数 |",
        "| --- | --- | --- | --- |",
    ]
    for path in sorted(SERVER_APP.glob("*.py")):
        doc, line_count, routes = _module_summary(path)
        lines.append(f"| `{path.name}` | {_md_cell(doc)} | {line_count} | {routes} |")

    lines += [
        "",
        "## 前端资源（server/static）",
        "",
        "| 文件 | 大小 |",
        "| --- | --- |",
    ]
    for path in sorted(STATIC_ROOT.rglob("*")):
        if path.is_file() and path.suffix in (".css", ".js", ".html", ".md", ".svg", ".woff2"):
            rel = path.relative_to(STATIC_ROOT).as_posix()
            lines.append(f"| `{rel}` | {_human_size(path.stat().st_size)} |")

    lines += [
        "",
        "## 脚本（scripts）",
        "",
        "| 脚本 | 说明 |",
        "| --- | --- |",
    ]
    for path in sorted(SCRIPTS_ROOT.glob("*")):
        if not path.is_file() or path.name == "__pycache__":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        doc = ""
        if path.suffix == ".py":
            try:
                doc = _first_line(ast.get_docstring(ast.parse(text)))
            except SyntaxError:
                doc = ""
        if not doc:
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("#!") or not stripped:
                    continue
                if stripped.startswith("#"):
                    doc = stripped.lstrip("# ").strip()
                    break
        lines.append(f"| `{path.name}` | {_md_cell(doc)} |")

    lines += [
        "",
        "## Agent 入口（各 AI 工具读同一套规则）",
        "",
        "| 文件 | 作用 |",
        "| --- | --- |",
        "| `AGENTS.md` | 唯一规则源（Arena Agent / Codex / Cursor / Copilot / Gemini CLI 都读） |",
        "| `CLAUDE.md` | Claude Code 入口，首行 `@AGENTS.md` |",
        "| `server/static/AGENTS.md` | 前端目录嵌套规则（最近的规则优先） |",
        "| `.claude/skills/*/SKILL.md` | Claude 按需加载的流程（verify-repo / layout-change / repo-audit） |",
        "| `.claude/rules/*.md` | 按路径加载的规则（server/static、server/app、tests） |",
        "| `.claude/agents/*.md` | 只读子代理（repo-auditor / layout-reviewer） |",
        "| `.claude/settings.json` | 权限：允许跑检查脚本，禁止直接改基线 / 危险命令 |",
        "| `.cursor/rules/*.mdc` | Cursor 规则（project 常驻，frontend 按路径） |",
        "| `.github/copilot-instructions.md` | Copilot 指令 |",
        "| `.gemini/settings.json` | Gemini CLI 指向 AGENTS.md |",
        "",
        "## 测试（tests）",
        "",
        "| 文件 | 测试函数数 |",
        "| --- | --- |",
    ]
    for path in sorted(TESTS_ROOT.glob("test_*.py")):
        lines.append(f"| `{path.name}` | {_test_count(path)} |")

    lines += [
        "",
        "## 文档（docs）",
        "",
        "| 文件 | 说明 |",
        "| --- | --- |",
        "| `API_MAP.md` | 前端 ↔ 后端接线图（`scripts/api_map.py` 生成） |",
        "| `AI_MAINTENANCE.md` | AI 维护手册：改哪里、怎么验证、禁止事项 |",
        "| `STATE.md` | 当前状态 / 交接记录（每次收工更新） |",
        "| `BASELINE.json` | 功能 / 测试 / 守卫文件清单（`scripts/audit_repo.py` 生成） |",
        "| `REPO_MAP.md` | 本文件 |",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    text = build_markdown()
    if "--check" in sys.argv:
        current = DOC_PATH.read_text(encoding="utf-8") if DOC_PATH.is_file() else ""
        if current != text:
            print("docs/REPO_MAP.md 已过期，请运行：python3 scripts/repo_map.py", file=sys.stderr)
            return 1
        return 0
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(text, encoding="utf-8")
    print(f"已写入 {DOC_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
