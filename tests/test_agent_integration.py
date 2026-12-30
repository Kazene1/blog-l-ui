"""Agent 入口集成：保证 Arena Agent / Claude Code / Cursor / Copilot / Gemini 读到同一套规则，且简短、不指错路。

- `AGENTS.md` 是唯一规则源（Codex 在 32 KiB 处会静默截断，所以必须远小于这个数）。
- `CLAUDE.md` 只 import AGENTS.md 并写 Claude 专属入口，< 200 行。
- `.claude/skills/<name>/SKILL.md` 按需加载（< 500 行，frontmatter 有 name + description）。
- `.claude/rules/*.md` 必须带 `paths:` 作用域，避免每条规则都占常驻上下文。
- `.cursor/rules/*.mdc` 的 frontmatter 要合法，`alwaysApply` 最多 2 条。
- 常驻上下文（AGENTS.md + CLAUDE.md + 嵌套 AGENTS.md + alwaysApply 规则）总量 < 16 KiB。
"""
from __future__ import annotations

import json
from pathlib import Path

from _helpers import REPO_ROOT, body_without_frontmatter, doc_path_references, frontmatter

CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
CLAUDE_DIR = REPO_ROOT / ".claude"
SKILLS_DIR = CLAUDE_DIR / "skills"
CLAUDE_AGENTS_DIR = CLAUDE_DIR / "agents"
CLAUDE_RULES_DIR = CLAUDE_DIR / "rules"
CLAUDE_SETTINGS = CLAUDE_DIR / "settings.json"
CURSOR_RULES_DIR = REPO_ROOT / ".cursor" / "rules"
COPILOT_INSTRUCTIONS = REPO_ROOT / ".github" / "copilot-instructions.md"
GEMINI_SETTINGS = REPO_ROOT / ".gemini" / "settings.json"
STATIC_AGENTS = REPO_ROOT / "server" / "static" / "AGENTS.md"

MAX_AGENTS_BYTES = 32 * 1024
MAX_CLAUDE_LINES = 200
MAX_SKILL_LINES = 500
MAX_ALWAYS_LOADED_BYTES = 16 * 1024


def _require(path: Path, what: str) -> str:
    assert path.is_file(), f"缺少 {what}：{path.relative_to(REPO_ROOT)}"
    return path.read_text(encoding="utf-8")


def test_claude_md_imports_agents_and_is_short():
    """Claude Code 的入口只 import AGENTS.md，保持 < 200 行。"""
    text = _require(CLAUDE_MD, "Claude 入口")
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    assert first == "@AGENTS.md", f"CLAUDE.md 第一行必须是 @AGENTS.md，实际是：{first!r}"
    assert len(text.splitlines()) < MAX_CLAUDE_LINES, "CLAUDE.md 超过 200 行，会把细节挤进常驻上下文"
    assert "check_all.sh" in text, "CLAUDE.md 要写明收工检查命令"


def test_agents_md_under_codex_limit():
    """AGENTS.md 是唯一规则源，必须远小于 Codex 的 32 KiB 截断线。"""
    text = _require(REPO_ROOT / "AGENTS.md", "规则主文件")
    size = len(text.encode("utf-8"))
    assert size < MAX_AGENTS_BYTES, f"AGENTS.md {size} 字节，超过 32 KiB（Codex 会静默截断）"
    assert "scripts/check_all.sh" in text
    for entry in ("CLAUDE.md", ".claude/", ".cursor/rules", ".github/copilot-instructions.md", ".gemini/settings.json"):
        assert entry in text, f"AGENTS.md 里要列出各 agent 入口 {entry}"


def test_static_agents_md_exists_and_is_scoped():
    """前端目录有嵌套 AGENTS.md（最近的规则优先），且点到接线表。"""
    text = _require(STATIC_AGENTS, "前端嵌套规则")
    assert "page_hooks.py" in text
    assert "?v=" in text
    assert len(text.splitlines()) <= 40, "嵌套 AGENTS.md 只放前端专属规则，保持简短"


def test_skills_have_valid_frontmatter():
    """每个 skill 都有 name + description，且体积可控（按需加载，< 500 行）。"""
    skill_files = sorted(SKILLS_DIR.glob("*/SKILL.md")) if SKILLS_DIR.is_dir() else []
    assert skill_files, "至少要有 verify-repo 这个 skill"
    names: list[str] = []
    for path in skill_files:
        text = path.read_text(encoding="utf-8")
        meta = frontmatter(text)
        assert meta.get("name"), f"{path.relative_to(REPO_ROOT)} 缺少 frontmatter name"
        assert meta.get("description"), f"{path.relative_to(REPO_ROOT)} 缺少 frontmatter description"
        assert meta["name"] == path.parent.name, f"skill 名要和目录名一致：{path.parent.name}"
        assert len(text.splitlines()) < MAX_SKILL_LINES, f"{path.parent.name} 的 SKILL.md 超过 500 行"
        assert body_without_frontmatter(text).strip(), f"{path.parent.name} 的 SKILL.md 没有正文"
        names.append(meta["name"])
    assert "verify-repo" in names, "需要有 verify-repo（收工前全量检查）"


def test_claude_agents_have_valid_frontmatter():
    """子代理（.claude/agents/*.md）要有 name + description，且默认只读。"""
    files = sorted(CLAUDE_AGENTS_DIR.glob("*.md"))
    assert files, "至少有一个只读审计子代理"
    for path in files:
        meta = frontmatter(path.read_text(encoding="utf-8"))
        assert meta.get("name"), f"{path.name} 缺少 name"
        assert meta.get("description"), f"{path.name} 缺少 description"
        assert body_without_frontmatter(path.read_text(encoding="utf-8")).strip(), f"{path.name} 没有正文"
        assert "只读" in path.read_text(encoding="utf-8"), f"{path.name} 应该声明只读，避免误改"


def test_claude_rules_are_path_scoped():
    """Claude 规则必须带 paths 作用域，否则会常驻每个会话、挤占上下文。"""
    files = sorted(CLAUDE_RULES_DIR.glob("*.md"))
    assert files, ".claude/rules/ 里要有路径规则"
    for path in files:
        meta = frontmatter(path.read_text(encoding="utf-8"))
        paths = meta.get("paths")
        assert isinstance(paths, list) and paths, f"{path.name} 缺少 paths 列表（常驻规则很贵）"
        assert all(isinstance(p, str) and p for p in paths), f"{path.name} 的 paths 不是字符串列表"
        assert body_without_frontmatter(path.read_text(encoding="utf-8")).strip(), f"{path.name} 没有正文"


def test_cursor_rules_frontmatter_and_budget():
    """Cursor 的 .mdc 规则要有合法 frontmatter，且 alwaysApply 最多 2 条。"""
    files = sorted(CURSOR_RULES_DIR.glob("*.mdc"))
    assert files, ".cursor/rules/ 里要有 .mdc 规则（普通 .md 会被忽略）"
    always = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        meta = frontmatter(text)
        assert meta.get("description"), f"{path.name} 缺少 description"
        assert "alwaysApply" in meta, f"{path.name} 缺少 alwaysApply"
        assert str(meta["alwaysApply"]).lower() in ("true", "false"), f"{path.name} 的 alwaysApply 必须是布尔"
        always += 1 if str(meta["alwaysApply"]).lower() == "true" else 0
        assert body_without_frontmatter(text).strip(), f"{path.name} 没有正文"
    assert always <= 2, f"alwaysApply: true 的规则有 {always} 条，最多 2 条（每条都在每个请求里占上下文）"


def test_copilot_and_gemini_pointers():
    """Copilot 与 Gemini CLI 的入口文件要指向 AGENTS.md。"""
    text = _require(COPILOT_INSTRUCTIONS, "Copilot 指令")
    assert "AGENTS.md" in text and "scripts/check_all.sh" in text
    meta = json.loads(_require(GEMINI_SETTINGS, "Gemini 配置"))
    assert meta.get("context", {}).get("fileName") == "AGENTS.md", "Gemini CLI 要读 AGENTS.md"


def test_claude_settings_allow_checks_and_deny_guards():
    """settings.json 要允许跑检查脚本，并强制禁止破坏基线 / 危险命令。"""
    settings = json.loads(_require(CLAUDE_SETTINGS, "Claude 设置"))
    permissions = settings.get("permissions", {})
    allow = permissions.get("allow", [])
    deny = permissions.get("deny", [])
    assert "Bash(bash scripts/check_all.sh)" in allow, "要允许跑全量检查"
    assert any("audit_repo.py" in rule for rule in allow), "要允许跑仓库审计"
    assert any("docs/BASELINE.json" in rule for rule in deny), "要禁止用 Write/Edit 直接改基线（走脚本）"
    assert any("rm -rf /" in rule for rule in deny), "要禁止 rm -rf /"
    assert deny, "deny 列表不能为空"


def test_always_loaded_context_budget():
    """常驻上下文总量要可控（Codex / Claude 的注意力都有限）。"""
    always: list[tuple[str, str]] = [
        ("AGENTS.md", _require(REPO_ROOT / "AGENTS.md", "规则主文件")),
        ("CLAUDE.md", _require(CLAUDE_MD, "Claude 入口")),
        ("server/static/AGENTS.md", _require(STATIC_AGENTS, "前端嵌套规则")),
    ]
    for path in sorted(CURSOR_RULES_DIR.glob("*.mdc")):
        if str(frontmatter(path.read_text(encoding="utf-8")).get("alwaysApply", "")).lower() == "true":
            always.append((str(path.relative_to(REPO_ROOT)), path.read_text(encoding="utf-8")))
    for path in sorted(CLAUDE_RULES_DIR.glob("*.md")):
        if not frontmatter(path.read_text(encoding="utf-8")).get("paths"):
            always.append((str(path.relative_to(REPO_ROOT)), path.read_text(encoding="utf-8")))
    total = sum(len(text.encode("utf-8")) for _name, text in always)
    assert total < MAX_ALWAYS_LOADED_BYTES, (
        f"常驻上下文合计 {total} 字节（上限 {MAX_ALWAYS_LOADED_BYTES}）："
        + "，".join(name for name, _ in always)
    )


def test_agent_files_reference_existing_paths():
    """Agent 配置里提到的仓库路径必须真实存在，避免 AI 照着过时的路径改。"""
    files = [
        CLAUDE_MD,
        REPO_ROOT / "AGENTS.md",
        STATIC_AGENTS,
        COPILOT_INSTRUCTIONS,
        *sorted(CLAUDE_DIR.rglob("*.md")),
        *sorted(CURSOR_RULES_DIR.glob("*.mdc")),
    ]
    problems: list[str] = []
    for path in files:
        if not path.is_file():
            problems.append(f"缺少文件：{path.relative_to(REPO_ROOT)}")
            continue
        for token in doc_path_references(path.read_text(encoding="utf-8")):
            if "*" in token:
                if not list(REPO_ROOT.glob(token)):
                    problems.append(f"{path.name}: 通配路径没有匹配：{token}")
                continue
            if not (REPO_ROOT / token).exists():
                problems.append(f"{path.name}: 引用了不存在的路径 {token}")
    assert problems == [], "Agent 配置引用了不存在的路径：\n" + "\n".join(problems[:20])
