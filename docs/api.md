# 接口说明

所有业务接口默认要求登录，认证方式为 HttpOnly Cookie `thesis_session`，也支持 `Authorization: Bearer <token>`。

## 认证

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | 公开 | 登录并创建会话 |
| GET | `/api/auth/me` | 已登录 | 获取当前用户 |
| POST | `/api/auth/logout` | 已登录 | 注销会话 |

## 公共

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/health` | 公开 | 健康检查 |
| GET | `/api/app-data` | 已登录 | 返回页面、批次、题目和管理数据 |

## 学生端

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/student/reserve` | 学生 | 创建临时占位 |
| POST | `/api/student/confirm` | 学生 | 确认选题 |
| POST | `/api/student/release` | 学生 | 释放有效选题 |
| POST | `/api/student/cancel-reservation` | 学生 | 取消临时占位 |

## 管理端

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/admin/review/{selection_id}/approve` | 管理员 | 通过自拟题复核 |
| POST | `/api/admin/review/{selection_id}/reject` | 管理员 | 退回自拟题 |
| POST | `/api/admin/results/lock` | 管理员 | 锁定最终结果 |
| POST/PUT | `/api/admin/batches` | 管理员 | 创建或编辑批次 |
| POST/PUT | `/api/admin/topics` | 管理员 | 创建或编辑题目 |
| PUT | `/api/admin/directions/{direction_id}/mappings` | 管理员 | 保存专业映射 |
| POST | `/api/admin/sync/{sync_no}/retry` | 管理员 | 重试父平台同步 |

完整请求和响应结构以 FastAPI 自动生成的 Swagger 文档为准。
