# SkillHub Bridge

<div align="center">

![SkillHub Bridge](https://img.shields.io/badge/SkillHub-Bridge-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8%2B-green?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)
![Version](https://img.shields.io/badge/Version-1.0.0-orange?style=for-the-badge)

**SkillHub Bridge** 是一款桌面 GUI 工具，用于将 AI Skill 发布到私有 SkillHub 注册中心，或从 SkillHub 下载 Skill 到本地。

[快速开始](#快速开始) · [功能特性](#功能特性) · [使用说明](#使用说明) · [开发文档](docs/development_guide.md)

</div>

---

## 📖 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [使用说明](#使用说明)
- [配置说明](#配置说明)
- [技术栈](#技术栈)
- [开发文档](#开发文档)
- [贡献指南](#贡献指南)
- [License](#license)

---

## 项目简介

SkillHub Bridge 是一个专为 **AI Agent Skill** 生态设计的桌面管理工具。它解决了以下核心问题：

- 如何把 GitHub 上的公开 Skill 仓库快速发布到团队私有 SkillHub？
- 如何在无法直连 GitHub 的网络环境下（如中国大陆）稳定下载 Skill？
- 如何批量管理和查找已发布到 SkillHub 的 Skill？

### 什么是 SkillHub？

SkillHub 是一个私有 AI Skill 注册中心（类似 npm registry 但专为 AI Agent Skill 设计），支持：
- 团队内部 Skill 发布与版本管理
- Skill 搜索与下载
- API 接口供 AI Agent 客户端（如 ClawHub）使用

### 什么是 Skill？

Skill 是一个包含 `SKILL.md` 文件的目录，`SKILL.md` 采用 YAML frontmatter 格式定义 Skill 元数据：

```yaml
---
name: my-skill
description: |
  This skill does something useful.
---

# My Skill

Detailed documentation here...
```

---

## 功能特性

### 📤 上行发布（上传到 SkillHub）

| 来源类型 | 说明 |
|---------|------|
| 🔗 **GitHub 仓库** | 填写 `owner/repo` 即可，自动下载并解析 |
| 📦 **GitHub Release ZIP** | 粘贴 Release 页面的 ZIP 直链 |
| 💾 **本地 ZIP 文件** | 选择本地已下载的 ZIP 包 |
| 📁 **本地文件夹** | 直接选择包含 `SKILL.md` 的本地目录 |

**发布特性：**
- ✅ 自动解析 `SKILL.md` 提取元数据（名称、版本、描述）
- ✅ 自动过滤服务器不支持的文件扩展名（`.gitignore`、`LICENSE` 等）
- ✅ 自动为 SKILL.md 补充缺失的 `version` 字段
- ✅ 发布进度实时显示
- ✅ 实时操作日志

### 📥 下行获取（从 SkillHub 下载）

- 🔍 浏览/搜索 SkillHub 上的所有 Skill
- ⬇️ 一键下载 Skill 到本地目录
- 📋 查看 Skill 详情（名称、版本、描述、文件列表）
- 🔄 分页浏览（每页 20 条）

### ⚙️ 连接设置

- 🌐 SkillHub 服务器地址配置
- 🔐 用户名/密码登录管理
- 🪄 GitHub Token 配置（可选，提高 API 限速上限）
- 🔀 GitHub HTTP 代理配置（解决国内访问 GitHub 问题）

### 🌐 国内网络优化

针对中国大陆网络环境的特殊优化：
1. 优先尝试系统代理（Clash/Shadowsocks）
2. 自动切换 `ghproxy.com` 镜像
3. 自动切换 `mirror.ghproxy.com` 镜像
4. 自动探测本地常用代理端口（7897/7890/7891/1080/8080）

---

## 目录结构

```
skillhub_soft/
├── main.py                    # 程序入口
├── requirements.txt           # Python 依赖
├── config.example.json        # 配置文件模板（不含敏感信息）
├── 启动SkillHubBridge.bat     # Windows 一键启动脚本
├── LICENSE                    # MIT 开源协议
├── README.md                  # 本文档
├── CHANGELOG.md               # 版本更新记录
│
├── core/                      # 核心业务逻辑
│   ├── __init__.py
│   ├── config_manager.py      # 配置文件读写
│   ├── github_client.py       # GitHub API 客户端（下载/解析仓库）
│   ├── skillhub_client.py     # SkillHub API 客户端（发布/下载/搜索）
│   ├── skill_parser.py        # SKILL.md 解析器
│   └── zip_handler.py         # ZIP 文件处理
│
├── ui/                        # 用户界面
│   ├── __init__.py
│   ├── app.py                 # 主窗口（Tab 结构）
│   ├── upload_panel.py        # 上行发布面板
│   ├── download_panel.py      # 下行获取面板
│   ├── settings_panel.py      # 设置面板
│   └── log_panel.py           # 操作日志面板
│
└── docs/                      # 文档目录
    ├── development_guide.md   # 开发创建书（完整开发历程）
    ├── usage_guide.md         # 详细使用说明
    └── api_reference.md       # SkillHub API 参考
```

---

## 快速开始

### 环境要求

- Python 3.8 或更高版本
- Windows 10/11（已在 Windows 10/11 测试）
- 网络可访问目标 SkillHub 服务器

### 安装步骤

**1. 克隆仓库**

```bash
git clone https://github.com/YOUR_USERNAME/skillhub-bridge.git
cd skillhub-bridge
```

**2. 安装依赖**

```bash
pip install -r requirements.txt
```

> 💡 推荐使用虚拟环境：
> ```bash
> python -m venv venv
> venv\Scripts\activate    # Windows
> pip install -r requirements.txt
> ```

**3. 配置 SkillHub 连接**

```bash
# 复制配置模板
copy config.example.json config.json
```

编辑 `config.json` 填入您的 SkillHub 服务器信息：

```json
{
  "skillhub_url": "http://your-server-ip:8090",
  "username": "admin",
  "password": "your-password"
}
```

**4. 启动程序**

```bash
python -X utf8 main.py
```

或直接双击 `启动SkillHubBridge.bat`

---

## 使用说明

### 发布 Skill 到 SkillHub（上行发布）

**方法一：从 GitHub 仓库发布**

1. 点击顶部「📤 上行发布」标签
2. 选择来源类型：「📂 GitHub 仓库」
3. 在「仓库 URL」输入框填写仓库地址：
   - 格式：`owner/repo`（如 `yizhiyanhua-ai/fireworks-tech-graph`）
   - 或完整 URL：`https://github.com/owner/repo`
4. 点击「获取」按钮，等待下载完成
5. 确认解析结果（名称、版本、描述）无误
6. 点击底部「🚀 发布到 SkillHub」按钮
7. 等待发布完成，查看操作日志

**方法二：从 GitHub Release ZIP 发布**

1. 选择来源类型：「🔗 GitHub Release ZIP」
2. 粘贴 Release ZIP 的完整下载链接
3. 其余步骤同上

**方法三：从本地 ZIP 文件发布**

1. 选择来源类型：「💾 本地 ZIP 文件」
2. 点击「选择文件」浏览并选择 ZIP 文件
3. 其余步骤同上

**方法四：从本地文件夹发布**

1. 选择来源类型：「📁 本地文件夹」
2. 点击「选择文件夹」选择包含 `SKILL.md` 的目录
3. 其余步骤同上

### 从 SkillHub 下载 Skill（下行获取）

1. 点击顶部「📥 下行获取」标签
2. 点击「🔄 刷新列表」获取服务器上的 Skill 列表
3. 在列表中找到需要的 Skill，点击选中
4. 右侧显示 Skill 详情（名称、版本、描述）
5. 点击「⬇️ 下载到本地」
6. 在弹出的对话框中选择保存目录
7. 等待下载完成

### 配置 GitHub 代理（国内用户）

如果您在中国大陆且无法直连 GitHub：

1. 点击「⚙️ 设置」标签
2. 在「GitHub HTTP 代理」输入框填写您的代理地址：
   - Clash 默认：`http://127.0.0.1:7890`
   - Shadowsocks 默认：`http://127.0.0.1:1080`
3. 点击「保存设置」

> 💡 如果不填写代理地址，程序会自动探测常用端口（7897/7890/1080/8080）

---

## 配置说明

配置文件路径：`config.json`（同目录下）

| 字段 | 说明 | 示例 |
|------|------|------|
| `skillhub_url` | SkillHub 服务器地址 | `http://47.100.15.167:8090` |
| `username` | 登录用户名 | `admin` |
| `password` | 登录密码 | `Admin@2026` |
| `github_token` | GitHub Personal Access Token（可选） | `ghp_xxxx` |
| `github_proxy` | GitHub 下载代理地址（可选） | `http://127.0.0.1:7890` |
| `download_dir` | 默认下载目录（可选） | `D:/skills` |

> ⚠️ **安全提示**：`config.json` 已加入 `.gitignore`，请勿将其提交到 Git 仓库。

---

## 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| GUI 框架 | `customtkinter` | 现代风格 tkinter 封装 |
| HTTP 请求 | `urllib` (标准库) | 无外部依赖的 HTTP 客户端 |
| ZIP 处理 | `zipfile` (标准库) | ZIP 文件读写 |
| YAML 解析 | `PyYAML` | SKILL.md frontmatter 解析 |
| 图像处理 | `Pillow` | 图标显示（预留） |
| 配置管理 | `json` (标准库) | 本地配置读写 |

---

## 开发文档

详细的开发历程、架构设计和测试说明请参阅：

- 📘 [开发创建书](docs/development_guide.md) — 完整的从零到一开发记录
- 📗 [使用说明](docs/usage_guide.md) — 详细的操作手册
- 📙 [API 参考](docs/api_reference.md) — SkillHub API 接口文档

---

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 提交改动：`git commit -m 'feat: add your feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

**代码规范：**
- 遵循 PEP 8 Python 代码风格
- 函数和类必须有 docstring
- 新功能请附带测试说明

---

## License

MIT License © 2026 SkillHub Bridge Contributors

详见 [LICENSE](LICENSE) 文件。

---

---

# SkillHub Bridge (English)

**SkillHub Bridge** is a desktop GUI tool for publishing AI Skills to a private SkillHub registry and downloading Skills from SkillHub to your local machine.

## Features

- **Upload Skills** from GitHub repos, GitHub Release ZIPs, local ZIPs, or local folders
- **Download Skills** from your private SkillHub instance
- **China-network optimized**: auto-fallback to ghproxy.com mirrors and local proxy auto-detection
- **Auto metadata extraction**: parses `SKILL.md` frontmatter automatically
- **Real-time logging**: all operations are logged in the UI

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/skillhub-bridge.git
cd skillhub-bridge
pip install -r requirements.txt
copy config.example.json config.json   # Edit with your SkillHub server info
python -X utf8 main.py
```

## Requirements

- Python 3.8+
- Windows 10/11
- Access to a running SkillHub server

## License

MIT License © 2026 SkillHub Bridge Contributors
