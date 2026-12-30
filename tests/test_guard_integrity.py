"""仓库自检：防止后续 AI 删功能、删测试、删守卫、把检查改弱或写误导性文档。

这些测试本身也受 `docs/BASELINE.json` 保护（哈希 + 测试名清单），
要改它们必须显式运行 `python3 scripts/audit_repo.py --update-baseline` 并在 PR 里说明理由。
"""
from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_APP = REPO_ROOT / "server" / "app"
STATIC_ROOT = REPO_ROOT / "server" / "static"
SCRIPTS_ROOT = REPO_ROOT / "scripts"
TESTS_ROOT = REPO_ROOT / "tests"
DOCS_ROOT = REPO_ROOT / "docs"

GUARD_TEST_FILES: dict[str, tuple[str, ...]] = {
    "test_static_integrity.py": (
        "test_html_local_assets_exist",
        "test_html_has_no_duplicate_ids",
        "test_python_39_compatibility",
        "test_no_duplicate_api_routes",
        "test_shared_window_callers_use_unique_namespaces",
        "test_single_theme_layer_per_surface",
        "test_page_render_hooks_exist_in_templates",
        "test_static_js_api_calls_exist",
        "test_api_map_up_to_date",
        "test_frontend_id_references_exist",
    ),
    "test_maintenance_hygiene.py": (
        "test_maintenance_docs_exist",
        "test_no_todo_fixme_markers",
        "test_no_debug_statements",
        "test_python_modules_have_docstrings",
        "test_repo_map_up_to_date",
        "test_check_all_script_covers_required_checks",
    ),
    "test_guard_integrity.py": (
        "test_guard_test_suites_intact",
        "test_no_skipped_or_hollow_tests",
        "test_no_debug_backdoors_in_tests",
        "test_baseline_audit_clean",
        "test_protected_files_present",
        "test_docs_reference_existing_paths",
        "test_maintenance_docs_have_required_sections",
        "test_check_all_runs_audit",
    ),
}

DOC_PATH_PREFIXES = (
    "server/",
    "scripts/",
    "tests/",
    "docs/",
    "install.sh",
    "AGENTS.md",
    "README.md",
    "pyproject.toml",
    ".github/",
)

BACKTICK = re.compile(r"`([^`\n]+)`")


def _audit_module():
    spec = importlib.util.spec_from_file_location("audit_repo", SCRIPTS_ROOT / "audit_repo.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _test_functions(path: Path) -> list[ast.FunctionDef]:
    """收集真正的测试函数（排除 conftest 的 fixture 和被 @pytest.fixture 装饰的函数）。"""
    if path.name == "conftest.py":
        return []
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: list[ast.FunctionDef] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or not node.name.startswith("test_"):
            continue
        decorated = any(
            "fixture" in ast.dump(dec) for dec in node.decorator_list
        )
        if not decorated:
            found.append(node)
    return found


def _has_effective_check(fn: ast.AST) -> bool:
    """测试函数必须有实际断言：assert / pytest.raises / pytest.warns / raise。"""
    for node in ast.walk(fn):
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, ast.Raise):
            return True
        if isinstance(node, ast.withitem):
            dump = ast.dump(node.context_expr)
            if "pytest" in dump and ("raises" in dump or "warns" in dump):
                return True
    return False


def test_guard_test_suites_intact():
    """守卫测试文件里的关键测试不能一个个被删掉。"""
    missing: list[str] = []
    for filename, names in GUARD_TEST_FILES.items():
        path = TESTS_ROOT / filename
        assert path.is_file(), f"守卫测试文件被删除：tests/{filename}"
        present = {fn.name for fn in _test_functions(path)}
        for name in names:
            if name not in present:
                missing.append(f"tests/{filename}::{name}")
    assert missing == [], f"这些守卫测试被删了：{missing}"


def test_no_skipped_or_hollow_tests():
    """不许把测试 skip / xfail，也不许把测试改成没有断言的空壳。"""
    problems: list[str] = []
    self_path = Path(__file__).resolve()
    for path in sorted(TESTS_ROOT.glob("*.py")):
        source = path.read_text(encoding="utf-8")
        if path.resolve() != self_path:
            for lineno, line in enumerate(source.splitlines(), 1):
                if re.search(r"pytest\.mark\.(skip|skipif|xfail)\b|pytest\.skip\s*\(|unittest\.skip", line):
                    problems.append(f"{path.name}:{lineno}: 跳过 / 弱化测试")
                if re.search(r"assert\s+True\b|assert\s+\(True\)", line):
                    problems.append(f"{path.name}:{lineno}: 空断言")
        for fn in _test_functions(path):
            if not _has_effective_check(fn):
                problems.append(f"{path.name}::{fn.name}: 没有任何断言（空壳测试）")
            body = [n for n in fn.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))]
            if all(isinstance(n, ast.Pass) or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and n.value.value is Ellipsis) for n in body):
                problems.append(f"{path.name}::{fn.name}: 函数体只有 pass / ...（空壳）")
    assert problems == [], "发现被跳过 / 空壳化的测试：\n" + "\n".join(problems[:20])


def test_no_debug_backdoors_in_tests():
    """测试里不许藏恒假条件后门，也不许 mock 掉检查 / 审计函数。"""
    problems: list[str] = []
    self_path = Path(__file__).resolve()
    for path in sorted(TESTS_ROOT.glob("*.py")):
        if path.resolve() == self_path:
            continue  # 本文件就是这些规则的检查器
        source = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(source.splitlines(), 1):
            if re.search(r"if\s+False\b|if\s+0\b|__debug__", line):
                problems.append(f"{path.name}:{lineno}: 恒假条件后门")
            if re.search(r"monkeypatch\.setattr\(.*(check|verify|audit|report)", line):
                problems.append(f"{path.name}:{lineno}: 把检查函数替换掉了")
    assert problems == [], "发现绕过检查的后门：\n" + "\n".join(problems[:20])


def test_baseline_audit_clean():
    """功能 / 测试 / 守卫文件的基线审计必须通过：删任何东西都要显式登记。"""
    problems = _audit_module().report()
    assert problems == [], (
        "仓库审计发现问题（要么恢复，要么明确运行 python3 scripts/audit_repo.py --update-baseline 并在 PR 说明理由）：\n"
        + "\n".join(problems[:30])
    )


def test_protected_files_present():
    """守卫文件必须在且非空，防止被替换成空文件骗过检查。"""
    audit = _audit_module()
    problems = []
    for rel in audit.PROTECTED_FILES:
        path = REPO_ROOT / rel
        if not path.is_file() or path.stat().st_size < 200:
            problems.append(rel)
    assert problems == [], f"受保护文件缺失或过短（< 200 字节）：{problems}"


def _doc_paths(text: str) -> set[str]:
    found: set[str] = set()
    for span in BACKTICK.findall(text):
        for piece in re.split(r"[、，,]", span):
            token = piece.strip().strip("（）：:；;。")
            if "::" in token:
                token = token.split("::", 1)[0]
            if token.startswith(DOC_PATH_PREFIXES):
                found.add(token)
    return found


def test_docs_reference_existing_paths():
    """文档里提到的仓库路径必须真实存在，避免 AI 照着过时的路径改。"""
    problems: list[str] = []
    docs = [REPO_ROOT / "AGENTS.md", REPO_ROOT / "README.md", *sorted(DOCS_ROOT.glob("*.md"))]
    for doc in docs:
        if not doc.is_file():
            problems.append(f"文档被删除：{doc.relative_to(REPO_ROOT)}")
            continue
        for token in _doc_paths(doc.read_text(encoding="utf-8")):
            if "*" in token:
                matches = list(REPO_ROOT.glob(token))
                if not matches:
                    problems.append(f"{doc.name}: 通配路径没有匹配：{token}")
                continue
            if not (REPO_ROOT / token).exists():
                problems.append(f"{doc.name}: 引用了不存在的路径 {token}")
    assert problems == [], "文档引用了不存在的路径：\n" + "\n".join(problems[:20])


def test_maintenance_docs_have_required_sections():
    """维护文档不能被改空 / 改得面目全非。"""
    required = {
        "STATE.md": ("## 当前状态", "下一步", "已知陷阱"),
        "AI_MAINTENANCE.md": ("## 改哪里查哪里", "Definition of Done", "## 禁止事项", "## 上下文丢失 / 交接"),
    }
    problems: list[str] = []
    for filename, sections in required.items():
        path = DOCS_ROOT / filename
        if not path.is_file():
            problems.append(f"缺少 docs/{filename}")
            continue
        text = path.read_text(encoding="utf-8")
        for section in sections:
            if section not in text:
                problems.append(f"docs/{filename} 缺少「{section}」")
    agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for section in ("## 提交前检查", "scripts/check_all.sh", "docs/STATE.md"):
        if section not in agents:
            problems.append(f"AGENTS.md 缺少「{section}」")
    assert problems == [], f"维护文档被删减：{problems}"


def test_check_all_runs_audit():
    """全量检查必须包含仓库审计，防止审计被跳过。"""
    script = (SCRIPTS_ROOT / "check_all.sh").read_text(encoding="utf-8")
    assert "audit_repo.py --check" in script, "scripts/check_all.sh 必须运行 python3 scripts/audit_repo.py --check"
