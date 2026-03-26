# AI Radar

AI Radar (`ai-radar`) 是一个面向 AI 热点调研场景的多 Agent 项目。用户输入一个调研主题，例如“近 7 天 AI Agent 热点”或“OpenAI 最新动态”，系统会自动创建任务，完成搜索规划、资讯收集、内容分析与 Markdown 报告生成，并在前端工作台中展示任务进度、事件时间线和最终报告。

项目当前采用 `FastAPI + LangGraph + Streamlit + SQLite` 的轻量方案，重点不是复杂业务，而是提供一套适合本地复现、便于继续扩展、同时也适合作为 GitHub 作品集展示的 AI 调研工作流。

导航：项目简介 | 核心功能 | 技术栈 | 项目结构 | 环境准备 | 启动方式 | 使用流程

## 项目简介

AI Radar 的目标是把“AI 热点调研”拆成一条清晰的任务链路：

- 用户从前端输入调研主题与时间范围
- 后端创建任务并异步执行 LangGraph 工作流
- 多 Agent 依次完成 `planner -> researcher -> analyst -> writer`
- 系统持续记录任务状态、当前阶段、进度和事件时间线
- 报告完成后保存到 SQLite，并在前端工作台中查看

这套方案适合：

- 快速搭建一个可运行的 AI Agent 项目
- 展示多 Agent 编排、任务流和报告生成能力
- 在本地稳定复现，不依赖复杂基础设施

## 核心功能

- 多 Agent 调研流程：基于 LangGraph 串联 `planner / researcher / analyst / writer`
- 任务异步执行：创建任务后立即返回 `task_id`，前端轮询状态与事件
- 任务进度跟踪：支持 `pending / running / completed / failed`
- 事件时间线：记录每个阶段的 `started / finished / failed / info` 事件
- 报告持久化：报告、任务和事件统一存储在 SQLite
- 历史任务面板：支持按状态筛选、按关键词过滤并重新打开历史报告
- Markdown 报告阅读：支持摘要、要点、正文、来源与 Markdown 下载

## 技术栈

### Backend

- Python 3.11
- FastAPI
- LangGraph
- Pydantic
- SQLAlchemy
- Uvicorn
- SQLite

### Frontend

- Streamlit

### Model / Provider

- OpenAI-compatible API
- 推荐接入 DashScope 的 OpenAI 兼容接口
- 推荐模型可配置为 `qwen-plus`、`qwen-max` 或你当前可用的 Qwen 模型

## 项目结构

```text
ai-radar/
  README.md
  .env.example
  .gitignore
  environment.yml
  requirements.txt
  backend/
    app/
      api/
      agents/
      core/
      db/
      models/
      repositories/
      schemas/
      services/
      main.py
  frontend/
    app.py
    styles.py
    ui_components.py
  tests/
```

## 环境准备

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/ai-radar.git
cd ai-radar
```

### 2. 准备 API Key

当前项目的 LLM 调用方式采用 OpenAI-compatible 协议，推荐直接使用 DashScope 的 OpenAI 兼容接口。

你至少需要准备：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

如果你后续还想接入真实搜索，再额外准备：

- `SERPER_API_KEY`

## Conda 启动方式

推荐使用 Conda 作为默认环境管理方式。

### 1. 创建环境

```bash
conda env create -f environment.yml
conda activate ai-radar
```

### 2. 复制环境变量文件

Linux / macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

## requirements 安装方式

如果你不使用 Conda，也可以直接通过 `requirements.txt` 安装依赖：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Windows PowerShell 激活虚拟环境：

```powershell
.\.venv\Scripts\Activate.ps1
```

## .env 配置方式

推荐把项目配置成“默认通过 DashScope 的 OpenAI 兼容接口调用 Qwen 模型生成报告”。

可以参考下面的配置方式：

```env
APP_ENV=development
LOG_LEVEL=INFO
REQUEST_TIMEOUT_SECONDS=45
DATABASE_URL=sqlite:///./ai_radar.db

SEARCH_PROVIDER=mock
SEARCH_FALLBACK_TO_MOCK=true
SERPER_API_KEY=
SERPER_API_URL=https://google.serper.dev/search

LLM_PROVIDER=openai
OPENAI_API_KEY=your_dashscope_api_key
OPENAI_BASE_URL=your_dashscope_openai_compatible_base_url
OPENAI_MODEL=qwen-plus

FRONTEND_API_BASE_URL=http://127.0.0.1:8000
```

说明：

- `LLM_PROVIDER=openai` 代表代码使用 OpenAI-compatible 调用方式
- `OPENAI_BASE_URL` 可以指向 DashScope 提供的兼容接口地址
- `OPENAI_MODEL` 可以替换为你实际可用的 Qwen 模型
- `SEARCH_PROVIDER=mock` 可以先保证本地完整跑通

## 后端启动命令

在项目根目录执行：

```bash
uvicorn backend.app.main:app --reload
```

启动成功后可访问：

- API 文档：[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- 健康检查：[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

## 前端启动命令

打开第二个终端，在项目根目录执行：

```bash
streamlit run frontend/app.py
```

启动后访问：

- 前端页面：[http://localhost:8501](http://localhost:8501)

## 使用流程

### 1. 创建调研任务

在左侧 `New Research` 面板输入：

- `topic`
- `time_range`

点击 `Start Research` 后，系统会创建一个后台任务并返回 `task_id`。

### 2. 查看任务进度

任务创建后，右侧工作区会持续展示：

- 当前状态
- 当前阶段
- 任务进度
- 事件时间线

### 3. 查看报告结果

任务完成后，系统会自动展示：

- 报告标题
- 执行摘要
- 关键要点
- 专题分析正文
- 来源列表
- Markdown 下载按钮

### 4. 查看历史任务

左侧 `Task History` 面板支持：

- 按状态筛选
- 按关键词过滤
- 重新打开已完成任务

## 最小启动示例

1. 创建环境并安装依赖
2. 配置 `.env`
3. 启动 FastAPI
4. 启动 Streamlit
5. 输入一个主题，例如：

```text
近 7 天 AI Agent 热点
```

或：

```text
OpenAI latest updates
```

然后等待任务执行完成，即可在页面中查看生成的调研报告。

## 说明

当前版本保持了轻量化工程边界，暂未包含：

- Docker
- Redis / Celery
- 用户登录
- 多用户权限
- 向量数据库
- 定时任务

但项目已经具备完整的前后端闭环、任务流、报告生成与本地持久化能力，适合作为 AI Agent 方向的演示型项目继续迭代。
