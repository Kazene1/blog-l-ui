#!/usr/bin/env python3
"""仓库审计：防止后续 AI 删功能 / 删测试 / 删守卫 / 把检查改残 / 写误导性文档。

基线（docs/BASELINE.json）记录三样东西：
  1. 功能清单：路由、首屏注入 hook、后端模块、静态文件
  2. 测试清单：每个测试文件里的测试函数名 + 断言总数
  3. 守卫文件哈希：AGENTS.md / AI_MAINTENANCE.md / page_hooks.py / scripts/* / tests/*

用法：
    python3 scripts/audit_repo.py                    # 输出审计结果（有问题退出码 1）
    python3 scripts/audit_repo.py --check            # 同上（check_all.sh / 测试用）
    python3 scripts/audit_repo.py --update-baseline  # 显式接受当前变化并重写基线
    python3 scripts/audit_repo.py --report           # 只打印当前清单摘要

注意：--update-baseline 是「显式承认删了东西」的唯一方式，必须在 PR 描述里说明理由，
并且不允许用来掩盖「测试变少 / 断言被删 / 守卫被改弱」。
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "server") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "server"))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

DOCS_ROOT = REPO_ROOT / "docs"
BASELINE_PATH = DOCS_ROOT / "BASELINE.json"
SERVER_APP = REPO_ROOT / "server" / "app"
STATIC_ROOT = REPO_ROOT / "server" / "static"
TESTS_ROOT = REPO_ROOT / "tests"
SCRIPTS_ROOT = REPO_ROOT / "scripts"

BASELINE_VERSION = 2

# 受保护文件：改动 / 删除必须显式更新基线（会在 git diff 里被看到）
PROTECTED_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "docs/AI_MAINTENANCE.md",
    "pyproject.toml",
    "server/app/page_hooks.py",
    "server/static/AGENTS.md",
    "scripts/check_all.sh",
    "scripts/api_map.py",
    "scripts/repo_map.py",
    "scripts/audit_repo.py",
    "tests/conftest.py",
    "tests/_helpers.py",
    "tests/test_static_integrity.py",
    "tests/test_maintenance_hygiene.py",
    "tests/test_guard_integrity.py",
    "tests/test_agent_integration.py",
    ".claude/settings.json",
    ".claude/rules/backend.md",
    ".claude/rules/frontend.md",
    ".claude/rules/tests.md",
    ".claude/skills/layout-change/SKILL.md",
    ".claude/skills/repo-audit/SKILL.md",
    ".claude/skills/verify-repo/SKILL.md",
    ".claude/agents/layout-reviewer.md",
    ".claude/agents/repo-auditor.md",
    ".cursor/rules/frontend.mdc",
    ".cursor/rules/project.mdc",
    ".github/copilot-instructions.md",
    ".gemini/settings.json",
)

STATIC_EXTENSIONS = {".css", ".js", ".html", ".svg", ".woff2", ".png", ".jpg", ".ico"}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _test_inventory() -> dict[str, dict]:
    """{文件名: {"tests": [...], "asserts": N}}；测试函数可以在模块级，也可以在类里。"""
    inventory: dict[str, dict] = {}
    for path in sorted(TESTS_ROOT.glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        names = sorted(
            node.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
        )
        asserts = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Assert))
        inventory[path.name] = {"tests": names, "asserts": asserts}
    return inventory


def _route_inventory() -> list[str]:
    import api_map  # 复用 API_MAP 的路由遍历（含 include 的子路由前缀）

    return sorted({f"{','.join(methods)} {path}" for path, methods, _module in api_map._iter_routes()})


def _hook_inventory() -> list[str]:
    from app import page_hooks

    return sorted([f"blog:{h.name}" for h in page_hooks.BLOG_HOOKS] + [f"admin:{h.name}" for h in page_hooks.ADMIN_HOOKS])


def _module_inventory() -> list[str]:
    return sorted(p.name for p in SERVER_APP.glob("*.py"))


def _static_inventory() -> list[str]:
    return sorted(
        p.relative_to(STATIC_ROOT).as_posix()
        for p in STATIC_ROOT.rglob("*")
        if p.is_file() and p.suffix in STATIC_EXTENSIONS
    )


def current_inventory() -> dict:
    return {
        "version": BASELINE_VERSION,
        "note": (
            "功能 / 测试 / 守卫文件清单，由 python3 scripts/audit_repo.py 生成。"
            "删功能、删测试、改守卫前先运行 --update-baseline 并在 PR 里说明理由。"
        ),
        "routes": _route_inventory(),
        "page_hooks": _hook_inventory(),
        "backend_modules": _module_inventory(),
        "static_files": _static_inventory(),
        "tests": _test_inventory(),
        "protected_hashes": {rel: _sha256(REPO_ROOT / rel) for rel in PROTECTED_FILES if (REPO_ROOT / rel).is_file()},
    }


def _load_baseline() -> dict:
    if not BASELINE_PATH.is_file():
        return {}
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


def _removed(current, baseline) -> list[str]:
    return [item for item in baseline if item not in current]


def report() -> list[str]:
    """返回审计问题列表（空 = 通过）。"""
    baseline = _load_baseline()
    if not baseline:
        return ["docs/BASELINE.json 不存在，无法审计：请运行 python3 scripts/audit_repo.py --update-baseline"]
    current = current_inventory()
    problems: list[str] = []

    if baseline.get("version") != BASELINE_VERSION:
        problems.append(f"基线版本不一致（文件 {baseline.get('version')} / 当前 {BASELINE_VERSION}），请重新生成基线")

    for route in _removed(current["routes"], baseline.get("routes", [])):
        problems.append(f"删减了后端路由：{route}")
    for hook in _removed(current["page_hooks"], baseline.get("page_hooks", [])):
        problems.append(f"删减了首屏注入 hook：{hook}")
    for module in _removed(current["backend_modules"], baseline.get("backend_modules", [])):
        problems.append(f"删除了后端模块：server/app/{module}")
    for asset in _removed(current["static_files"], baseline.get("static_files", [])):
        problems.append(f"删除了静态资源：server/static/{asset}")

    base_tests: dict = baseline.get("tests", {})
    for filename, info in current["tests"].items():
        base_info = base_tests.get(filename)
        if base_info is None:
            continue  # 新增测试文件不阻止
        for name in _removed(info["tests"], base_info.get("tests", [])):
            problems.append(f"删减了测试：tests/{filename}::{name}")
        if info["asserts"] < base_info.get("asserts", 0):
            problems.append(
                f"tests/{filename} 的断言从 {base_info.get('asserts')} 个减少到 {info['asserts']} 个"
            )
    for filename in base_tests:
        if filename not in current["tests"]:
            problems.append(f"删除了整个测试文件：tests/{filename}")

    base_hashes: dict = baseline.get("protected_hashes", {})
    for rel, digest in current["protected_hashes"].items():
        old = base_hashes.get(rel)
        if old is None:
            problems.append(f"受保护文件是新增的：{rel}（请运行 --update-baseline 登记）")
        elif old != digest:
            problems.append(f"受保护文件被改动：{rel}（若是有意改动，请运行 --update-baseline 并在 PR 说明）")
    for rel in base_hashes:
        if rel not in current["protected_hashes"]:
            problems.append(f"受保护文件被删除：{rel}")

    return problems


def _summary_lines() -> list[str]:
    inventory = current_inventory()
    return [
        f"路由 {len(inventory['routes'])} 条",
        f"首屏 hook {len(inventory['page_hooks'])} 个",
        f"后端模块 {len(inventory['backend_modules'])} 个",
        f"静态资源 {len(inventory['static_files'])} 个",
        f"测试函数 {sum(len(v['tests']) for v in inventory['tests'].values())} 个"
        f"（断言 {sum(v['asserts'] for v in inventory['tests'].values())} 条）",
        f"受保护文件 {len(inventory['protected_hashes'])} 个",
    ]


def _write_baseline(inventory: dict) -> None:
    DOCS_ROOT.mkdir(parents=True, exist_ok=True)
    BASELINE_PATH.write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _deletions(old: dict, current: dict) -> list[str]:
    """列出相对旧基线被删掉的东西（用于更新基线时提醒）。"""
    out: list[str] = []
    for route in _removed(current["routes"], old.get("routes", [])):
        out.append(f"路由 {route}")
    for hook in _removed(current["page_hooks"], old.get("page_hooks", [])):
        out.append(f"hook {hook}")
    for module in _removed(current["backend_modules"], old.get("backend_modules", [])):
        out.append(f"后端模块 {module}")
    for asset in _removed(current["static_files"], old.get("static_files", [])):
        out.append(f"静态资源 {asset}")
    for filename, info in old.get("tests", {}).items():
        now = current["tests"].get(filename)
        if now is None:
            out.append(f"测试文件 {filename}")
            continue
        for name in _removed(now["tests"], info.get("tests", [])):
            out.append(f"测试 {filename}::{name}")
        if now["asserts"] < info.get("asserts", 0):
            out.append(f"{filename} 断言 {info.get('asserts')} → {now['asserts']}")
    return out


def main() -> int:
    if "--update-baseline" in sys.argv:
        old = _load_baseline()
        current = current_inventory()
        _write_baseline(current)
        print(f"已写入 {BASELINE_PATH.relative_to(REPO_ROOT)}")
        for line in _summary_lines():
            print("  " + line)
        removed = _deletions(old, current) if old else []
        if removed:
            print("注意：基线记录到这些删减，必须在 PR 描述里说明理由：")
            for item in removed:
                print("  - " + item)
        elif old:
            print("（没有删减，基线仅同步了改动）")
        return 0
    if "--report" in sys.argv:
        for line in _summary_lines():
            print(line)
        return 0
    problems = report()
    if problems:
        print("仓库审计发现问题：")
        for item in problems:
            print("  - " + item)
        if "--check" in sys.argv:
            return 1
        return 1
    print("仓库审计通过（没有删减功能 / 测试 / 守卫文件）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
