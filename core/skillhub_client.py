"""
skillhub_client.py — SkillHub API 客户端

认证方式：Cookie 会话 + XSRF-TOKEN
  - 登录后自动保存 SESSION Cookie
  - 每次 POST 请求需携带 X-XSRF-TOKEN Header
"""

import http.cookiejar
import urllib.request
import urllib.parse
import json
import os


ALLOWED_EXT = {
    '.md', '.txt', '.json', '.yaml', '.yml',
    '.js', '.cjs', '.mjs', '.ts', '.py', '.sh',
    '.png', '.jpg', '.jpeg', '.svg', '.gif',
}

CT_MAP = {
    '.md':   'text/markdown',
    '.txt':  'text/plain',
    '.json': 'application/json',
    '.yaml': 'application/x-yaml',
    '.yml':  'application/x-yaml',
    '.ts':   'text/typescript',
    '.js':   'text/javascript',
    '.cjs':  'text/javascript',
    '.mjs':  'text/javascript',
    '.py':   'text/x-python',
    '.sh':   'text/x-sh',
    '.png':  'image/png',
    '.jpg':  'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.svg':  'image/svg+xml',
    '.gif':  'image/gif',
}


class SkillHubClient:
    """
    SkillHub 私有注册中心 API 客户端。

    使用示例：
        client = SkillHubClient("http://47.100.15.167:8090")
        client.login("admin", "Admin@2026")
        skills = client.list_skills()
        result = client.publish_skill(files_dict, payload_meta)
    """

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self._cj = http.cookiejar.CookieJar()
        # 强制不使用系统代理（绕过 VPN/Shadowsocks 等本地代理）
        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),          # 空代理 = 直连
            urllib.request.HTTPCookieProcessor(self._cj)
        )
        self._xsrf_token = ""
        self.logged_in = False
        self.user_info = {}

    # ──────────────────────────────────────────
    # 认证
    # ──────────────────────────────────────────

    def login(self, username: str, password: str) -> dict:
        """
        登录 SkillHub，保存 SESSION + XSRF-TOKEN Cookie。
        返回用户信息字典，或抛出异常。
        """
        url = f"{self.base_url}/api/v1/auth/local/login"
        body = json.dumps({
            "username": username,
            "password": password,
        }).encode('utf-8')

        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
        )
        resp = self._opener.open(req, timeout=15)
        data = json.loads(resp.read())

        # 提取 XSRF-TOKEN
        self._xsrf_token = next(
            (c.value for c in self._cj if c.name == "XSRF-TOKEN"), ""
        )
        self.logged_in = True
        self.user_info = data
        return data

    def logout(self):
        """登出并清理状态。"""
        try:
            url = f"{self.base_url}/api/v1/auth/logout"
            req = urllib.request.Request(
                url,
                data=b'{}',
                headers={
                    "Content-Type": "application/json",
                    "X-XSRF-TOKEN": self._xsrf_token,
                },
                method="POST"
            )
            self._opener.open(req, timeout=10)
        except Exception:
            pass
        finally:
            self._cj.clear()
            self._xsrf_token = ""
            self.logged_in = False
            self.user_info = {}

    # ──────────────────────────────────────────
    # Skill 列表 & 详情
    # ──────────────────────────────────────────

    def list_skills(self, cursor: str = "", limit: int = 50) -> dict:
        """
        获取 Skill 列表。
        返回 {"items": [...], "nextCursor": null|str}
        """
        params = f"?limit={limit}"
        if cursor:
            params += f"&cursor={urllib.parse.quote(cursor)}"
        url = f"{self.base_url}/api/v1/skills{params}"
        req = urllib.request.Request(url)
        resp = self._opener.open(req, timeout=15)
        return json.loads(resp.read())

    def get_skill(self, namespace: str, slug: str) -> dict:
        """获取单个 Skill 的详情。"""
        url = f"{self.base_url}/api/v1/skills/{namespace}/{slug}"
        req = urllib.request.Request(url)
        resp = self._opener.open(req, timeout=15)
        return json.loads(resp.read())

    def search_skills(self, query: str, limit: int = 20) -> dict:
        """搜索 Skill。"""
        q = urllib.parse.quote(query)
        url = f"{self.base_url}/api/v1/skills?search={q}&limit={limit}"
        req = urllib.request.Request(url)
        resp = self._opener.open(req, timeout=15)
        return json.loads(resp.read())

    # ──────────────────────────────────────────
    # 发布
    # ──────────────────────────────────────────

    def publish_skill(
        self,
        files: dict,          # {相对路径: bytes}
        name: str,
        namespace: str,
        slug: str,
        version: str,
        description: str,
        progress_callback=None   # callable(current, total)
    ) -> dict:
        """
        发布 Skill 到 SkillHub。

        参数：
            files         — {相对路径: bytes}，必须含 SKILL.md
            name          — Skill 名称
            namespace     — 命名空间（通常为用户名）
            slug          — URL 标识（通常与 name 相同）
            version       — 版本号，如 "1.0.0"
            description   — Skill 描述
            progress_callback — 进度回调 f(current_file_index, total_files)

        返回：{"ok": true, "skillId": "...", "versionId": "..."}
        """
        # ── 过滤：只保留服务器允许的扩展名 ──
        # 根据指南：.gitignore/.npmignore/LICENSE 等会被拒绝
        files = {
            k: v for k, v in files.items()
            if os.path.splitext(k)[1].lower() in ALLOWED_EXT
        }

        boundary = "SkillHubBridgeBoundary2026"
        B = f"--{boundary}".encode()

        # ── 预处理：确保 SKILL.md 含有 version 字段 ──
        skill_md_key = next(
            (k for k in files if k.lower() == "skill.md"), None
        )
        if skill_md_key:
            raw = files[skill_md_key]
            text = raw.decode("utf-8", errors="replace").lstrip("\ufeff")  # 去掉 BOM
            if text.startswith("---"):
                # 有 frontmatter：若缺少 version，则插入
                end = text.find("---", 3)
                if end != -1:
                    fm = text[3:end]  # frontmatter 正文
                    if "version:" not in fm:
                        new_fm = fm.rstrip() + f"\nversion: {version}\n"
                        text = "---" + new_fm + text[end:]
            else:
                # 没有 frontmatter，补一个完整的
                text = (
                    f"---\nname: {slug}\ndescription: {description}\n"
                    f"version: {version}\n---\n"
                ) + text
            files = dict(files)  # 浅拷贝，避免修改原字典
            files[skill_md_key] = text.encode("utf-8")

        parts = []

        # ── Part 1：payload 元数据 ──
        payload_json = json.dumps({
            "name":        name,
            "namespace":   namespace,
            "slug":        slug,
            "version":     version,
            "description": description,
        }, ensure_ascii=False)

        parts += [
            B,
            b'Content-Disposition: form-data; name="payload"',
            b'Content-Type: application/json; charset=utf-8',
            b'',
            payload_json.encode('utf-8'),
        ]

        # ── Part 2~N：每个文件 ──
        total = len(files)
        for idx, (rel_path, data) in enumerate(files.items()):
            if progress_callback:
                progress_callback(idx + 1, total)
            ext = os.path.splitext(rel_path)[1].lower()
            ct = CT_MAP.get(ext, 'application/octet-stream')
            filename_encoded = rel_path.replace('\\', '/')
            parts += [
                b'',
                B,
                f'Content-Disposition: form-data; name="files"; filename="{filename_encoded}"'
                .encode('utf-8'),
                f'Content-Type: {ct}'.encode(),
                b'',
                data,
            ]

        parts += [b'', B + b'--']
        body = b'\r\n'.join(parts)

        try:
            req = urllib.request.Request(
                f"{self.base_url}/api/v1/skills",
                data=body,
                headers={
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "X-XSRF-TOKEN": self._xsrf_token,
                },
                method="POST"
            )
            resp = self._opener.open(req, timeout=120)
            return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            # 读取服务器返回的详细错误信息
            err_body = e.read()
            try:
                err_data = json.loads(err_body)
                msg = err_data.get("msg", str(err_body))
            except Exception:
                msg = err_body.decode("utf-8", errors="replace")
            raise Exception(
                f"HTTP {e.code} 发布失败：{msg}"
            ) from e

    # ──────────────────────────────────────────
    # 下载
    # ──────────────────────────────────────────

    def download_skill_zip(
        self,
        slug: str,
        version: str,
        dest_path: str,
        namespace: str = "global",
        progress_callback=None  # callable(bytes_downloaded, total_bytes)
    ) -> str:
        """
        下载 Skill 的 ZIP 包到 dest_path。
        正确接口格式：GET /api/v1/skills/{namespace}/{slug}/download
        namespace 默认为 "global"（SkillHub 的全局命名空间）
        """
        # 先尝试带版本号的接口，再回退到不带版本的
        urls_to_try = [
            f"{self.base_url}/api/v1/skills/{namespace}/{slug}/versions/{version}/download",
            f"{self.base_url}/api/v1/skills/{namespace}/{slug}/download",
        ]

        last_error = None
        resp = None
        for url in urls_to_try:
            try:
                req = urllib.request.Request(url, headers={"X-XSRF-TOKEN": self._xsrf_token})
                resp = self._opener.open(req, timeout=60)
                break  # 成功则退出循环
            except urllib.error.HTTPError as e:
                last_error = e
                continue

        if resp is None:
            raise last_error

        total = int(resp.headers.get('Content-Length', 0))
        downloaded = 0

        os.makedirs(os.path.dirname(dest_path) or '.', exist_ok=True)
        with open(dest_path, 'wb') as f:
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback:
                    progress_callback(downloaded, total)

        return dest_path

    def get_skill_namespace(self, slug: str) -> str:
        """
        尝试获取 Skill 的真实命名空间（默认返回 'global'）。
        SkillHub 目前统一使用 global 命名空间。
        """
        return "global"

