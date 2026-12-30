# AI 维护手册

给接手这个仓库的 AI（和人类）看的操作手册。上下文被压缩或换会话时，按这个顺序读：

1. `docs/STATE.md` —— 上次做到哪、下一步是什么
2. `AGENTS.md` —— 硬性约定（改界面 / 接口 / 版本号的规则）
3. `docs/REPO_MAP.md` —— 每个文件是干什么的
4. `docs/API_MAP.md` —— 前端 ↔ 后端接线（首屏注入 + 接口）

## 30 秒上手

```bash
bash scripts/check_all.sh   # 全量检查：ruff + compileall + pytest + node + bash -n + 生成文档校验 + 仓库审计 + diff --check
```

## 各 Agent 入口与上下文预算

同一个仓库会被 Arena Agent、Claude Code、Cursor、Copilot、Gemini CLI 等工具读。规则只有一份（`AGENTS.md`），其余都是指向它的入口：

| 工具 | 入口文件 | 说明 |
| --- | --- | --- |
| Arena Agent / Codex / Cursor / Copilot / Gemini CLI | `AGENTS.md` | 唯一规则源；改前端时还会读 `server/static/AGENTS.md`（最近的规则优先） |
| Claude Code | `CLAUDE.md` → `.claude/` | 首行 `@AGENTS.md`；`.claude/skills/` 按需加载流程，`.claude/rules/` 按路径加载规则，`.claude/agents/` 只读子代理，`.claude/settings.json` 用权限强制（不许直接改 `docs/BASELINE.json`、`rm -rf /`、强制 push） |
| Cursor | `.cursor/rules/*.mdc` | `project.mdc` 常驻（短），`frontend.mdc` 按 `server/static/**` 自动附带 |
| GitHub Copilot | `.github/copilot-instructions.md` | 短指针 + 硬性边界 |
| Gemini CLI | `.gemini/settings.json` | `context.fileName = AGENTS.md` |

上下文预算（`tests/test_agent_integration.py` 会查）：`AGENTS.md` < 32 KiB（Codex 截断线）、`CLAUDE.md` < 200 行、单个 `SKILL.md` < 500 行、常驻上下文（AGENTS.md + CLAUDE.md + 嵌套 AGENTS.md + alwaysApply 规则）合计 < 16 KiB。新规则写进 `AGENTS.md`；只在部分目录生效的写 `.claude/rules/*.md`（带 `paths:`）；多步流程写 skill。

## 改哪里查哪里

| 需求 | 主要文件 | 改完必做 |
| --- | --- | --- |
| 改博客界面外观 / 布局 | `server/static/blog/blog.css`、`blog.js`、`index.html` | 跑 `check_all.sh`；布局变化看 `page_hooks.py` |
| 改后台界面外观 / 布局 | `server/static/admin/admin.css`、`admin.js`、`index.html` | 跑 `check_all.sh` |
| 加 / 改博客公开接口 | `server/app/public.py` / `comments.py` / `community.py` + `blog.js` | 重新生成 `docs/API_MAP.md` |
| 加 / 改后台接口 | `server/app/admin_*.py` + `admin.js` | 重新生成 `docs/API_MAP.md` |
| 首屏注入 / 首帧数据 | `server/app/page_hooks.py`、`main.py` 的 `render_blog_index` | `pytest -k page_render_hooks` |
| 站点域名 / TLS / Cloudflare | `server/app/site_config.py`、`admin_site.py`、`admin_cf.py`、`scripts/site_apply.sh` | `pytest -q` |
| 数据库 / 迁移 | `server/app/db.py` | `pytest -q` |
| 安装 / 部署 | `install.sh`、`scripts/l-ui.sh`、`scripts/uninstall.sh` | `bash -n` |
| 改目录结构 / 加模块 | 先更新 `docs/REPO_MAP.md`（`python3 scripts/repo_map.py`） | `check_all.sh` |
| 改 agent 入口（`CLAUDE.md` / `.claude/` / `.cursor/` / `.github/` / `.gemini/`） | 改完同步 `AGENTS.md` 的入口表 | `pytest -k agent_integration` |
| 确实要删功能 / 测试 / 守卫文件 | `python3 scripts/audit_repo.py --update-baseline` + PR 里写清删了什么、为什么 | `check_all.sh` |

## 改完必须做（Definition of Done）

- [ ] `bash scripts/check_all.sh` 全绿。
- [ ] 没有新增 `TODO` / `FIXME` / `HACK` 注释；没做完的事写进 `docs/STATE.md` 的「下一步」，不要留在代码里。
- [ ] 没有新增「兼容旧客户端 / 旧版回退」的空壳分支：先全仓搜索调用方，没有就删。
- [ ] 没有第二套主题、第二套配色表、重复的首屏字符串注入（有守卫测试）。
- [ ] 改了 CSS / JS 后更新了 `index.html` 里的 `?v=` 缓存版本号。
- [ ] 改了接口 / 路由 / 目录结构后重新运行 `python3 scripts/api_map.py` 和 `python3 scripts/repo_map.py`。
- [ ] 收工前更新 `docs/STATE.md` 的「当前状态」和「下一步」。
- [ ] 删功能 / 测试 / 守卫文件时运行过 `python3 scripts/audit_repo.py --update-baseline`，并在 PR 里说明理由。

## 禁止事项（避免写出史代码）

- 不写「先这样，以后再说」的分支：要么现在删掉，要么完整实现并写测试。
- 不在 Python 里用 `str.replace` 拼 HTML：首屏注入只走 `server/app/page_hooks.py` 的 hooks。
- 不复制粘贴主题样式：博客只有 `body.blog-body` 主题，后台只有 `admin.css` 文末「Admin Flat 主题」。
- 不留 `print` / `console.log` / `debugger` 调试代码。
- 不重复实现已有的助手函数：动手前先 `grep -rn "def " server/app` 和 `grep -rn "function " server/static`。
- 不破坏 Python 3.9 兼容（`X | Y` 注解必须有 `from __future__ import annotations`）。
- 不删测试、不 skip 测试、不把断言改弱、不删守卫测试：`tests/test_guard_integrity.py` + `docs/BASELINE.json` 会拦住；要改就显式更新基线并在 PR 说明理由。
- 不写误导性文档：文档里提到的路径必须真实存在（`test_docs_reference_existing_paths`），维护文档的章节不能删（`test_maintenance_docs_have_required_sections`）。
- 不把站点配置改回平铺结构（`blog` / `admin` 两个独立入口是现在的唯一结构）。

## 上下文丢失 / 交接

- 先看 `git status`、`git log --oneline -5`、`git diff --stat`，确认当前分支和未提交改动。
- 再读 `docs/STATE.md` 的「当前状态」和「下一步」。
- 不确定时直接跑 `bash scripts/check_all.sh`，失败信息会指出哪里断了。
- 新会话不要假设上次做过什么：以仓库里的文件和 `docs/STATE.md` 为准。

## 常见陷阱

- **主题被基础段盖住**：主题段选择器必须与基础段同级但更靠后；手机 / 窄屏布局放在主题之后的「响应式布局覆盖」。
- **首屏注入静默失效**：改 `index.html` 布局后跑 `pytest -k page_render_hooks`，缺哪个 hook 会指名报错。
- **新首帧数据**：优先放进 `window.__SITE_BOOT__`（`main.py` 的 `boot` 字典），由 `blog.js` / `admin.js` 渲染，不要新增字符串替换。
- **接口写错路径**：`test_static_js_api_calls_exist` 会拦截；接口清单见 `docs/API_MAP.md`。
- **缓存不更新**：改 CSS / JS 记得 bump `?v=`。
- **版本号**：只在 `server/app/admin_core.py` 的 `APP_VERSION`（与 `install.sh` / `scripts/l-ui.sh` 保持一致）。
- **审计失败**：`python3 scripts/audit_repo.py --check` 会逐条列出删掉的路由 / hook / 模块 / 静态文件 / 测试 / 断言，以及被改动的守卫文件哈希。恢复它们，或明确运行 `--update-baseline` 并在 PR 里说明。