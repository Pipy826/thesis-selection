# 需求追踪矩阵

| 需求 | 页面 | 接口 | 数据表 | 权限 |
| --- | --- | --- | --- | --- |
| 批次开放与截止 | 学生首页、选题批次 | `/api/app-data`、批次接口 | `batches` | 学生读、管理员写 |
| 专业方向匹配 | 专业方向、专业映射 | `/api/app-data`、映射接口 | `directions` | 学生读、管理员写 |
| 题目浏览与筛选 | 题目列表、题目详情 | `/api/app-data` | `topics` | 学生读 |
| 临时占位 | 临时占位 | `/api/student/reserve` | `reservations` | 学生 |
| 确认选题 | 我的选题 | `/api/student/confirm` | `selections`、`topics` | 学生 |
| 自拟题复核 | 自拟题复核 | 复核接口 | `selections`、`audit_logs` | 管理员 |
| 结果锁定 | 结果管理与导出 | `/api/admin/results/lock` | `batches`、`selections` | 管理员 |
| 异常处理 | 异常处理 | 管理端聚合接口 | `exceptions` | 管理员 |
| 父平台同步 | 父平台同步 | 重试接口 | `sync_records` | 管理员 |
| 审计留痕 | 操作日志 | 各写接口 | `audit_logs` | 管理员 |
