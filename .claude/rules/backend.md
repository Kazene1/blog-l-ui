---
paths:
  - "server/app/**/*.py"
---

# 后端约定

- 首屏注入只走 `server/app/page_hooks.py` 的 hooks；不要在 Python 里用 `str.replace` 拼 HTML。
- 新首帧数据放 `window.__SITE_BOOT__`（`main.py` 的 `boot` 字典）。
- Python 3.9 兼容：`X | Y` 注解必须有 `from __future__ import annotations`；`ruff check server/app scripts tests` 通过。
- 站点配置保持嵌套（`blog` / `admin` 两个入口）；`config.json` 的 `blog_host` / `admin_host` 不要删。
- 版本号只改 `server/app/admin_core.py` 的 `APP_VERSION`（与 `install.sh` / `scripts/l-ui.sh` 一致）。
- 删接口 / 字段前先全仓搜索调用方，不留「兼容旧客户端」的空壳分支。
- 模块保留模块级 docstring，路由加 docstring。
