# 仓库地图（自动生成）

> 由 `python3 scripts/repo_map.py` 生成，不要手改；目录结构变化后重新生成。
> 上下文丢失 / 换会话时先读这里，再看 `docs/AI_MAINTENANCE.md`。

## 顶层文件

| 文件 | 说明 |
| --- | --- |
| `install.sh` | 安装、依赖与部署流程 |
| `AGENTS.md` | 给 AI 维护者的约定（每次开工先读） |
| `README.md` | 项目说明与目录结构 |
| `pyproject.toml` | Ruff（兼容 Python 3.9）与 Pytest 配置 |

## 后端模块（server/app）

| 模块 | 说明 | 行数 | 路由数 |
| --- | --- | --- | --- |
| `admin_cf.py` | 管理后台 API：Cloudflare 小黄云域名绑定（Token / DNS 记录 / SSL 模式）。 | 217 | 6 |
| `admin_core.py` | 管理后台 API（一）：状态/首次设置/登录/仪表盘/站点与 Telegram 设置/备份到 Telegram | 2090 | 16 |
| `admin_health.py` | 后台「运行状态与提醒」：磁盘、数据库、功能组合冲突检查。 | 227 | 1 |
| `admin_net.py` | 网络出口相关的后台接口：Telegram 机器人代理（SOCKS / HTTP） + 可选 Xray。 | 239 | 12 |
| `admin_passkeys.py` | 管理后台 API（五）：安全密钥（Passkey / WebAuthn） | 139 | 8 |
| `admin_posts.py` | 管理后台 API（二）：文章 CRUD（FTS 秒搜索）、媒体上传（Telegram 落盘） | 581 | 12 |
| `admin_sec.py` | 管理后台 API（三）：访客日志（默认脱敏，可关闭）、IP 封禁（单个/CIDR/批量）、账号批量管理 | 688 | 20 |
| `admin_site.py` | 管理后台 API：站点与访问（域名 / 端口 / TLS 四模式 / Cloudflare 小黄云 / 连通性测试） | 526 | 10 |
| `admin_storage.py` | 管理后台 API（四）：媒体存储位置（TG/磁盘）查看、迁移、进度、全量导出 | 66 | 6 |
| `ads.py` | 博客广告：数据结构、校验、前台输出。 | 185 | 0 |
| `archive_sync.py` | 定时把站点提交给互联网档案馆（Wayback Machine Save Page Now）。 | 180 | 0 |
| `cloudflare.py` | Cloudflare API 客户端（只做「小黄云域名绑定」需要的几件事）。 | 409 | 0 |
| `comments.py` | 博客侧边栏留言板：公开留言 / 图片上传 / 管理员审核、回复与批量管理。 | 600 | 6 |
| `common.py` | 公共助手：设置读写、客户端真实 IP、管理员会话鉴权 | 649 | 0 |
| `community.py` | 友链与相册：后台可配置，博客前台只读取启用/已加入相册的内容。 | 717 | 19 |
| `config.py` | 全局配置：路径、config.json、密钥 | 187 | 0 |
| `cors.py` | 跨域（CORS）：白名单 / 黑名单两种模式，默认关闭。 | 183 | 0 |
| `db.py` | SQLite 数据层：schema、FTS 全文搜索、通用查询助手（全部参数化，杜绝注入） | 774 | 0 |
| `frontend_export.py` | 把博客前台打包成可以直接上传到 Cloudflare Pages 的 ZIP。 | 143 | 0 |
| `geo.py` | IP → 国家码 / 网络类型识别（「访问与 IP」页的国旗、世界地图与智能封禁）。 | 351 | 0 |
| `image_types.py` | 浏览器能直接显示的图片 MIME 白名单。 | 90 | 0 |
| `limits.py` | 进程内有界计数器。 | 74 | 0 |
| `main.py` | 我的博客 —— FastAPI 主程序 | 1506 | 4 |
| `media_store.py` | 媒体文件的落盘 / Telegram 存储与索引清理。 | 365 | 0 |
| `page_hooks.py` | 博客 / 后台首屏的服务端注入点（唯一接线表）。 | 202 | 0 |
| `parts.py` | 大文件分片中转：>20MB 的媒体切成 16MB 分片逐个 sendDocument 落 TG 存储会话， | 108 | 0 |
| `passkeys.py` | 安全密钥（Passkey / WebAuthn）：注册 / 免密登录 / 用密钥重置密码。 | 317 | 0 |
| `public.py` | 博客公开 API：文章列表/全文搜索/阅读、访问统计、媒体经 VPS 代理（绝不外露 t.me 链接） | 807 | 7 |
| `request_limits.py` | 限制 API 请求体，并在 FastAPI / Starlette 解析 multipart 前限制上传。 | 283 | 0 |
| `security.py` | 安全工具：密码哈希（PBKDF2）、会话令牌、IP 脱敏/标记、IP/CIDR 解析与封禁匹配、本机/内网地址识别 | 907 | 0 |
| `sensitive_words.py` | 留言敏感词过滤：两套内置词库，后台可分别开关。 | 421 | 0 |
| `shared_limits.py` | 跨进程固定窗口限流。 | 152 | 0 |
| `site_config.py` | 站点接入配置：每个域名独立的端口 / TLS / 小黄云（生成 Caddyfile 由 root 助手应用） | 861 | 0 |
| `site_guard.py` | 站点防护：防扒站过滤 + 维护模式（熔断）。 | 155 | 0 |
| `storage_migrate.py` | 媒体存储位置：TG ↔ 服务器磁盘 双向迁移（后台任务 + 进度轮询）与全量数据打包导出。 | 653 | 0 |
| `telegram.py` | Telegram Bot API 客户端（异步）。用作博客媒体存储：照片/视频/文档落到私有频道， | 235 | 0 |
| `thumbs.py` | 媒体缩略图：把大图压成小 JPEG，后台媒体库不再一次下载原图。 | 155 | 0 |
| `turnstile.py` | Cloudflare Turnstile：可选的人机验证（不是 reCAPTCHA，国内可直连） | 256 | 2 |
| `xray.py` | 可选的 Xray-core 管理（默认不安装、不运行）。 | 997 | 0 |

## 前端资源（server/static）

| 文件 | 大小 |
| --- | --- |
| `AGENTS.md` | 988 B |
| `README.md` | 3.4 KB |
| `admin/admin-a11y.css` | 2.5 KB |
| `admin/admin-ux.css` | 3.8 KB |
| `admin/admin.css` | 147.7 KB |
| `admin/admin.js` | 322.7 KB |
| `admin/index.html` | 148.7 KB |
| `admin/visit-details.css` | 4.7 KB |
| `blog/blocker-notice.js` | 4.7 KB |
| `blog/blog.css` | 88.8 KB |
| `blog/blog.js` | 95.8 KB |
| `blog/gate.html` | 7.6 KB |
| `blog/index.html` | 16.7 KB |
| `shared/avatar-frame.css` | 1.1 KB |
| `shared/avatar-frame.js` | 7.3 KB |
| `shared/fonts/TWEMOJI-COUNTRY-FLAGS-LICENSE.md` | 2.7 KB |
| `shared/fonts/lxgw-wenkai-lite-common.woff2` | 873.9 KB |
| `shared/fonts/lxgw-wenkai-lite-regular.woff2` | 1.6 MB |
| `shared/fonts/lxgw-wenkai.css` | 45.7 KB |
| `shared/fonts/twemoji-country-flags.woff2` | 76.5 KB |
| `shared/geo-names.js` | 7.1 KB |
| `shared/icon.svg` | 300 B |
| `shared/icons.js` | 10.4 KB |
| `shared/m3.css` | 37.2 KB |
| `shared/md.js` | 9.8 KB |
| `shared/theme.js` | 14.4 KB |
| `shared/turnstile.js` | 8.3 KB |
| `shared/video-link.js` | 9.9 KB |
| `shared/world.svg` | 1.2 MB |

## 脚本（scripts）

| 脚本 | 说明 |
| --- | --- |
| `api_map.py` | 生成 docs/API_MAP.md：前端 UI ↔ 后端路由 / 首屏注入点的唯一接线图。 |
| `audit_repo.py` | 仓库审计：防止后续 AI 删功能 / 删测试 / 删守卫 / 把检查改残 / 写误导性文档。 |
| `check_all.sh` | 全量检查：改完仓库后运行这个脚本，全部通过才算完成。 |
| `l-ui.sh` | ============================================================================ |
| `repo_map.py` | 生成 docs/REPO_MAP.md：整仓速览（模块 / 行数 / 路由数 / 静态资源 / 测试 / 脚本）。 |
| `reset_admin_password.py` | 我的博客 · 管理员密码重置工具 |
| `site_apply.sh` | ============================================================ |
| `uninstall.sh` | 我的博客 · 卸载脚本（保留数据可选） |

## Agent 入口（各 AI 工具读同一套规则）

| 文件 | 作用 |
| --- | --- |
| `AGENTS.md` | 唯一规则源（Arena Agent / Codex / Cursor / Copilot / Gemini CLI 都读） |
| `CLAUDE.md` | Claude Code 入口，首行 `@AGENTS.md` |
| `server/static/AGENTS.md` | 前端目录嵌套规则（最近的规则优先） |
| `.claude/skills/*/SKILL.md` | Claude 按需加载的流程（verify-repo / layout-change / repo-audit） |
| `.claude/rules/*.md` | 按路径加载的规则（server/static、server/app、tests） |
| `.claude/agents/*.md` | 只读子代理（repo-auditor / layout-reviewer） |
| `.claude/settings.json` | 权限：允许跑检查脚本，禁止直接改基线 / 危险命令 |
| `.cursor/rules/*.mdc` | Cursor 规则（project 常驻，frontend 按路径） |
| `.github/copilot-instructions.md` | Copilot 指令 |
| `.gemini/settings.json` | Gemini CLI 指向 AGENTS.md |

## 测试（tests）

| 文件 | 测试函数数 |
| --- | --- |
| `test_agent_integration.py` | 11 |
| `test_auth_and_rbac.py` | 0 |
| `test_backup_and_export.py` | 0 |
| `test_common_and_limits.py` | 0 |
| `test_content_comments_media.py` | 0 |
| `test_guard_integrity.py` | 8 |
| `test_maintenance_hygiene.py` | 6 |
| `test_middleware.py` | 0 |
| `test_static_integrity.py` | 10 |

## 文档（docs）

| 文件 | 说明 |
| --- | --- |
| `API_MAP.md` | 前端 ↔ 后端接线图（`scripts/api_map.py` 生成） |
| `AI_MAINTENANCE.md` | AI 维护手册：改哪里、怎么验证、禁止事项 |
| `STATE.md` | 当前状态 / 交接记录（每次收工更新） |
| `BASELINE.json` | 功能 / 测试 / 守卫文件清单（`scripts/audit_repo.py` 生成） |
| `REPO_MAP.md` | 本文件 |
