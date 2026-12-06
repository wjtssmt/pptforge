#!/usr/bin/env bash
# pptforge 统一入口：自动定位仓库根目录，支持从任意工作目录调用。
# 用法：bash /path/to/pptforge/scripts/pptforge.sh <cli 子命令> [参数...]
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"

PY=""
for candidate in \
  "$REPO_ROOT/.venv/Scripts/python.exe" \
  "$REPO_ROOT/.venv/bin/python" \
  "$(command -v python3 2>/dev/null || true)" \
  "$(command -v python 2>/dev/null || true)"
do
  if [[ -n "$candidate" && -x "$candidate" ]]; then
    PY="$candidate"
    break
  fi
done

if [[ -z "$PY" ]]; then
  echo "未找到可用的 Python 解释器。请先安装 Python 3.10+，并在仓库根目录创建 .venv 后执行 pip install -e ." >&2
  exit 127
fi

# Windows Python 不识别 MSYS 的 /c/... 路径，也不使用冒号作路径分隔符。
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    REPO_ROOT_PY="$(cygpath -w "$REPO_ROOT" 2>/dev/null || printf '%s' "$REPO_ROOT")"
    SEP=";"
    ;;
  *)
    REPO_ROOT_PY="$REPO_ROOT"
    SEP=":"
    ;;
esac
if [[ -n "${PYTHONPATH:-}" ]]; then
  export PYTHONPATH="$REPO_ROOT_PY$SEP$PYTHONPATH"
else
  export PYTHONPATH="$REPO_ROOT_PY"
fi
exec "$PY" -m pptforge "$@"
