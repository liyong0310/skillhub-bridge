"""
main.py — SkillHub Bridge 程序入口
"""

import sys
import os

# 确保能正确导入本地模块（打包成 exe 后也能工作）
if getattr(sys, 'frozen', False):
    base_dir = sys._MEIPASS
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, base_dir)

from ui.app import App


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
