# 需求追踪矩阵

| 需求 | 页面 | 接口 | 数据表 | 权限 |
| --- | --- | --- | --- | --- |
| 活动配置与发布 | 管理端选题发布 | `/api/admin/activities`、发布状态接口 | `selection_activity`、`operation_log` | 管理员 |
| 题目维护与导入 | 管理端题目管理 | `/api/admin/topics`、导入接口 | `thesis_topic` | 管理员 |
| 全部题目浏览与建议专业 | 学生选题页 | `/api/student/topics` | `thesis_topic`、`student` | 学生 |
| 临时锁定 | 学生选题页 | `/api/student/reservations` | `topic_reservation`、`thesis_topic` | 学生 |
| 确认与取消选题 | 我的选题、选题结果 | `/api/student/confirm`、取消接口 | `thesis_selection`、`thesis_topic` | 学生、管理员 |
| 学生进度与结果导出 | 管理端学生进度、选题结果 | 进度和结果查询接口 | `student`、`thesis_selection`、`thesis_topic` | 管理员 |
| 操作留痕 | 管理端发布历史 | `/api/admin/activities/{activity_id}/history` | `operation_log` | 管理员 |
