# 实施边界

## 当前实现

- 后端使用 FastAPI、SQLAlchemy 2.x 和 SQLite；可通过 `DATABASE_URL` 切换到 MySQL。
- 前端使用 Vue 2、Vite 和 Element UI。
- 教师不是登录角色，指导教师信息作为题目字段维护。
- 当前保留本地演示账号；后续接入大平台时替换认证和用户来源。

## 当前流程

1. 管理员配置活动并发布题目。
2. 学生在开放时间内浏览全部已发布题目；专业标签仅作为选题参考。
3. 学生临时锁定题目，锁定超时自动释放名额。
4. 学生确认锁定后形成正式选题结果。
5. 学生或管理员可取消已确认选题并释放名额。
6. 管理员查看进度、锁定、操作历史和导出结果。

## 数据范围

当前主要实体为 `selection_activity`、`thesis_topic`、`student`、`user_account`、`topic_reservation`、`thesis_selection` 和 `operation_log`。

## 后续接入

- 大平台认证、用户同步和结果回传协议尚未提供，当前不实现相关接口。
- 生产环境使用 MySQL 时应配置固定 `AUTH_SECRET`，并完成事务与并发压测。
