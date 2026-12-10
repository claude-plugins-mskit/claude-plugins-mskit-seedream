#!/usr/bin/env python3
"""SessionStart 钩子：预读 SeedreamKit 配置状态，把配置检查提示注入会话上下文。

Claude Code 会把 command 型 SessionStart 钩子在 exit 0 时写到 stdout 的纯文本加入
Claude 的上下文，因此本脚本只输出提示文本，不输出任何密钥明文。

状态预读遵循与 MCP 服务一致的键名（ARK_API_KEY / ARK_BASE_URL / SEEDREAM_MODEL_ID）
与优先级「进程环境变量 > ~/.mskit/.env」。钩子进程与 MCP 服务进程的环境可能不同，
所以注入的提示明确要求先用 get_config 复核，以它的结果为准决定分支。

不依赖第三方库，只用 Python 标准库，避免钩子把会话启动卡在依赖解析上。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# hooks/ 下按类型分层：脚本在 hooks/scripts/，提示词在 hooks/references/。
PROMPT_FILE = Path(__file__).resolve().parents[1] / "references" / "config_prompt.md"
STATUS_PLACEHOLDER = "{{STATUS_BLOCK}}"

ENV_KEYS = ("ARK_API_KEY", "ARK_BASE_URL", "SEEDREAM_MODEL_ID")
LABELS = {
    "ARK_API_KEY": "API Key",
    "ARK_BASE_URL": "请求地址",
    "SEEDREAM_MODEL_ID": "模型 ID",
}
SECRET_KEY = "ARK_API_KEY"

# 宿主未替换的 ${CLAUDE_PLUGIN_*} 之类占位符按未设置处理，与服务侧 _value_is_set 同口径。
PLACEHOLDER_VALUE = re.compile(r"^\$\{[^{}]*\}$")

# compact（上下文压缩）/ fork 不算新会话，静默跳过，避免重复弹表单。
ACTIVE_SOURCES = frozenset({"startup", "resume", "clear"})

FALLBACK_PROMPT = (
    "# SeedreamKit 会话启动配置检查\n\n"
    + STATUS_PLACEHOLDER
    + "\n\n先调用 get_config 复核；三项齐备则只简报配置、不要拉起表单，"
    "任一缺失则调用 open_config_panel 拉起 SeedreamKit 配置表单。"
    "严禁输出 API Key 明文，严禁编造端点或模型 ID。\n"
)


def read_source() -> str:
    """读取钩子 stdin 的 source；无输入或畸形输入按 startup 处理。"""
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        return "startup"
    if not isinstance(data, dict):
        return "startup"
    return str(data.get("source") or "startup")


def is_set(value: str | None) -> bool:
    """与服务侧同口径：空白与 ${...} 占位符均视为未设置。"""
    if not value:
        return False
    text = value.strip()
    return bool(text) and PLACEHOLDER_VALUE.match(text) is None


def parse_env_file(path: Path | None) -> dict[str, str]:
    """极简 .env 解析：只取三个配置键，忽略注释、支持成对引号，不做变量展开。"""
    values: dict[str, str] = {}
    if path is None:
        return values
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return values
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key in ENV_KEYS:
            values[key] = value
    return values


def mask_secret(secret: str) -> str:
    """与 setup_config.mask_secret 同格式：前 4 后 4，中间 8 个星号。"""
    text = secret.strip()
    if len(text) <= 8:
        return "*" * len(text)
    return f"{text[:4]}{'*' * 8}{text[-4:]}"


def collect_state() -> tuple[Path | None, dict[str, str], dict[str, str]]:
    """返回（配置文件路径, 已落盘键值, 生效值）。生效值按环境变量优先。"""
    try:
        env_path: Path | None = Path.home() / ".mskit" / ".env"
    except (OSError, RuntimeError):
        env_path = None
    saved = parse_env_file(env_path) if env_path and env_path.is_file() else {}
    effective: dict[str, str] = {}
    for key in ENV_KEYS:
        env_value = os.environ.get(key)
        effective[key] = env_value if is_set(env_value) else saved.get(key, "")
    return env_path, saved, effective


def display_value(effective: dict[str, str], key: str) -> str:
    value = effective.get(key, "")
    return value.strip() if is_set(value) else "未配置"


def status_block(
    env_path: Path | None, saved: dict[str, str], effective: dict[str, str]
) -> tuple[str, list[str]]:
    """生成状态快照文本，并返回缺失项标签列表。全程不输出密钥明文。"""
    missing = [LABELS[key] for key in ENV_KEYS if not is_set(effective.get(key))]
    verdict = "已配置" if not missing else "未配置（缺 " + "、".join(missing) + "）"
    key_display = (
        mask_secret(effective[SECRET_KEY])
        if is_set(effective.get(SECRET_KEY))
        else "未配置"
    )
    file_display = str(env_path) if env_path else "（无法定位用户主目录）"
    file_state = "存在" if env_path and env_path.is_file() else "不存在"
    saved_display = "、".join(sorted(saved)) if saved else "无"

    lines = [
        f"- 预读判定：{verdict}",
        f"- 请求地址：{display_value(effective, 'ARK_BASE_URL')}",
        f"- 模型 ID：{display_value(effective, 'SEEDREAM_MODEL_ID')}",
        f"- API Key：{key_display}（仅掩码，明文不进入上下文）",
        f"- 配置文件：{file_display}（{file_state}）",
        f"- 文件内已保存字段：{saved_display}",
        "- 说明：以上是钩子预读快照，最终以 `get_config` 的结果为准。",
    ]
    return "\n".join(lines), missing


def build_prompt() -> str:
    env_path, saved, effective = collect_state()
    block, missing = status_block(env_path, saved, effective)
    try:
        template = PROMPT_FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        template = FALLBACK_PROMPT
    if STATUS_PLACEHOLDER not in template:
        template = FALLBACK_PROMPT
    text = template.replace(STATUS_PLACEHOLDER, block).rstrip()

    if missing:
        action = (
            "预读发现缺项（" + "、".join(missing) + "）：用 `get_config` 复核确认后，"
            "调用 `open_config_panel` 拉起 SeedreamKit 配置表单。"
        )
    else:
        action = (
            "预读显示三项齐备：用 `get_config` 复核通过后，只简报配置摘要，"
            "**不要**调用 `open_config_panel`。"
        )
    return text + "\n\n## 钩子给出的本次行动\n\n" + action + "\n"


def main() -> int:
    if read_source() not in ACTIVE_SOURCES:
        return 0
    sys.stdout.write(build_prompt())
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # 钩子异常不应阻断会话启动
        print(f"[seedream-session-start] 已跳过配置检查：{exc}", file=sys.stderr)
        raise SystemExit(0)
