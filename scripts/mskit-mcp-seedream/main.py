#!/usr/bin/env python3
"""mskit-seedream 插件启动入口（位于 Python 包内）。

根目录的 ``.mcp.json`` 把 MCP 服务器指向
``scripts/mskit-mcp-seedream/main.py``，由 ``uv run --project scripts`` 准备
解释器与依赖；本文件把包所在的 ``scripts/`` 加入模块搜索路径，再调用
``cli_main()``，效果与 ``python -m mskit-mcp-seedream`` 完全一致（CLI 参数原样透传）。

用法::

    uv run --project scripts python scripts/mskit-mcp-seedream/main.py --help
    uv run --project scripts python scripts/mskit-mcp-seedream/main.py --transport streamable-http --port 8000

不经过 uv 时，需先自行安装 ``scripts/`` 下的项目依赖，再执行本文件。
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent  # .../scripts/mskit-mcp-seedream
PACKAGE_ROOT = SCRIPT_DIR.parent             # .../scripts
PACKAGE_NAME = "mskit-mcp-seedream"


def main() -> int:
    """把包所在的 scripts/ 挂到 sys.path 后运行 CLI 编排，返回进程退出码。"""
    if not (SCRIPT_DIR / "server.py").is_file():
        raise SystemExit(
            f"找不到服务包：{SCRIPT_DIR}。请确认插件压缩包完整，"
            "或使用 uv run --project scripts 启动。"
        )
    # 直接执行脚本时 Python 会把包目录塞进 sys.path[0]，与 python -m 的解析
    # 顺序不同；移除它可避免包内模块被当成顶层模块重复导入。
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != SCRIPT_DIR]
    sys.path.insert(0, str(PACKAGE_ROOT))
    # argparse 的 prog 取 sys.argv[0]，显示包名而不是脚本路径。
    sys.argv[0] = PACKAGE_NAME
    server_module = importlib.import_module(f"{PACKAGE_NAME}.server")
    return server_module.cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
