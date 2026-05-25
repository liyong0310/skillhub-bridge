# Changelog

All notable changes to **SkillHub Bridge** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-05-25

### 🎉 首次发布 (Initial Release)

#### 新增功能 (Added)

**上行发布（Upload）**
- 支持从 GitHub 仓库 URL（`owner/repo`）直接下载并发布 Skill
- 支持从 GitHub Release ZIP 链接下载并发布
- 支持从本地 ZIP 文件发布
- 支持从本地文件夹发布
- 自动解析 `SKILL.md` frontmatter，提取名称、版本、描述
- 自动过滤服务器不支持的文件扩展名（`.gitignore`、`.npmignore`、`LICENSE` 等）
- 自动为缺失 `version` 字段的 SKILL.md 补充版本号
- 发布进度条实时显示
- 实时操作日志面板

**下行获取（Download）**
- 浏览 SkillHub 上所有已发布的 Skill
- 关键词搜索 Skill
- 分页浏览（每页 20 条）
- 查看 Skill 详情（名称、版本、描述、文件列表）
- 一键下载 Skill 到本地目录
- 下载进度实时显示

**连接管理（Settings）**
- SkillHub 服务器地址、用户名、密码配置
- 自动登录（启动时读取已保存配置）
- GitHub Personal Access Token 配置
- GitHub HTTP 代理配置
- 配置持久化（保存到 `config.json`）

**国内网络优化（China Network）**
- 直连 GitHub 失败时自动切换 `ghproxy.com` 镜像
- 再次失败时切换 `mirror.ghproxy.com` 镜像
- 所有镜像失败时自动探测本地代理端口（7897/7890/7891/1080/8080/10809）
- 镜像站强制绕过系统代理（国内可直达，不走 VPN）

**UI/UX**
- 基于 `customtkinter` 的现代深色主题界面
- 三 Tab 布局（上行发布 / 下行获取 / 设置）
- 发布面板使用可滚动表单，底部固定发布/重置按钮（防止被遮挡）
- HTTP 错误体捕获，显示服务器返回的详细错误信息

#### 修复 (Fixed)

- 修复系统代理（如 Shadowsocks 127.0.0.1:1080）未启动时导致的 `WinError 10060` 超时问题
- 修复 lambda 闭包在 `tkinter.after()` 回调中异常变量失效的问题
- 修复下载 URL 中命名空间错误（应为 `global` 而非 `admin`）
- 修复 SkillHub 多命名空间下 Skill 分类显示错误的问题
- 修复发布面板因窗口高度不足导致发布按钮不可见的问题

#### 技术栈 (Tech Stack)

- Python 3.8+
- customtkinter >= 5.2.2（GUI 框架）
- urllib（标准库，HTTP 客户端）
- zipfile（标准库，ZIP 处理）
- PyYAML >= 6.0（SKILL.md 解析）
- Pillow >= 10.0（图像处理）

---

## [Unreleased]

### 计划功能 (Planned)

- [ ] SSH 远程部署（将 Skill 部署到 OpenClaw 云端环境）
- [ ] Skill 版本更新（覆盖已有版本）
- [ ] 批量发布（一次发布多个 Skill）
- [ ] 下载历史记录
- [ ] Skill 预览（在 UI 中渲染 SKILL.md 内容）
- [ ] 打包为 Windows 可执行文件（.exe，免安装 Python）
- [ ] macOS / Linux 适配

---

*For older versions, see [git log](https://github.com/YOUR_USERNAME/skillhub-bridge/commits/main).*
