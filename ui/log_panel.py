"""
log_panel.py — 操作日志面板组件
"""

import customtkinter as ctk
from datetime import datetime


class LogPanel(ctk.CTkFrame):
    """
    底部滚动日志面板，显示带时间戳的操作记录。
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, corner_radius=8, **kwargs)
        self._build()

    def _build(self):
        # 标题栏
        header = ctk.CTkFrame(self, height=30, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(6, 0))

        ctk.CTkLabel(
            header, text="📋 操作日志",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("gray40", "gray70"),
        ).pack(side="left")

        ctk.CTkButton(
            header, text="清空", width=50, height=22,
            font=ctk.CTkFont(size=11),
            fg_color="transparent",
            border_color=("gray60", "gray40"),
            border_width=1,
            text_color=("gray40", "gray70"),
            hover_color=("gray85", "gray25"),
            command=self.clear,
        ).pack(side="right")

        # 日志文本区
        self._textbox = ctk.CTkTextbox(
            self,
            height=120,
            font=ctk.CTkFont(family="Consolas", size=11),
            wrap="word",
            state="disabled",
            fg_color=("gray95", "gray10"),
            border_width=0,
        )
        self._textbox.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        # 颜色标签
        self._textbox._textbox.tag_configure("info",    foreground="#4FC3F7")
        self._textbox._textbox.tag_configure("success", foreground="#81C784")
        self._textbox._textbox.tag_configure("warning", foreground="#FFB74D")
        self._textbox._textbox.tag_configure("error",   foreground="#E57373")
        self._textbox._textbox.tag_configure("muted",   foreground="#9E9E9E")

    def _append(self, message: str, tag: str = "info"):
        now = datetime.now().strftime("%H:%M:%S")
        self._textbox.configure(state="normal")
        self._textbox._textbox.insert(
            "end", f"[{now}] {message}\n", tag
        )
        self._textbox.configure(state="disabled")
        self._textbox._textbox.see("end")

    def info(self, msg: str):
        self._append(f"ℹ {msg}", "info")

    def success(self, msg: str):
        self._append(f"✅ {msg}", "success")

    def warning(self, msg: str):
        self._append(f"⚠ {msg}", "warning")

    def error(self, msg: str):
        self._append(f"❌ {msg}", "error")

    def muted(self, msg: str):
        self._append(msg, "muted")

    def clear(self):
        self._textbox.configure(state="normal")
        self._textbox.delete("1.0", "end")
        self._textbox.configure(state="disabled")
