# Copilot 指令（仓库）

规则以 `AGENTS.md` 为准；开工先读 `docs/STATE.md` → `AGENTS.md` → `docs/REPO_MAP.md` → `docs/API_MAP.md`。

- 收工前 `bash scripts/check_all.sh` 必须全绿，并更新 `docs/STATE.md`。
- 不删测试、不 skip、不改弱断言、不删守卫文件；确认要删减时运行 `python3 scripts/audit_repo.py --update-baseline` 并在 PR 说明理由。
- 博客视觉只改 `server/static/blog/blog.css` 的 `body.blog-body`；后台只改 `server/static/admin/admin.css` 文末「Admin Flat 主题」。
- 改 CSS / JS 后 bump `index.html` 的 `?v=`；改 `index.html` 布局后保住 `server/app/page_hooks.py` 的 targets。
- 新首帧数据放 `window.__SITE_BOOT__`，由前端 JS 渲染，不要新增字符串替换。
