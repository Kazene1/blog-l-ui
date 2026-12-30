# 当前状态 / 交接记录

> **每次收工前更新本节**（开工时先读它）。这里只写「当前状态 / 下一步 / 已知陷阱」，
> 不要把未完成的代码逻辑留在源码里（源码里不允许出现 TODO / FIXME）。

## 当前状态（最近更新：2026-12-30）

- 分支：`arena/c54f0693-blog-l-ui`（PR #122）
- 最近提交：以 `git log --oneline -1` 为准（本阶段提交包含：维护手册、仓库地图、全量检查脚本）
- 已完成：
  - 死代码 / 过期产物清理（Phase 1）
  - 单一主题层 + 删除旧版兼容分支（Phase 2）
  - `page_hooks.py` 首屏注入接线表 + API_MAP / 守卫测试（Phase 3）
  - 维护手册 / 仓库地图 / 交接文件 / `scripts/check_all.sh` + 半成品与史代码守卫测试（Phase 4）
  - 仓库审计 `scripts/audit_repo.py` + `docs/BASELINE.json` + `tests/test_guard_integrity.py`（Phase 5）：删功能 / 删测试 / 改守卫会被拦住
  - 多 Agent 入口对齐（Phase 6）：`CLAUDE.md`、`.claude/` 下的 skills / rules / agents / settings.json、`.cursor/rules/*.mdc`、`.github/copilot-instructions.md`、`.gemini/settings.json`、`server/static/AGENTS.md` + `tests/test_agent_integration.py`
- 进行中：无
- 下一步（可选）：
  - 如果继续改博客 UI，先读 `docs/AI_MAINTENANCE.md` 的「改哪里查哪里」，改完跑 `bash scripts/check_all.sh`
- 已知陷阱：
  - 改 `server/static/blog/index.html` 布局后，必须确认 `server/app/page_hooks.py` 的 `targets` 还在（`pytest -k page_render_hooks` 会查）
  - 新增接口后记得 `python3 scripts/api_map.py` 重新生成 `docs/API_MAP.md`
  - 改目录结构后记得 `python3 scripts/repo_map.py` 重新生成 `docs/REPO_MAP.md`
  - 确实删了功能 / 测试 / 守卫文件后，运行 `python3 scripts/audit_repo.py --update-baseline` 并在 PR 说明理由
  - 改 agent 入口文件（`CLAUDE.md` / `.claude/` / `.cursor/` / `.github/` / `.gemini/`）后跑 `pytest -k agent_integration`，并保持 `AGENTS.md` < 32 KiB、常驻上下文 < 16 KiB