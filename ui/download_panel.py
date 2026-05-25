"""
download_panel.py — 下行面板（SkillHub → 本地目录 / 云端 OpenClaw）
"""

import threading
import os
import customtkinter as ctk
from tkinter import filedialog, messagebox

from core.skillhub_client import SkillHubClient
from core.zip_handler import extract_to_folder


class DownloadPanel(ctk.CTkFrame):
    """
    下行面板：从 SkillHub 浏览并下载 Skill 到本地或云端 OpenClaw。
    """

    def __init__(self, master, get_client, log, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_client = get_client
        self._log = log
        self._skills: list = []       # 当前列表数据
        self._selected: dict = None   # 已选择的 Skill
        self._build()

    # ──────────────────────────────────────────
    # 构建 UI
    # ──────────────────────────────────────────

    def _build(self):
        self.columnconfigure(0, weight=1)

        # ── 搜索栏 ──
        search_frame = ctk.CTkFrame(self, corner_radius=10)
        search_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 12))
        search_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            search_frame, text="🔍 搜索 Skill",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, padx=(16, 8), pady=(12, 8))

        self._search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="输入 Skill 名称或描述关键词...",
            font=ctk.CTkFont(size=12),
        )
        self._search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(12, 8))
        self._search_entry.bind("<Return>", lambda e: self._search())

        ctk.CTkButton(
            search_frame, text="搜索", width=70,
            command=self._search,
        ).grid(row=0, column=2, padx=(0, 8), pady=(12, 8))

        ctk.CTkButton(
            search_frame, text="🔄 刷新全部", width=90,
            fg_color="transparent", border_width=1,
            command=self._refresh,
        ).grid(row=0, column=3, padx=(0, 16), pady=(12, 8))

        # ── Skill 列表 ──
        list_frame = ctk.CTkFrame(self, corner_radius=10)
        list_frame.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0, 12))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        ctk.CTkLabel(
            list_frame, text="📦 Skill 列表",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))

        # 滚动容器
        self._scroll_frame = ctk.CTkScrollableFrame(
            list_frame,
            label_text="",
            corner_radius=0,
            fg_color=("gray95", "gray13"),
        )
        self._scroll_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self._scroll_frame.columnconfigure(0, weight=1)

        self._empty_label = ctk.CTkLabel(
            self._scroll_frame,
            text="点击「刷新全部」加载 SkillHub 上的 Skill 列表",
            text_color=("gray50", "gray60"),
            font=ctk.CTkFont(size=12),
        )
        self._empty_label.grid(row=0, column=0, pady=40)

        # ── 部署目标区 ──
        deploy_frame = ctk.CTkFrame(self, corner_radius=10)
        deploy_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=(0, 12))
        deploy_frame.columnconfigure(1, weight=1)
        deploy_frame.columnconfigure(3, weight=1)

        ctk.CTkLabel(
            deploy_frame, text="🎯 部署目标",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=16, pady=(12, 8))

        # 已选择显示
        self._selected_label = ctk.CTkLabel(
            deploy_frame,
            text="尚未选择 Skill",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60"),
        )
        self._selected_label.grid(row=1, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 8))

        # 部署模式
        self._deploy_var = ctk.StringVar(value="local")
        ctk.CTkRadioButton(
            deploy_frame, text="📁 本地目录", value="local",
            variable=self._deploy_var,
            command=self._on_deploy_change,
            font=ctk.CTkFont(size=12),
        ).grid(row=2, column=0, padx=(16, 8), pady=(0, 8), sticky="w")

        ctk.CTkRadioButton(
            deploy_frame, text="☁️ 云端 OpenClaw (SSH)", value="cloud",
            variable=self._deploy_var,
            command=self._on_deploy_change,
            font=ctk.CTkFont(size=12),
        ).grid(row=2, column=1, padx=(0, 8), pady=(0, 8), sticky="w")

        # 本地路径行
        self._local_deploy_row = ctk.CTkFrame(deploy_frame, fg_color="transparent")
        self._local_deploy_row.columnconfigure(1, weight=1)
        ctk.CTkLabel(self._local_deploy_row, text="保存路径:", width=70, anchor="e").grid(
            row=0, column=0, padx=(16, 4), pady=(0, 12)
        )
        self._local_dir_entry = ctk.CTkEntry(
            self._local_deploy_row,
            placeholder_text="选择本地保存目录...",
            font=ctk.CTkFont(size=12),
        )
        self._local_dir_entry.grid(row=0, column=1, sticky="ew", padx=(0, 4), pady=(0, 12))
        ctk.CTkButton(
            self._local_deploy_row, text="浏览", width=60,
            command=self._browse_dest,
        ).grid(row=0, column=2, padx=(0, 16), pady=(0, 12))
        self._local_deploy_row.grid(row=3, column=0, columnspan=4, sticky="ew")

        # ── 下载按钮 ──
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=3, column=0, sticky="ew", pady=(4, 0))

        self._download_btn = ctk.CTkButton(
            btn_frame,
            text="💾 下载并部署",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=40,
            command=self._download,
        )
        self._download_btn.pack(side="right")

        # 进度条
        self._progress = ctk.CTkProgressBar(self, height=6, corner_radius=3)
        self._progress.grid(row=4, column=0, sticky="ew", padx=0, pady=(8, 0))
        self._progress.set(0)

        self._progress_label = ctk.CTkLabel(
            self, text="",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        )
        self._progress_label.grid(row=5, column=0, sticky="w", pady=(2, 0))

    def _on_deploy_change(self):
        mode = self._deploy_var.get()
        if mode == "local":
            self._local_deploy_row.grid()
        else:
            self._local_deploy_row.grid_remove()

    def _browse_dest(self):
        path = filedialog.askdirectory(title="选择保存目录")
        if path:
            self._local_dir_entry.delete(0, "end")
            self._local_dir_entry.insert(0, path)

    # ──────────────────────────────────────────
    # 搜索 & 刷新
    # ──────────────────────────────────────────

    def _refresh(self):
        self._search_entry.delete(0, "end")
        self._load_skills(query="")

    def _search(self):
        query = self._search_entry.get().strip()
        self._load_skills(query=query)

    def _load_skills(self, query: str = ""):
        self._log.info("正在获取 Skill 列表...")
        threading.Thread(target=self._do_load_skills, args=(query,), daemon=True).start()

    def _do_load_skills(self, query: str):
        try:
            client = self._get_client()
            if client is None:
                self.after(0, lambda: self._log.error("尚未登录，请先配置 SkillHub 连接"))
                return
            if query:
                result = client.search_skills(query)
            else:
                result = client.list_skills()
            skills = result.get("items", [])
            self.after(0, lambda: self._render_skills(skills))
        except Exception as e:
            self.after(0, lambda: self._log.error(f"获取列表失败：{e}"))

    def _render_skills(self, skills: list):
        self._skills = skills

        # 清空旧列表
        for widget in self._scroll_frame.winfo_children():
            widget.destroy()

        if not skills:
            self._empty_label = ctk.CTkLabel(
                self._scroll_frame,
                text="没有找到 Skill，请确认已登录且 SkillHub 上有数据",
                text_color=("gray50", "gray60"),
                font=ctk.CTkFont(size=12),
            )
            self._empty_label.grid(row=0, column=0, pady=40)
            self._log.warning(f"未找到任何 Skill")
            return

        self._log.success(f"共找到 {len(skills)} 个 Skill")

        for i, skill in enumerate(skills):
            self._render_skill_card(i, skill)

    def _render_skill_card(self, row: int, skill: dict):
        """渲染单个 Skill 卡片。"""
        card = ctk.CTkFrame(
            self._scroll_frame,
            corner_radius=8,
            border_width=1,
            border_color=("gray80", "gray30"),
        )
        card.grid(row=row, column=0, sticky="ew", padx=4, pady=4)
        card.columnconfigure(1, weight=1)

        # 使用真实 API 字段名
        slug      = skill.get("slug", "?")
        name      = skill.get("displayName", slug)
        version   = skill.get("latestVersion", {}).get("version", "?")
        desc      = skill.get("summary", "")[:100]
        stats     = skill.get("stats", {})
        downloads = stats.get("downloads", 0)
        stars     = stats.get("stars", 0)

        # 图标
        ctk.CTkLabel(
            card, text="📦",
            font=ctk.CTkFont(size=24),
        ).grid(row=0, column=0, rowspan=2, padx=(12, 8), pady=8)

        # 名称 + 版本
        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.grid(row=0, column=1, sticky="ew", pady=(8, 0))
        ctk.CTkLabel(
            header_frame,
            text=name,
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")
        ctk.CTkLabel(
            header_frame,
            text=f"  v{version}",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(side="left")
        ctk.CTkLabel(
            header_frame,
            text=f"⭐{stars}  ⬇{downloads}",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(side="right", padx=(0, 8))

        # 描述
        ctk.CTkLabel(
            card,
            text=desc or "(无描述)",
            font=ctk.CTkFont(size=11),
            text_color=("gray40", "gray70"),
            anchor="w",
        ).grid(row=1, column=1, sticky="ew", pady=(0, 4))

        # 选择按钮
        ctk.CTkButton(
            card,
            text="选择",
            width=60,
            height=28,
            font=ctk.CTkFont(size=11),
            command=lambda s=skill: self._select_skill(s),
        ).grid(row=0, column=2, rowspan=2, padx=12, pady=8)
        card._skill_slug = slug  # 存储 slug 备用

    def _select_skill(self, skill: dict):
        self._selected = skill
        slug = skill.get("slug", "?")
        name = skill.get("displayName", slug)
        ver  = skill.get("latestVersion", {}).get("version", "?")
        self._selected_label.configure(
            text=f"已选择：{name}  v{ver}",
            text_color=("green4", "#81C784"),
        )
        self._log.info(f"已选择 Skill：{name} v{ver}")

    # ──────────────────────────────────────────
    # 下载 & 部署
    # ──────────────────────────────────────────

    def _download(self):
        if self._selected is None:
            messagebox.showwarning("提示", "请先从列表中选择一个 Skill")
            return

        mode = self._deploy_var.get()
        if mode == "local":
            dest = self._local_dir_entry.get().strip()
            if not dest:
                messagebox.showwarning("提示", "请选择本地保存目录")
                return
            self._set_busy(True)
            threading.Thread(
                target=self._do_download_local,
                args=(self._selected, dest),
                daemon=True,
            ).start()
        else:
            messagebox.showinfo("提示", "云端 SSH 部署功能将在后续版本中实现，请先使用本地部署。")

    def _do_download_local(self, skill: dict, dest_dir: str):
        try:
            client = self._get_client()
            slug    = skill.get("slug", "skill")
            name    = skill.get("displayName", slug)
            version = skill.get("latestVersion", {}).get("version", "latest")

            self._log.info(f"正在下载：{name} v{version}...")

            import tempfile
            tmp_zip = os.path.join(tempfile.gettempdir(), f"{slug}-{version}.zip")

            client.download_skill_zip(
                slug=slug,
                version=version,
                namespace="global",   # SkillHub 使用 global 命名空间
                dest_path=tmp_zip,
                progress_callback=lambda d, t: self._update_progress(d, t, "下载中"),
            )

            # 解压
            self._log.info(f"正在解压到：{dest_dir}...")
            from core.zip_handler import read_zip_file
            files = read_zip_file(tmp_zip, strip_top_dir=True)
            skill_dir = os.path.join(dest_dir, slug)
            extract_to_folder(
                files,
                skill_dir,
                write_origin={
                    "skillhub_name": name,
                    "slug": slug,
                    "version": version,
                    "source": "skillhub",
                },
            )
            # 清理临时文件
            try:
                os.remove(tmp_zip)
            except OSError:
                pass

            self.after(0, lambda: self._on_download_done(name, version, skill_dir))
        except Exception as e:
            self.after(0, lambda: self._on_download_error(str(e)))

    def _on_download_done(self, name, version, skill_dir):
        self._set_busy(False)
        self._progress.set(1.0)
        self._log.success(f"下载成功：{name} v{version} → {skill_dir}")
        messagebox.showinfo(
            "下载成功",
            f"✅ Skill 已成功部署！\n\n"
            f"名称：{name}\n版本：{version}\n保存位置：{skill_dir}"
        )

    def _on_download_error(self, error_msg: str):
        self._set_busy(False)
        self._progress.set(0)
        self._log.error(f"下载失败：{error_msg}")
        messagebox.showerror("下载失败", f"下载过程中出现错误：\n\n{error_msg}")

    def _set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self._download_btn.configure(state=state)

    def _update_progress(self, current, total, label=""):
        ratio = current / total if total > 0 else 0
        self.after(0, lambda: self._progress.set(ratio))
        if label and total > 0:
            self.after(0, lambda: self._progress_label.configure(
                text=f"{label}  {current / 1024:.0f}/{total / 1024:.0f} KB"
            ))
