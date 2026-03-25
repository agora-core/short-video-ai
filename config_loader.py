"""配置加载"""

import os
import yaml
from pathlib import Path

_config = None


def load_config(path: str = "config.yaml") -> dict:
    global _config
    if _config is not None:
        return _config

    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    with open(config_path, encoding="utf-8") as f:
        raw = f.read()

    # 支持 ${ENV_VAR} 语法
    for key, val in os.environ.items():
        raw = raw.replace(f"${{{key}}}", val)

    _config = yaml.safe_load(raw)
    return _config


def get_config(*keys, default=None):
    """嵌套取值: get_config('video', 'fps') -> config['video']['fps']"""
    cfg = load_config()
    for k in keys:
        if isinstance(cfg, dict):
            cfg = cfg.get(k)
        else:
            return default
        if cfg is None:
            return default
    return cfg
