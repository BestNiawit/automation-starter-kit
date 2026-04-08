from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from robot.api.deco import keyword
from robot.libraries.BuiltIn import BuiltIn

_CACHE: dict[str, dict[str, Any]] = {}


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _get_variable(variable_name: str, default: str) -> str:
    try:
        value = BuiltIn().get_variable_value(variable_name, default)
    except Exception:
        value = default
    return str(value)


@keyword("Load Environment Config")
def load_environment_config(env: str | None = None) -> dict[str, Any]:
    selected_env = env or _get_variable("${ENV}", default="") or _get_variable("${env}", default="dev")
    if selected_env in _CACHE:
        return _CACHE[selected_env]

    env_path = _project_root() / "config" / "environments" / f"{selected_env}.yaml"
    if not env_path.exists():
        raise FileNotFoundError(f"Environment file not found: {env_path}")

    with env_path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}

    _CACHE[selected_env] = data
    return data


@keyword("Get Env Value")
def get_env_value(dotted_key: str, env: str | None = None, default: Any = None) -> Any:
    config = load_environment_config(env)
    value: Any = config
    for key in dotted_key.split("."):
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default
    return value


@keyword("Get Base Url")
def get_base_url(env: str | None = None) -> str:
    base_url = get_env_value("app.base_url", env=env)
    if not base_url:
        raise ValueError("Missing app.base_url in environment config")
    return str(base_url)
