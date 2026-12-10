"""包主入口，支持 python -m mskit-mcp-seedream 启动服务器。

与包内 ``main.py`` 共用 ``cli_main()``；统一 argv[0] 让 argparse 的用法行
在两种启动方式下都显示包名。
"""

import sys

from .server import cli_main

if __name__ == "__main__":
    sys.argv[0] = "mskit-mcp-seedream"
    raise SystemExit(cli_main())
