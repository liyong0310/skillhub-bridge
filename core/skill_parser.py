"""
skill_parser.py — SKILL.md 解析与验证

解析 SKILL.md 的 YAML front matter，提取 name / description / version 等字段。
"""

import re
import yaml


REQUIRED_FIELDS = ("name", "description")

ALLOWED_EXT = {
    '.md', '.txt', '.json', '.yaml', '.yml',
    '.js', '.cjs', '.mjs', '.ts', '.py', '.sh',
    '.png', '.jpg', '.jpeg', '.svg', '.gif',
}


class SkillParseError(Exception):
    """SKILL.md 解析或验证失败。"""


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """
    解析 Markdown 文件的 YAML front matter。

    返回 (meta_dict, body_str)
    如果没有 front matter，返回 ({}, content)
    """
    pattern = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.DOTALL)
    match = pattern.match(content)
    if not match:
        return {}, content
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as e:
        raise SkillParseError(f"YAML 解析错误：{e}") from e
    body = content[match.end():]
    return meta, body


def parse_skill_md(skill_md_bytes: bytes) -> dict:
    """
    解析 SKILL.md 文件内容，返回元数据字典。

    必需字段：name, description
    可选字段：version, slug, tags, metadata 等

    抛出 SkillParseError 如果缺少必需字段。
    """
    try:
        content = skill_md_bytes.decode('utf-8')
    except UnicodeDecodeError:
        content = skill_md_bytes.decode('latin-1')

    meta, body = parse_frontmatter(content)

    # 检查必需字段
    missing = [f for f in REQUIRED_FIELDS if not meta.get(f)]
    if missing:
        raise SkillParseError(
            f"SKILL.md 缺少必需字段：{', '.join(missing)}\n"
            f"请确保 SKILL.md 开头有 YAML front matter，包含 name 和 description。"
        )

    # 规范化字段
    name = str(meta.get('name', '')).strip()
    description = str(meta.get('description', '')).strip()
    version = str(meta.get('version', '1.0.0')).strip()
    slug = str(meta.get('slug', name)).strip().lower().replace(' ', '-')

    return {
        "name":        name,
        "description": description,
        "version":     version,
        "slug":        slug,
        "raw_meta":    meta,
        "body":        body.strip(),
    }


def validate_files(files: dict) -> list[str]:
    """
    验证文件集合是否符合 SkillHub 要求。

    参数：
        files — {相对路径: bytes}

    返回：警告信息列表（空列表表示完全通过）
    抛出：SkillParseError 如有严重错误
    """
    import os

    warnings = []

    # 1. 必须包含 SKILL.md
    skill_md_keys = [k for k in files if k.lower() in ('skill.md',)]
    if not skill_md_keys:
        raise SkillParseError(
            "找不到 SKILL.md！\n"
            "SkillHub 要求根目录必须有 SKILL.md 文件。"
        )

    # 2. 检查文件扩展名
    rejected = []
    for path in files:
        ext = os.path.splitext(path)[1].lower()
        if ext and ext not in ALLOWED_EXT:
            rejected.append(path)

    if rejected:
        warnings.append(
            f"以下 {len(rejected)} 个文件扩展名不被允许，将被跳过：\n"
            + "\n".join(f"  • {p}" for p in rejected[:10])
            + ("\n  ..." if len(rejected) > 10 else "")
        )

    # 3. 检查总大小
    total_size = sum(len(v) for v in files.values())
    if total_size > 50 * 1024 * 1024:
        raise SkillParseError(
            f"Skill 包总大小 {total_size / 1024 / 1024:.1f} MB 超过 50 MB 限制。"
        )

    return warnings


def filter_allowed_files(files: dict) -> dict:
    """
    过滤文件集合，只保留 SkillHub 允许的扩展名。

    参数：files — {相对路径: bytes}
    返回：过滤后的 {相对路径: bytes}
    """
    import os
    result = {}
    for path, data in files.items():
        ext = os.path.splitext(path)[1].lower()
        if not ext or ext in ALLOWED_EXT:
            result[path] = data
    return result
