#!/usr/bin/env bash
# 将 pptforge 安装为 WorkBuddy 用户级技能，并安装 Python 依赖。
# 用法：bash scripts/install.sh
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_DIR="$HOME/.workbuddy/skills"
LINK="$SKILL_DIR/pptforge"

mkdir -p "$SKILL_DIR"
if [[ -e "$LINK" || -L "$LINK" ]]; then
  echo "技能目录已存在：$LINK（跳过链接步骤）"
else
  ln -s "$REPO_ROOT" "$LINK"
  echo "已注册技能：$LINK -> $REPO_ROOT"
fi

PY=""
for candidate in \
  "$(command -v python3 2>/dev/null || true)" \
  "$(command -v python 2>/dev/null || true)"
do
  if [[ -n "$candidate" && -x "$candidate" ]]; then
    PY="$candidate"
    break
  fi
done
if [[ -z "$PY" ]]; then
  echo "未找到 Python 解释器，请先安装 Python 3.10+。" >&2
  exit 1
fi

if [[ ! -d "$REPO_ROOT/.venv" ]]; then
  "$PY" -m venv "$REPO_ROOT/.venv"
fi

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) VENV_PY="$REPO_ROOT/.venv/Scripts/python.exe" ;;
  *)                    VENV_PY="$REPO_ROOT/.venv/bin/python" ;;
esac

"$VENV_PY" -m pip install -e "$REPO_ROOT"
echo "安装完成。重启 WorkBuddy 会话后，对话中说「把这份 Word 按这个模板做成可编辑 PPT」即可触发。"
