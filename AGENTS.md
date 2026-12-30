# 给 AI 维护者的约定

**每次开工按顺序读**：`docs/STATE.md`（上次做到哪）→ 本文件（硬性约定）→ `docs/REPO_MAP.md`（每个文件干什么）→ `docs/API_MAP.md`（前端 ↔ 后端接线）。上下文被压缩时以这四份为准，不要凭记忆猜。

**每次收工必须**：`bash scripts/check_all.sh` 全绿，并更新 `docs/STATE.md` 的「当前状态 / 下一步」。更完整的操作手册见 `docs/AI_MAINTENANCE.md`。

**删减功能 / 测试 / 守卫文件要显式登记**：`docs/BASELINE.json` 记录了所有路由、首屏 hook、后端模块、静态文件、测试函数和守卫文件哈希。删掉任何东西会让 `python3 scripts/audit_repo.py --check` 失败；确认是有意删减后运行 `python3 scripts/audit_repo.py --update-baseline`，并在 PR 描述里写清删了什么、为什么删。不允许用改基线来掩盖「测试变少 / 断言被删 / 守卫被改弱」。

## 各 Agent 入口（同一套规则）

| 工具 | 读哪些文件 |
| --- | --- |
| Arena Agent / Codex / Cursor / Copilot / Gemini CLI / 通用 | `AGENTS.md`（本文件，唯一规则源）；改前端时还会读 `server/static/AGENTS.md` |
| Claude Code | `CLAUDE.md`（首行 `@AGENTS.md`）+ `.claude/skills/`、`.claude/rules/`、`.claude/agents/`、`.claude/settings.json` |
| Cursor | `AGENTS.md` + `.cursor/rules/*.mdc`（`project.mdc` 常驻，`frontend.mdc` 按路径） |
| GitHub Copilot | `AGENTS.md` + `.github/copilot-instructions.md` |
| Gemini CLI | `.gemini/settings.json` 指定读 `AGENTS.md` |

这些文件只是入口，规则内容以本文件为准；`tests/test_agent_integration.py` 会检查它们仍然一致、简短、没有指向不存在的路径。

这个仓库刻意保持「每个界面只有一套主题 / 一套实现」。改动前先读这几条，避免把已经删掉的旧界面又改回来。

## 改界面

- 博客前台：视觉只改 `server/static/blog/blog.css` 中 `body.blog-body` 主题段（文件下半部分「纸页 · 秋叶」）。
- 管理后台：视觉只改 `server/static/admin/admin.css` 文末「Admin Flat 主题」段。
- 布局 / 结构 / 交互状态：改各自 CSS 文件的前半部分。
- 完整分层说明见 `server/static/README.md`。
- 已经删除的东西不要再加回来：旧 M3 博客主题、`admin/flat.css`、`.flat-admin` 皮肤类、`myblog-theme` / `myblog-admin-theme` 旧 localStorage 键。
- 配色表只在 `server/static/shared/m3.css` 的 `html[data-palette="…"]` 块里维护；`shared/theme.js` 的 `PALETTES` 只用于对话框色块。

## 改博客界面布局时，后端功能怎么接上

1. **首屏注入只有一个接线表：`server/app/page_hooks.py`**。
   改 `server/static/blog/index.html` 的布局时，先保住每个 hook 的 `targets`（id / 标签结构），
   或同步更新 hook 里的标记。跑 `pytest -q tests/test_static_integrity.py -k page_render_hooks`
   会立刻指出哪一处断了（标题 / 作者名 / 性别 / 简介 / 公告 / 头像 / 头像框 / 备案号 / 首帧数据）。
2. **首帧数据优先走 `window.__SITE_BOOT__`**：新字段放进 `main.py` 的 `boot` 字典，由 `blog.js`
   读取并渲染；不要为它新增字符串替换。
3. **接口调用查 `docs/API_MAP.md`**：每个 `/api/...` 对应哪个后端模块、哪个前端文件在调，一目了然。
   改完前端 / 后端后运行 `python3 scripts/api_map.py` 重新生成；`test_api_map_up_to_date` 会检查文档是否过期。
4. 前端调用的 `/api/...` 必须存在：`test_static_js_api_calls_exist` 会拦截写错的路径。
5. 改布局时如果确实删掉了某个首屏功能，请同时删掉 `page_hooks.py` 里对应 hook 和 `main.py` 里只为它准备的上下文字段，不要留着不生效的注入。

## 改前端资源

- 改完 CSS / JS 后，同步更新 `blog/index.html` 或 `admin/index.html` 里对应资源的 `?v=` 查询串，否则浏览器会用旧缓存。
- 不要新建“覆盖层”CSS 文件：补充样式优先写进现有文件（后台的 `admin-ux.css` / `admin-a11y.css` / `visit-details.css` 只放对应主题的补充规则）。

## 改后端 / 接口

- 站点配置保持嵌套结构（`blog` / `admin` 两个独立入口各自带 `host` / `http_port` / `https_port` / `tls_mode` / `cf_proxy` 等）；`config.json` 里的 `blog_host` / `admin_host` 是安装脚本写入的实际域名，不要删。
- 版本号只有一处来源：`server/app/admin_core.py` 的 `APP_VERSION`（安装脚本与 CLI 里同值）。
- 删除接口字段或函数前先全仓搜索调用方；没有调用方的才删，不要留“兼容旧客户端”的空壳分支。

## 提交前检查

```bash
bash scripts/check_all.sh
```

它依次跑：ruff、compileall、pytest、所有静态 JS 的 `node --check`、`bash -n`、
`api_map.py --check`、`repo_map.py --check`、`audit_repo.py --check`（功能 / 测试 / 守卫文件清单审计）、
`git diff --check`。

另有守卫测试防止半成品 / 史代码：
- `tests/test_static_integrity.py::test_single_theme_layer_per_surface`（不许第二套主题）
- `tests/test_static_integrity.py::test_page_render_hooks_exist_in_templates`（首屏注入标记不能丢）
- `tests/test_static_integrity.py::test_frontend_id_references_exist`（JS 引用的 id 必须还在）
- `tests/test_static_integrity.py::test_static_js_api_calls_exist`（前端接口必须存在）
- `tests/test_maintenance_hygiene.py::test_no_todo_fixme_markers`（源码里不许留 TODO / FIXME）
- `tests/test_maintenance_hygiene.py::test_no_debug_statements`（不许留 console.log / debugger / print）
- `tests/test_agent_integration.py`（各 agent 入口一致、`AGENTS.md` < 32 KiB、`CLAUDE.md` < 200 行、常驻上下文 < 16 KiB）