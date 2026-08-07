# 毕业论文选题平台

一个用于毕业论文选题管理的轻量系统。当前版本采用模块化 FastAPI 后端和 Vue 2 + Vite 前端，已接入登录鉴权、管理员活动发布、题目维护与导入、学生锁题确认、进度跟踪、结果导出和选题取消等流程。

## 当前版本功能

### 管理员端

- 登录后管理选题活动，支持保存配置、发布、暂停、恢复和结束活动。
- 维护论文题目，支持新增、编辑、关闭、删除、一键删除未占用题目。
- 通过 Excel/CSV 工作簿导入题目，并可下载前端内置导入模板。
- 查看活动容量汇总、发布历史、学生进度、临时锁定和最终选题结果。
- 可释放学生临时锁定，或取消已确认选题并释放题目名额。
- 支持按年级、专业、区队、指导老师筛选并导出选题结果或未选学生名单。

### 学生端

- 登录后查看当前活动信息、开放状态、倒计时和本人信息。
- 浏览、搜索、筛选论文题目，查看题目详情和剩余名额。
- 活动进行中可临时锁定题目，并在锁定有效期内确认选题。
- 在“我的选题”查看最终结果，也可取消本人已确认选题后重新选择。
- 选题列表和个人页支持移动端样式、分页加载和下拉刷新。

## 技术栈

- 后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Pydantic 2.x
- 前端：Vue 2.7、Vite 4、Vue Router、Vuex、Element UI、Axios
- 数据库：默认 SQLite，可通过 `DATABASE_URL` 切换 MySQL
- 认证：自实现 HMAC JWT，接口使用 `Authorization: Bearer <token>`
- 前端构建产物：`static-vue2/`

## 目录说明

- `backend/`：当前 FastAPI 后端，包含 API、模型、Schema、服务和测试。
- `frontend-vue2/`：当前主前端，Vue 2 + Vite + Element UI。
- `static-vue2/`：前端构建输出目录。
- `data/`：本地 SQLite 数据目录，默认数据库为 `data/thesis_selection_v2.db`。
- `docs/`：接口、部署、分析和追踪文档。
- `sql/`：数据库初始化或索引脚本。
- `deploy/`：部署相关辅助文件。
- `Demo/`、`docx/`：演示和文档材料。

## 本地启动

### 1. 准备后端环境

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

根目录也有 `requirements.txt`，但当前模块化后端以 `backend\requirements.txt` 为准。

### 2. 配置环境变量

可复制 `.env.example` 为本地私有 `.env`，或直接在当前 PowerShell 会话设置环境变量：

```powershell
$env:DATABASE_URL = "sqlite:///./data/thesis_selection_v2.db"
$env:APP_ENV = "development"
$env:AUTH_SECRET = "<仅本地使用的随机字符串>"
```

开发环境未设置 `AUTH_SECRET` 时会自动生成临时密钥；生产环境必须显式配置固定密钥，否则后端会拒绝启动。

### 3. 启动后端

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
```

常用地址：

- 健康检查：`http://127.0.0.1:8002/api/health`
- Swagger UI：`http://127.0.0.1:8002/docs`
- ReDoc：`http://127.0.0.1:8002/redoc`

后端启动时会自动创建数据表，并为旧库补充轻量字段和索引。

### 4. 初始化本地账号和数据

如果本地数据库为空，需要先创建管理员账号、学生账号、学生资料和学生所属活动。账号、密码和密钥只应来自环境变量或本地私有配置，不要写进 README、代码或提交记录。

服务器初始化流程可参考 [docs/deployment.md](docs/deployment.md) 中的账号创建步骤；本地也应采用同样思路：先确认 `DATABASE_URL`，再向当前数据库写入测试数据。

### 5. 启动前端

```powershell
cd frontend-vue2
npm.cmd install
npm.cmd run dev
```

前端开发地址：`http://127.0.0.1:5174/`

`frontend-vue2\vite.config.js` 已将 `/api` 代理到 `http://127.0.0.1:8002`。如果后端端口临时变化，可设置：

```powershell
$env:VITE_API_TARGET = "http://127.0.0.1:8002"
```

### 6. 构建前端静态资源

```powershell
cd frontend-vue2
npm.cmd run build
```

构建结果输出到 `static-vue2/`。

## 核心业务规则

- 除健康检查和登录外，接口都需要登录令牌。
- 管理员创建活动后，需要至少有一个已发布题目才能发布活动。
- 活动状态包括 `draft`、`published`、`paused`、`ended`。
- 学生在活动未开始、已暂停或已结束时只能浏览，不能锁定或确认。
- 学生只能持有一个有效临时锁定，也只能拥有一个已确认选题。
- 临时锁定过期后自动释放题目名额；暂停或结束活动也会释放活动下的临时锁定。
- 确认锁定后形成正式选题结果；取消选题会释放容量，保留操作历史。
- 管理员删除题目前会校验是否存在已选或临时锁定，占用题目不能直接删除。

## 接口文档

- 简版接口清单：[docs/api.md](docs/api.md)
- 运行时 Swagger：`http://127.0.0.1:8002/docs`

主要接口分组：

- `/api/auth/*`：登录和当前用户。
- `/api/student/*`：学生题目列表、我的选题、锁定、确认、取消。
- `/api/admin/*`：活动、题目、导入、进度、锁定、结果和操作历史。

## 测试与验证

后端测试：

```powershell
python -m pytest backend\tests -q
```

前端构建验证：

```powershell
cd frontend-vue2
npm.cmd run build
```

基础联调检查：

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8002/api/health" -UseBasicParsing
```

## 部署

推荐部署方式见 [docs/deployment.md](docs/deployment.md)。当前推荐结构是：

```text
/var/www/thesis-selection          # 源码目录
/var/www/thesis-selection-web      # Nginx 前端静态目录
/var/lib/thesis-selection/data     # SQLite 运行数据库目录
/etc/thesis-selection/thesis.env   # 服务器私有配置
```

部署要点：

- 后端由 systemd 启动，监听 `127.0.0.1:8002`。
- Nginx 根路径指向前端构建产物，`/api/` 反向代理到后端。
- 生产环境必须设置固定 `AUTH_SECRET`。
- 数据库、`.env`、构建产物和真实账号信息不要提交到 Git。

## 最近注意事项

- 前端请求使用同源 `baseURL: '/api'`，开发环境由 Vite 代理转发。
- 管理端活动时间按本地时间提交，避免 UTC 偏移导致时间被错误改写。
- `static-vue2/` 是构建产物，开发时优先修改 `frontend-vue2/`。
- SQLite 默认数据库在 `data/thesis_selection_v2.db`，切换环境前先确认 `DATABASE_URL`，避免账号或数据写错库。
- 不要在代码、README 或提交记录中硬编码真实账号、密码、Token、`AUTH_SECRET` 或其他敏感信息。
