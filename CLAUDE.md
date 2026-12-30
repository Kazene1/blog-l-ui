@AGENTS.md

# Claude Code 入口

本文件只是入口：规则以 `AGENTS.md` 为准（首行 `@AGENTS.md` 会一起加载），细节在 `docs/`。

## 开工 / 收工

- 开工顺序：`docs/STATE.md` → `AGENTS.md` → `docs/REPO_MAP.md` → `docs/API_MAP.md`。
- 收工前 `bash scripts/check_all.sh` 必须全绿，并更新 `docs/STATE.md` 的「当前状态 / 下一步」。
- 只有确实要删功能 / 测试 / 守卫文件时才跑 `python3 scripts/audit_repo.py --update-baseline`，并在 PR 里写清删了什么、为什么删。

## 本仓库自带的 Claude 配置

- `.claude/skills/`：按需加载的流程（`verify-repo`、`layout-change`、`repo-audit`），调用方式 `/verify-repo` 等。
- `.claude/rules/`：按路径自动加载的规则（`server/static/**`、`server/app/**`、`tests/**`）。
- `.claude/agents/`：只读子代理（`repo-auditor`、`layout-reviewer`），用于大范围审计，不污染主上下文。
- `.claude/settings.json`：允许跑检查脚本；禁止 `rm -rf /`、强制 push、直接用 Write/Edit 改 `docs/BASELINE.json`。

保持本文件简短（< 200 行）；新规则优先写进 `AGENTS.md` 或对应 skill / rule。
