"""
upload_panel.py — 上行面板（GitHub URL / 本地ZIP → SkillHub 发布）
"""

import threading
import os
import customtkinter as ctk
from tkinter import filedialog, messagebox

from core.skillhub_client import SkillHubClient
from core.github_client import GitHubClient, GitHubClientError
from core.zip_handler import read_zip_file, read_folder, get_file_stats, ZipHandlerError
from core.skill_parser import parse_skill_md, validate_files, filter_allowed_files, SkillParseError


class UploadPanel(ctk.CTkFrame):
    """
    上行面板：将 GitHub Release ZIP / 本地 ZIP / 本地文件夹 发布到 SkillHub。
    """

    def __init__(self, master, get_client, get_github_client, log, **kwargs):
        """
        参数：
            get_client        — callable() → SkillHubClient（已登录）
            get_github_client — callable() → GitHubClient
            log               — LogPanel 实例
        """
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_client = get_client
        self._get_github = get_github_client
        self._log = log
        self._files: dict = {}     # 当前加载的文件集合
        self._meta: dict = {}      # 解析出的元数据
        self._build()

    # ──────────────────────────────────────────
    # 构建 UI
    # ──────────────────────────────────────────

    def _build(self):
        # row 0: 可滚动内容区（weight=1 自动撑满）
        # row 1: 进度条（固定高度）
        # row 2: 进度标签（固定高度）
        # row 3: 按钮栏（固定高度，永远可见）
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        # ── 可滚动内容容器 ──
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        scroll.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 4))
        scroll.columnconfigure(0, weight=1)

        # ── 来源选择区 ──
        src_frame = ctk.CTkFrame(scroll, corner_radius=10)
        src_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 10))
        src_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            src_frame, text="📤 来源类型",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=16, pady=(10, 6))

        self._src_var = ctk.StringVar(value="github_release")
        srcs = [
            ("github_release", "🔗 GitHub Release ZIP"),
            ("github_repo",    "📂 GitHub 仓库"),
            ("local_zip",      "📦 本地 ZIP 文件"),
            ("local_folder",   "🗂 本地文件夹"),
        ]
        for col, (val, label) in enumerate(srcs):
            rb = ctk.CTkRadioButton(
                src_frame, text=label, value=val,
                variable=self._src_var,
                font=ctk.CTkFont(size=12),
                command=self._on_source_change,
            )
            rb.grid(row=1, column=col, padx=(16 if col == 0 else 8), pady=(0, 10), sticky="w")

        # ── 输入区 ──
        input_frame = ctk.CTkFrame(scroll, corner_radius=10)
        input_frame.grid(row=1, column=0, sticky="ew", padx=0, pady=(0, 10))
        input_frame.columnconfigure(1, weight=1)

        # GitHub Release ZIP URL
        self._github_release_row = ctk.CTkFrame(input_frame, fg_color="transparent")
        self._github_release_row.columnconfigure(1, weight=1)
        ctk.CTkLabel(self._github_release_row, text="Release ZIP URL:", width=110, anchor="w").grid(row=0, column=0, padx=(16, 4), pady=10)
        self._url_entry = ctk.CTkEntry(
            self._github_release_row,
            placeholder_text="https://github.com/owner/repo/releases/download/tag/file.zip",
            font=ctk.CTkFont(size=12),
        )
        self._url_entry.grid(row=0, column=1, sticky="ew", padx=(0, 4), pady=10)
        ctk.CTkButton(
            self._github_release_row, text="获取", width=60,
            command=self._load_from_github_release,
        ).grid(row=0, column=2, padx=(0, 16), pady=10)
        self._github_release_row.grid(row=0, column=0, sticky="ew")

        # GitHub 仓库 URL
        self._github_repo_row = ctk.CTkFrame(input_frame, fg_color="transparent")
        self._github_repo_row.columnconfigure(1, weight=1)
        ctk.CTkLabel(self._github_repo_row, text="仓库 URL:", width=110, anchor="w").grid(row=0, column=0, padx=(16, 4), pady=10)
        self._repo_entry = ctk.CTkEntry(
            self._github_repo_row,
            placeholder_text="https://github.com/owner/repo 或 owner/repo@branch",
            font=ctk.CTkFont(size=12),
        )
        self._repo_entry.grid(row=0, column=1, sticky="ew", padx=(0, 4), pady=10)
        ctk.CTkButton(
            self._github_repo_row, text="获取", width=60,
            command=self._load_from_github_repo,
        ).grid(row=0, column=2, padx=(0, 16), pady=10)
        # 子目录行
        ctk.CTkLabel(self._github_repo_row, text="子目录（选填）:", width=110, anchor="w").grid(row=1, column=0, padx=(16, 4), pady=(0, 10))
        self._subdir_entry = ctk.CTkEntry(
            self._github_repo_row,
            placeholder_text="如：web-video-presentation（仓库内的子文件夹）",
            font=ctk.CTkFont(size=12),
        )
        self._subdir_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 16), pady=(0, 10))

        # 本地文件路径
        self._local_row = ctk.CTkFrame(input_frame, fg_color="transparent")
        self._local_row.columnconfigure(1, weight=1)
        ctk.CTkLabel(self._local_row, text="文件路径:", width=110, anchor="w").grid(row=0, column=0, padx=(16, 4), pady=10)
        self._local_entry = ctk.CTkEntry(
            self._local_row,
            placeholder_text="选择 ZIP 文件或文件夹...",
            font=ctk.CTkFont(size=12),
        )
        self._local_entry.grid(row=0, column=1, sticky="ew", padx=(0, 4), pady=10)
        ctk.CTkButton(
            self._local_row, text="浏览", width=60,
            command=self._browse_local,
        ).grid(row=0, column=2, padx=(0, 4), pady=10)
        ctk.CTkButton(
            self._local_row, text="加载", width=60,
            command=self._load_from_local,
        ).grid(row=0, column=3, padx=(0, 16), pady=10)

        self._on_source_change()  # 初始显示

        # ── 解析结果区 ──
        result_frame = ctk.CTkFrame(scroll, corner_radius=10)
        result_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=(0, 4))
        result_frame.columnconfigure(1, weight=1)
        result_frame.columnconfigure(3, weight=1)

        ctk.CTkLabel(
            result_frame, text="📋 解析结果",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=16, pady=(10, 6))

        # 文件统计
        self._stats_label = ctk.CTkLabel(
            result_frame, text="尚未加载文件",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        )
        self._stats_label.grid(row=1, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 6))

        # 元数据编辑字段
        fields = [
            ("名称 name",    "_name_entry"),
            ("Slug",         "_slug_entry"),
            ("版本 version", "_ver_entry"),
            ("命名空间",      "_ns_entry"),
        ]
        for i, (label, attr) in enumerate(fields):
            row = 2 + i // 2
            col = (i % 2) * 2
            ctk.CTkLabel(result_frame, text=f"{label}:", width=90, anchor="e").grid(
                row=row, column=col, padx=(16 if col == 0 else 8, 4), pady=4, sticky="e"
            )
            entry = ctk.CTkEntry(result_frame, font=ctk.CTkFont(size=12))
            entry.grid(row=row, column=col + 1, sticky="ew", padx=(0, 8 if col == 0 else 16), pady=4)
            setattr(self, attr, entry)

        # 描述
        ctk.CTkLabel(result_frame, text="描述:", anchor="e", width=90).grid(
            row=4, column=0, padx=(16, 4), pady=(4, 10), sticky="ne"
        )
        self._desc_entry = ctk.CTkTextbox(result_frame, height=60, font=ctk.CTkFont(size=12))
        self._desc_entry.grid(row=4, column=1, columnspan=3, sticky="ew", padx=(0, 16), pady=(4, 10))

        # 默认命名空间
        self._ns_entry.insert(0, "admin")

        # ── 进度条（固定在底部，不滚动）──
        self._progress = ctk.CTkProgressBar(self, height=6, corner_radius=3)
        self._progress.grid(row=1, column=0, sticky="ew", padx=0, pady=(2, 0))
        self._progress.set(0)

        self._progress_label = ctk.CTkLabel(
            self, text="",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        )
        self._progress_label.grid(row=2, column=0, sticky="w", pady=(2, 4))

        # ── 操作按钮（固定在底部，始终可见）──
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=3, column=0, sticky="ew", pady=(0, 4))

        self._publish_btn = ctk.CTkButton(
            btn_frame,
            text="🚀 发布到 SkillHub",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=40,
            command=self._publish,
        )
        self._publish_btn.pack(side="right")

        ctk.CTkButton(
            btn_frame,
            text="🔄 重置",
            font=ctk.CTkFont(size=13),
            height=40,
            fg_color="transparent",
            border_width=1,
            command=self._reset,
        ).pack(side="right", padx=(0, 10))

    # ──────────────────────────────────────────
    # 来源切换
    # ──────────────────────────────────────────

    def _on_source_change(self):
        src = self._src_var.get()
        self._github_release_row.grid_remove()
        self._github_repo_row.grid_remove()
        self._local_row.grid_remove()

        input_frame = self._github_release_row.master
        if src == "github_release":
            self._github_release_row.grid(row=0, column=0, sticky="ew")
        elif src == "github_repo":
            self._github_repo_row.grid(row=0, column=0, sticky="ew")
        else:
            self._local_row.grid(row=0, column=0, sticky="ew")

    # ──────────────────────────────────────────
    # 加载文件
    # ──────────────────────────────────────────

    def _load_from_github_release(self):
        url = self._url_entry.get().strip()
        if not url:
            messagebox.showwarning("提示", "请输入 GitHub Release ZIP URL")
            return
        self._set_busy(True)
        threading.Thread(target=self._do_load_github_release, args=(url,), daemon=True).start()

    def _do_load_github_release(self, url):
        try:
            self._log.info(f"正在从 GitHub Release 下载：{url[:60]}...")
            client = self._get_github()
            files = client.fetch_from_release_url(
                url,
                progress_callback=lambda d, t: self._update_progress(d, t, "下载中"),
            )
            self.after(0, lambda: self._on_files_loaded(files))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_load_error(err_msg))

    def _load_from_github_repo(self):
        url = self._repo_entry.get().strip()
        if not url:
            messagebox.showwarning("提示", "请输入 GitHub 仓库 URL")
            return
        self._set_busy(True)
        threading.Thread(target=self._do_load_github_repo, args=(url,), daemon=True).start()

    def _do_load_github_repo(self, url):
        try:
            self._log.info(f"正在从 GitHub 仓库下载：{url}（若失败将自动切换镜像）...")
            client = self._get_github()
            files = client.fetch_from_repo(
                url,
                progress_callback=lambda d, t: self._update_progress(d, t, "下载中"),
            )
            # 如果有子目录输入
            subdir = self._subdir_entry.get().strip()
            if subdir and files:
                prefix = subdir.strip('/') + '/'
                filtered = {k[len(prefix):]: v for k, v in files.items() if k.startswith(prefix)}
                if filtered:
                    files = filtered
                    self._log.info(f"应用子目录过滤：{subdir}，剩余 {len(files)} 个文件")
            self.after(0, lambda: self._on_files_loaded(files))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_load_error(err_msg))

    def _browse_local(self):
        src = self._src_var.get()
        if src == "local_zip":
            path = filedialog.askopenfilename(
                title="选择 ZIP 文件",
                filetypes=[("ZIP 文件", "*.zip"), ("所有文件", "*.*")],
            )
        else:
            path = filedialog.askdirectory(title="选择 Skill 文件夹")
        if path:
            self._local_entry.delete(0, "end")
            self._local_entry.insert(0, path)

    def _load_from_local(self):
        path = self._local_entry.get().strip()
        if not path:
            messagebox.showwarning("提示", "请先选择文件或文件夹")
            return
        self._set_busy(True)
        threading.Thread(target=self._do_load_local, args=(path,), daemon=True).start()

    def _do_load_local(self, path):
        try:
            if os.path.isfile(path):
                self._log.info(f"正在读取 ZIP 文件：{path}")
                files = read_zip_file(path)
            elif os.path.isdir(path):
                self._log.info(f"正在读取文件夹：{path}")
                files = read_folder(path)
            else:
                raise ZipHandlerError(f"路径不存在：{path}")
            self.after(0, lambda: self._on_files_loaded(files))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_load_error(err_msg))

    # ──────────────────────────────────────────
    # 文件加载完成处理
    # ──────────────────────────────────────────

    def _on_files_loaded(self, files: dict):
        self._files = files
        stats = get_file_stats(files)
        self._set_busy(False)
        self._progress.set(1.0)

        # 更新统计标签
        self._stats_label.configure(
            text=f"已加载 {stats['count']} 个文件，总大小 {stats['total_size_kb']} KB"
                 + ("  ✅ 含 SKILL.md" if stats['has_skill_md'] else "  ❌ 缺少 SKILL.md"),
            text_color=("green4", "#81C784") if stats['has_skill_md'] else ("red3", "#E57373"),
        )

        # 解析 SKILL.md
        skill_md_data = next(
            (v for k, v in files.items() if k.lower() == 'skill.md'), None
        )
        if skill_md_data:
            try:
                meta = parse_skill_md(skill_md_data)
                self._meta = meta
                self._fill_form(meta)
                self._log.success(f"解析成功：{meta['name']} v{meta['version']}，{stats['count']} 个文件")
            except SkillParseError as e:
                self._log.warning(f"SKILL.md 解析问题：{e}")
        else:
            self._log.warning("未找到 SKILL.md，请手动填写发布信息")

    def _on_load_error(self, error_msg: str):
        self._set_busy(False)
        self._progress.set(0)
        self._log.error(f"加载失败：{error_msg}")
        messagebox.showerror("加载失败", error_msg)

    def _fill_form(self, meta: dict):
        """用解析结果填充表单字段。"""
        for entry, key in [
            (self._name_entry, "name"),
            (self._slug_entry, "slug"),
            (self._ver_entry,  "version"),
        ]:
            entry.delete(0, "end")
            entry.insert(0, meta.get(key, ""))

        self._desc_entry.delete("1.0", "end")
        self._desc_entry.insert("1.0", meta.get("description", ""))

    # ──────────────────────────────────────────
    # 发布
    # ──────────────────────────────────────────

    def _publish(self):
        if not self._files:
            messagebox.showwarning("提示", "请先加载 Skill 文件")
            return

        name      = self._name_entry.get().strip()
        slug      = self._slug_entry.get().strip()
        version   = self._ver_entry.get().strip()
        namespace = self._ns_entry.get().strip()
        desc      = self._desc_entry.get("1.0", "end").strip()

        if not all([name, slug, version, namespace]):
            messagebox.showwarning("提示", "请填写完整的名称、Slug、版本和命名空间")
            return

        try:
            warnings = validate_files(self._files)
            if warnings:
                msg = "验证警告：\n" + "\n".join(warnings) + "\n\n继续发布？"
                if not messagebox.askyesno("验证警告", msg):
                    return
        except SkillParseError as e:
            messagebox.showerror("验证失败", str(e))
            return

        self._set_busy(True)
        self._log.info(f"开始发布：{name} v{version} → SkillHub...")

        args = (name, slug, version, namespace, desc)
        threading.Thread(target=self._do_publish, args=args, daemon=True).start()

    def _do_publish(self, name, slug, version, namespace, desc):
        try:
            client = self._get_client()
            if client is None:
                self.after(0, lambda: self._on_publish_error("尚未登录，请先在设置中配置 SkillHub 连接信息"))
                return

            total_files = len(self._files)

            def on_progress(current, total):
                self._update_progress(current, total, f"上传文件 {current}/{total}")

            result = client.publish_skill(
                files=self._files,
                name=name,
                namespace=namespace,
                slug=slug,
                version=version,
                description=desc,
                progress_callback=on_progress,
            )
            self.after(0, lambda: self._on_publish_done(result, name, version))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_publish_error(err_msg))

    def _on_publish_done(self, result: dict, name: str, version: str):
        self._set_busy(False)
        self._progress.set(1.0)
        skill_id = result.get("skillId", "?")
        self._log.success(
            f"发布成功！{name} v{version}  SkillId={skill_id}"
        )
        messagebox.showinfo(
            "发布成功",
            f"✅ Skill 发布成功！\n\n"
            f"名称：{name}\n版本：{version}\nSkillId：{skill_id}\n\n"
            f"现在可以在 SkillHub 上搜索到这个 Skill。"
        )

    def _on_publish_error(self, error_msg: str):
        self._set_busy(False)
        self._progress.set(0)
        self._log.error(f"发布失败：{error_msg}")
        messagebox.showerror("发布失败", f"发布过程中出现错误：\n\n{error_msg}")

    # ──────────────────────────────────────────
    # 辅助方法
    # ──────────────────────────────────────────

    def _reset(self):
        self._files = {}
        self._meta = {}
        self._progress.set(0)
        self._progress_label.configure(text="")
        self._stats_label.configure(
            text="尚未加载文件",
            text_color=("gray50", "gray60"),
        )
        for entry in [self._name_entry, self._slug_entry, self._ver_entry]:
            entry.delete(0, "end")
        self._desc_entry.delete("1.0", "end")
        self._log.muted("已重置上传面板")

    def _set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self._publish_btn.configure(state=state)
        if busy:
            self._progress_label.configure(text="处理中...")
        else:
            self._progress_label.configure(text="")

    def _update_progress(self, current, total, label=""):
        ratio = current / total if total > 0 else 0
        self.after(0, lambda: self._progress.set(ratio))
        if label:
            size_str = f"{current / 1024:.0f} KB" if total <= 0 else f"{current / 1024:.0f}/{total / 1024:.0f} KB"
            self.after(0, lambda: self._progress_label.configure(
                text=f"{label}  {size_str}"
            ))
