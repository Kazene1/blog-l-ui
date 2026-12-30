---
name: repo-audit
description: 检查本次改动有没有删功能 / 删测试 / 删守卫 / 改弱检查，以及什么时候该更新基线。提交前、用户问「有没有少东西」时使用。
---

# 仓库审计

1. 跑 `python3 scripts/audit_repo.py --check`（或看 `docs/BASELINE.json`）。
2. 报错时逐条确认：
   - 删了路由 / hook / 后端模块 / 静态文件 → 恢复，或确认是有意删减；
   - 删了测试 / 减少断言 → 恢复，绝不允许静默删减；
   - 受保护文件哈希变化 → 若是有意修改（例如新增守卫规则），需要更新基线。
3. 确认要更新基线时：运行 `python3 scripts/audit_repo.py --update-baseline`，脚本会列出相对旧基线的删减项；把删了什么、为什么删写进 PR 描述。
4. 禁止：为了过检查而改弱断言、skip 测试、把守卫文件换成空文件。
