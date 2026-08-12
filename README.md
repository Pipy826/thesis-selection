# 毕业论文选题平台

毕业论文选题平台是一个用于管理论文选题活动的轻量级系统，覆盖管理员发布活动、维护题目、导入数据、查看进度与导出结果，以及学生浏览题目、锁定题目、确认选题和取消选题等流程。

当前项目包含一个 FastAPI 后端、一个 Vue 2 主前端，以及一个 Vue 3 桌面端前端。

## 功能概览

### 管理员端

- 登录后管理选题活动，支持保存配置、发布、暂停、恢复和结束活动。
- 维护论文题目，支持新增、编辑、关闭、删除和批量导入。
- 通过 Excel/CSV 导入题目，并可下载前端内置导入模板。
- 查看活动容量汇总、发布历史、学生进度、临时锁定和最终选题结果。
- 释放学生临时锁定，或取消已确认选题并释放题目名额。
- 按年级、专业、区队、指导教师等条件筛选并导出结果。

### 学生端

- 登录后查看当前活动、开放状态、倒计时和个人信息。
- 浏览、搜索和筛选论文题目，查看题目详情和剩余名额。
- 在活动开放期间临时锁定题目，并在有效期内确认选题。
- 在“我的选题”中查看最终结果，也可取消本人已确认选题后重新选择。
- 支持移动端样式、分页加载和下拉刷新。

## 技术栈

- 后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Pydantic 2.x
- 主前端：Vue 2.7、Vite 4、Vue Router、Vuex、Element UI、Axios
- 桌面端前端：Vue 3、Vite 5、Vue Router、Element Plus、TypeScript
- 数据库：默认 SQLite，可通过 `DATABASE_URL` 切换到 MySQL
- 认证：自实现 HMAC JWT，接口使用 `Authorization: Bearer <token>`

## 目录结构

```text
backend/         FastAPI 后端代码、模型、Schema、服务和测试
frontend-vue2/   Vue 2 主前端源码
frontend-vue3/   Vue 3 桌面端前端源码
static-vue2/     Vue 2 构建产物
static-vue3/     Vue 3 构建产物
data/            本地 SQLite 数据目录
docs/            API、部署、分析和追踪文档
sql/             数据库初始化或索引脚本
deploy/          部署辅助文件
tests/           项目级测试或辅助测试
```

默认本地数据库为：

```text
data/thesis_selection_v2.db
```

## 本地开发

以下命令均以 PowerShell 为例，并默认在项目根目录执行。

### 1. 准备后端环境

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

根目录也存在 `requirements.txt`，但当前模块化后端以 `backend\requirements.txt` 为准。

### 2. 配置环境变量

可以复制 `.env.example` 为本地私有 `.env`，或在当前 PowerShell 会话中设置：

```powershell
$env:DATABASE_URL = "sqlite:///./data/thesis_selection_v2.db"
$env:APP_ENV = "development"
$env:AUTH_SECRET = ""
```

开发环境未设置 `AUTH_SECRET` 时会自动生成临时密钥。生产环境必须显式配置固定密钥，否则后端会拒绝启动。

不要把真实账号、密码、Token、`AUTH_SECRET` 或其他敏感信息写入代码、README 或提交记录。

### 3. 启动后端

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
```

常用地址：

- 健康检查：<http://127.0.0.1:8002/api/health>
- Swagger UI：<http://127.0.0.1:8002/docs>
- ReDoc：<http://127.0.0.1:8002/redoc>

后端启动时会自动创建数据表，并为旧库补充轻量字段和索引。

### 4. 启动 Vue 2 主前端

```powershell
cd frontend-vue2
npm.cmd install
npm.cmd run dev
```

默认开发地址：

- <http://127.0.0.1:5174/>

`frontend-vue2\vite.config.js` 会将 `/api` 代理到 `http://127.0.0.1:8002`。如果后端端口变化，可在启动前设置：

```powershell
$env:VITE_API_TARGET = "http://127.0.0.1:8002"
```

### 5. 启动 Vue 3 桌面端

```powershell
cd frontend-vue3
npm.cmd install
npm.cmd run dev
```

默认开发地址：

- <http://127.0.0.1:5175/>

`frontend-vue3\vite.config.ts` 会将 `/api` 代理到 `http://127.0.0.1:8002`。

## 构建

构建 Vue 2 主前端：

```powershell
cd frontend-vue2
npm.cmd run build
```

构建产物输出到 `static-vue2/`。

构建 Vue 3 桌面端：

```powershell
cd frontend-vue3
npm.cmd run build
```

构建产物输出到 `static-vue3/`。

## 测试与验证

后端测试：

```powershell
python -m pytest backend\tests -q
```

后端健康检查：

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8002/api/health" -UseBasicParsing
```

前端构建验证：

```powershell
cd frontend-vue2
npm.cmd run build

cd ..\frontend-vue3
npm.cmd run build
```

## 核心业务规则

- 除健康检查和登录外，业务接口均需要登录令牌。
- 管理员创建活动后，至少需要一个已发布题目才能发布活动。
- 活动状态包括 `draft`、`published`、`paused` 和 `ended`。
- 学生在活动未开始、已暂停或已结束时只能浏览，不能锁定或确认。
- 学生只能持有一个有效临时锁定，也只能拥有一个已确认选题。
- 临时锁定过期后会自动释放题目名额；暂停或结束活动也会释放活动下的临时锁定。
- 确认锁定后形成正式选题结果；取消选题会释放容量并保留操作历史。
- 管理员删除题目前会校验是否存在已选或临时锁定，占用中的题目不能直接删除。

## 接口文档

- 简版接口清单：[docs/api.md](docs/api.md)
- 运行时 Swagger：<http://127.0.0.1:8002/docs>

主要接口分组：

- `/api/auth/*`：登录和当前用户
- `/api/student/*`：学生题目列表、我的选题、锁定、确认和取消
- `/api/admin/*`：活动、题目、导入、进度、锁定、结果和操作历史

## 部署

部署说明见 [docs/deployment.md](docs/deployment.md)。

推荐生产结构：

```text
/var/www/thesis-selection          源码目录
/var/www/thesis-selection-web      Nginx 前端静态目录
/var/lib/thesis-selection/data     SQLite 运行数据目录
/etc/thesis-selection/thesis.env   服务器私有配置
```

部署要点：

- 后端由 systemd 启动，监听 `127.0.0.1:8002`。
- Nginx 根路径指向前端构建产物，`/api/` 反向代理到后端。
- 生产环境必须设置固定 `AUTH_SECRET`。
- 数据库、`.env`、构建产物和真实账号信息不应提交到 Git。

## 开发注意事项

- 主业务前端优先修改 `frontend-vue2/`，桌面端原型和 Vue 3 页面修改 `frontend-vue3/`。
- 前端请求使用同源 `baseURL: '/api'`，开发环境由 Vite 代理转发。
- 管理端活动时间按本地时间提交，避免 UTC 偏移导致时间被错误改写。
- 切换数据库前先确认 `DATABASE_URL`，避免账号或数据写错库。
