---
name: verify-repo
description: 改完仓库后跑全量检查并按失败类型修复。提交、收工前或 check_all.sh 报错时使用。
---

# 全量验证（收工前必跑）

1. 运行 `bash scripts/check_all.sh`。
2. 按输出顺序定位失败：

| 失败项 | 处理方式 |
| --- | --- |
| ruff | 修代码本身；不要改 `pyproject.toml` 的规则来绕过 |
| compileall / pytest | 看失败断言和测试名，修根因；不许改弱断言、加 skip、删测试 |
| node --check / bash -n | 修语法错误 |
| api_map --check | 运行 `python3 scripts/api_map.py` 重新生成 `docs/API_MAP.md` |
| repo_map --check | 运行 `python3 scripts/repo_map.py` 重新生成 `docs/REPO_MAP.md` |
| audit --check | 按报错逐条恢复；确认是有意删减才运行 `python3 scripts/audit_repo.py --update-baseline` 并在 PR 说明理由 |
| git diff --check | 修掉行尾空白 / 缺失换行 |

3. 禁止：改测试让它通过、skip 测试、删守卫测试、改守卫文件绕过检查、在代码里留 TODO / FIXME。
4. 全绿后更新 `docs/STATE.md`，再提交；需要时跑 `python3 scripts/audit_repo.py --update-baseline`。
