#!/usr/bin/env bash
# Cloud Agent 基础工具：安装固定版本的 uv。从 /tmp 执行，避免受仓库包管理规则影响。
set -euo pipefail
cd /tmp

UV_VERSION="0.14.0"
ARCHIVE="uv-x86_64-unknown-linux-gnu.tar.gz"
EXTRACT_DIR="uv-x86_64-unknown-linux-gnu"

curl -fsSL "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/${ARCHIVE}" -o "/tmp/${ARCHIVE}"
tar -xzf "/tmp/${ARCHIVE}" -C /tmp
sudo install -m 755 "/tmp/${EXTRACT_DIR}/uv" /usr/local/bin/uv
sudo install -m 755 "/tmp/${EXTRACT_DIR}/uvx" /usr/local/bin/uvx
uv --version
