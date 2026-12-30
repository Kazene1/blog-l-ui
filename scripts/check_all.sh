#!/usr/bin/env bash
# 全量检查：改完仓库后运行这个脚本，全部通过才算完成。
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== ruff =="
ruff check server/app scripts tests

echo "== compileall =="
python3 -m compileall -q server/app scripts

echo "== pytest =="
python3 -m pytest -q

echo "== node --check =="
find server/static -name '*.js' -print0 | xargs -0 -n1 node --check

echo "== bash -n =="
bash -n install.sh scripts/*.sh

echo "== api_map =="
python3 scripts/api_map.py --check

echo "== repo_map =="
python3 scripts/repo_map.py --check

echo "== audit =="
python3 scripts/audit_repo.py --check

if git rev-parse --git-dir >/dev/null 2>&1; then
  echo "== git diff --check =="
  git diff --check
fi

echo "ALL CHECKS PASSED"