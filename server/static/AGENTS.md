# 前端目录约定（server/static）

改本目录的文件时先读这份；根目录 `AGENTS.md` 仍是总规则。

- 视觉主题只有一层：博客 `blog/blog.css` 的 `body.blog-body`「纸页 · 秋叶」；后台 `admin/admin.css` 文末「Admin Flat 主题」（覆盖登录页和对话框）。
- 配色表只在 `shared/m3.css` 的 `html[data-palette="…"]`；`shared/theme.js` 的 `PALETTES` 只用于色块。
- 改完 CSS / JS 同步 bump `blog/index.html` 或 `admin/index.html` 的 `?v=` 版本号。
- 改 `index.html` 布局后，检查 `server/app/page_hooks.py` 的 targets，跑 `python3 -m pytest -q tests/test_static_integrity.py -k page_render_hooks`。
- 前端 `/api/...` 必须存在（`docs/API_MAP.md` 有对照）；新首帧数据放 `window.__SITE_BOOT__`，由 `blog.js` / `admin.js` 渲染。
- 不要恢复已删除的旧主题（`flat.css`、`.flat-admin`），不要新建覆盖层 CSS。
- 更细的分层说明见 `server/static/README.md`。
