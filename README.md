# Focus · Todo App

一个用 **Python（FastAPI）** 与 **Vue 3** 构建的轻盈待办应用。设计目标是让记录和完成一件事都足够顺手：写下来、专注做、然后划掉。

![界面预览](docs/preview.jpg)

## 功能

- 新增任务，双击标题或点击铅笔按钮即可就地编辑
- 完成 / 恢复任务，删除任务，一键清除全部已完成
- 「全部 / 进行中 / 已完成」筛选，标题关键词实时搜索
- 任务列表分页，默认每页 5 条，支持页码跳转
- 完成进度圆环与实时统计（待完成、已完成、总数）
- 空清单、筛选无结果、加载失败、请求异常都有对应反馈
- 表单校验（去空格、1–200 字符）与后端 422 校验提示
- 响应式布局，支持键盘操作（`Enter` 保存、`Esc` 取消）
- 前端乐观更新，请求失败时自动回滚并弹出提示
- 生产构建后由 FastAPI 单端口托管，无需额外 Web 服务器

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.11+、FastAPI、SQLAlchemy 2、Pydantic 2、SQLite |
| 前端 | Vue 3（Composition API）、Vite、原生 CSS |
| 测试 | pytest、FastAPI TestClient、SQLite 内存库 |

## 项目结构

```text
todo-app/
├── backend/
│   ├── app/
│   │   ├── database.py          # 引擎、Session、依赖注入
│   │   ├── models.py            # Todo ORM 模型
│   │   ├── schemas.py           # 请求 / 响应校验
│   │   ├── main.py              # FastAPI 应用、CORS、静态托管
│   │   └── routers/todos.py     # Todo API 路由
│   ├── tests/                   # 14 个接口行为测试
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── api/todos.js         # fetch 封装与错误处理
│   │   ├── composables/useTodos.js
│   │   ├── components/          # 表单、列表项、分页器、筛选页脚等
│   │   ├── assets/main.css      # 设计变量与响应式样式
│   │   └── App.vue
│   ├── index.html
│   └── vite.config.js           # /api 开发代理
└── docs/preview.jpg
```

## 快速开始

环境要求：**Python 3.11+**、**Node.js 20.19+**（Vite 7 要求）。本项目已在 Python 3.14 / Node.js 26 下验证。

### macOS 一键启动

在 Finder 中打开项目目录，双击：

- `start.command`：自动准备依赖、构建前端并启动，就绪后自动打开 <http://127.0.0.1:8000>
- `test.command`：运行后端全部测试，结束后窗口会保留测试结果

关闭启动脚本所在的终端窗口（或按 `Ctrl+C`）即可停止服务。

### 1. 启动后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

首次启动会自动创建 `backend/todos.db`。接口文档：<http://127.0.0.1:8000/api/docs>。

### 2. 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>。Vite 已将 `/api` 代理到 `http://127.0.0.1:8000`。

### 单端口生产运行

```bash
cd frontend
npm ci
npm run build

cd ../backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

打开 <http://127.0.0.1:8000>，前端页面与 API 同源提供。后端在启动时检测 `frontend/dist`，因此请**先构建前端，再启动（或重启）后端**。

## 测试

```bash
cd backend
.venv/bin/python -m pytest
```

测试覆盖：创建与标题校验、列表与排序、状态筛选、关键词搜索、分页（默认 5 条 / 翻页 / 参数校验）、编辑与完成状态、删除、统计、清除已完成、404、非法筛选参数。当前结果：**14 passed**。

前端可执行生产构建做编译检查：

```bash
cd frontend
npm run build
```

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/todos?status=all\|active\|completed&q=关键词&page=1&page_size=5` | 分页任务列表，未完成在前、新任务在前；返回 `{items, total, page, page_size, pages}` |
| `POST` | `/api/todos` | 创建任务，body：`{"title": "..."}` |
| `GET` | `/api/todos/{id}` | 获取单个任务 |
| `PATCH` | `/api/todos/{id}` | 更新标题或完成状态 |
| `DELETE` | `/api/todos/{id}` | 删除任务，返回 `204` |
| `GET` | `/api/todos/stats` | `{total, active, completed}` |
| `POST` | `/api/todos/clear-completed` | 清除已完成，返回 `{deleted}` |
| `GET` | `/api/health` | 健康检查 |

数据模型 `todos`：`id`、`title`（1–200 字符）、`completed`、`created_at`、`updated_at`（UTC）。

## 配置

数据库默认位于 `backend/todos.db`，可通过环境变量覆盖：

```bash
TODO_DATABASE_URL="sqlite:////tmp/focus-todos.db" \
  uvicorn app.main:app --host 127.0.0.1 --port 8000
```

也支持传入其他 SQLAlchemy 数据库 URL（例如 PostgreSQL，需自行安装对应驱动）。

## 实现说明

- **接口与校验**：Pydantic 负责标题去空格、长度校验；路由层统一返回 `404 Todo not found`。
- **前端状态**：`useTodos` 组合式函数集中管理列表、筛选、搜索和统计；切换完成状态与删除采用乐观更新，失败时回滚。
- **排序**：后端按「未完成优先、创建时间倒序」排序，分页在数据库层完成（`OFFSET` / `LIMIT`）。
- **分页**：`page_size` 默认 5、最大 100；筛选与搜索会同步作用于 `total` / `pages`。前端切换筛选、搜索或新增任务时回到第 1 页，删除末页最后一条后自动回退到有效页。
- **样式**：以米白纸感为底，深绿作为唯一强调色；所有交互均有 hover / focus / disabled 状态，并适配 `prefers-reduced-motion`。
