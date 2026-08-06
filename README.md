# 毕业论文选题平台

这是一个用于毕业论文选题管理的轻量 MVP。后端使用 FastAPI，当前主前端使用 Vue 2 + Vite，支持管理员发布选题活动、维护题目、查看学生进度与选题结果；学生端支持浏览、搜索、筛选、锁定和确认选题。

## 技术栈

- 后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Pydantic 2.x
- 前端：Vue 2.7、Vite 4、Element UI、Axios
- 数据库：默认 SQLite，可通过 `DATABASE_URL` 切换 MySQL
- 前端构建产物：`static-vue2/`

## 本地启动

### 1. 安装后端依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

也可以使用根目录的 `requirements.txt`，但当前模块化后端依赖以 `backend\requirements.txt` 为准。

### 2. 启动后端

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
```

后端地址：

- API 健康检查：`http://127.0.0.1:8002/api/health`
- Swagger UI：`http://127.0.0.1:8002/docs`
- ReDoc：`http://127.0.0.1:8002/redoc`

### 3. 安装并启动前端

```powershell
cd frontend-vue2
npm.cmd install
npm.cmd run dev
```

前端开发地址：`http://127.0.0.1:5174/`

`frontend-vue2\vite.config.js` 已将 `/api` 代理到 `http://127.0.0.1:8002`。如果需要临时改后端端口，可设置 `VITE_API_TARGET`。

### 4. 构建前端静态资源

```powershell
cd frontend-vue2
npm.cmd run build
```

构建结果会输出到 `static-vue2/`。

## 核心业务规则

- 管理员可以保存活动配置，发布、暂停、恢复或结束当前选题活动。
- 学生在活动未开始前可以浏览、搜索、点击筛选和查看题目详情，但不能锁定或确认选题。
- 学生只能在活动进行中锁定题目；后端会校验活动状态、开放时间和截止时间。
- 锁题是临时状态，超时后会自动释放名额。
- 学生确认临时锁定后即形成正式选题结果，题目名称使用已发布题目名称。
- 管理端可以查看学生进度、临时锁定、发布历史和最终选题结果。

## 最近注意事项

- 前端请求使用同源 `baseURL: '/api'`，避免开发环境硬编码到错误后端端口。
- 管理端保存活动时间时按本地时间提交，避免 `toISOString()` 造成 UTC 偏移后把已配置时间改掉。
- Vue Devtools、浏览器 LanguageDetector、字体 fallback 等控制台提示不是业务错误。

## 测试

后端测试：

```powershell
python -m pytest backend\tests -q
```

前端构建验证：

```powershell
cd frontend-vue2
npm.cmd run build
```

## 目录说明

- `backend/`：模块化 FastAPI 后端，包含 API、模型、Schema、服务和测试。
- `frontend-vue2/`：当前主前端，Vue 2 + Vite + Element UI。
- `static-vue2/`：Vue 2 前端构建产物。
- `data/`：本地数据文件目录。
- `docs/`：需求、设计或接口相关文档。
- `sql/`：数据库初始化脚本。
- `app.py`、`frontend/`、`static/`：早期单体/旧版实现相关文件，当前开发优先使用 `backend/` 和 `frontend-vue2/`。

## 配置

可通过环境变量或本地 `.env` 配置数据库连接：

```text
DATABASE_URL=mysql+pymysql://user:password@127.0.0.1:3306/thesis_selection
```

不要在代码、README 或提交记录中硬编码真实账号、密码、Token 或其他敏感信息。
