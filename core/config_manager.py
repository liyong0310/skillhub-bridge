"""
config_manager.py — 用户配置管理

在 config.json 中持久化存储用户设置。
"""

import json
import os

DEFAULT_CONFIG = {
    "skillhub": {
        "url":      "http://47.100.15.167:8090",
        "username": "admin",
        "password": "",
    },
    "github": {
        "token": "",
    },
    "download": {
        "local_dir": "",
    },
    "openclaw_cloud": {
        "type":           "ssh",
        "host":           "",
        "port":           22,
        "user":           "",
        "key_path":       "",
        "password":       "",
        "remote_workdir": "/home/user/skills",
    },
}

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")


def load_config() -> dict:
    """加载配置文件，如不存在则返回默认配置。"""
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # 合并默认值（避免新字段缺失）
            return _deep_merge(DEFAULT_CONFIG, data)
        except (json.JSONDecodeError, OSError):
            pass
    return _deep_merge(DEFAULT_CONFIG, {})


def save_config(config: dict):
    """保存配置到文件。"""
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def _deep_merge(base: dict, override: dict) -> dict:
    """递归合并两个字典，override 覆盖 base。"""
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result
