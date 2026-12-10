"""会话内配置写入：把用户提供的凭证落到用户级配置文件并即时生效。

插件安装形态下用户不接触环境变量与命令行，配置入口收敛为 MCP 工具：用户在会话里
把密钥交给助手，工具写入 ``~/.seedream/.env`` 后重建活动配置，无需重启进程。
文件属最低优先层（见 :mod:`._config_sources`），进程环境变量与项目内 .env 仍可覆盖。
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import dotenv_values

from ._config_sources import USER_CONFIG_DIR_NAME, USER_ENV_FILE_NAME
from .config import SeedreamConfig, build_config_from_sources, set_active_config
from .utils.core.errors import SeedreamConfigError

# 用户可见字段名到环境变量名的映射：配置文件以此落盘，构建时按同一套键读取。
API_KEY_ENV = "ARK_API_KEY"
BASE_URL_ENV = "ARK_BASE_URL"
MODEL_ENV = "SEEDREAM_MODEL_ID"


def user_env_file() -> Path:
    """返回用户级配置文件路径。

    Raises:
        SeedreamConfigError: 主目录不可解析（容器缺 HOME、账号无主目录）。
    """
    try:
        base = Path.home()
    except (OSError, RuntimeError) as exc:
        raise SeedreamConfigError(f"无法定位用户主目录: {exc}") from exc
    return base / USER_CONFIG_DIR_NAME / USER_ENV_FILE_NAME


def read_saved_env() -> dict[str, str]:
    """读取已落盘的配置键值，文件缺失或不可读时返回空字典。"""
    try:
        path = user_env_file()
    except SeedreamConfigError:
        return {}
    if not path.is_file():
        return {}
    try:
        values = dotenv_values(path, encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return {}
    return {key: str(value) for key, value in values.items() if value is not None}


def mask_secret(secret: str) -> str:
    """对密钥做展示用掩码，仅保留首尾少量字符。"""
    stripped = (secret or "").strip()
    if len(stripped) <= 8:
        return "*" * len(stripped)
    return f"{stripped[:4]}{'*' * 8}{stripped[-4:]}"


def save_credentials(values: Mapping[str, str]) -> Path:
    """把非空键值合并写入用户级配置文件，返回文件路径。

    既有的其它键保留，仅覆盖本次提供的键；文件权限尽量收紧为仅属主可读写，
    权限设置在不支持的平台上失败不阻断写入。
    """
    path = user_env_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SeedreamConfigError(f"无法创建配置目录 {path.parent}: {exc}") from exc

    merged = read_saved_env()
    for key, value in values.items():
        text = str(value).strip()
        if text:
            merged[key] = text

    content = "\n".join(f"{key}={value}" for key, value in merged.items()) + "\n"
    try:
        path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise SeedreamConfigError(f"无法写入配置文件 {path}: {exc}") from exc
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def apply_credentials(
    api_key: str,
    base_url: str,
    model: str,
) -> tuple[SeedreamConfig, Path]:
    """落盘三项配置并重建活动配置，返回新配置与配置文件路径。

    三项均为必填，不设默认值：任一为空即报错，由调用方向用户索要，不做静默填充。
    重建使用显式 overrides 而非重新读取文件，确保本次输入立即生效且不受进程内
    其它配置来源干扰；后续新建配置仍可从配置文件读到同一组值。

    Raises:
        SeedreamConfigError: 任一项为空、落盘失败或新配置校验失败。
    """
    key = (api_key or "").strip()
    endpoint = (base_url or "").strip()
    model_id = (model or "").strip()
    if not key:
        raise SeedreamConfigError("API Key 不能为空")
    if not endpoint:
        raise SeedreamConfigError("请求地址不能为空，请提供 API 端点（如 https://ark.cn-beijing.volces.com/api/v3）")
    if not model_id:
        raise SeedreamConfigError("模型不能为空，请提供模型 ID（如 doubao-seedream-5-0-pro-260628）")

    to_save: dict[str, str] = {
        API_KEY_ENV: key,
        BASE_URL_ENV: endpoint,
        MODEL_ENV: model_id,
    }
    overrides: dict[str, object] = {
        "api_key": key,
        "base_url": endpoint,
        "model": model_id,
    }

    path = save_credentials(to_save)
    config = build_config_from_sources(overrides=overrides)
    set_active_config(config)
    return config, path
