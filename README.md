# mskit-seedream

Claude Code 插件：内置 [Seedream 图像生成 MCP 服务器](scripts/mskit-mcp-seedream)（基于 FastMCP 4，文生图 / 图生图 / 多图融合 / 组图生成 / 图层拆分），并附带 `mskit-seedream-image-generation` 技能，让 Claude 在生成、编辑、融合、找回图片时自动调用正确工具与参数。支持 MCP Apps 的宿主还可直接在对话里打开内嵌配置表单。

## 项目结构

```
mskit-seedream/
├── .mcp.json                        # MCP 服务器定义（stdio，uv 启动；规范默认位置）
├── .claude-plugin/plugin.json     # 插件清单（规范强制位置；技能路径、图标、许可证）
├── assets/icon.jpg                 # 1024×1024 插件图标，由清单 icon 字段指向
├── hooks/                          # 会话启动钩子（规范默认自动发现 hooks/hooks.json）
│   ├── hooks.json                  # SessionStart 注册，指向 hooks/scripts/session_start.py
│   ├── references/
│   │   └── config_prompt.md        # 注入会话的配置检查提示词（可直接编辑）
│   └── scripts/
│       └── session_start.py        # 预读配置状态并生成注入文本（仅标准库）
├── skills/                         # 插件技能，由清单 skills: ["./skills/"] 指定
│   └── mskit-seedream-image-generation/
├── README.md / LICENSE / .gitignore
└── scripts/                        # Python 包、启动入口与依赖
    ├── pyproject.toml / uv.lock    # 依赖定义与锁定（fastmcp[apps] 4.x）
    ├── skills/                     # 与根目录 skills/ 同步的技能副本
    │   └── mskit-seedream-image-generation/
    └── mskit-mcp-seedream/
        ├── main.py                 # 启动入口：把 scripts/ 挂到 sys.path 后运行 cli_main()
        ├── config_app.py          # MCP App 工具与 ui:// 资源注册
        ├── config_panel.html      # 内嵌配置界面（单文件，随 wheel 分发）
        ├── resources.py           # FastMCP 实例与共享资源生命周期
        ├── server.py              # 工具 / 资源 / Prompt 注册
        └── skills/                # 随 wheel 分发的 skill:// 资源副本
```

根目录 `.mcp.json` 是插件规范的默认位置，MCP 服务器定义就放在这里；技能目录在根目录 `skills/`，由清单的 `skills` 字段指到 `./skills/`（规范支持的自定义路径），`scripts/skills/` 与包内 `skills/` 是同步副本，分别供脚本目录与 wheel 内的 `skill://` 资源使用。启动入口也随 Python 包一起收在 `scripts/mskit-mcp-seedream/main.py`，根目录不再有 Python 文件。会话启动钩子单独收在根目录 `hooks/`，内部再按类型分层：注册清单 `hooks/hooks.json` 是规范默认发现位置（清单无需再声明 `hooks` 字段），提示词在 `hooks/references/`，执行脚本在 `hooks/scripts/`；根目录 `scripts/` 只放 Python 包、启动入口与依赖定义，两者不混。`.mcp.json` 实际的启动命令是：

```bash
uv run --project "${CLAUDE_PLUGIN_ROOT}/scripts" python "${CLAUDE_PLUGIN_ROOT}/scripts/mskit-mcp-seedream/main.py"
```

`${CLAUDE_PLUGIN_ROOT}` 由宿主替换。手动启动时在仓库根目录执行：

```bash
uv run --project scripts python scripts/mskit-mcp-seedream/main.py --help
uv run --project scripts python scripts/mskit-mcp-seedream/main.py --transport streamable-http --port 8000
```

`main.py` 与 `python -m mskit-mcp-seedream`（在 `scripts/` 下或已安装环境中执行）等价，CLI 参数原样透传。`main.py` 只是薄启动层，不负责装依赖；依赖由 `uv run --project scripts` 按 `scripts/pyproject.toml` 准备。直接执行脚本时 Python 默认会把包目录塞进模块搜索路径，`main.py` 会把它换成包的父目录 `scripts/`，保证包内模块始终按包路径导入。

> 布局约束：`.claude-plugin/plugin.json` 必须固定在插件根目录，`.mcp.json` 与 `LICENSE` 按规范放在根目录；Python 包、启动入口、依赖定义与技能资源统一收在 `scripts/` 下；会话启动钩子按规范放在根目录 `hooks/`，其内部再分 `references/`（提示词）与 `scripts/`（执行脚本），不与 Python 包的 `scripts/` 混用。

## 前置要求

- **Claude Code**（支持插件的版本）
- **[uv](https://docs.astral.sh/uv/)**：MCP 服务器经 `uv run --project scripts` 启动，首次运行自动创建 Python ≥3.11 环境并安装依赖（venv 缓存在 `${CLAUDE_PLUGIN_DATA}/venv`，插件升级后不必重装）
- **火山方舟 API Key / 请求地址 / 模型**：无需提前准备。支持 MCP Apps 的客户端可用 `open_config_panel` 打开内嵌表单填写；否则在会话里给出哪项就设置哪项，助手调用 `set_api_key` / `set_base_uri` / `set_model_id`（或一次配齐三项的 `configure`）写入 `~/.mskit/.env` 并立即生效
- 可访问火山方舟 API（`ark.cn-beijing.volces.com`）的网络

## 安装

本地目录加载（开发调试）：

```bash
claude --plugin-dir /path/to/claude-plugins-mskit-seedream
```

从 marketplace 一步安装（Claude Code 2.1.275 及以上）：

```bash
/plugin install mskit-seedream --marketplace <owner>/<repo>
```

`<owner>/<repo>` 换成发布该插件的 marketplace 仓库标识；本仓库未附带 `marketplace.json`，实际名称以发布方为准。也可经 `/plugin` 界面从本地路径安装。插件清单不含安装期配置字段，**启用时无需填任何配置**，装完即可用；三项在首次使用时通过会话或内嵌表单填写。

插件会在每次新会话开始时自动检查配置状态（见「会话启动自动配置检查」）：已配置只简报信息，未配置自动拉起下面的表单。也可以随时手动用以下两种方式配置，任选其一：

1. **内嵌表单**（宿主支持 MCP Apps 时）：让助手调用 `open_config_panel`，对话里会渲染 SeedreamKit 配置界面，填好三项点「保存」即可。留空字段不修改，API Key 只以掩码回显。
2. **在对话里给值**：一次给齐或分次给都行：

```
我的火山方舟 API Key 是 xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
请求地址是 https://ark.cn-beijing.volces.com/api/v3
模型是 doubao-seedream-5-0-pro-260628
```

三项都给了就调用 `configure` 一次写入；只给了某一项就调用对应的单项工具，只更新该项、其余保持当前值。三项最终都要配齐，**没有默认值**——助手不会自行填充端点或模型，只针对缺的那一项向你索要。所有值写入 `~/.mskit/.env` 并立即生效，不需要重启、不需要命令行。之后想换 Key / 换模型，同样一句话即可覆盖；想看当前配置就问「当前 Seedream 配置是什么」，助手用 `get_config` 返回（Key 打码）。

| 配置项 | 说明 | 会话内设置工具 |
| :- | :- | :- |
| 请求地址 | API 端点 `ARK_BASE_URL`，必填，如 `https://ark.cn-beijing.volces.com/api/v3`（可填至 `/images/generations` 的完整端点，两种写法均可） | `set_base_uri` |
| 火山方舟 API Key | 必填，明文存于用户级 `~/.mskit/.env`（权限 `0600`） | `set_api_key` |
| 图像模型 | 必填，自由填写版本化模型 ID，如 `doubao-seedream-5-0-pro-260628` | `set_model_id` |

安装/启用时无需填任何配置，清单不含配置字段。三项在首次使用时由助手在会话里向你索要，助手不会猜一个填上；也可以直接打开内嵌表单填写。

图片、配置与日志统一落在用户主目录下的 `.mskit`（如 `C:\Users\<用户名>\.mskit`）：`~/.mskit/.env` 由 `configure`、三个 `set_*` 工具与内嵌界面维护（权限 `0600`）；图片在 `~/.mskit/images`，缩略图在 `~/.mskit/thumbs`，日志为 `~/.mskit/logs/mskit-mcp-seedream.log`。

## 会话启动自动配置检查（SessionStart hook）

插件注册了一个 `SessionStart`（会话启动）钩子：规范默认发现 `hooks/hooks.json` → `hooks/scripts/session_start.py`，脚本再读取 `hooks/references/config_prompt.md`，只用 Python 标准库，不装依赖、不发起网络请求。每次新会话开始或恢复时，它先预读配置状态，再把一段提示注入会话上下文：

- 预读按 `ARK_API_KEY` / `ARK_BASE_URL` / `SEEDREAM_MODEL_ID` 三个键，优先级为「进程环境变量 > `~/.mskit/.env`」；未替换的 `${...}` 占位符按未配置处理。**API Key 只以掩码进入上下文，明文绝不输出。**
- 注入的提示要求模型先用只读工具 `get_config` 复核（钩子进程与 MCP 服务进程的环境可能不同），然后二选一：
  - 三项齐备：只简报当前配置（请求地址、模型 ID、Key 掩码、配置文件位置），**不拉起表单、不再索要密钥**；
  - 任一缺失：立即调用 `open_config_panel` 拉起 SeedreamKit 配置表单；宿主不支持 MCP Apps 时退化为在对话里索要缺失项并用 `set_*` 工具写入。
- 上下文压缩（compact）/ fork 后静默跳过，避免重复弹表单；钩子异常也只是跳过检查，不会阻断会话启动。

提示词正文在 `hooks/references/config_prompt.md`，想改话术直接编辑该文件即可；其中的 `{{STATUS_BLOCK}}` 由脚本替换为状态快照，提示词文件缺失时脚本会降级到内置简版。`hooks/hooks.json` 位于规范默认发现位置，因此插件清单无需再写 `hooks` 字段；该钩子按 Claude Code 插件 hooks 规范加载，需要宿主支持 `hooks`；只通过 `mcp.json` 直连 MCP 服务器、不加载插件清单的宿主不会触发它。

## 内嵌配置界面（MCP App）

服务器用 FastMCP 4 的 `AppConfig` 注册 MCP Apps 扩展：

| 工具 | 角色 |
| :- | :- |
| `open_config_panel` | 入口工具，其 `_meta.ui.resourceUri` 指向 `ui://mskit-seedream/config.html`；宿主支持扩展时渲染沙箱 iframe 界面 |
| `read_config_for_panel` | 界面读当前值，`visibility: ["app"]` |
| `save_config_from_panel` | 界面保存，`visibility: ["app"]`，逐项复用 `set_*` 的校验与落盘逻辑 |

界面本体是包内 `scripts/mskit-mcp-seedream/config_panel.html` 单文件（明暗主题自适应、无 CDN、无外部网络请求），通过 `postMessage` JSON-RPC 的 `tools/call` 回调上面两个工具。它只提交非空字段、校验失败时不会把坏值写进 `.env`、密钥永不出现在界面返回值里；握手无应答时表单与工具调用仍照常可用。宿主不支持 MCP Apps 时，`open_config_panel` 退化为返回配置摘要的纯文本工具，`set_*` / `configure` 照常可用。

框架层为 `fastmcp[apps]>=4,<5` 加 `mcp>=2.3,<3` 协议类型；服务器单例与共享资源生命周期在 `resources.py`，HTTP 传输由 `FastMCP.http_app()` 装配，stdio 与 streamable-http 均保留。

## 提供的工具

| 工具 | 用途 |
| :- | :- |
| `text_to_image` | 文生图 |
| `image_to_image` | 图生图、换风格、图层拆分、透明背景 |
| `multi_image_fusion` | 多张参考图融合（2 张起） |
| `sequential_generation` | 一次生成一组连贯组图（连环画 / 故事书） |
| `browse_images` | 浏览已保存图片（只读） |
| `get_model_info` | 查询当前模型能力（只读） |
| `set_base_uri` | 只设置请求地址并立即生效，其余保持原值 |
| `set_api_key` | 只设置 API Key 并立即生效，其余保持原值 |
| `set_model_id` | 只设置模型 ID 并立即生效，其余保持原值 |
| `configure` | 一次配齐三项（API Key、请求地址、模型）并立即生效 |
| `get_config` | 查看当前生效配置，Key 打码（只读）；会话启动配置状态判定的首选工具 |
| `open_config_panel` | 仅在配置缺项时打开内嵌配置界面（MCP Apps）；不支持扩展的宿主收到配置摘要 |
| `read_config_for_panel` | 界面专用：读取当前值，Key 打码 |
| `save_config_from_panel` | 界面专用：保存非空字段并立即生效 |

详细用法、提示词写法与排错见插件技能 `mskit-seedream-image-generation`（位于根目录 `skills/`；`scripts/skills/` 与包内 `scripts/mskit-mcp-seedream/skills/` 是同步副本，后者随 wheel 分发并同时经 MCP 资源 `skill://mskit-seedream-image-generation/SKILL.md` 暴露）。

## 配置与环境变量

三项核心配置统一由配置工具与内嵌界面写入用户级 `~/.mskit/.env`。插件不再在安装期向进程注入 `ARK_*` 环境变量：系统环境变量的优先级高于用户级 `.env`，注入会让安装时填的旧值覆盖后来在界面里改过的新值。根目录 `.mcp.json` 的 `env` 只保留两个运行期变量——`UV_PROJECT_ENVIRONMENT`（虚拟环境缓存位置）与 `PYTHONUTF8`（强制 UTF-8 编码）。

调优项可经环境变量覆盖（优先级：CLI > 系统环境变量 > `.env`）：

- `ARK_BASE_URL` / `ARK_API_KEY` / `SEEDREAM_MODEL_ID`：三项核心配置，无默认值，缺失时服务器仍可启动，生成前会提示补齐
- `SEEDREAM_DEFAULT_SIZE`：默认尺寸（默认 `2K`）
- `SEEDREAM_DATA_ROOT`：高级覆盖项，默认固定为用户主目录（数据目录为 `<主目录>/.mskit`）
- `SEEDREAM_LOG_LEVEL`：日志级别（默认 `INFO`）
- `SEEDREAM_AUTO_SAVE_ENABLED`：自动下载保存开关（默认开启）
- 其余完整清单见 `scripts/mskit-mcp-seedream/config.py`

`.env` 文件可放在当前项目目录，支持 `ARK_API_KEY` 与上述 `SEEDREAM_*` 变量（适合多 Key 切换场景）。

## 图片保存

- 生成结果自动下载到 `<用户主目录>/.mskit/images/<日期>/<工具名>/`（如 `C:\Users\<用户名>\.mskit\images`），文件名含提示词词干；缩略图在 `~/.mskit/thumbs`，日志在 `<用户主目录>/.mskit/logs/mskit-mcp-seedream.log`
- API 返回的图片 URL 仅 24 小时有效，引用历史图片请使用本地保存路径（可经 `browse_images` 找回）
- 保存目录默认 30 天清理、总量 10GB 上限，重要图片另行归档

## 无 uv 环境

若机器没有 uv，先自行准备已装好 `scripts/pyproject.toml` 依赖的 Python 环境，再把根目录 `.mcp.json` 里 `mcpServers.mskit-mcp-seedream` 的 `command` 改为 `python`、`args` 改为 `["${CLAUDE_PLUGIN_ROOT}/scripts/mskit-mcp-seedream/main.py"]`（`main.py` 会自行把 `scripts/` 挂到模块搜索路径）：

```bash
pip install -e scripts
```

## Qoder 加载

Qoder 兼容 Claude Code 插件，仓库只维护 `.claude-plugin/plugin.json` 单清单。打包产物 `mskit-seedream-4.4.1.zip`（内含 `mskit-seedream/` 根目录）可直接用于 Qoder 插件安装，安装后在会话里或内嵌界面填入请求地址、API Key 与模型即可。

> `.mcp.json` 已回到规范默认位置，MCP 服务器定义与清单分离；技能目录也回到根目录 `skills/`，由清单 `skills` 字段指到 `./skills/`，兼容客户端无需再临时生成标准布局。`scripts/skills/` 与包内 `skills/` 是同步副本，供 wheel 分发与 `skill://` 资源使用。

插件通道的 MCP 服务器名为 `mskit-mcp-seedream`（工具前缀 `mcp__mskit-mcp-seedream__`）。若改用 Qoder「MCP 连接器」手动配置，请在 `scripts/` 下启动 `python -m mskit-mcp-seedream`（或执行 `python scripts/mskit-mcp-seedream/main.py`，需已装依赖），并为连接器另取名字，避免与插件通道同名：同名时两路启动会互相挤占，先失败的一路会连名字一起锁住，导致会话里两路都无法连接。

## 安全说明

- API Key 不写入仓库文件；默认由配置工具或内嵌界面写入用户级 `~/.mskit/.env`（权限 `0600`），也可由宿主注入 `ARK_API_KEY` 环境变量
- 内嵌界面与 `get_config` 只回传掩码，不回传密钥明文
- 插件以 stdio 传输运行；如需 HTTP 模式，参见 `scripts/mskit-mcp-seedream/transport.py` 与 `cli.py` 的 `--transport streamable-http` 说明
