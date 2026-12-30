---
paths:
  - "server/static/**/*"
---

# 前端资源约定

- 视觉主题只有一层：博客只改 `blog/blog.css` 的 `body.blog-body`「纸页 · 秋叶」；后台只改 `admin/admin.css` 文末「Admin Flat 主题」；配色表只在 `shared/m3.css` 的 `html[data-palette="…"]`。
- 布局 / 结构改各 CSS 前半部分；不要新建覆盖层 CSS；不要恢复已删除的旧主题（`flat.css`、`.flat-admin`）。
- 改完 CSS / JS 同步更新 `blog/index.html` 或 `admin/index.html` 的 `?v=` 版本号。
- 改 `index.html` 布局后：确认 `server/app/page_hooks.py` 的 `targets` 还在，跑 `python3 -m pytest -q tests/test_static_integrity.py -k page_render_hooks`。
- 前端调用的 `/api/...` 必须存在（对照 `docs/API_MAP.md`）；新首帧数据放 `window.__SITE_BOOT__`，由 `blog.js` / `admin.js` 渲染。
- 不留 `console.log` / `debugger` / `TODO`。
