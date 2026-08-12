# 部署说明与问题处理记录

本文记录论文选题系统当前推荐的服务器部署结构、这次部署中遇到的问题，以及下一次最简单的更新方式。

## 当前推荐结构

服务器建议使用下面的长期结构：

```text
/var/www/thesis-selection          # Gitee 拉取的源码目录
/var/www/thesis-selection-mobile   # Nginx 对外访问的 Vue2 移动端静态目录
/var/www/thesis-selection-desktop  # Nginx 对外访问的 Vue3 桌面端静态目录
/var/lib/thesis-selection/data     # SQLite 运行数据库目录
/etc/thesis-selection/thesis.env   # 服务器私有配置文件
```

核心原则：

- Git 目录只放源码。
- `.env`、数据库、前端构建产物不放进 Git。
- 后端由 systemd 启动，监听 `127.0.0.1:8002`。
- Nginx 对外监听 80 端口，`/mobile/` 访问移动端，`/desktop/` 访问桌面端，`/api/` 反向代理到后端。

## 代码来源

服务器使用 Gitee 拉取：

```bash
https://gitee.com/pipy826/thesis-selection.git
```

如果 GitHub 访问不稳定，服务器不要直接拉 GitHub。先在本地推送 GitHub，再同步到 Gitee，服务器只从 Gitee 更新。

## 私有配置

服务器配置文件：

```bash
/etc/thesis-selection/thesis.env
```

内容格式：

```text
DATABASE_URL=sqlite:////var/lib/thesis-selection/data/thesis_selection_v2.db
AUTH_SECRET=<服务器私有固定密钥>
TOKEN_EXPIRE_MINUTES=480
COOKIE_SECURE=0
```

注意：

- 不要把 `AUTH_SECRET` 提交到 Git。
- 不要把 `.env`、数据库文件提交到 Git。
- 本地脚本如果要连接线上同一个数据库，必须先加载 `/etc/thesis-selection/thesis.env`，否则可能写到默认数据库。

## systemd 服务

服务文件：

```bash
/etc/systemd/system/thesis-selection.service
```

推荐内容：

```ini
[Unit]
Description=Thesis Selection Backend
After=network.target

[Service]
Type=simple
WorkingDirectory=/var/www/thesis-selection
EnvironmentFile=/etc/thesis-selection/thesis.env
ExecStart=/var/www/thesis-selection/.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

重载服务：

```bash
systemctl daemon-reload
systemctl enable thesis-selection
systemctl restart thesis-selection
```

## Nginx 配置

推荐让 Nginx 分别指向移动端和桌面端静态目录：

```nginx
server {
    listen 80;
    server_name 81.70.191.136;

    location /api/ {
        proxy_pass http://127.0.0.1:8002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location = / {
        return 302 /desktop/;
    }

    location /mobile/ {
        alias /var/www/thesis-selection-mobile/;
        try_files $uri $uri/ /mobile/index.html;
    }

    location /desktop/ {
        alias /var/www/thesis-selection-desktop/;
        try_files $uri $uri/ /desktop/index.html;
    }
}
```

验证并重载：

```bash
nginx -t && systemctl reload nginx
```

## 第一次干净部署

如果旧数据都不要，只保留测试账号，可以按下面流程重装。

```bash
systemctl stop thesis-selection 2>/dev/null || true

rm -rf /var/www/thesis-selection
rm -rf /var/www/thesis-selection-web
rm -rf /var/lib/thesis-selection
rm -rf /etc/thesis-selection

cd /var/www
git clone https://gitee.com/pipy826/thesis-selection.git thesis-selection
cd /var/www/thesis-selection

/usr/bin/python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt

mkdir -p /var/lib/thesis-selection/data
mkdir -p /etc/thesis-selection

AUTH_SECRET=$(openssl rand -hex 32)
cat > /etc/thesis-selection/thesis.env <<EOF
DATABASE_URL=sqlite:////var/lib/thesis-selection/data/thesis_selection_v2.db
AUTH_SECRET=$AUTH_SECRET
TOKEN_EXPIRE_MINUTES=480
COOKIE_SECURE=0
EOF
```

创建测试账号时，先加载线上配置，再执行脚本：

```bash
cd /var/www/thesis-selection
. .venv/bin/activate

set -a
. /etc/thesis-selection/thesis.env
set +a

read -p "Admin username [admin]: " ADMIN_USERNAME
ADMIN_USERNAME=${ADMIN_USERNAME:-admin}
read -s -p "Admin password: " ADMIN_PASSWORD
echo
read -p "Student username [20260001]: " STUDENT_USERNAME
STUDENT_USERNAME=${STUDENT_USERNAME:-20260001}
read -s -p "Student password: " STUDENT_PASSWORD
echo

ADMIN_USERNAME="$ADMIN_USERNAME" ADMIN_PASSWORD="$ADMIN_PASSWORD" STUDENT_USERNAME="$STUDENT_USERNAME" STUDENT_PASSWORD="$STUDENT_PASSWORD" python3 - <<'PY'
import os
from datetime import datetime, timedelta, timezone

from backend.app.core.security import hash_password
from backend.app.db import SessionLocal, engine
from backend.app.models import Base, SelectionActivity, Student, UserAccount

admin_username = os.environ["ADMIN_USERNAME"]
admin_password = os.environ["ADMIN_PASSWORD"]
student_username = os.environ["STUDENT_USERNAME"]
student_password = os.environ["STUDENT_PASSWORD"]

Base.metadata.create_all(bind=engine)

session = SessionLocal()
try:
    now = datetime.now(timezone.utc)

    activity = session.query(SelectionActivity).filter_by(code="TEST2026").first()
    if not activity:
        activity = SelectionActivity(
            code="TEST2026",
            name="毕业论文选题测试",
            grade="2026",
            status="draft",
            open_at=now - timedelta(days=1),
            close_at=now + timedelta(days=365),
            lock_minutes=5,
            description="测试活动",
        )
        session.add(activity)
        session.flush()

    student = session.query(Student).filter_by(student_no=student_username).first()
    if not student:
        student = Student(
            student_no=student_username,
            name="测试学生",
            major_code="TEST",
            major_name="测试专业",
            grade="2026",
            squad="测试班级",
            activity_id=activity.id,
            active=True,
        )
        session.add(student)
        session.flush()

    admin = session.query(UserAccount).filter_by(username=admin_username).first()
    if not admin:
        admin = UserAccount(username=admin_username)
        session.add(admin)
    admin.password_hash = hash_password(admin_password)
    admin.role = "admin"
    admin.display_name = "管理员"
    admin.student_id = None
    admin.active = True

    student_user = session.query(UserAccount).filter_by(username=student_username).first()
    if not student_user:
        student_user = UserAccount(username=student_username)
        session.add(student_user)
    student_user.password_hash = hash_password(student_password)
    student_user.role = "student"
    student_user.display_name = "测试学生"
    student_user.student_id = student.id
    student_user.active = True

    session.commit()
    print("测试账号已创建或重置")
finally:
    session.close()
PY
```

构建前端并发布：

```bash
cd /var/www/thesis-selection/frontend-vue2
npm install
npm run build

mkdir -p /var/www/thesis-selection-web
rm -rf /var/www/thesis-selection-web/*
cp -r /var/www/thesis-selection/static-vue2/* /var/www/thesis-selection-web/
```

启动并验证：

```bash
systemctl restart thesis-selection
nginx -t && systemctl reload nginx

curl http://127.0.0.1:8002/api/health
curl http://81.70.191.136/api/health
curl -s http://81.70.191.136/ | head
```

## 下一次最简单更新方式

以后正常更新只需要这一组命令：

```bash
cd /var/www/thesis-selection
git pull

. .venv/bin/activate
pip install -r backend/requirements.txt

cd /var/www/thesis-selection/frontend-vue2
npm install
npm run build

rm -rf /var/www/thesis-selection-web/*
cp -r /var/www/thesis-selection/static-vue2/* /var/www/thesis-selection-web/

systemctl restart thesis-selection
nginx -t && systemctl reload nginx

curl http://127.0.0.1:8002/api/health
curl http://81.70.191.136/api/health
```

如果只是后端代码变更、前端没有改，也可以跳过 `npm install`、`npm run build` 和复制静态文件。

## 这次遇到的问题和解决方法

### 1. GitHub clone 卡住或 TLS 失败

现象：

```text
GnuTLS recv error (-110)
TLS connection was non-properly terminated
```

原因：

- 服务器访问 GitHub 不稳定。

解决：

- 改用 Gitee 仓库部署。
- 本地推送后，确保 Gitee 同步到最新提交，再在服务器 `git pull`。

### 2. `git pull` 被数据库或构建文件阻塞

现象：

```text
Your local changes to the following files would be overwritten by merge
data/thesis_selection_v2.db
static-vue2/index.html
```

原因：

- 数据库和前端构建产物曾经被 Git 跟踪。
- 服务器运行时又修改了这些文件。

解决：

- 本地 `.gitignore` 忽略数据库和构建产物。
- 执行 `git rm --cached` 取消跟踪。
- 长期把数据库放到 `/var/lib/thesis-selection/data`，把前端发布到 `/var/www/thesis-selection-web`。

### 3. systemd 启动失败，提示环境文件不存在

现象：

```text
Failed to load environment files: No such file or directory
```

原因：

- 服务文件引用的 `.env` 或 `thesis.env` 不存在。

解决：

- 创建 `/etc/thesis-selection/thesis.env`。
- systemd 使用 `EnvironmentFile=/etc/thesis-selection/thesis.env`。
- 执行 `systemctl daemon-reload` 后重启服务。

### 4. 登录接口返回 401

现象：

```text
POST /api/auth/login 401 Unauthorized
```

常见原因：

- 当前数据库没有测试账号。
- 创建账号脚本没有加载 `/etc/thesis-selection/thesis.env`，导致账号写到了默认数据库。
- 浏览器保留了旧 token。

解决：

- 执行账号脚本前先运行：

```bash
set -a
. /etc/thesis-selection/thesis.env
set +a
```

- 后端测试登录：

```bash
curl -i -X POST http://127.0.0.1:8002/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"<测试密码>"}'
```

- 浏览器清理旧状态：

```javascript
localStorage.clear();
sessionStorage.clear();
location.href = "/";
```

### 5. 页面没有显示发布、暂停、结束按钮

可能原因：

- 前端没有更新成功。
- 浏览器缓存了旧 JS。
- 数据库状态值不是前端识别的状态。

检查：

```bash
cd /var/www/thesis-selection
git log -1 --oneline --decorate
curl -s http://81.70.191.136/ | grep -E "index-.*\.js|index-.*\.css|title"
```

如果是缓存问题：

- 浏览器按 `Ctrl + F5`。
- 或使用无痕窗口访问。

如果是状态问题，检查活动状态：

```bash
sqlite3 /var/lib/thesis-selection/data/thesis_selection_v2.db \
  "select id, code, name, status from selection_activity;"
```

常用状态：

```text
draft      # 未发布，显示发布按钮
published  # 已发布，显示暂停和结束按钮
paused     # 已暂停，显示恢复和结束按钮
ended      # 已结束，可重新发布
```

## 验证清单

部署完成后至少检查：

```bash
systemctl status thesis-selection --no-pager -l
curl http://127.0.0.1:8002/api/health
curl http://81.70.191.136/api/health
curl -s http://81.70.191.136/ | head
```

如果 `/api/health` 正常，但页面异常，优先检查 Nginx 静态目录、前端构建结果和浏览器缓存。

如果页面正常，但登录失败，优先检查数据库账号和 `DATABASE_URL`。
