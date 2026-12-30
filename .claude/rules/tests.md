---
paths:
  - "tests/**/*.py"
---

# 测试约定

- 不许 `pytest.mark.skip` / `xfail` / `pytest.skip` / 空断言 / 空壳测试；不许把断言改弱。
- 新功能补测试；静态资源改动看 `tests/test_static_integrity.py`。
- 删测试或改守卫文件前：运行 `python3 scripts/audit_repo.py --update-baseline`，并在 PR 里说明删了什么、为什么删。
- 夹具在 `tests/conftest.py`；`_home_html_cache` 的重置键是 `["expires"]` 和 `["page"]`。
