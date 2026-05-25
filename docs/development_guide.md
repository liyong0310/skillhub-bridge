# SkillHub Bridge 开发创建书

> **版本**：v1.0.0  
> **日期**：2026-05-25  
> **作者**：SkillHub Bridge 开发团队  

---

## 📋 目录

1. [项目背景与目标](#1-项目背景与目标)
2. [系统架构设计](#2-系统架构设计)
3. [开发环境搭建](#3-开发环境搭建)
4. [核心模块开发](#4-核心模块开发)
5. [用户界面开发](#5-用户界面开发)
6. [关键问题与解决方案](#6-关键问题与解决方案)
7. [测试说明](#7-测试说明)
8. [部署与发布](#8-部署与发布)
9. [二次开发指南](#9-二次开发指南)

---

## 1. 项目背景与目标

### 1.1 背景

**SkillHub** 是一个部署在阿里云服务器（`http://47.100.15.167:8090`）上的私有 AI Skill 注册中心。它支持：
- 团队内部 Skill 发布与版本管理
- 通过 REST API 供 AI Agent 客户端调用

**问题**：GitHub 上有大量优质的 AI Agent Skill 仓库（如 `garden-skills`、`fireworks-tech-graph` 等），但将这些公开 Skill 发布到私有 SkillHub 需要：
1. 下载 GitHub ZIP
2. 手动解压并过滤文件
3. 构造复杂的 multipart/form-data 请求
4. 处理认证（Cookie + XSRF-TOKEN）

这个过程繁琐且容易出错，需要一个自动化工具。

### 1.2 目标

开发 **SkillHub Bridge** 桌面应用，实现：
1. **上行发布**：从多种来源（GitHub/本地）将 Skill 发布到 SkillHub
2. **下行获取**：从 SkillHub 搜索、浏览、下载 Skill 到本地
3. **国内网络兼容**：自动处理 GitHub 连接问题

---

## 2. 系统架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────┐
│              SkillHub Bridge GUI             │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  │
│  │ 上行发布  │  │ 下行获取  │  │   设置    │  │
│  │UploadPanel│  │Download  │  │ Settings  │  │
│  └────┬─────┘  └────┬─────┘  └─────┬─────┘  │
│       │              │               │        │
│  ┌────▼──────────────▼───────────────▼─────┐  │
│  │              App（主窗口）               │  │
│  └────────────────────┬────────────────────┘  │
└───────────────────────┼─────────────────────┘
                        │
         ┌──────────────┴──────────────┐
         │          Core Layer          │
         │  ┌──────────────────────┐   │
         │  │   GitHubClient       │   │  ← 下载 Skill
         │  │   SkillHubClient     │   │  ← 发布/下载 Skill
         │  │   SkillParser        │   │  ← 解析 SKILL.md
         │  │   ZipHandler         │   │  ← 处理 ZIP 文件
         │  │   ConfigManager      │   │  ← 管理配置
         │  └──────────────────────┘   │
         └─────────────────────────────┘
                        │
         ┌──────────────┴──────────────┐
         │        外部服务             │
         │  GitHub API / 镜像站        │
         │  SkillHub REST API          │
         └─────────────────────────────┘
```

### 2.2 数据流

**上行发布流程：**
```
用户输入 URL/文件
    ↓
GitHubClient.fetch_from_repo() / ZipHandler.extract()
    ↓ {rel_path: bytes} 文件字典
SkillParser.parse_skill_md() 
    ↓ 元数据（名称/版本/描述）
UI 显示解析结果，用户确认
    ↓
SkillHubClient.login()
SkillHubClient.publish_skill()
    ↓ multipart/form-data POST
SkillHub Server → 返回 {ok: true, skillId, versionId}
```

**下行获取流程：**
```
SkillHubClient.list_skills() / search_skills()
    ↓ Skill 列表
UI 列表显示，用户选择
    ↓
SkillHubClient.download_skill_zip()
    ↓ ZIP bytes
ZipHandler.save_to_dir()
    ↓
本地目录
```

---

## 3. 开发环境搭建

### 3.1 环境要求

| 工具 | 版本 | 用途 |
|------|------|------|
| Python | 3.8+ | 运行环境 |
| pip | 最新版 | 包管理 |
| Git | 最新版 | 版本控制 |
| Windows | 10/11 | 目标平台 |

### 3.2 初始化项目

```bash
# 1. 克隆或创建项目目录
mkdir skillhub_soft && cd skillhub_soft

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 3. 安装依赖
pip install customtkinter>=5.2.2 PyYAML>=6.0 Pillow>=10.0

# 4. 创建目录结构
mkdir core ui docs
```

### 3.3 项目文件结构初始化

```bash
# 创建入口文件
echo. > main.py
echo. > core\__init__.py
echo. > ui\__init__.py
```

---

## 4. 核心模块开发

### 4.1 ConfigManager（配置管理）

**文件：** `core/config_manager.py`

**职责：** 读写 `config.json` 配置文件。

**关键实现：**
```python
class ConfigManager:
    _DEFAULT_PATH = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    
    def load(self) -> dict:
        """加载配置，文件不存在时返回空字典"""
        try:
            with open(self._path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
    
    def save(self, data: dict):
        """保存配置到文件"""
        with open(self._path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
```

**设计决策：**
- 使用 JSON 格式（人类可读，方便直接编辑）
- 不使用环境变量（桌面应用场景下 JSON 更直观）
- 配置文件加入 `.gitignore`（含密码等敏感信息）

---

### 4.2 SkillHubClient（SkillHub API 客户端）

**文件：** `core/skillhub_client.py`

**职责：** 与私有 SkillHub 服务器通信。

#### 4.2.1 认证机制

SkillHub 使用 **Cookie 会话认证**（非 Bearer Token）：

```
POST /api/v1/auth/local/login
Body: {"username": "admin", "password": "xxx"}
↓
服务器设置两个 Cookie：
- SESSION: 会话令牌（HTTP-only，urllib 自动携带）
- XSRF-TOKEN: CSRF 防护令牌（需手动提取，每次 POST 放入 Header）
```

**关键代码：**
```python
def login(self, username: str, password: str) -> dict:
    req = urllib.request.Request(
        f"{self.base_url}/api/v1/auth/local/login",
        data=json.dumps({"username": username, "password": password}).encode(),
        headers={"Content-Type": "application/json"}
    )
    resp = self._opener.open(req, timeout=10)
    # 从 Cookie Jar 提取 XSRF-TOKEN
    self._xsrf_token = next(
        (c.value for c in self._cj if c.name == "XSRF-TOKEN"), ""
    )
```

**坑点记录：**
- SkillHub 登录 **不返回** accessToken，必须用 Cookie 认证
- 所有 POST 请求都需要在 Header 中加 `X-XSRF-TOKEN`，否则返回 403

#### 4.2.2 发布 Skill

SkillHub 要求 `multipart/form-data` 上传（不能直接传 ZIP）：

```
POST /api/v1/skills
Content-Type: multipart/form-data; boundary=BOUNDARY

--BOUNDARY
Content-Disposition: form-data; name="payload"
Content-Type: application/json

{"name": "skill-name", "namespace": "admin", "slug": "skill-name", 
 "version": "1.0.0", "description": "..."}

--BOUNDARY
Content-Disposition: form-data; name="files"; filename="SKILL.md"
Content-Type: text/markdown

---
name: skill-name
description: ...
---
# Skill Content

--BOUNDARY--
```

**文件过滤规则（白名单）：**
```python
ALLOWED_EXT = {
    '.md', '.txt', '.json', '.yaml', '.yml',
    '.js', '.cjs', '.mjs', '.ts', '.py', '.sh',
    '.png', '.jpg', '.jpeg', '.svg', '.gif',
}
```
> ⚠️ 注意：`.gitignore`、`.npmignore`、`LICENSE`（无扩展名）等都不在白名单内，服务器会返回 400 拒绝

**SKILL.md 预处理：**
发布前自动检查并补充缺失的 `version` 字段：
```python
if "version:" not in frontmatter:
    frontmatter += f"\nversion: {version}\n"
```

#### 4.2.3 下载 Skill

```
GET /api/v1/skills/global/{slug}/download
↓ 返回 ZIP 字节流
```

注意命名空间：列表接口返回的 `namespace` 字段可能是 `admin`，但下载接口必须用 `global` 作为命名空间路径参数。

---

### 4.3 GitHubClient（GitHub 下载客户端）

**文件：** `core/github_client.py`

**职责：** 从 GitHub 仓库/Release 下载文件。

#### 4.3.1 URL 解析

支持多种格式：
```python
# 完整 URL
"https://github.com/owner/repo"
"https://github.com/owner/repo/tree/branch/subdir"

# 简短格式
"owner/repo"
"owner/repo@branch"
"github:owner/repo@branch"
```

#### 4.3.2 国内网络问题解决方案

GitHub 在中国大陆可能无法直连，采用多层回退策略：

```python
MIRRORS = [
    "",                            # 直连（优先，走系统代理/VPN）
    "https://ghproxy.com/",        # 镜像 1（国内可直达）
    "https://mirror.ghproxy.com/", # 镜像 2（国内可直达）
]

COMMON_PROXY_PORTS = [7897, 7890, 7891, 1080, 8080, 10809]
```

**回退顺序：**
1. 直连（使用系统代理或用户配置的代理）
2. ghproxy.com 镜像（强制绕过系统代理，因镜像站国内直达）
3. mirror.ghproxy.com 镜像（同上）
4. 自动探测本地代理端口（7897, 7890, 7891, 1080...）

**关键坑：** 镜像站必须 `bypass_proxy=True`（不能走系统代理），否则流量被路由到已停止的 Shadowsocks 实例而超时。

#### 4.3.3 ZIP 下载

```python
# 仓库 ZIP 地址格式
f"https://github.com/{owner}/{repo}/archive/HEAD.zip"

# 提取后去掉顶层目录前缀，使 SKILL.md 位于根目录
parts = name.split('/', 1)
rel_path = parts[1]  # 去掉 "repo-HEAD/" 前缀
```

---

### 4.4 SkillParser（SKILL.md 解析器）

**文件：** `core/skill_parser.py`

**职责：** 解析 SKILL.md 文件，提取元数据。

**SKILL.md 格式：**
```yaml
---
name: skill-name
description: >-
  Multi-line description...
version: 1.0.0      # 可选，某些仓库可能没有
---

# Skill Title

Skill documentation...
```

**解析逻辑：**
```python
def parse_skill_md(content: bytes) -> dict:
    text = content.decode('utf-8', errors='replace').lstrip('\ufeff')
    
    if not text.startswith('---'):
        return {"name": "", "version": "1.0.0", "description": ""}
    
    end = text.find('---', 3)
    frontmatter = text[3:end]
    
    data = yaml.safe_load(frontmatter)
    return {
        "name":        data.get("name", ""),
        "version":     data.get("version", "1.0.0"),  # 默认 1.0.0
        "description": data.get("description", ""),
    }
```

---

## 5. 用户界面开发

### 5.1 主窗口（app.py）

使用 `customtkinter` 构建现代风格界面：

```python
import customtkinter as ctk

ctk.set_appearance_mode("dark")    # 深色主题
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SkillHub Bridge v1.0.0")
        self.geometry("1100x700")
        
        # 顶部 Tab 栏
        self._tab_view = ctk.CTkTabview(self)
        self._upload_panel = UploadPanel(...)
        self._download_panel = DownloadPanel(...)
        self._settings_panel = SettingsPanel(...)
```

### 5.2 上行发布面板（upload_panel.py）

**布局设计：**
```
┌─────────────────────────────────────────────┐
│ 来源类型 Radio Buttons                        │
├─────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────┐ │
│ │  CTkScrollableFrame（可滚动区域）        │ │
│ │  - URL/文件选择输入区                   │ │
│ │  - 解析结果表单                         │ │
│ │    (名称/Slug/版本/命名空间/描述)        │ │
│ └─────────────────────────────────────────┘ │
│ ProgressBar（固定不滚动）                    │
│ [重置按钮]  [🚀 发布到 SkillHub]（固定底部） │
└─────────────────────────────────────────────┘
```

> ⚠️ 关键设计：使用 `CTkScrollableFrame` 承载表单，将发布/重置按钮**固定在可滚动区域外部**，防止因窗口高度不足导致按钮被遮挡。

**异步操作模式（防止 UI 冻结）：**
```python
def _on_fetch_click(self):
    url = self._url_entry.get()
    self._progress_label.configure(text="处理中...")
    # 在后台线程中执行耗时操作
    threading.Thread(
        target=self._do_load_github_repo,
        args=(url,),
        daemon=True
    ).start()

def _do_load_github_repo(self, url):
    try:
        files = client.fetch_from_repo(url, ...)
        # 用 after() 切回主线程更新 UI
        self.after(0, lambda: self._on_files_loaded(files))
    except Exception as e:
        err_msg = str(e)
        # ⚠️ 必须先存到局部变量，否则 lambda 在 after 执行时 e 已失效
        self.after(0, lambda m=err_msg: self._on_load_error(m))
```

### 5.3 下行获取面板（download_panel.py）

**布局：**
```
┌──────────────────┬─────────────────────────┐
│  搜索框 + 刷新   │  Skill 详情              │
├──────────────────┤  - 名称/版本/描述        │
│  Skill 列表      │  - 文件列表              │
│  (可选中)        │                          │
│                  │  [⬇️ 下载到本地]          │
│  [上一页][下一页] │                          │
└──────────────────┴─────────────────────────┘
```

---

## 6. 关键问题与解决方案

### 问题 1：系统代理导致所有连接超时

**现象：** GitHub 和镜像站都返回 `WinError 10060`（连接超时）。

**根因：** 用户系统代理设置为 `127.0.0.1:1080`（Shadowsocks），但 Shadowsocks 未运行。`urllib.build_opener()` 自动读取系统代理 → 流量走向死代理 → 超时。

**解决方案：**
- **直连 GitHub**：使用用户配置的代理地址（可能是运行中的 Clash/V2Ray）
- **镜像站**：强制 `ProxyHandler({})`（空代理 = 绕过系统代理），因为 ghproxy.com 本身就是国内可达的镜像

```python
def _make_opener(self, proxy: str = "", bypass_proxy: bool = False):
    if bypass_proxy:
        opener = urllib.request.build_opener(ProxyHandler({}))
    elif proxy:
        opener = urllib.request.build_opener(ProxyHandler({"http": proxy, "https": proxy}))
    else:
        opener = urllib.request.build_opener()  # 系统代理
```

---

### 问题 2：发布按钮不可见

**现象：** 上行发布面板内容太多，发布按钮被截在窗口可视区域外。

**解决方案：** 使用 `CTkScrollableFrame` 承载表单，将按钮区域独立在可滚动框架外部并使用 `pack(side=BOTTOM)` 固定在底部。

---

### 问题 3：HTTP 400 - 文件扩展名不允许

**现象：** `Disallowed file extension: .gitignore, .npmignore, LICENSE`

**根因：** GitHub 仓库中的 `.gitignore`、`.npmignore`、`LICENSE` 等文件在 `os.path.splitext()` 后扩展名为空字符串（`''`），不在 SkillHub 白名单内。

**解决方案：** 在 `publish_skill` 发送前过滤：
```python
files = {k: v for k, v in files.items()
         if os.path.splitext(k)[1].lower() in ALLOWED_EXT}
```

---

### 问题 4：HTTP 400 - SKILL.md 缺少 version 字段

**现象：** `Package validation failed: Invalid SKILL.md frontmatter`

**根因：** 某些 GitHub 仓库的 SKILL.md frontmatter 只有 `name` 和 `description`，缺少 `version` 字段。

**解决方案：** 发布前预处理 SKILL.md，自动插入 version：
```python
if "version:" not in frontmatter:
    new_fm = frontmatter.rstrip() + f"\nversion: {version}\n"
    text = "---" + new_fm + rest_of_file
```

---

### 问题 5：lambda 闭包在 tkinter.after() 中失效

**现象：** 后台线程的异常被 `except e:` 捕获，但 `lambda: func(str(e))` 执行时 `e` 已经失效（`NameError` 或 `UnboundLocalError`）。

**解决方案：** 使用默认参数提前捕获变量：
```python
err_msg = str(e)
self.after(0, lambda m=err_msg: self._on_error(m))
# 而不是：self.after(0, lambda: self._on_error(str(e)))
```

---

### 问题 6：SkillHub 命名空间差异

**现象：** Skill 列表 API 返回的 Skill 的 `namespace` 是 `admin`，但下载 API 需要用 `global` 作为路径参数。

**根因：** SkillHub 内部将所有公开 Skill 存储在 `global` 命名空间，列表接口显示的是发布者的用户名，但下载 URL 固定为 `/api/v1/skills/global/{slug}/download`。

**解决方案：** 下载时强制使用 `global` 命名空间：
```python
url = f"{self.base_url}/api/v1/skills/global/{slug}/download"
```

---

## 7. 测试说明

### 7.1 测试环境

| 组件 | 值 |
|------|-----|
| SkillHub 服务器 | `http://47.100.15.167:8090` |
| 管理员账号 | `admin` / `Admin@2026` |
| 测试 Skill（GitHub） | `yizhiyanhua-ai/fireworks-tech-graph` |
| 测试 Skill（Release） | `https://github.com/ConardLi/garden-skills/releases/download/web-video-presentation-v1.2.1/web-video-presentation-1.2.1.zip` |

### 7.2 启动测试

```bash
# 1. 激活虚拟环境
venv\Scripts\activate

# 2. 启动程序
python -X utf8 main.py
```

或直接双击 `启动SkillHubBridge.bat`。

### 7.3 连接测试

1. 启动后，窗口右上角应显示「🟢 已连接 用户名」
2. 如果显示红色「连接失败」，检查：
   - `config.json` 中的 `skillhub_url` 是否正确
   - 网络是否能访问该 IP 和端口
   - 用户名密码是否正确

### 7.4 上行发布测试

**测试用例 1：从 GitHub 仓库发布**
1. 点「📤 上行发布」
2. 选「📂 GitHub 仓库」
3. 输入 `yizhiyanhua-ai/fireworks-tech-graph`
4. 点「获取」
5. 等待日志显示「解析成功：fireworks-tech-graph v1.0.0，48 个文件」
6. 点「🚀 发布到 SkillHub」
7. 预期：日志显示「发布成功！skillId=X」

**测试用例 2：从本地文件夹发布**
1. 找一个包含 `SKILL.md` 的本地目录
2. 选「📁 本地文件夹」
3. 点「选择文件夹」选择该目录
4. 确认解析结果后点发布
5. 预期：发布成功

**测试用例 3：网络错误处理**
1. 在「⚙️ 设置」中填入错误的 GitHub 代理（如 `http://127.0.0.1:9999`）
2. 尝试从 GitHub 获取
3. 预期：日志显示详细错误信息，提示检查代理设置

### 7.5 下行获取测试

**测试用例 1：浏览 Skill 列表**
1. 点「📥 下行获取」
2. 点「🔄 刷新列表」
3. 预期：列出服务器上所有 Skill

**测试用例 2：搜索 Skill**
1. 在搜索框输入关键词（如 `fireworks`）
2. 点搜索图标或回车
3. 预期：显示匹配的 Skill

**测试用例 3：下载 Skill**
1. 在列表中选择一个 Skill
2. 点「⬇️ 下载到本地」
3. 选择保存目录
4. 预期：下载成功，本地目录中出现 Skill 文件

### 7.6 API 直接测试（命令行验证）

如需直接验证 SkillHub API 是否正常：

```python
# 运行调试脚本（需先创建）
python -X utf8 debug_publish.py
```

调试脚本可测试：
- 登录并获取 XSRF-TOKEN
- 查询 Skill 列表
- 发布最小化测试 Skill

---

## 8. 部署与发布

### 8.1 推送到 GitHub

```bash
# 进入项目目录
cd D:\skillhub_soft

# 初始化 Git 仓库
git init

# 添加所有文件（.gitignore 会自动排除 config.json 等敏感文件）
git add .

# 首次提交
git commit -m "feat: initial release of SkillHub Bridge v1.0.0"

# 添加远程仓库（替换为您的仓库地址）
git remote add origin https://github.com/YOUR_USERNAME/skillhub-bridge.git

# 推送
git branch -M main
git push -u origin main
```

> ⚠️ **安全提醒**：推送前确认 `config.json` 未被追踪（`.gitignore` 已配置）。  
> 运行 `git status` 确认没有 `config.json` 出现在待提交列表中。

### 8.2 打包为可执行文件（可选）

使用 PyInstaller 打包为 Windows .exe：

```bash
pip install pyinstaller

pyinstaller --onefile --windowed --name "SkillHub Bridge" \
    --add-data "ui;ui" \
    --add-data "core;core" \
    main.py
```

生成文件在 `dist/SkillHub Bridge.exe`，可独立运行（无需安装 Python）。

---

## 9. 二次开发指南

### 9.1 添加新的来源类型

在 `ui/upload_panel.py` 的 `_setup_source_section()` 中添加新的 Radio Button，并在 `_on_source_change()` 中处理新来源。

### 9.2 连接到不同的 SkillHub 实例

修改 `config.json` 中的 `skillhub_url` 即可。如果 API 格式有差异，修改 `core/skillhub_client.py` 中的对应方法。

### 9.3 添加 SSH 远程部署功能

计划使用 `paramiko` 实现 SSH 连接并将 Skill 部署到 OpenClaw：

```bash
pip install paramiko
```

```python
# 在 core/ 中添加 ssh_client.py
import paramiko

class SSHClient:
    def deploy_skill(self, host, user, key_path, skill_dir):
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(host, username=user, key_filename=key_path)
        # 上传并安装 Skill
        ...
```

### 9.4 添加批量发布功能

在 `upload_panel.py` 中添加「批量模式」，读取包含多个 Skill 的目录，逐一发布：

```python
def batch_publish(self, base_dir):
    for skill_dir in Path(base_dir).iterdir():
        if (skill_dir / 'SKILL.md').exists():
            self._publish_single_skill(skill_dir)
```

### 9.5 扩展支持的 Skill 格式

如果需要支持除 `SKILL.md` 之外的其他格式（如 `package.json` 中的元数据），修改 `core/skill_parser.py`：

```python
def parse_skill_from_package_json(content: bytes) -> dict:
    data = json.loads(content)
    return {
        "name": data.get("name", ""),
        "version": data.get("version", "1.0.0"),
        "description": data.get("description", ""),
    }
```

---

## 附录 A：SkillHub API 速查

| 接口 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 登录 | POST | `/api/v1/auth/local/login` | Body: `{username, password}` |
| 退出 | POST | `/api/v1/auth/logout` | 清除 Session |
| 列出 Skill | GET | `/api/v1/skills?limit=20&cursor=xxx` | 分页列表 |
| 搜索 Skill | GET | `/api/v1/skills?search=keyword&limit=20` | 关键词搜索 |
| 获取 Skill 详情 | GET | `/api/v1/skills/{namespace}/{slug}` | 单个 Skill |
| 发布 Skill | POST | `/api/v1/skills` | `multipart/form-data` |
| 下载 Skill | GET | `/api/v1/skills/global/{slug}/download` | 返回 ZIP |

## 附录 B：常见错误排查

| 错误 | 可能原因 | 解决方案 |
|------|---------|---------|
| `WinError 10060` 超时 | 系统代理未运行 | 在设置中填写正确的代理地址 |
| `HTTP 403` | 未携带 XSRF-TOKEN | 检查登录状态，重新登录 |
| `HTTP 400 Disallowed file extension` | 上传了不支持的文件 | 检查 `ALLOWED_EXT` 白名单 |
| `HTTP 400 Missing SKILL.md` | 文件路径带顶层目录 | 确保解压时去掉顶层目录前缀 |
| `HTTP 400 missing --- marker` | SKILL.md 无 frontmatter | 程序自动补充，重试发布 |
| `Remote end closed connection` | GitHub 直连被拒（国内） | 配置 GitHub 代理或等待镜像自动切换 |
| `429 Too Many Requests` | 密码错误次数过多 | 等待 8 分钟冷却后再试 |
