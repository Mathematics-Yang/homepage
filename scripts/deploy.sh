#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."
PYTHON_BIN="${PYTHON_BIN:-python}"

case "${1:-help}" in
    install) "$PYTHON_BIN" -m pip install -r requirements.txt ;;
    run)     "$PYTHON_BIN" app.py ;;
    build)   "$PYTHON_BIN" app.py generate_static ;;
    deploy)
        echo "先执行 bash scripts/deploy.sh build，再将 static_build/ 的内容发布至 GitHub Pages。"
        echo "使用 Vercel 或 Docker 时，请参阅 README.md 中的部署说明。"
        ;;
    help)
        echo "用法  bash scripts/deploy.sh [install|run|build|deploy|help]"
        echo "install 安装依赖，run 启动本地服务，build 导出静态页面，deploy 查看发布指南。"
        ;;
    *)
        echo "未知选项 $1" >&2
        exit 1
        ;;
esac
