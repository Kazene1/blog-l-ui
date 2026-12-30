"""测试共用的小工具：frontmatter 解析、文档里的仓库路径引用、项目根目录。"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# 文档里提到的仓库内路径前缀（只校验这些，避免把 /api/... 之类误判）
DOC_PATH_PREFIXES = (
    "server/",
    "scripts/",
    "tests/",
    "docs/",
    "install.sh",
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "pyproject.toml",
    ".claude/",
    ".cursor/",
    ".github/",
    ".gemini/",
)

_BACKTICK = re.compile(r"`([^`\n]+)`")


def frontmatter(text: str) -> dict:
    """解析文件开头的 --- YAML 块（只处理 key: value 和 "- item" 列表，够用即可）。"""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    data: dict = {}
    key: str | None = None
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            key = match.group(1)
            value = match.group(2).strip()
            data[key] = [] if value == "" else value
        elif line.lstrip().startswith("- ") and key is not None:
            if not isinstance(data[key], list):
                data[key] = []
            data[key].append(line.lstrip()[2:].strip().strip("\"'"))
    return data


def body_without_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[end + 4 :].lstrip("\n")
    return text


def doc_path_references(text: str) -> set[str]:
    """抽出文档里用反引号包住的、指向仓库内文件的路径（去掉 :: 后缀，保留通配）。"""
    found: set[str] = set()
    for span in _BACKTICK.findall(text):
        for piece in re.split(r"[、，,]", span):
            token = piece.strip().strip("（）：:；;。")
            if "::" in token:
                token = token.split("::", 1)[0]
            if token.startswith(DOC_PATH_PREFIXES):
                found.add(token)
    return found
