#!/bin/bash
# Focus Todo App · 一键启动（macOS）
# 双击本文件即可启动后端并在浏览器打开应用。

set -e
cd "$(dirname "$0")"

APP_URL="http://127.0.0.1:8000"

# 如果服务已经在运行，直接打开浏览器。
if curl -sf "$APP_URL/api/health" >/dev/null 2>&1; then
  echo "应用已在运行：$APP_URL"
  open "$APP_URL"
  exit 0
fi

# 首次运行时准备 Python 环境。
if [ ! -x backend/.venv/bin/python ]; then
  echo "首次运行：创建 Python 虚拟环境并安装依赖…"
  python3 -m venv backend/.venv
  backend/.venv/bin/python -m pip install --upgrade pip
  backend/.venv/bin/pip install -r backend/requirements.txt
fi

# 前端尚未构建时自动构建。
if [ ! -f frontend/dist/index.html ]; then
  echo "首次运行：安装前端依赖并构建页面…"
  (cd frontend && npm install && npm run build)
fi

echo ""
echo "  Focus Todo App"
echo "  地址：$APP_URL"
echo "  API 文档：$APP_URL/api/docs"
echo "  按 Ctrl+C 停止服务"
echo ""

# 等服务就绪后再打开浏览器。
(
  for _ in $(seq 1 40); do
    if curl -sf "$APP_URL/api/health" >/dev/null 2>&1; then
      open "$APP_URL"
      exit 0
    fi
    sleep 0.5
  done
) &

cd backend
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
