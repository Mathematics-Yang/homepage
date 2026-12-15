#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
PYTHON_BIN="${PYTHON_BIN:-python}"

case "${1:-help}" in
    install)      "$PYTHON_BIN" -m pip install -r requirements.txt ;;
    run|build)    "$PYTHON_BIN" app.py "$1" ;;
    test)         "$PYTHON_BIN" -m unittest discover -s tests -v ;;
    update-stats) "$PYTHON_BIN" scripts/update_github_stats.py ;;
    help|-h|--help)
        echo "用法  bash scripts/homepage.sh <命令>"
        echo "  install       安装 Python 依赖"
        echo "  run           启动本地预览"
        echo "  test          运行测试"
        echo "  build         导出静态站点到 static_build/"
        echo "  update-stats  从 GitHub 刷新 Star 数据和项目列表"
        echo "部署说明见 docs/maintenance.md。"
        ;;
    *)
        echo "未知命令 $1，请运行 bash scripts/homepage.sh help 查看用法。" >&2
        exit 1
        ;;
esac
