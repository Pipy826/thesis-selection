# 接口说明

除健康检查和登录外，接口使用 `Authorization: Bearer <token>` 认证。登录成功后返回访问令牌和当前用户信息；前端退出登录时清除本地令牌。

## 认证与公共接口

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | 公开 | 登录并返回访问令牌 |
| GET | `/api/auth/me` | 已登录 | 获取当前用户 |
| GET | `/api/health` | 公开 | 健康检查 |

## 学生端

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/student/topics` | 学生 | 查看当前活动全部已发布题目，专业字段仅供参考 |
| GET | `/api/student/mine` | 学生 | 获取活动、学生、锁定和确认结果 |
| POST | `/api/student/reservations` | 学生 | 临时锁定题目 |
| POST | `/api/student/confirm` | 学生 | 确认已锁定题目 |
| POST | `/api/student/selections/{selection_id}/cancel` | 学生 | 取消本人已确认选题 |

## 管理端

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET / POST | `/api/admin/activities` | 管理员 | 查询或创建活动 |
| PUT | `/api/admin/activities/{activity_id}` | 管理员 | 更新活动配置 |
| POST | `/api/admin/activities/{activity_id}/publish` | 管理员 | 发布活动 |
| POST | `/api/admin/activities/{activity_id}/pause` | 管理员 | 暂停活动并释放锁定 |
| POST | `/api/admin/activities/{activity_id}/resume` | 管理员 | 恢复活动 |
| POST | `/api/admin/activities/{activity_id}/end` | 管理员 | 结束活动并释放锁定 |
| GET / POST | `/api/admin/topics` | 管理员 | 查询或创建题目 |
| PUT / DELETE | `/api/admin/topics/{topic_id}` | 管理员 | 更新或删除题目 |
| POST | `/api/admin/activities/{activity_id}/topics/import` | 管理员 | 导入题目工作簿 |
| DELETE | `/api/admin/activities/{activity_id}/topics` | 管理员 | 删除活动下未占用题目 |
| GET | `/api/admin/activities/{activity_id}/progress` | 管理员 | 获取题目与容量汇总 |
| GET | `/api/admin/activities/{activity_id}/history` | 管理员 | 获取活动操作历史 |
| GET | `/api/admin/reservations` | 管理员 | 查询临时锁定 |
| POST | `/api/admin/reservations/{reservation_id}/release` | 管理员 | 释放临时锁定 |
| GET | `/api/admin/students/progress` | 管理员 | 查询学生选题进度 |
| GET | `/api/admin/selections` | 管理员 | 查询确认选题结果 |
| POST | `/api/admin/selections/{selection_id}/cancel` | 管理员 | 取消确认选题 |

请求和响应结构以 FastAPI 自动生成的 Swagger 文档为准。
