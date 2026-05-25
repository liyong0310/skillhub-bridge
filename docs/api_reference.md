# SkillHub API 接口参考文档

> **适用版本**：SkillHub v1.x  
> **服务器**：`http://47.100.15.167:8090`  
> **认证方式**：Cookie 会话 + XSRF-TOKEN

---

## 认证

### 登录

```
POST /api/v1/auth/local/login
Content-Type: application/json

{"username": "admin", "password": "Admin@2026"}
```

**成功响应（HTTP 200）：**
```json
{
  "code": 0,
  "data": {
    "userId": "1",
    "displayName": "admin",
    "email": "admin@example.com",
    "platformRoles": ["ADMIN"]
  }
}
```

**同时设置 Cookie：**
- `SESSION`：会话令牌（HTTP-only）
- `XSRF-TOKEN`：CSRF 防护令牌

### 退出

```
POST /api/v1/auth/logout
X-XSRF-TOKEN: <token>
```

---

## Skill 管理

### 获取 Skill 列表

```
GET /api/v1/skills?limit=20&cursor=<cursor>
```

| 参数 | 类型 | 说明 |
|------|------|------|
| `limit` | int | 每页数量（默认 20，最大 50） |
| `cursor` | string | 分页游标（首页不传） |
| `search` | string | 关键词搜索 |

**响应：**
```json
{
  "items": [
    {
      "id": "1",
      "slug": "web-video-presentation",
      "displayName": "web-video-presentation",
      "namespace": "admin",
      "description": "...",
      "latestVersion": {
        "version": "20260524.135647",
        "createdAt": "2026-05-24T13:56:47Z"
      }
    }
  ],
  "nextCursor": null
}
```

### 获取 Skill 详情

```
GET /api/v1/skills/{namespace}/{slug}
```

### 发布 Skill

```
POST /api/v1/skills
Content-Type: multipart/form-data; boundary=BOUNDARY
X-XSRF-TOKEN: <token>
```

**multipart body 格式：**
```
--BOUNDARY
Content-Disposition: form-data; name="payload"
Content-Type: application/json; charset=utf-8

{"name":"skill-name","namespace":"admin","slug":"skill-name","version":"1.0.0","description":"..."}

--BOUNDARY
Content-Disposition: form-data; name="files"; filename="SKILL.md"
Content-Type: text/markdown

---
name: skill-name
description: ...
version: 1.0.0
---
# Content...

--BOUNDARY--
```

**成功响应：**
```json
{"ok": true, "skillId": "2", "versionId": "2"}
```

### 下载 Skill

```
GET /api/v1/skills/global/{slug}/download
```

> ⚠️ 注意：路径中命名空间固定为 `global`，不是发布时的用户命名空间。

**响应：** ZIP 字节流（`Content-Type: application/zip`）

---

## 错误码

| HTTP Code | SkillHub Code | 说明 |
|-----------|--------------|------|
| 200 | 0 | 成功 |
| 400 | 400 | 请求参数错误（详见 `msg` 字段） |
| 401 | 401 | 未登录或 Session 过期 |
| 403 | 403 | 无权限（通常是缺少 X-XSRF-TOKEN） |
| 404 | 404 | 资源不存在 |
| 429 | 429 | 请求频率超限（密码错误次数过多，等待 8 分钟） |
| 500 | 500 | 服务器内部错误 |

**错误响应格式：**
```json
{
  "code": 400,
  "msg": "Package validation failed: Disallowed file extension: .gitignore",
  "data": null,
  "timestamp": "2026-05-25T01:59:44Z",
  "requestId": "7edd099a-..."
}
```
