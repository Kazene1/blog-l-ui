# 前端资源说明

这个目录是博客前台、管理后台和共用组件唯一的静态资源来源。改 UI 之前先看这里，避免把已经删掉的旧主题又改回来。

## 文件分层

| 文件 | 作用 |
| --- | --- |
| `shared/m3.css` | 设计 token（`:root` / `[data-theme="dark"]` / 配色）和通用基础组件（按钮、卡片、输入框、对话框等）。**不含任何具体页面的布局。** |
| `shared/theme.js` | 亮 / 暗 / 跟随设备 + 配色面板；模式存 `localStorage['myblog-theme-mode']`。 |
| `shared/{icons,md,avatar-frame,turnstile,video-link,geo-names}.js` | 共用脚本；`world.svg` 只给后台地图用，不要加进前台导出包。 |
| `blog/blog.css` | 博客前台样式。**只有一个视觉主题：`body.blog-body`（暖纸与墨色）。** |
| `blog/blog.js` | 博客前台逻辑（文章、相册、友链、留言、广告、阅读器）。 |
| `admin/admin.css` | 管理后台样式。**只有一个视觉主题：文末「Admin Flat 主题」，作用于整个 `body.admin-body`（含登录页与对话框）。** |
| `admin/admin.js` | 管理后台逻辑。 |
| `admin/{admin-ux,admin-a11y,visit-details}.css` | 后台的补充样式（可用性 / 无障碍 / 访问详情表格），只放布局和可访问性规则，不是第二套主题。 |
| `blog/gate.html` | 入口人机验证页，自带内联样式；主色取自 `shared/m3.css` 的 `[data-palette]` 块。 |

## 样式修改规则（重要）

1. **改视觉（颜色、背景、纸感、边框、圆角、阴影）**
   - 博客：只改 `blog/blog.css` 中「纸页 · 秋叶」这一段（`body.blog-body` 开头）。
   - 后台：只改 `admin/admin.css` 末尾「Admin Flat 主题」这一段（`body.admin-body` 开头，覆盖登录页和对话框）。
2. **改布局 / 结构（尺寸、排列、间距、显示隐藏）**
   - 博客：`blog.css` 上半部分。
   - 后台：`admin.css` 前半部分。
3. **不要恢复已经删除的旧主题**
   - 博客旧 M3 视觉覆盖（`body.blog-body` 之外的重复颜色 / 背景 / 阴影）已删除；同一属性只保留一处定义。
   - 后台旧 M3 紫色配色和 `flat.css` 已删除，`.flat-admin` 皮肤类也去掉了；`admin.css` 末尾的 Flat 主题是唯一视觉来源。
4. **缓存刷新**：改完 JS / CSS 后，把 `admin/index.html` 或 `blog/index.html` 里对应 `?v=` 版本号一起更新，否则浏览器会继续用旧缓存。
5. **不要引入第二套主题或“旧版兼容”分支**：主题切换只走 `shared/theme.js` 的 `data-theme` / `data-palette`；配色表只在 `shared/m3.css` 的 `html[data-palette="…"]` 块里；接口字段保持当前嵌套结构（`blog` / `admin` 两个独立入口）。
6. **不要新建覆盖层 CSS**：补充样式写进现有文件；后台的三个补充文件只放布局与可访问性规则。
## 改博客 / 后台界面时，后端接线在哪里

- 首屏注入（标题、作者资料、公告、备案号、`window.__SITE_BOOT__`）全部列在 `server/app/page_hooks.py`，
  每个 hook 的 `targets` 必须仍存在于对应 `index.html`；改布局后跑
  `pytest -q tests/test_static_integrity.py -k page_render_hooks`。
- 前端调用的接口与后端模块的对应关系见 `docs/API_MAP.md`（`python3 scripts/api_map.py` 重新生成）。
- 新首帧数据请放进 `window.__SITE_BOOT__`，由 `blog.js` / `admin.js` 渲染，不要新增字符串替换。
