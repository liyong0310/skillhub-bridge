# 将 GitHub Skill 发布到私有 SkillHub 完整操作指南

> **目标**：把 `https://github.com/ConardLi/garden-skills` 中的
> `web-video-presentation` 发布到阿里云 SkillHub（`http://47.100.15.167:8090`）

---

## 一、背景概念

| 系统 | 说明 |
|------|------|
| **garden-skills**（GitHub） | AI Agent Skill 集合，格式为 `SKILL.md`，供 Claude Code / Cursor 使用 |
| **SkillHub**（私有） | 私有 Skill 注册中心，用于团队内部发布、搜索、下载 Skill 包 |

两者格式兼容：SkillHub 要求根目录有 `SKILL.md`，garden-skills 正好满足此要求。

---

## 二、环境信息

| 参数 | 值 |
|------|----|
| SkillHub 地址 | `http://47.100.15.167:8090` |
| 后端 API 基础路径 | `http://47.100.15.167:8090/api/v1/` |
| 管理员用户名 | `admin` |
| 管理员密码 | `Admin@2026` |
| Skill zip URL | `https://github.com/ConardLi/garden-skills/releases/download/web-video-presentation-v1.2.1/web-video-presentation-1.2.1.zip` |

---

## 三、认证机制

SkillHub 使用 **Cookie 会话认证**，非 Bearer Token。

登录后服务器下发两个 Cookie：
- `SESSION`：会话令牌（HTTP-only，自动携带）
- `XSRF-TOKEN`：CSRF 令牌（需手动提取，在 POST 请求 Header 中以 `X-XSRF-TOKEN` 传回）

---

## 四、Skill 包格式要求

| 要求 | 说明 |
|------|------|
| 必须文件 | 根目录必须有 `SKILL.md`（含 `name` + `description` 的 YAML front matter） |
| 上传方式 | `multipart/form-data`，**逐文件上传，不能直接传 zip** |
| 允许扩展名 | `.md .txt .json .yaml .yml .js .ts .py .sh .png .jpg .svg` 等 |
| 元数据字段 | 表单字段 `payload`（JSON），包含 `name`、`namespace`、`slug`、`version`、`description` |
| 文件字段名 | `files`（可重复多次，每次一个文件） |
| API 端点 | `POST /api/v1/skills` |

---

## 五、完整操作步骤

### 步骤 1：在 Windows 本地下载 zip

> 服务器访问 GitHub SSL 失败，故在本地下载

```python
import urllib.request

SKILL_ZIP_URL = (
    "https://github.com/ConardLi/garden-skills/releases/download/"
    "web-video-presentation-v1.2.1/web-video-presentation-1.2.1.zip"
)
LOCAL_ZIP = r"E:\openclaw_Soft\PengLaiBoat\web-video-presentation.zip"

urllib.request.urlretrieve(SKILL_ZIP_URL, LOCAL_ZIP)
# 下载结果：~168KB，136 个文件
```

---

### 步骤 2：解压并筛选合法文件

```python
import zipfile, os

ALLOWED_EXT = {'.md','.txt','.json','.yaml','.yml',
               '.js','.cjs','.mjs','.ts','.py','.sh',
               '.png','.jpg','.jpeg','.svg','.gif'}

all_files = {}  # {相对路径: bytes}

with zipfile.ZipFile(LOCAL_ZIP, 'r') as zf:
    for name in zf.namelist():
        if name.endswith('/'):
            continue
        parts = name.split('/', 1)
        if len(parts) < 2:
            continue
        # 关键：去掉顶层目录前缀，使 SKILL.md 位于根目录
        rel_path = parts[1]
        ext = os.path.splitext(rel_path)[1].lower()
        if ext not in ALLOWED_EXT:
            continue
        all_files[rel_path] = zf.read(name)

# 结果：52 个合法文件，SKILL.md 在根目录
```

**关键说明**：
- `parts[1]` 去掉 `web-video-presentation/` 前缀，确保 `SKILL.md` 在根目录
- 不在白名单的扩展名（如 `.tsx`、`.css`、`.zip`）会被 SkillHub 拒绝

---

### 步骤 3：登录获取 Cookie

```python
import http.cookiejar, urllib.request, json

BASE_URL = "http://47.100.15.167:8090"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(cj)
)

req = urllib.request.Request(
    f"{BASE_URL}/api/v1/auth/local/login",
    data=json.dumps({
        "username": "admin",       # 用户名（非邮箱）
        "password": "Admin@2026"   # 密码
    }).encode(),
    headers={"Content-Type": "application/json"}
)
resp = opener.open(req, timeout=10)
# code=0 表示成功

# 提取 XSRF-TOKEN
xsrf_token = next(
    (c.value for c in cj if c.name == "XSRF-TOKEN"), ""
)
```

**说明**：
- 登录接口返回用户信息（`userId/displayName/email/platformRoles`），无 accessToken
- `XSRF-TOKEN` 必须从 Cookie 中提取，POST 请求时在 Header 加 `X-XSRF-TOKEN: <值>`

---

### 步骤 4：构造 multipart 请求体

```python
boundary = "SkillHubBoundary2026"
B = f"--{boundary}".encode()

parts = []

# ── part 1: payload 元数据 ──
payload = json.dumps({
    "name":        "web-video-presentation",  # Skill 唯一名称
    "namespace":   "admin",                   # 命名空间（当前用户名）
    "slug":        "web-video-presentation",  # URL 标识（同 name）
    "version":     "1.2.1",                   # 版本号
    "description": "把文章做成视频演示网页，23种主题，可选TTS音频"
}, ensure_ascii=False)

parts += [B,
    b'Content-Disposition: form-data; name="payload"',
    b'Content-Type: application/json; charset=utf-8',
    b'', payload.encode('utf-8')]

# ── part 2~N: 每个文件 ──
ct_map = {
    '.md':'text/markdown', '.json':'application/json',
    '.ts':'text/typescript', '.js':'text/javascript',
    '.sh':'text/x-sh', '.png':'image/png', '.svg':'image/svg+xml'
}

for rel_path, data in all_files.items():
    ext = os.path.splitext(rel_path)[1].lower()
    ct = ct_map.get(ext, 'application/octet-stream')
    parts += [b'', B,
        f'Content-Disposition: form-data; name="files"; filename="{rel_path}"'
        .encode('utf-8'),
        f'Content-Type: {ct}'.encode(),
        b'', data]

parts += [b'', B + b'--']
multipart_body = b'\r\n'.join(parts)
```

**关键参数**：
- `name="payload"`：固定字段名，SkillHub 读取元数据
- `name="files"`：固定字段名，每个文件重复一次
- `filename="{rel_path}"`：**文件在 Skill 包内的相对路径**（含子目录），用于重建目录结构

---

### 步骤 5：发送发布请求

```python
req = urllib.request.Request(
    f"{BASE_URL}/api/v1/skills",
    data=multipart_body,
    headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "X-XSRF-TOKEN": xsrf_token,  # 必须与 Cookie 中的值一致
    },
    method="POST"
)

resp = opener.open(req, timeout=60)  # opener 自动携带 SESSION Cookie
result = json.loads(resp.read())
```

**成功响应**：
```json
{ "ok": true, "skillId": "1", "versionId": "1" }
```

---

## 六、发布结果

| 项目 | 值 |
|------|----|
| Skill 名称 | `web-video-presentation` |
| 命名空间 | `@global` |
| 平台版本号 | `v20260524.135647` |
| SkillId | `1` |
| 状态 | ✅ 正常，可搜索 |
| 验证地址 | `http://47.100.15.167:8090/` → 搜索页 → 找到 1 个技能 |

---

## 七、踩坑记录

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 登录返回无 accessToken | SkillHub 用 Cookie 认证 | 用 CookieJar 保存 SESSION+XSRF |
| POST 返回 403 | 未带 X-XSRF-TOKEN | 从 Cookie 提取后加入 Header |
| 上传返回 `Disallowed file extension: .zip` | 不能直接传 zip | 解压后逐文件上传 |
| 上传返回 `Missing SKILL.md at root` | 文件路径带顶层目录 | 解压时去掉 `web-video-presentation/` 前缀 |
| 服务器下载 GitHub zip 失败 | 阿里云 SSL 连接异常 | 在 Windows 下载后传服务器 |
| 登录返回 429 | 密码错误次数过多 | 等待 8 分钟冷却期 |

---

## 八、复用脚本

完整脚本：`E:\openclaw_Soft\PengLaiBoat\run_upload_skill5.py`

**发布其他 Skill 时只需修改以下三处**：

```python
SKILL_ZIP_URL = "https://github.com/.../releases/download/.../xxx.zip"
LOCAL_ZIP     = r"E:\...\xxx.zip"
payload = json.dumps({
    "name": "your-skill-name",
    "namespace": "admin",
    "slug": "your-skill-name",
    "version": "x.y.z",
    "description": "技能描述"
}, ensure_ascii=False)
```

运行命令：
```
python -X utf8 E:\openclaw_Soft\PengLaiBoat\run_upload_skill5.py
```

---

*生成时间：2026-05-24 | SkillHub 实例：47.100.15.167:8090*
