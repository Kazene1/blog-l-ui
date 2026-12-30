"""博客 / 后台首屏的服务端注入点（唯一接线表）。

为什么要有这个文件：
  `main.py` 会把站点名、作者资料、公告、备案号等直接写进 `index.html` 首帧，
  避免页面加载后再闪一下。这些注入依赖模板里的固定标记（id / 标签结构）。
  改 `server/static/blog/index.html` 的布局时，先看这里每个 hook 的 `targets`：
  - `targets` 里的字面量或正则必须仍然能在模板里找到；
  - 找不到时首屏数据会静默丢失（不会报错，只是显示成默认值）。
  `tests/test_static_integrity.py::test_page_render_hooks_exist_in_templates` 会拦住这种情况。

新增首帧数据的推荐做法：
  把数据塞进 `window.__SITE_BOOT__`（main.py 的 boot 字典），由 `blog.js` 用 DOM 渲染，
  不要在这里再加字符串替换；只有当某个字段必须在 HTML 首帧就存在时才加 hook。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Mapping


@dataclass(frozen=True)
class PageHook:
    """一个首屏注入点。

    name: 给人看的名字（测试报错时会打印它）
    targets: 模板里必须存在的字面量或正则；match 为 "literal" 时按子串查找，否则按正则
    apply: 用 ctx 里的值改 page，返回新 page
    note: 简短说明改布局时要保住什么
    """

    name: str
    targets: tuple[str, ...]
    match: str
    apply: Callable[[str, Mapping[str, object]], str]
    note: str = ""


def _sub_by_id(page: str, element_id: str, value: str) -> str:
    """把 `<... id="x">旧内容<` 里的旧内容换成 value（只替换第一处）。"""
    pattern = rf'(id="{re.escape(element_id)}">)[^<]*(<)'
    return re.sub(pattern, lambda m: m.group(1) + value + m.group(2), page, count=1)


# ---------------------------------------------------------------------------
# 博客前台首屏 hooks（顺序 = 注入顺序）
# ---------------------------------------------------------------------------
BLOG_HOOKS: tuple[PageHook, ...] = (
    PageHook(
        name="title",
        targets=("<title>我的博客</title>",),
        match="literal",
        apply=lambda page, c: page.replace(
            "<title>我的博客</title>", f"<title>{c['title']}</title>", 1
        ),
        note="页面 <title>",
    ),
    PageHook(
        name="site_name_attr",
        targets=("data-site-name>我的博客<",),
        match="literal",
        apply=lambda page, c: page.replace(
            "data-site-name>我的博客<", f"data-site-name>{c['title']}<"
        ),
        note="侧栏 / 页脚里带 data-site-name 的站点名",
    ),
    PageHook(
        name="author_name",
        targets=(r'(id="authorName">)[^<]*(<)', r'(id="aboutName">)[^<]*(<)'),
        match="regex",
        apply=lambda page, c: _sub_by_id(_sub_by_id(page, "authorName", c["name"]), "aboutName", c["name"]),
        note="侧栏与「关于」页的作者名",
    ),
    PageHook(
        name="author_gender",
        targets=(
            '<span class="profile-gender" id="authorGender" hidden></span>',
            '<span class="profile-gender about-gender" id="aboutGender" hidden></span>',
        ),
        match="literal",
        apply=lambda page, c: page
        .replace(
            '<span class="profile-gender" id="authorGender" hidden></span>',
            f'<span class="profile-gender" id="authorGender"{c["gender_hidden"]}>{c["gender_label"]}</span>',
            1,
        )
        .replace(
            '<span class="profile-gender about-gender" id="aboutGender" hidden></span>',
            f'<span class="profile-gender about-gender" id="aboutGender"{c["gender_hidden"]}>{c["gender_label"]}</span>',
            1,
        ),
        note="性别标签（无资料时保持 hidden）",
    ),
    PageHook(
        name="announcement",
        targets=('      <div class="search-wrap">',),
        match="literal",
        apply=lambda page, c: (
            page
            if not c["announcement_html"]
            else page.replace(
                '      <div class="search-wrap">',
                "      " + c["announcement_html"] + "\n\n      <div class=\"search-wrap\">",
                1,
            )
        ),
        note="站点公告插在搜索框上方",
    ),
    PageHook(
        name="author_bio",
        targets=(r'(id="authorBio">)[^<]*(<)', r'(id="aboutBio">)[^<]*(<)'),
        match="regex",
        apply=lambda page, c: _sub_by_id(_sub_by_id(page, "authorBio", c["bio"]), "aboutBio", c["bio"]),
        note="作者简介",
    ),
    PageHook(
        name="avatar",
        targets=('src="/static/shared/avatar-placeholder.jpg"',),
        match="literal",
        apply=lambda page, c: page.replace(
            'src="/static/shared/avatar-placeholder.jpg"', f'src="{c["avatar"]}"'
        ),
        note="头像地址",
    ),
    PageHook(
        name="avatar_frame",
        targets=('data-avatar-frame="none"',),
        match="literal",
        apply=lambda page, c: page.replace('data-avatar-frame="none"', f'data-avatar-frame="{c["frame_id"]}"'),
        note="头像框 id",
    ),
    PageHook(
        name="avatar_frame_style",
        targets=("</head>",),
        match="literal",
        apply=lambda page, c: (
            page if not c["frame_style"] else page.replace("</head>", c["frame_style"] + "\n</head>", 1)
        ),
        note="自定义头像框的 <style>（插在 </head> 前）",
    ),
    PageHook(
        name="boot_json",
        targets=("</head>",),
        match="literal",
        apply=lambda page, c: page.replace("</head>", c["boot_script"] + "\n</head>", 1),
        note="首帧数据 window.__SITE_BOOT__（插在 </head> 前）",
    ),
    PageHook(
        name="favicon",
        targets=('<link rel="icon" href="/favicon.ico">',),
        match="literal",
        apply=lambda page, c: (
            page if not c["favicon_tag"] else page.replace('<link rel="icon" href="/favicon.ico">', c["favicon_tag"], 1)
        ),
        note="自定义站点图标的缓存版本号",
    ),
    PageHook(
        name="icp",
        targets=(
            r'(<span>© <span id="footYear">\d{4}</span> <b data-site-name>[^<]*</b>)(</span>)',
        ),
        match="regex",
        apply=lambda page, c: (
            page
            if not c["icp_html"]
            else re.sub(
                r'(<span>© <span id="footYear">\d{4}</span> <b data-site-name>[^<]*</b>)(</span>)',
                lambda m: m.group(1) + c["icp_html"] + m.group(2),
                page,
                count=1,
            )
        ),
        note="页脚备案号（挂在 © 年份后面）",
    ),
)

# ---------------------------------------------------------------------------
# 管理后台首屏 hooks
# ---------------------------------------------------------------------------
ADMIN_HOOKS: tuple[PageHook, ...] = (
    PageHook(
        name="admin_site_name",
        targets=("我的博客",),
        match="literal",
        apply=lambda page, c: page.replace("我的博客", c["title"]),
        note="后台 HTML 里写死的默认站点名（标题 / 登录页 / 侧栏品牌）",
    ),
)


def check_targets(hooks: tuple[PageHook, ...], template: str) -> list[str]:
    """返回 hook 里找不到的 target 描述；空列表表示全部命中。"""
    missing: list[str] = []
    for hook in hooks:
        for target in hook.targets:
            if hook.match == "regex":
                ok = bool(re.search(target, template))
            else:
                ok = target in template
            if not ok:
                missing.append(f"{hook.name}: {target!r} 不在模板里（{hook.note or '见 page_hooks.py'}）")
    return missing
