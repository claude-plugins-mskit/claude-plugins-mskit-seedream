# mskit-seedream

Claude Code 插件：内置 [Seedream 图像生成 MCP 服务器](server/seedream_mcp)（文生图 / 图生图 / 多图融合 / 组图生成 / 图层拆分），并附带 `mskit-seedream-image-generation` 技能，让 Claude 在生成、编辑、融合、找回图片时自动调用正确工具与参数。

## 前置要求

- **Claude Code**（支持插件的版本）
- **[uv](https://docs.astral.sh/uv/)**：MCP 服务器经 `uv run` 启动，首次运行自动创建 Python ≥3.10 环境并安装依赖（venv 缓存在 `${CLAUDE_PLUGIN_DATA}/venv`，插件升级后不必重装）
- **火山方舟 API Key**：无需提前准备，安装后首次在会话里说「我的 API Key 是 xxx」即可，助手调用 `configure` 工具写入 `~/.seedream/.env` 并立即生效
- 可访问火山方舟 API（`ark.cn-beijing.volces.com`）的网络

## 安装

本地目录加载（开发调试）：

```bash
claude --plugin-dir /path/to/claude-plugins-mskit-seedream
```

或经 `/plugin` 界面从 marketplace / 本地路径安装后启用。**启用时不强制填任何配置**，三项均可留空，装完即可用。

首次使用只需在会话里说一句（把 Key 换成你自己的）：

```
我的火山方舟 API Key 是 xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

助手会调用 `configure` 工具把三项一起写入 `~/.seedream/.env` 并立即生效，不需要重启、不需要命令行。之后想换 Key / 换模型，同样一句话即可覆盖；想看当前配置就问「当前 Seedream 配置是什么」，助手用 `get_config` 返回（Key 打码）。

会话内配置也要把三项给齐，**没有默认值**——助手不会自行填充端点或模型：

| 配置项 | 说明 |
| :- | :- |
| 请求地址 | API 端点 `ARK_BASE_URL`，必填，如 `https://ark.cn-beijing.volces.com/api/v3`（可填至 `/images/generations` 的完整端点，两种写法均可） |
| 火山方舟 API Key | 必填，明文存于插件配置或 `~/.seedream/.env` |
| 图像模型 | 必填，自由填写版本化模型 ID，如 `doubao-seedream-5-0-pro-260628` |

安装/启用时同样三项都要填，清单未设默认值；若某项没填，助手会在会话里向你索要，不会猜一个填上。

图片、日志与配置文件统一保存在用户主目录下的 `.seedream`（如 `C:\Users\<用户名>\.seedream`），其中 `.env` 由 `configure` 工具维护。

## 提供的工具

| 工具 | 用途 |
| :- | :- |
| `text_to_image` | 文生图 |
| `image_to_image` | 图生图、换风格、图层拆分、透明背景 |
| `multi_image_fusion` | 多张参考图融合（2 张起） |
| `sequential_generation` | 一次生成一组连贯组图（连环画 / 故事书） |
| `browse_images` | 浏览已保存图片（只读） |
| `get_model_info` | 查询当前模型能力（只读） |
| `configure` | 保存 API Key（可选带端点、模型）并立即生效 |
| `get_config` | 查看当前生效配置，Key 打码（只读） |

详细用法、提示词写法与排错见插件技能 `mskit-seedream-image-generation`（位于 `server/seedream_mcp/skills/`，同时经 MCP 资源 `skill://mskit-seedream-image-generation/SKILL.md` 暴露）。

## 配置与环境变量

`userConfig` 之外的调优项可经环境变量覆盖（优先级：CLI > 系统环境变量 > `.env`）：

- `ARK_BASE_URL` / `ARK_API_KEY` / `SEEDREAM_MODEL_ID`：三项核心配置，无默认值，缺失时服务器仍可启动，生成前会提示补齐
- `SEEDREAM_DEFAULT_SIZE`：默认尺寸（默认 `2K`）
- `SEEDREAM_DATA_ROOT`：高级覆盖项，默认固定为用户主目录（数据目录为 `<主目录>/.seedream`）
- `SEEDREAM_LOG_LEVEL`：日志级别（默认 `INFO`）
- `SEEDREAM_AUTO_SAVE_ENABLED`：自动下载保存开关（默认开启）
- 其余完整清单见 `seedream_mcp/config.py`

`.env` 文件可放在当前项目目录，支持 `ARK_API_KEY` 与上述 `SEEDREAM_*` 变量（适合多 Key 切换场景）。

## 图片保存

- 生成结果自动下载到 `<用户主目录>/.seedream/images/<日期>/<工具名>/`（如 `C:\Users\<用户名>\.seedream\images`），文件名含提示词词干；日志在 `<用户主目录>/.seedream/logs/`
- API 返回的图片 URL 仅 24 小时有效，引用历史图片请使用本地保存路径（可经 `browse_images` 找回）
- 保存目录默认 30 天清理、总量 10GB 上限，重要图片另行归档

## 无 uv 环境

若机器没有 uv，可手工准备环境后在 `.mcp.json` 中把 `command` 改为 `python`、`args` 改为 `["-m", "seedream_mcp"]`，并保证：

```bash
pip install -e server/seedream_mcp
```

## 目录结构

```
├── .claude-plugin/plugin.json     # 插件清单（Claude Code 与 Qoder 通用）
├── .mcp.json                      # seedream MCP 服务器（stdio，uv 启动）
├── skills/                        # 插件根技能目录（两个客户端默认扫描）
└── server/
    ├── pyproject.toml / uv.lock   # 依赖定义与锁定
    └── seedream_mcp/              # MCP 服务器包（含 skill:// 资源副本）
```

## Qoder 加载

Qoder 兼容 Claude Code 插件，仓库只维护 `.claude-plugin/plugin.json` 单清单。打包产物 `mskit-seedream-4.3.2.zip`（内含 `mskit-seedream/` 根目录）可直接用于 Qoder 插件安装，安装后在插件配置中填入请求地址、API Key 与模型即可。

插件通道的 MCP 服务器名为 `mskit-mcp-seedream`（工具前缀 `mcp__mskit-mcp-seedream__`）。若改用 Qoder「MCP 连接器」手动配置（例如 `uvx seedream-image-mcp`），请为连接器另取名字，避免与插件通道同名：同名时两路启动会互相挤占，先失败的一路会连名字一起锁住，导致会话里两路都无法连接。

## 安全说明

- API Key 只经 `user_config` / 环境变量注入，不写入仓库文件
- 插件以 stdio 传输运行；如需 HTTP 模式（含 Web 控制台），参见包内 `server/seedream_mcp/transport.py` 与 `cli.py` 的 `--transport streamable-http` 说明
