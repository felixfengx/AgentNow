#!/usr/bin/env bash
# Cloud Agent 依赖安装：前端 pnpm、Electron 二进制、后端 uv。必须可重复执行。
set -euo pipefail

# Builds 通常把仓库放在 /agent/repos/AgentNow；部分运行的工作区是 /workspace。
if [ -d '/agent/repos/AgentNow' ]; then
  cd '/agent/repos/AgentNow' || exit $?
elif [ -f '/workspace/package.json' ] && [ -d '/workspace/backend' ]; then
  cd /workspace || exit $?
fi

if ! command -v uv >/dev/null 2>&1; then
  bash .cursor/base-install.sh
fi

corepack enable
corepack prepare pnpm@10.14.0 --activate

pnpm install --frozen-lockfile

# Electron 42+ 不再通过 postinstall 下载二进制，首次运行前需要显式安装
node node_modules/electron/install.js

(
  cd backend
  uv sync --frozen
)
