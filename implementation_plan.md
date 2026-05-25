# SkillHub Bridge 工具 — 实现方案

## 目标描述

开发一个 Python 桌面应用，提供图形操作界面，让用户能够：
- **上行**：将 GitHub 仓库或本地压缩文件中的 Skill 部署到私有 SkillHub（47.100.15.167:8090）
- **下行**：从 SkillHub 下载 Skill，部署到本地使用或推送到云端 OpenClaw 实例

---

## 工具整体架构

```
┌──────────────────────────────────────────────────────────┐
│              SkillHub Bridge (Python Desktop App)         │
│                                                          │
│  ┌────────────────────┐    ┌────────────────────────┐   │
│  │   上行模块 UPLOAD   │    │  下行模块 DOWNLOAD     │   │
│  │                    │    │                        │   │
│  │  ① GitHub URL 输入 │    │  ① 浏览 SkillHub 列表  │   │
│  │  ② 本地 ZIP 选择   │    │  ② 选择 Skill 下载     │   │
│  │  ③ 解析 SKILL.md   │    │  ③ 部署到本地目录      │   │
│  │  ④ 格式验证        │    │  ④ 部署到云端 OpenClaw │   │
│  │  ⑤ 发布到 SkillHub │    │                        │   │
│  └────────────────────┘    └────────────────────────┘   │
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │              设置模块 SETTINGS                   │    │
│  │  SkillHub URL | Auth Token | OpenClaw 连接配置   │    │
│  └─────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘
         │                              │
    ┌────┴───┐                    ┌─────┴──────┐
    │ GitHub │                    │  云端       │
    │  API   │                    │  OpenClaw  │
    └────────┘                    └────────────┘
         │                              │
    ┌────┴────────────────────────┐     │
    │   SkillHub 私有注册中心      │─────┘
    │   47.100.15.167:8090        │
    │   /api/v1/skills            │
    └─────────────────────────────┘
```

---

## 技术选型

| 模块 | 技术选择 | 理由 |
|------|---------|------|
| GUI 框架 | **CustomTkinter** | 现代 UI 风格，无需安装额外依赖，跨平台（Win/Mac/Linux） |
| HTTP 客户端 | **requests** | 成熟稳定，支持 multipart 上传 |
| YAML 解析 | **PyYAML** | 解析 SKILL.md frontmatter |
| ZIP 处理 | Python 内置 **zipfile** | 无需额外依赖 |
| GitHub API | **PyGithub** 或直接 requests | 拉取仓库文件 |
| 云端连接 | **paramiko**（SSH）或 HTTP API | 部署到远程 OpenClaw |
| 配置存储 | **json** 本地文件 | 保存用户设置 |
| 打包发行 | **PyInstaller** | 生成单文件可执行程序（.exe/.app） |

---

## 项目目录结构

```
d:\skillhub_soft\
├── main.py                    # 程序入口
├── requirements.txt           # 依赖列表
├── config.json                # 用户配置（运行时生成）
│
├── core/                      # 核心业务逻辑
│   ├── __init__.py
│   ├── skillhub_client.py     # SkillHub API 客户端
│   ├── github_client.py       # GitHub API 客户端
│   ├── skill_parser.py        # SKILL.md 解析与验证
│   ├── zip_handler.py         # ZIP 文件处理
│   └── openclaw_deployer.py   # 云端 OpenClaw 部署
│
├── ui/                        # UI 界面组件
│   ├── __init__.py
│   ├── app.py                 # 主窗口
│   ├── upload_panel.py        # 上行面板
│   ├── download_panel.py      # 下行面板
│   ├── settings_panel.py      # 设置面板
│   ├── skill_card.py          # Skill 卡片组件
│   └── log_panel.py           # 操作日志面板
│
└── assets/                    # 图标等资源
    └── icon.png
```

---

## 功能模块详细设计

### 🔼 上行模块（GitHub / ZIP → SkillHub）

#### 数据来源
```
来源 A：GitHub 仓库
  输入：https://github.com/user/my-skill 或 user/repo@branch
  流程：GitHub API → 下载 SKILL.md 及支持文件 → 打包 → 上传

来源 B：本地 ZIP / 文件夹
  输入：文件选择器（.zip / 目录）
  流程：读取压缩包 → 解析内容 → 验证 → 上传
```

#### 上传流程
```
1. 选择来源（GitHub URL 或 本地 ZIP）
2. 解析 SKILL.md frontmatter（name/description/version）
3. 格式验证（必须有 SKILL.md，文件大小 ≤50MB，只含文本文件）
4. 填写/确认元数据（名称、版本、Slug、Changelog）
5. 预览（dry-run 模式）
6. 确认后调用 POST /api/v1/skills 发布
7. 显示发布结果（版本记录 URL）
```

#### 关键 API
```python
# 发布 Skill（参考 clawhub CLI 的实现）
POST /api/v1/skills
Content-Type: multipart/form-data
Headers: Authorization: Bearer <token>

Body:
  slug: "my-skill"
  version: "1.0.0"
  changelog: "Initial release"
  file: <zip bytes>
```

---

### 🔽 下行模块（SkillHub → 本地 / 云端 OpenClaw）

#### 下载流程
```
1. 浏览/搜索 SkillHub 上已有的 Skill 列表
2. 选择目标 Skill 和版本
3. 调用 GET /api/v1/skills/<slug> 获取详情
4. 调用 GET /api/v1/download 下载 ZIP
5. 选择部署目标：
   ├── 本地目录：解压到指定文件夹
   └── 云端 OpenClaw：通过 SSH 或 API 推送到远程服务器
6. 写入 .skillhub/origin.json（追踪来源信息）
```

#### 云端 OpenClaw 部署方式（二选一）

**方式 A：SSH 部署**（适合有服务器访问权限的情况）
```
配置：远程服务器 IP + SSH 端口 + 用户名 + 密钥/密码
操作：SFTP 上传 ZIP → SSH 执行解压命令
```

**方式 B：OpenClaw HTTP API**（适合 OpenClaw 开放了 API 的情况）
```
配置：OpenClaw 服务器地址 + API Token
操作：调用 OpenClaw 的 skills install API
```

---

### ⚙️ 设置模块

```json
{
  "skillhub": {
    "url": "http://47.100.15.167:8090",
    "token": "your-api-token"
  },
  "github": {
    "token": "ghp_..."
  },
  "openclaw_local": {
    "workdir": "C:/Users/user/skills"
  },
  "openclaw_cloud": {
    "type": "ssh",
    "host": "your-server.com",
    "port": 22,
    "user": "ubuntu",
    "key_path": "~/.ssh/id_rsa",
    "remote_workdir": "/home/ubuntu/skills"
  }
}
```

---

## UI 界面设计方案

### 主窗口布局
```
┌──────────────────────────────────────────────────────────┐
│  🏠 SkillHub Bridge    [上传] [下载] [设置]    ⚙ v1.0   │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  [当前激活面板内容 - 占 70% 高度]                         │
│                                                          │
├──────────────────────────────────────────────────────────┤
│  📋 操作日志（实时滚动）                                   │
│  > [2026-05-24 23:05] 正在从 GitHub 下载 my-skill...     │
│  > [2026-05-24 23:05] ✅ 发布成功！版本 1.0.0            │
└──────────────────────────────────────────────────────────┘
```

### 上传面板
```
┌─────────────────────────────────────────────────┐
│  📤 上传 Skill 到 SkillHub                       │
│                                                 │
│  来源类型：○ GitHub 仓库   ○ 本地 ZIP 文件       │
│                                                 │
│  [GitHub 模式]                                  │
│  GitHub URL: [https://github.com/user/repo____] │
│  分支/标签:  [main___________] [获取]           │
│                                                 │
│  [本地 ZIP 模式]                                │
│  文件路径: [________________________] [浏览...]  │
│                                                 │
│  ─────── 解析结果 ───────                       │
│  名称:    my-skill                              │
│  版本:    [1.0.0_______]  ← 可修改              │
│  描述:    A great skill...                      │
│  Slug:    [my-skill_____]  ← 可修改             │
│  Changelog: [________________]                 │
│                                                 │
│  [🔍 预览 Dry-run]    [🚀 发布到 SkillHub]       │
└─────────────────────────────────────────────────┘
```

### 下载面板
```
┌─────────────────────────────────────────────────┐
│  📥 从 SkillHub 下载 Skill                       │
│                                                 │
│  🔍 [搜索 Skill...___________] [搜索]  [刷新]   │
│                                                 │
│  ┌──────────────────────────────────────────┐  │
│  │ 📦 my-skill      v1.0.0    ⭐ 42        │  │
│  │ A great skill for doing things...        │  │
│  │ 来源: github.com/user/repo  [详情] [选择]│  │
│  ├──────────────────────────────────────────┤  │
│  │ 📦 another-skill v2.1.0    ⭐ 18        │  │
│  │ Another useful skill...                  │  │
│  │ 来源: 本地上传                [详情] [选择]│  │
│  └──────────────────────────────────────────┘  │
│                                                 │
│  已选择: my-skill v1.0.0                        │
│                                                 │
│  部署目标：                                      │
│  ○ 本地目录  路径: [C:\skills\_______] [浏览]   │
│  ○ 云端 OpenClaw（SSH: your-server.com）        │
│                                                 │
│  [💾 下载并部署]                                 │
└─────────────────────────────────────────────────┘
```

---

## 开发阶段计划

### Phase 1 — 核心功能（MVP）
- [ ] 项目搭建 + 依赖配置
- [ ] `skillhub_client.py`：GET /api/v1/skills（列表），POST /api/v1/skills（发布），下载 ZIP
- [ ] `skill_parser.py`：解析 SKILL.md YAML frontmatter
- [ ] `zip_handler.py`：本地 ZIP 读取 + 打包
- [ ] `github_client.py`：通过 GitHub API 拉取仓库文件并打包
- [ ] 主窗口 UI + 上传面板（本地 ZIP → SkillHub）

### Phase 2 — 完整上行
- [ ] 上传面板（GitHub → SkillHub）
- [ ] 格式验证 + 错误提示
- [ ] Dry-run 预览模式

### Phase 3 — 下行功能
- [ ] 下载面板 + SkillHub Skill 列表浏览
- [ ] 下载并解压到本地目录
- [ ] origin.json 来源记录写入

### Phase 4 — 云端部署
- [ ] SSH 部署模块（paramiko）
- [ ] 云端 OpenClaw API 部署模块（可选）
- [ ] 设置面板 + 配置持久化

### Phase 5 — 打包发行
- [ ] PyInstaller 打包为单文件 .exe
- [ ] 图标设计
- [ ] 发布测试

---

## 开放问题（需您确认）

> [!IMPORTANT]
> **问题 1：SkillHub 发布 API 参数**
> 
> 发布接口 `POST /api/v1/skills` 的具体参数格式（字段名、multipart 结构）需要确认。您能提供：
> - 后端代码路径，或
> - 登录 SkillHub 后在浏览器开发者工具中抓取发布请求的网络包？

> [!IMPORTANT]
> **问题 2：云端 OpenClaw 部署方式**
>
> 云端 OpenClaw 是您自己管理的服务器吗？部署方式倾向于：
> - A：SSH 直接推送文件（需要服务器 SSH 访问权限）
> - B：通过 OpenClaw 的 HTTP API 安装（需要 OpenClaw 开放了 install API）

> [!NOTE]
> **问题 3：初始版本平台**
>
> 工具主要在 Windows 上使用吗？（CustomTkinter 在 Windows 上效果最佳，也支持 Mac/Linux）

---

## 验证计划

### 自动化测试
- 单元测试：`skill_parser.py` 解析各种 frontmatter 格式
- 单元测试：`zip_handler.py` 打包/解包正确性
- 集成测试：对 `47.100.15.167:8090` 的 API 调用

### 手动验证
1. 从 GitHub 仓库 `openclaw/openclaw` 导入一个示例 Skill
2. 从本地 ZIP 导入自制 Skill
3. 从 SkillHub 下载 Skill 并解压到本地
4. 全流程：GitHub → SkillHub → 本地使用
