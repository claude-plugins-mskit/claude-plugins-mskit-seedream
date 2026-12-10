"""MCP App：在对话内嵌界面里配置 base_uri / api_key / model_id 三项。

界面本体是同目录的单文件 HTML（``config_panel.html``），经 ``ui://`` 资源暴露，
由 ``AppConfig(resource_uri=...)`` 挂在入口工具上；宿主支持 MCP Apps 扩展时会在
沙箱 iframe 中渲染。界面通过 ``tools/call`` 回调本模块的两个 app-only 工具读写
配置，不依赖外部 CDN、不发起网络请求，密钥只以掩码回显。

不支持 MCP Apps 的宿主仍可正常调用 ``set_base_uri`` / ``set_api_key`` /
``set_model_id`` 与 ``get_config``，入口工具退化为返回配置摘要的纯文本工具。
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastmcp.apps import AppConfig

from .config import get_active_config
from .resources import mcp
from .setup_config import apply_setting, mask_secret, read_saved_env, user_env_file
from .utils.core.errors import SeedreamConfigError

_PANEL_URI = "ui://mskit-seedream/config.html"
_HTML_PATH = Path(__file__).resolve().with_name("config_panel.html")

# 界面字段名 -> apply_setting 的设置名，顺序决定保存次序。
_PANEL_FIELDS: tuple[tuple[str, str], ...] = (
    ("base_uri", "base_uri"),
    ("api_key", "api_key"),
    ("model_id", "model_id"),
)


def _panel_state() -> dict[str, Any]:
    """返回界面可安全展示的配置快照：密钥只给掩码，不回传明文。"""
    config = get_active_config()
    try:
        file_display = str(user_env_file())
    except SeedreamConfigError:
        file_display = "（无法定位用户主目录）"
    return {
        "base_uri": config.base_url,
        "api_key_masked": mask_secret(config.api_key) if config.api_key else "未配置",
        "model_id": config.model_id,
        "config_file": file_display,
        "saved_fields": sorted(read_saved_env()),
        "ready": all((config.api_key, config.base_url, config.model_id)),
    }


@mcp.tool(
    name="open_config_panel",
    title="打开 SeedreamKit 配置面板",
    app=AppConfig(resource_uri=_PANEL_URI, prefers_border=True),
)
async def open_config_panel() -> dict[str, Any]:
    """打开内嵌配置界面，查看并设置请求地址、API Key 与模型 ID。

    前置：先用 get_config 拉取状态，仅在三项有缺项、或用户明确要求改配置时调用；
    三项齐备时只需简报当前配置，不要重复拉起表单。
    界面里留空的字段表示不修改；保存后立即生效，无需重启。不支持内嵌界面的客户端
    会收到当前配置摘要（密钥打码），仍可改用 set_* 单项工具完成配置。
    """
    return _panel_state()


@mcp.tool(
    name="read_config_for_panel",
    title="读取 SeedreamKit 配置面板当前值",
    app=AppConfig(visibility=["app"]),
)
async def read_config_for_panel() -> dict[str, Any]:
    """供配置界面读取当前生效值，API Key 只回掩码。"""
    return _panel_state()


@mcp.tool(
    name="save_config_from_panel",
    title="保存 SeedreamKit 配置面板提交的值",
    app=AppConfig(visibility=["app"]),
)
async def save_config_from_panel(
    base_uri: str = "",
    api_key: str = "",
    model_id: str = "",
) -> dict[str, Any]:
    """保存界面提交的字段；空字符串表示不修改该项，其余配置保持原值。

    逐项调用 apply_setting 复用单项工具的校验与落盘逻辑，任一字段失败不影响
    其它字段已完成的保存，错误以字段名前缀返回，界面据此显示结果。
    """
    values = {"base_uri": base_uri, "api_key": api_key, "model_id": model_id}
    saved: list[str] = []
    errors: list[str] = []
    for field, setting in _PANEL_FIELDS:
        value = (values.get(field) or "").strip()
        if not value:
            continue
        try:
            await asyncio.to_thread(apply_setting, setting, value)
            saved.append(field)
        except SeedreamConfigError as exc:
            errors.append(f"{field}: {exc.message}")

    if errors:
        message = "部分配置未保存：" + "；".join(errors)
    elif saved:
        message = "已保存并立即生效：" + "、".join(saved)
    else:
        message = "没有需要保存的修改（三项均为空）"

    return {
        "ok": not errors and bool(saved),
        "message": message,
        "saved": saved,
        "errors": errors,
        "state": _panel_state(),
    }


@mcp.resource(
    _PANEL_URI,
    name="config_panel",
    title="SeedreamKit 配置面板界面",
)
def config_panel_html() -> str:
    """返回内嵌配置界面的单文件 HTML，随包分发，无外部依赖。"""
    return _HTML_PATH.read_text(encoding="utf-8")
