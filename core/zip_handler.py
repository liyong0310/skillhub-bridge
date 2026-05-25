"""
zip_handler.py — ZIP 文件处理

支持：
  - 从本地 ZIP 文件读取内容（自动去除顶层目录前缀）
  - 从本地文件夹打包成 ZIP 内存字典
  - 将文件集合解压到本地目录
"""

import zipfile
import os
import io
from core.skill_parser import ALLOWED_EXT, filter_allowed_files


class ZipHandlerError(Exception):
    """ZIP 处理失败。"""


def read_zip_file(zip_path: str, strip_top_dir: bool = True) -> dict:
    """
    从 ZIP 文件读取所有合法文件。

    参数：
        zip_path      — 本地 ZIP 文件路径
        strip_top_dir — 是否自动去除顶层目录前缀（推荐开启）

    返回：{相对路径: bytes}（已过滤只保留允许的扩展名）
    """
    if not os.path.isfile(zip_path):
        raise ZipHandlerError(f"文件不存在：{zip_path}")

    all_files = {}

    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            namelist = [n for n in zf.namelist() if not n.endswith('/')]

            # 判断是否存在统一的顶层目录
            top_dir = None
            if strip_top_dir and namelist:
                prefixes = set()
                for name in namelist:
                    parts = name.split('/', 1)
                    if len(parts) >= 2:
                        prefixes.add(parts[0])
                if len(prefixes) == 1:
                    top_dir = next(iter(prefixes)) + '/'

            for name in namelist:
                rel_path = name
                if top_dir and name.startswith(top_dir):
                    rel_path = name[len(top_dir):]
                if not rel_path:
                    continue
                all_files[rel_path] = zf.read(name)

    except zipfile.BadZipFile as e:
        raise ZipHandlerError(f"无效的 ZIP 文件：{e}") from e

    return filter_allowed_files(all_files)


def read_folder(folder_path: str) -> dict:
    """
    从本地文件夹读取所有合法文件。

    返回：{相对路径: bytes}（已过滤只保留允许的扩展名）
    """
    if not os.path.isdir(folder_path):
        raise ZipHandlerError(f"目录不存在：{folder_path}")

    all_files = {}
    for root, _dirs, files in os.walk(folder_path):
        for fname in files:
            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, folder_path).replace('\\', '/')
            with open(full_path, 'rb') as f:
                all_files[rel_path] = f.read()

    return filter_allowed_files(all_files)


def extract_to_folder(files: dict, dest_dir: str, write_origin: dict = None):
    """
    将文件集合解压到目标目录。

    参数：
        files      — {相对路径: bytes}
        dest_dir   — 目标目录（不存在会自动创建）
        write_origin — 可选，来源信息字典，写入 .skillhub/origin.json
    """
    import json

    os.makedirs(dest_dir, exist_ok=True)

    for rel_path, data in files.items():
        full_path = os.path.join(dest_dir, rel_path.replace('/', os.sep))
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'wb') as f:
            f.write(data)

    if write_origin:
        meta_dir = os.path.join(dest_dir, '.skillhub')
        os.makedirs(meta_dir, exist_ok=True)
        origin_path = os.path.join(meta_dir, 'origin.json')
        with open(origin_path, 'w', encoding='utf-8') as f:
            json.dump(write_origin, f, ensure_ascii=False, indent=2)


def files_to_zip_bytes(files: dict) -> bytes:
    """
    将文件集合打包为 ZIP 字节流（用于临时中转）。
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for rel_path, data in files.items():
            zf.writestr(rel_path, data)
    return buf.getvalue()


def get_file_stats(files: dict) -> dict:
    """
    统计文件集合的基本信息。

    返回：{"count": int, "total_size_kb": float, "has_skill_md": bool}
    """
    total_size = sum(len(v) for v in files.values())
    has_skill_md = any(k.lower() == 'skill.md' for k in files)
    return {
        "count": len(files),
        "total_size_kb": round(total_size / 1024, 1),
        "has_skill_md": has_skill_md,
    }
