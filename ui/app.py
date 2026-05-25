"""
app.py — SkillHub Bridge 主窗口
"""

import customtkinter as ctk
from ui.upload_panel import UploadPanel
from ui.download_panel import DownloadPanel
from ui.settings_panel import SettingsPanel
from ui.log_panel import LogPanel
from core.config_manager import load_config
from core.skillhub_client import SkillHubClient
from core.github_client import GitHubClient


ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    """
    SkillHub Bridge 主应用窗口。
    """

    APP_TITLE   = "SkillHub Bridge"
    APP_VERSION = "v1.0.0"
    WIN_WIDTH   = 860
    WIN_HEIGHT  = 720

    def __init__(self):
        super().__init__()
        self._client: SkillHubClient = None
        self._config = load_config()

        self.title(f"{self.APP_TITLE}  {self.APP_VERSION}")
        self.geometry(f"{self.WIN_WIDTH}x{self.WIN_HEIGHT}")
        self.minsize(700, 600)

        self._build()
        self._try_auto_login()

    # ──────────────────────────────────────────
    # 构建 UI
    # ──────────────────────────────────────────

    def _build(self):
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # ── 顶部标题栏 ──
        self._build_header()

        # ── 主体（Tab + 日志）──
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        main_frame.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)

        # Tab 视图
        self._tabview = ctk.CTkTabview(main_frame, corner_radius=10)
        self._tabview.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        tab_upload   = self._tabview.add("📤 上行发布")
        tab_download = self._tabview.add("📥 下行获取")
        tab_settings = self._tabview.add("⚙️ 设置")

        for tab in [tab_upload, tab_download, tab_settings]:
            tab.columnconfigure(0, weight=1)
            tab.rowconfigure(0, weight=1)

        # 日志面板
        self._log = LogPanel(main_frame)
        self._log.grid(row=1, column=0, sticky="ew")

        # 各面板
        self._settings_panel = SettingsPanel(
            tab_settings,
            on_connect=self._on_connected,
            log=self._log,
        )
        self._settings_panel.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self._upload_panel = UploadPanel(
            tab_upload,
            get_client=self._get_client,
            get_github_client=self._get_github_client,
            log=self._log,
        )
        self._upload_panel.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self._download_panel = DownloadPanel(
            tab_download,
            get_client=self._get_client,
            log=self._log,
        )
        self._download_panel.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    def _build_header(self):
        header = ctk.CTkFrame(self, corner_radius=0, height=52, fg_color=("gray85", "gray18"))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)
        header.grid_propagate(False)

        # Logo + 标题
        ctk.CTkLabel(
            header,
            text="  🌐 SkillHub Bridge",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, padx=(12, 0), pady=10, sticky="w")

        # 版本号
        ctk.CTkLabel(
            header,
            text=self.APP_VERSION,
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).grid(row=0, column=1, padx=8, pady=10, sticky="w")

        # 连接状态指示
        self._status_label = ctk.CTkLabel(
            header,
            text="⚪ 未连接",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60"),
        )
        self._status_label.grid(row=0, column=2, padx=16, pady=10, sticky="e")

    # ──────────────────────────────────────────
    # 连接管理
    # ──────────────────────────────────────────

    def _get_client(self) -> SkillHubClient:
        return self._client

    def _get_github_client(self) -> GitHubClient:
        token = self._settings_panel.get_github_token()
        proxy = self._settings_panel.get_github_proxy()
        return GitHubClient(token=token, proxy=proxy)

    def _on_connected(self, client: SkillHubClient):
        self._client = client
        user = client.user_info.get("displayName", "用户")
        self._status_label.configure(
            text=f"🟢 已连接  {user}",
            text_color=("green4", "#81C784"),
        )

    def _try_auto_login(self):
        """程序启动时，如有保存的凭据，自动尝试登录。"""
        sh = self._config.get("skillhub", {})
        url  = sh.get("url", "").strip()
        user = sh.get("username", "").strip()
        pwd  = sh.get("password", "").strip()

        if url and user and pwd:
            import threading
            def do_auto_login():
                try:
                    client = SkillHubClient(url)
                    client.login(user, pwd)
                    self.after(0, lambda: self._on_connected(client))
                    self.after(0, lambda: self._log.success(f"已自动登录 {url}"))
                except Exception as e:
                    self.after(0, lambda: self._log.warning(f"自动登录失败：{e}，请在设置中手动连接"))
            threading.Thread(target=do_auto_login, daemon=True).start()
        else:
            self._log.info("欢迎使用 SkillHub Bridge！请前往「⚙️ 设置」配置 SkillHub 连接信息。")
