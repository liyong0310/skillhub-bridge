"""
settings_panel.py — 设置面板
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
from core.config_manager import load_config, save_config


class SettingsPanel(ctk.CTkFrame):
    """
    设置面板：配置 SkillHub 连接信息、GitHub Token、下载目录等。
    """

    def __init__(self, master, on_connect, log, **kwargs):
        """
        参数：
            on_connect — callable(client) 连接成功后回调
            log        — LogPanel 实例
        """
        super().__init__(master, fg_color="transparent", **kwargs)
        self._on_connect = on_connect
        self._log = log
        self._config = load_config()
        self._build()
        self._load_values()

    # ──────────────────────────────────────────
    # 构建 UI
    # ──────────────────────────────────────────

    def _build(self):
        self.columnconfigure(0, weight=1)

        # ── SkillHub 连接 ──
        sh_frame = ctk.CTkFrame(self, corner_radius=10)
        sh_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 12))
        sh_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            sh_frame, text="🔗 SkillHub 连接配置",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 8))

        fields_sh = [
            ("服务器地址:", "_sh_url",  "http://47.100.15.167:8090", False),
            ("用户名:",    "_sh_user", "admin",                       False),
            ("密码:",      "_sh_pass", "••••••••",                    True),
        ]
        for i, (label, attr, placeholder, is_pass) in enumerate(fields_sh):
            ctk.CTkLabel(sh_frame, text=label, width=90, anchor="e").grid(
                row=i + 1, column=0, padx=(16, 4), pady=6, sticky="e"
            )
            entry = ctk.CTkEntry(
                sh_frame,
                placeholder_text=placeholder,
                show="*" if is_pass else "",
                font=ctk.CTkFont(size=12),
            )
            entry.grid(row=i + 1, column=1, sticky="ew", padx=(0, 8), pady=6)
            setattr(self, attr, entry)

        # 连接状态 + 按钮
        status_row = ctk.CTkFrame(sh_frame, fg_color="transparent")
        status_row.grid(row=4, column=0, columnspan=3, sticky="ew", padx=16, pady=(4, 12))
        status_row.columnconfigure(0, weight=1)

        self._conn_status = ctk.CTkLabel(
            status_row,
            text="⚪ 未连接",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60"),
        )
        self._conn_status.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            status_row,
            text="测试连接 & 登录",
            font=ctk.CTkFont(size=12),
            command=self._test_connect,
        ).grid(row=0, column=1)

        # ── GitHub Token ──
        gh_frame = ctk.CTkFrame(self, corner_radius=10)
        gh_frame.grid(row=1, column=0, sticky="ew", padx=0, pady=(0, 12))
        gh_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            gh_frame, text="🐙 GitHub 配置（可选）",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 4))

        ctk.CTkLabel(
            gh_frame,
            text="GitHub Token 可提高 API 速率限制（60次/小时 → 5000次/小时），不填也可使用",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 6))

        ctk.CTkLabel(gh_frame, text="Personal Token:", width=120, anchor="e").grid(
            row=2, column=0, padx=(16, 4), pady=(0, 8), sticky="e"
        )
        self._gh_token = ctk.CTkEntry(
            gh_frame,
            placeholder_text="ghp_xxxxxxxxxxxxxxxxxxxx（可选）",
            show="*",
            font=ctk.CTkFont(size=12),
        )
        self._gh_token.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=(0, 8))

        # GitHub 代理
        ctk.CTkLabel(
            gh_frame,
            text="🌏 国内访问 GitHub 通常需要 VPN代理才能正常下载，请填写代理地址（如 Clash 的 7890 端口）",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).grid(row=3, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 6))
        ctk.CTkLabel(gh_frame, text="HTTP 代理:", width=120, anchor="e").grid(
            row=4, column=0, padx=(16, 4), pady=(0, 12), sticky="e"
        )
        self._gh_proxy = ctk.CTkEntry(
            gh_frame,
            placeholder_text="http://127.0.0.1:7890  （留空则自动检测系统代理）",
            font=ctk.CTkFont(size=12),
        )
        self._gh_proxy.grid(row=4, column=1, sticky="ew", padx=(0, 16), pady=(0, 12))

        # ── 下载默认目录 ──
        dl_frame = ctk.CTkFrame(self, corner_radius=10)
        dl_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=(0, 12))
        dl_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            dl_frame, text="📁 下载默认目录",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 8))

        ctk.CTkLabel(dl_frame, text="保存路径:", width=90, anchor="e").grid(
            row=1, column=0, padx=(16, 4), pady=(0, 12), sticky="e"
        )
        self._dl_dir = ctk.CTkEntry(
            dl_frame,
            placeholder_text="选择默认下载目录...",
            font=ctk.CTkFont(size=12),
        )
        self._dl_dir.grid(row=1, column=1, sticky="ew", padx=(0, 4), pady=(0, 12))
        ctk.CTkButton(
            dl_frame, text="浏览", width=60,
            command=lambda: self._browse_dir(self._dl_dir),
        ).grid(row=1, column=2, padx=(0, 16), pady=(0, 12))

        # ── 外观 ──
        appear_frame = ctk.CTkFrame(self, corner_radius=10)
        appear_frame.grid(row=3, column=0, sticky="ew", padx=0, pady=(0, 12))

        ctk.CTkLabel(
            appear_frame, text="🎨 外观",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        theme_row = ctk.CTkFrame(appear_frame, fg_color="transparent")
        theme_row.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
        ctk.CTkLabel(theme_row, text="主题模式:").pack(side="left", padx=(0, 8))
        self._theme_seg = ctk.CTkSegmentedButton(
            theme_row,
            values=["System", "Dark", "Light"],
            command=self._on_theme_change,
        )
        self._theme_seg.set("Dark")
        self._theme_seg.pack(side="left")

        # ── 保存按钮 ──
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=4, column=0, sticky="ew", pady=(4, 0))

        ctk.CTkButton(
            btn_frame,
            text="💾 保存设置",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=40,
            command=self._save,
        ).pack(side="right")

    # ──────────────────────────────────────────
    # 逻辑
    # ──────────────────────────────────────────

    def _load_values(self):
        """从配置文件填充 UI 字段。"""
        sh = self._config.get("skillhub", {})
        self._sh_url.insert(0, sh.get("url", ""))
        self._sh_user.insert(0, sh.get("username", ""))
        self._sh_pass.insert(0, sh.get("password", ""))
        self._gh_token.insert(0, self._config.get("github", {}).get("token", ""))
        self._gh_proxy.insert(0, self._config.get("github", {}).get("proxy", ""))
        self._dl_dir.insert(0, self._config.get("download", {}).get("local_dir", ""))

    def _save(self):
        self._config["skillhub"]["url"]      = self._sh_url.get().strip()
        self._config["skillhub"]["username"] = self._sh_user.get().strip()
        self._config["skillhub"]["password"] = self._sh_pass.get()
        self._config["github"]["token"]      = self._gh_token.get().strip()
        self._config["github"]["proxy"]      = self._gh_proxy.get().strip()
        self._config["download"]["local_dir"] = self._dl_dir.get().strip()
        save_config(self._config)
        self._log.success("设置已保存")
        messagebox.showinfo("保存成功", "✅ 设置已保存")

    def _test_connect(self):
        from core.skillhub_client import SkillHubClient
        import threading

        url  = self._sh_url.get().strip()
        user = self._sh_user.get().strip()
        pwd  = self._sh_pass.get()

        if not all([url, user, pwd]):
            messagebox.showwarning("提示", "请填写服务器地址、用户名和密码")
            return

        self._conn_status.configure(text="🔄 连接中...", text_color=("orange3", "#FFB74D"))
        self._log.info(f"正在连接 {url}...")

        def do_connect():
            try:
                client = SkillHubClient(url)
                info = client.login(user, pwd)
                display = info.get("displayName", user)
                self.after(0, lambda: self._on_connected(client, display))
            except Exception as e:
                self.after(0, lambda: self._on_connect_failed(str(e)))

        threading.Thread(target=do_connect, daemon=True).start()

    def _on_connected(self, client, display_name: str):
        self._conn_status.configure(
            text=f"🟢 已连接  用户：{display_name}",
            text_color=("green4", "#81C784"),
        )
        self._log.success(f"登录成功，欢迎 {display_name}！")
        self._on_connect(client)
        # 自动保存配置
        self._config["skillhub"]["url"]      = self._sh_url.get().strip()
        self._config["skillhub"]["username"] = self._sh_user.get().strip()
        self._config["skillhub"]["password"] = self._sh_pass.get()
        save_config(self._config)

    def _on_connect_failed(self, error_msg: str):
        self._conn_status.configure(
            text="🔴 连接失败",
            text_color=("red3", "#E57373"),
        )
        self._log.error(f"连接失败：{error_msg}")
        messagebox.showerror("连接失败", f"无法连接到 SkillHub：\n\n{error_msg}")

    def _browse_dir(self, entry: ctk.CTkEntry):
        path = filedialog.askdirectory(title="选择目录")
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)

    def _on_theme_change(self, mode: str):
        ctk.set_appearance_mode(mode)

    def get_github_token(self) -> str:
        return self._gh_token.get().strip()

    def get_github_proxy(self) -> str:
        return self._gh_proxy.get().strip()

    def get_download_dir(self) -> str:
        return self._dl_dir.get().strip()
