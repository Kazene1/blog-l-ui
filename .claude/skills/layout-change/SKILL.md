---
name: layout-change
description: 改博客前台或管理后台的界面布局 / 样式时，保证后端接线不断。改 server/static 下 CSS / JS / HTML 时使用。
---

# 改界面布局时，后端功能怎么接上

1. 读 `docs/AI_MAINTENANCE.md` 的「改哪里查哪里」，以及 `server/static/README.md`。
2. 视觉主题只有一层：
   - 博客：只改 `server/static/blog/blog.css` 的 `body.blog-body`「纸页 · 秋叶」段。
   - 后台：只改 `server/static/admin/admin.css` 文末「Admin Flat 主题」段。
   - 布局 / 结构改各 CSS 文件前半部分；不要新建覆盖层 CSS；不要恢复 `flat.css` / `.flat-admin`。
3. 首屏注入只有一个接线表 `server/app/page_hooks.py`：
   - 改 `blog/index.html` / `admin/index.html` 后，先确认每个 hook 的 `targets` 还在（id / 标签结构），或同步更新 hook。
   - 跑 `python3 -m pytest -q tests/test_static_integrity.py -k page_render_hooks`。
4. 新首帧数据放 `window.__SITE_BOOT__`（`main.py` 的 `boot` 字典），由 `blog.js` / `admin.js` 渲染；不要新增字符串替换。
5. 改完 CSS / JS 同步 bump `index.html` 里对应资源的 `?v=` 版本号。
6. 前端调用的 `/api/...` 必须存在（`docs/API_MAP.md` 有对照）；接口变了重新运行 `python3 scripts/api_map.py`。
7. 收工跑 `bash scripts/check_all.sh`，并更新 `docs/STATE.md`。
