#!/bin/bash
# Focus Todo App · 运行后端测试（macOS）
# 双击本文件即可运行 pytest。

set -e
cd "$(dirname "$0")/backend"

if [ ! -x .venv/bin/python ]; then
  echo "首次运行：创建 Python 虚拟环境并安装测试依赖…"
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/pip install -r requirements-dev.txt
fi

echo "运行后端测试…"
echo ""
set +e
.venv/bin/python -m pytest
status=$?
set -e

echo ""
echo "测试完成（退出码 $status）。按任意键关闭窗口…"
read -n 1 -s -r
exit $status
