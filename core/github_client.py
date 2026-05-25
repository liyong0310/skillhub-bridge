"""
github_client.py — GitHub 仓库文件拉取

支持两种模式：
  1. Release ZIP 下载（推荐）：直接下载 GitHub Release 的 zip 包
  2. 仓库内容 API：通过 GitHub API 拉取指定目录（需要可访问 api.github.com）

用法示例：
    client = GitHubClient()
    files = client.fetch_from_release_url(
        "https://github.com/ConardLi/garden-skills/releases/download/"
        "web-video-presentation-v1.2.1/web-video-presentation-1.2.1.zip"
    )
    # 或
    files = client.fetch_from_repo("ConardLi/garden-skills", subdir="web-video-presentation")
"""

import urllib.request
import urllib.parse
import json
import io
import os
import zipfile
from core.skill_parser import ALLOWED_EXT, filter_allowed_files


class GitHubClientError(Exception):
    """GitHub 客户端错误。"""


class GitHubClient:
    """
    从 GitHub 拉取 Skill 文件的客户端。
    """

    GITHUB_API = "https://api.github.com"
    DEFAULT_TIMEOUT = 60
    # 国内 GitHub 镜像（连接 github.com 失败时自动尝试）
    MIRRORS = [
        "",                          # 直连（优先，用系统代理）
        "https://ghproxy.com/",      # 镜像 1
        "https://mirror.ghproxy.com/",  # 镜像 2
    ]
    # 本地代理常用端口（系统代理读取失败时依次尝试）
    COMMON_PROXY_PORTS = [7897, 7890, 7891, 1080, 8080, 10809]

    def __init__(self, token: str = "", proxy: str = ""):
        """
        参数：
            token — GitHub Personal Access Token（可选）
            proxy — 代理地址（可选），如 "http://127.0.0.1:7890"
                    留空自动使用系统代理（Clash/Shadowsocks 全局模式即可）
        """
        self.token = token
        self.proxy = proxy

    def _make_opener(self, proxy: str = "", bypass_proxy: bool = False):
        """
        proxy:        显式代理地址（如 "http://127.0.0.1:7890"）
        bypass_proxy: True = 强制不走任何代理（用于 ghproxy.com 等国内直达镜像）
        """
        if bypass_proxy:
            # 强制直连，不走系统代理（适用于 ghproxy.com 等国内镜像）
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({})
            )
        elif proxy:
            # 显式指定代理
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            )
        else:
            # 使用系统代理（VPN/Clash/Shadowsocks 自动生效）
            opener = urllib.request.build_opener()
        headers = [
            ("User-Agent", "SkillHub-Bridge/1.0"),
            ("Accept", "application/vnd.github+json"),
        ]
        if self.token:
            headers.append(("Authorization", f"Bearer {self.token}"))
        opener.addheaders = headers
        return opener

    # ──────────────────────────────────────────
    # 模式 1：从 Release ZIP URL 下载
    # ──────────────────────────────────────────

    def fetch_from_release_url(
        self,
        zip_url: str,
        progress_callback=None,
        strip_top_dir: bool = True,
    ) -> dict:
        """
        从 GitHub Release 的 ZIP 下载链接拉取文件。
        自动尝试直连 → ghproxy.com 镜像，解决国内访问问题。
        返回：{相对路径: bytes}（已过滤）
        """
        # 构造镜像 URL 列表
        urls_to_try = [zip_url]  # 直连优先
        if "github.com" in zip_url:
            for mirror in self.MIRRORS[1:]:  # 跳过第一个（直连）
                urls_to_try.append(mirror + zip_url)

        last_error = None
        for i, url in enumerate(urls_to_try):
            is_mirror = i > 0  # 第1个是直连，之后是镜像
            try:
                # 镜像站强制绕过系统代理（ghproxy.com 国内直达）
                opener = self._make_opener(
                    proxy=self.proxy,
                    bypass_proxy=is_mirror,
                )
                req = urllib.request.Request(url)
                resp = opener.open(req, timeout=120)

                total = int(resp.headers.get('Content-Length', 0))
                downloaded = 0
                chunks = []
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(downloaded, total)

                zip_bytes = b''.join(chunks)
                return self._parse_zip_bytes(zip_bytes, strip_top_dir=strip_top_dir)

            except urllib.error.HTTPError as e:
                raise GitHubClientError(
                    f"下载失败（HTTP {e.code}）：{url}\n{e.reason}"
                ) from e
            except (urllib.error.URLError, OSError) as e:
                last_error = e
                continue  # 尝试下一个镜像

        raise GitHubClientError(
            f"所有连接方式均失败（直连 + 镜像），最后错误：{last_error}\n"
            f"请在「⚙️ 设置」中配置 GitHub 代理地址，或检查网络连接。"
        ) from last_error


    # ──────────────────────────────────────────
    # 模式 2：从仓库 URL 解析并下载
    # ──────────────────────────────────────────

    def parse_github_url(self, url: str) -> dict:
        """
        解析 GitHub URL，提取 owner/repo/ref/subdir 信息。

        支持格式：
          - https://github.com/owner/repo
          - https://github.com/owner/repo/tree/branch/subdir
          - owner/repo
          - owner/repo@branch
          - github:owner/repo@branch
        """
        url = url.strip()
        if url.startswith("github:"):
            url = url[7:]

        # 处理 github.com URL
        if "github.com" in url:
            url = url.split("github.com/", 1)[-1].rstrip('/')
            parts = url.split('/')
            owner = parts[0] if len(parts) > 0 else ""
            repo = parts[1] if len(parts) > 1 else ""
            ref = "HEAD"
            subdir = ""
            if len(parts) > 2 and parts[2] == "tree":
                ref = parts[3] if len(parts) > 3 else "HEAD"
                subdir = "/".join(parts[4:]) if len(parts) > 4 else ""
            return {"owner": owner, "repo": repo, "ref": ref, "subdir": subdir}

        # 处理 owner/repo@branch 格式
        if '@' in url:
            repo_part, ref = url.split('@', 1)
        else:
            repo_part, ref = url, "HEAD"

        parts = repo_part.split('/')
        owner = parts[0] if len(parts) > 0 else ""
        repo = parts[1] if len(parts) > 1 else ""
        return {"owner": owner, "repo": repo, "ref": ref, "subdir": ""}

    def fetch_from_repo(
        self,
        repo_url: str,
        progress_callback=None,
        strip_top_dir: bool = True,
    ) -> dict:
        """
        从 GitHub 仓库（通过 zipball API）下载所有文件。
        自动尝试直连 → ghproxy.com 镜像，解决国内访问问题。
        """
        info = self.parse_github_url(repo_url)
        owner = info["owner"]
        repo  = info["repo"]
        ref   = info.get("ref", "HEAD")

        if not owner or not repo:
            raise GitHubClientError(
                f"无法解析 GitHub 仓库 URL：{repo_url}\n"
                "请使用格式：https://github.com/owner/repo 或 owner/repo"
            )

        base_zip = (
            f"https://github.com/{owner}/{repo}/archive/HEAD.zip"
            if ref == "HEAD"
            else f"https://github.com/{owner}/{repo}/archive/refs/heads/{ref}.zip"
        )

        last_error = None
        for i, mirror in enumerate(self.MIRRORS):
            zip_url = mirror + base_zip if mirror else base_zip
            is_mirror = i > 0  # 第1个是直连，之后是镜像
            try:
                # 镜像站强制绕过系统代理（ghproxy.com 国内直达）
                opener = self._make_opener(
                    proxy=self.proxy,
                    bypass_proxy=is_mirror,
                )
                req = urllib.request.Request(zip_url)
                resp = opener.open(req, timeout=120)

                total = int(resp.headers.get('Content-Length', 0))
                downloaded = 0
                chunks = []
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(downloaded, total)

                zip_bytes = b''.join(chunks)
                files = self._parse_zip_bytes(zip_bytes, strip_top_dir=True)

                # 如果指定了子目录，只保留该子目录下的文件
                subdir = info.get("subdir", "")
                if subdir:
                    prefix = subdir.strip('/') + '/'
                    files = {
                        k[len(prefix):]: v
                        for k, v in files.items()
                        if k.startswith(prefix)
                    }
                return files

            except (urllib.error.URLError, OSError) as e:
                last_error = e
                # 当前 URL 失败，尝试下一个镜像
                continue

        # 所有镜像失败 → 尝试自动探测本地代理端口（7897/7890/1080...）
        for port in self.COMMON_PROXY_PORTS:
            proxy_addr = f"http://127.0.0.1:{port}"
            # 跳过用户已配置的代理（已在第一轮试过）
            if self.proxy and self.proxy.endswith(str(port)):
                continue
            zip_url = base_zip
            try:
                opener = self._make_opener(proxy=proxy_addr)
                req = urllib.request.Request(zip_url)
                resp = opener.open(req, timeout=15)  # 快速探测：15秒

                total = int(resp.headers.get('Content-Length', 0))
                downloaded = 0
                chunks = []
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(downloaded, total)

                zip_bytes = b''.join(chunks)
                files = self._parse_zip_bytes(zip_bytes, strip_top_dir=True)
                subdir = info.get("subdir", "")
                if subdir:
                    prefix = subdir.strip('/') + '/'
                    files = {
                        k[len(prefix):]: v
                        for k, v in files.items()
                        if k.startswith(prefix)
                    }
                return files
            except (urllib.error.URLError, OSError):
                continue  # 该端口未开，换下一个

        raise GitHubClientError(
            f"所有连接方式均失败（直连 + 镜像 + 本地代理探测），最后错误：{last_error}\n"
            f"请在「⚙️ 设置」→「GitHub HTTP 代理」中填写正确的代理地址（如 http://127.0.0.1:7897）。"
        ) from last_error

    # ──────────────────────────────────────────
    # 辅助
    # ──────────────────────────────────────────

    def _parse_zip_bytes(self, zip_bytes: bytes, strip_top_dir: bool) -> dict:
        """解析 ZIP 字节流为文件字典。"""
        all_files = {}
        buf = io.BytesIO(zip_bytes)

        try:
            with zipfile.ZipFile(buf, 'r') as zf:
                namelist = [n for n in zf.namelist() if not n.endswith('/')]

                # 检测顶层目录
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
            raise GitHubClientError(f"下载的文件不是有效的 ZIP：{e}") from e

        return filter_allowed_files(all_files)

    def get_rate_limit(self) -> dict:
        """查询 GitHub API 速率限制状态（调试用）。"""
        opener = self._make_opener(self.proxy)
        req = urllib.request.Request(f"{self.GITHUB_API}/rate_limit")
        try:
            resp = opener.open(req, timeout=10)
            return json.loads(resp.read())
        except Exception as e:
            return {"error": str(e)}
