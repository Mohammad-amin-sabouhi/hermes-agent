"""Read and write ``config.yaml`` for the bot control panel.

Uses the project's own config store (comment-preserving, atomic) when it can
be imported. Falls back to a direct YAML edit for light-weight processes.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

logger = logging.getLogger(__name__)


def _config_path() -> Path:
    try:
        from hermes_cli.config import get_config_path
        return Path(get_config_path())
    except Exception:
        pass
    home = os.environ.get("HERMES_HOME") or os.environ.get("HARNESS_HOME")
    if home:
        return Path(home).expanduser() / "config.yaml"
    return Path.home() / ".hermes" / "config.yaml"


def _fallback_load() -> dict[str, Any]:
    path = _config_path()
    if not path.is_file():
        return {}
    for mod_name, attr in (("ruamel.yaml", "YAML"),):
        try:
            mod = __import__(mod_name, fromlist=[attr])
            yaml = getattr(mod, attr)(typ="safe")
            data = yaml.load(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            continue
    try:
        import yaml  # type: ignore[import-not-found]
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        logger.debug("Could not read config at %s", path, exc_info=True)
        return {}


def load_config_dict() -> dict[str, Any]:
    """Merged configuration as a plain dict (never raises)."""
    try:
        from hermes_cli.config import load_config
        cfg = load_config()
        if isinstance(cfg, dict):
            return cfg
    except Exception:
        logger.debug("Config store unavailable; using direct read", exc_info=True)
    return _fallback_load()


def get_value(path: str, default: Any = None) -> Any:
    node: Any = load_config_dict()
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return default if node is None else node


def set_values(values: Mapping[str, Any]) -> bool:
    """Persist dotted keys into ``config.yaml``; True on success."""
    if not values:
        return True
    try:
        from hermes_cli.config_store import ConfigStore
        ConfigStore.active().patch_keys(set_keys=dict(values))
        return True
    except Exception:
        logger.debug("ConfigStore write failed; using direct YAML write", exc_info=True)
    return _direct_write(values, ())


def unset_values(keys: Iterable[str]) -> bool:
    keys = tuple(keys)
    if not keys:
        return True
    try:
        from hermes_cli.config_store import ConfigStore
        ConfigStore.active().patch_keys(unset_keys=keys)
        return True
    except Exception:
        logger.debug("ConfigStore unset failed; using direct YAML write", exc_info=True)
    return _direct_write({}, keys)


def set_top_level(key: str, value: Any) -> bool:
    """Replace one top-level config value (for example ``custom_providers``)."""
    try:
        from hermes_cli.config_store import ConfigStore
        ConfigStore.active().patch_keys(set_keys={key: value})
        return True
    except Exception:
        logger.debug("ConfigStore top-level write failed; using direct YAML write", exc_info=True)
    return _direct_write({key: value}, ())


def _env_path() -> Path:
    try:
        from hermes_cli.config import get_env_path
        return Path(get_env_path())
    except Exception:
        pass
    home = os.environ.get("HERMES_HOME") or os.environ.get("HARNESS_HOME")
    base = Path(home).expanduser() if home else Path.home() / ".hermes"
    return base / ".env"


def get_env_value(key: str) -> str:
    """Read one secret from the profile ``.env`` (never raises)."""
    try:
        from hermes_cli.config import get_env_value as _get_env
        value = _get_env(key)
        if value:
            return str(value)
    except Exception:
        pass
    if os.environ.get(key):
        return str(os.environ[key])
    path = _env_path()
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#") or "=" not in raw:
                continue
            name, _, value = raw.partition("=")
            name = name.strip()
            if name.startswith("export "):
                name = name[len("export "):].strip()
            if name == key:
                return value.strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def set_env_value(key: str, value: str) -> bool:
    """Persist one secret into the profile ``.env``; True on success."""
    key = str(key or "").strip()
    if not key:
        return False
    value = str(value or "").strip()
    try:
        from hermes_cli.config import save_env_value
        save_env_value(key, value)
        return True
    except Exception:
        logger.debug("Config env store unavailable; using direct .env write", exc_info=True)
    path = _env_path()
    try:
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        updated = False
        out: list[str] = []
        for line in lines:
            stripped = line.strip()
            name = stripped[7:].strip() if stripped.startswith("export ") else stripped
            if name.startswith(key + "="):
                out.append(f"{key}={value}" if value else "")
                updated = True
            else:
                out.append(line)
        if not updated and value:
            out.append(f"{key}={value}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(line for line in out if line is not None).rstrip("\n") + "\n", encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return True
    except Exception:
        logger.warning("Could not write env file at %s", path, exc_info=True)
        return False


def _direct_write(values: Mapping[str, Any], unset: Iterable[str]) -> bool:
    path = _config_path()
    try:
        from ruamel.yaml import YAML
        yaml = YAML()
        yaml.preserve_quotes = True
        data = yaml.load(path.read_text(encoding="utf-8")) if path.is_file() else {}
        data = data if isinstance(data, dict) else {}
        for dotted, value in values.items():
            node = data
            parts = dotted.split(".")
            for part in parts[:-1]:
                child = node.get(part)
                if not isinstance(child, dict):
                    child = {}
                    node[part] = child
                node = child
            node[parts[-1]] = value
        for dotted in unset:
            node = data
            parts = dotted.split(".")
            for part in parts[:-1]:
                node = node.get(part) if isinstance(node, dict) else None
                if not isinstance(node, dict):
                    break
            else:
                node.pop(parts[-1], None)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            yaml.dump(data, fh)
        return True
    except Exception:
        logger.warning("Could not write config at %s", path, exc_info=True)
        return False
