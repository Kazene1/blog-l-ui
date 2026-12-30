# 前端 ↔ 后端接线图

> 本文件由 `python3 scripts/api_map.py` 自动生成，不要手改；
> 改完前端 / 后端后重新生成（`tests/test_static_integrity.py::test_api_map_up_to_date` 会检查）。

## 1. 博客前台首屏注入（server/app/page_hooks.py）

改 `server/static/blog/index.html` 的布局时，先看这一节：每个 hook 的标记必须在模板里存在，
否则首屏数据会静默变成默认值。

| Hook | 模板里必须存在的标记 | 说明 |
| --- | --- | --- |
| `title` | `<title>我的博客</title>` | 页面 <title> |
| `site_name_attr` | `data-site-name>我的博客<` | 侧栏 / 页脚里带 data-site-name 的站点名 |
| `author_name` | `(id="authorName">)[^<]*(<)`<br>`(id="aboutName">)[^<]*(<)` | 侧栏与「关于」页的作者名 |
| `author_gender` | `<span class="profile-gender" id="authorGender" hidden></span>`<br>`<span class="profile-gender about-gender" id="aboutGender" hidden></span>` | 性别标签（无资料时保持 hidden） |
| `announcement` | `      <div class="search-wrap">` | 站点公告插在搜索框上方 |
| `author_bio` | `(id="authorBio">)[^<]*(<)`<br>`(id="aboutBio">)[^<]*(<)` | 作者简介 |
| `avatar` | `src="/static/shared/avatar-placeholder.jpg"` | 头像地址 |
| `avatar_frame` | `data-avatar-frame="none"` | 头像框 id |
| `avatar_frame_style` | `</head>` | 自定义头像框的 <style>（插在 </head> 前） |
| `boot_json` | `</head>` | 首帧数据 window.__SITE_BOOT__（插在 </head> 前） |
| `favicon` | `<link rel="icon" href="/favicon.ico">` | 自定义站点图标的缓存版本号 |
| `icp` | `(<span>© <span id="footYear">\d{4}</span> <b data-site-name>[^<]*</b>)(</span>)` | 页脚备案号（挂在 © 年份后面） |

## 2. 管理后台首屏注入（server/app/page_hooks.py）

| Hook | 模板里必须存在的标记 | 说明 |
| --- | --- | --- |
| `admin_site_name` | `我的博客` | 后台 HTML 里写死的默认站点名（标题 / 登录页 / 侧栏品牌） |

## 3. 博客前台调用的 API（server/static/blog）

| API | 方法 | 后端模块 | 前端调用位置 |
| --- | --- | --- | --- |
| `/api/album` | GET | `app.community` | `blog/blog.js` |
| `/api/album/{photo_id}/thumb` | GET | `app.community` | （无直接调用，由首帧数据或其它入口使用） |
| `/api/albums` | GET | `app.community` | （无直接调用，由首帧数据或其它入口使用） |
| `/api/comments` | GET, POST | `app.comments` | `blog/blog.js` |
| `/api/friends` | GET | `app.community` | `blog/blog.js` |
| `/api/posts` | GET | `app.public` | `blog/blog.js` |
| `/api/posts/{slug}` | GET | `app.public` | `blog/blog.js` |
| `/api/site/meta` | GET | `app.public` | `blog/blog.js` |
| `/api/stats` | GET | `app.public` | `blog/blog.js` |
| `/api/tags` | GET | `app.public` | `blog/blog.js` |
| `/api/turnstile/config` | GET | `app.turnstile` | `shared/turnstile.js` |
| `/api/turnstile/verify` | POST | `app.turnstile` | `blog/gate.html`、`shared/turnstile.js` |
| `/api/visit/activity` | POST | `app.public` | `blog/blog.js` |

## 4. 管理后台调用的 API（server/static/admin）

| API | 方法 | 后端模块 | 前端调用位置 |
| --- | --- | --- | --- |
| `/api/admin/accounts` | GET, POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/accounts/bulk` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/accounts/bulk-action` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/accounts/{user_id}` | DELETE, PUT | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/album` | GET, POST | `app.community` | `admin/admin.js` |
| `/api/admin/album/upload` | POST | `app.community` | `admin/admin.js` |
| `/api/admin/album/{photo_id}` | DELETE, PUT | `app.community` | `admin/admin.js` |
| `/api/admin/album/{photo_id}/thumb` | GET | `app.community` | （无直接调用） |
| `/api/admin/albums` | GET, POST | `app.community` | `admin/admin.js` |
| `/api/admin/albums/{album_id}` | DELETE, PUT | `app.community` | `admin/admin.js` |
| `/api/admin/archive/status` | GET | `app.admin_site` | `admin/admin.js` |
| `/api/admin/archive/sync` | POST | `app.admin_site` | `admin/admin.js` |
| `/api/admin/backup` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/backup/download` | GET | `app.admin_core` | `admin/admin.js` |
| `/api/admin/blocks` | GET, POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/blocks/bulk` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/blocks/export` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/blocks/{block_id}` | DELETE | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/cf/bind` | POST | `app.admin_cf` | `admin/admin.js` |
| `/api/admin/cf/ip` | GET | `app.admin_cf` | `admin/admin.js` |
| `/api/admin/cf/status` | GET | `app.admin_cf` | `admin/admin.js` |
| `/api/admin/cf/token` | DELETE, GET, PUT | `app.admin_cf` | `admin/admin.js` |
| `/api/admin/change-password` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/comments` | GET | `app.comments` | `admin/admin.js` |
| `/api/admin/comments/bulk` | POST | `app.comments` | `admin/admin.js` |
| `/api/admin/comments/{comment_id}` | DELETE, PUT | `app.comments` | `admin/admin.js` |
| `/api/admin/dashboard` | GET | `app.admin_core` | `admin/admin.js` |
| `/api/admin/friends` | GET, POST | `app.community` | `admin/admin.js` |
| `/api/admin/friends/avatar` | POST | `app.community` | `admin/admin.js` |
| `/api/admin/friends/{friend_id}` | DELETE, PUT | `app.community` | `admin/admin.js` |
| `/api/admin/health` | GET | `app.admin_health` | `admin/admin.js` |
| `/api/admin/import` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/import/tg` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/login` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/logout` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/me` | GET | `app.admin_core` | `admin/admin.js` |
| `/api/admin/media` | GET, POST | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/media/{media_id}` | DELETE | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/net/proxy` | GET, PUT | `app.admin_net` | `admin/admin.js` |
| `/api/admin/net/proxy/test` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/net/proxy/use-xray` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/passkeys` | GET | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/login/begin` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/login/finish` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/password/begin` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/password/finish` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/register/begin` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/register/finish` | POST | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/passkeys/{cred_id}` | DELETE | `app.admin_passkeys` | `admin/admin.js` |
| `/api/admin/posts` | GET, POST | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/posts/{post_id}` | DELETE, GET, PUT | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/posts/{post_id}/pin` | POST | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/posts/{post_id}/toggle` | POST | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/security/audit` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/sessions` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/sessions/revoke-others` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/sessions/{sid}` | DELETE | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/settings` | GET, PUT | `app.admin_core` | `admin/admin.js` |
| `/api/admin/settings/export` | GET | `app.admin_core` | `admin/admin.js` |
| `/api/admin/settings/import` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/settings/reset` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/settings/test-telegram` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/setup` | POST | `app.admin_core` | `admin/admin.js` |
| `/api/admin/site` | GET, PUT | `app.admin_site` | `admin/admin.js` |
| `/api/admin/site/frontend.zip` | GET | `app.admin_site` | `admin/admin.js` |
| `/api/admin/site/frontend/info` | GET | `app.admin_site` | `admin/admin.js` |
| `/api/admin/site/origin-cert` | DELETE, GET, POST | `app.admin_site` | `admin/admin.js` |
| `/api/admin/site/test` | POST | `app.admin_site` | `admin/admin.js` |
| `/api/admin/status` | GET | `app.admin_core` | `admin/admin.js` |
| `/api/admin/storage/export` | GET | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/storage/info` | GET | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/storage/migrate` | POST | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/storage/migrate/cancel` | POST | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/storage/migrate/status` | GET | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/storage/plan` | GET | `app.admin_storage` | `admin/admin.js` |
| `/api/admin/tags` | GET | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/video/resolve` | POST | `app.admin_posts` | `admin/admin.js` |
| `/api/admin/visits` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/visits/geo` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/visits/{visit_id}/ban` | POST | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/visits/{visit_id}/details` | GET | `app.admin_sec` | `admin/admin.js` |
| `/api/admin/xray/install` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/node` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/start` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/status` | GET | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/stop` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/test` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/uninstall` | POST | `app.admin_net` | `admin/admin.js` |
| `/api/admin/xray/update` | POST | `app.admin_net` | `admin/admin.js` |

## 5. 其它后端路由（静态资源 / 媒体 / 健康检查等）

| 路径 | 方法 | 后端模块 |
| --- | --- | --- |
| `/favicon.ico` | GET | `app.main` |
| `/healthz` | GET | `app.main` |
| `/media/{media_id}` | GET | `app.public` |
| `/robots.txt` | GET | `app.main` |
| `/{full_path:path}` | GET | `app.main` |
