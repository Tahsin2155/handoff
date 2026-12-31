import json, os
from pathlib import Path

DEFAULTS = {
    "model": "gemini-3.5-flash-lite",
    "api_timeout_ms": 30_000,
    "workspace": "workspace",
    "memory_dir": "memory",
    "desktop_exe": "bin/agent-desktop-1.4.1.exe",
    "browser_exe": "bin/agent-browser-0.45.0.exe",
    "cdp_port": None,
    "max_tool_calls": 20,
    "default_tool_timeout_s": 30.0,
    "log_level": "INFO",
    "log_file": "handoff.log"
}

def home_dir() -> Path:
    value = os.environ.get("HANDOFF_HOME")
    home = Path(value) if value else Path.home() / ".handoff"
    home.mkdir(parents=True, exist_ok=True)
    return home

def load() -> dict:
    path = home_dir()
    defaults_path = path / "config.default.json"

    with open(defaults_path, "w", encoding="utf-8") as f:
        json.dump(DEFAULTS, f, indent=4)

    config_path = path / "config.json"

    if not config_path.exists():
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump({}, f, indent=4)

    with open(config_path, "r", encoding="utf-8") as f:
        try:
            settings = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in config file: {config_path}") from e

    if not isinstance(settings, dict):
        raise ValueError(f"Invalid config format in config file {config_path}: expected dict, got {type(settings)}")

    if settings.keys() - DEFAULTS.keys():
        raise ValueError(f"Invalid config keys in config file {config_path}: {settings.keys() - DEFAULTS.keys()}")
    
    settings = {**DEFAULTS, **settings}

    PATH_KEYS = ("workspace", "memory_dir", "desktop_exe", "browser_exe", "log_file")

    for key in PATH_KEYS:
        value = settings[key]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid config value for '{key}' in config file {config_path}: must be a non-empty string.")
        settings[key] = str(path / value)
        
    if path.resolve().is_relative_to(Path(settings["workspace"]).resolve()):
        raise ValueError(f"Invalid config value for 'workspace' in config file {config_path}: cannot be HANDOFF_HOME or a folder that contains it.")
    
    return settings
