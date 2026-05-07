# TradingAgents Web 前端设计文档

## 概述

为 TradingAgents 多智能体金融交易框架构建一个全功能 Web 前端，替代现有 CLI 界面。采用 FastAPI + Vue 前后端分离架构，支持服务器部署、多用户、角色权限，全中文化。

## 技术栈

| 层级 | 技术选型 |
|------|---------|
| 前端框架 | Vue 3 + TypeScript + Vite |
| UI 组件库 | Element Plus（深色主题） |
| 图表库 | ECharts（K线图、技术指标、收益曲线） |
| 状态管理 | Pinia |
| 路由 | Vue Router |
| HTTP 客户端 | Axios |
| WebSocket | 原生 WebSocket API |
| 后端框架 | FastAPI + Uvicorn |
| 数据库 | SQLite（起步）→ PostgreSQL（升级） |
| 认证 | JWT + bcrypt |
| 后台任务 | FastAPI BackgroundTasks（起步）→ Celery + Redis（升级） |
| 反向代理 | Nginx（生产环境） |

## 架构设计

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Nginx (反向代理)                            │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐      │
│   │  Vue SPA     │    │  /api/*      │    │  /ws/*           │      │
│   │  静态文件     │───▶│  FastAPI     │───▶│  WebSocket       │      │
│   │  (构建产物)   │    │  REST API    │    │  实时推送         │      │
│   └──────────────┘    └──────┬───────┘    └────────┬─────────┘      │
│                              │                     │                │
└──────────────────────────────┼─────────────────────┼────────────────┘
                               │                     │
                    ┌──────────▼─────────────────────▼──────────┐
                    │              FastAPI 后端                   │
                    │  ┌─────────┐ ┌──────────┐ ┌────────────┐  │
                    │  │ 认证模块 │ │ 任务管理  │ │ WebSocket  │  │
                    │  │ JWT+角色 │ │ 后台执行  │ │ 状态广播   │  │
                    │  └────┬────┘ └────┬─────┘ └─────┬──────┘  │
                    │       │          │              │          │
                    │  ┌────▼──────────▼──────────────▼──────┐  │
                    │  │         TradingAgentsGraph           │  │
                    │  │  (LangGraph DAG — 原有核心逻辑)       │  │
                    │  └─────────────────────────────────────┘  │
                    │       │                                    │
                    │  ┌────▼─────┐  ┌───────────┐              │
                    │  │ SQLite   │  │ 文件存储   │              │
                    │  │ (用户/   │  │ (报告/     │              │
                    │  │  任务)   │  │  日志)     │              │
                    │  └──────────┘  └───────────┘              │
                    └───────────────────────────────────────────┘
```

### 升级路径

- **数据库**: SQLite → PostgreSQL（用户量增大时，通过 SQLAlchemy 抽象层切换）
- **任务队列**: BackgroundTasks → Celery + Redis（并发分析增多时）
- **部署**: 单机 → Docker Compose（Nginx + FastAPI + PostgreSQL + Redis）

## 项目结构

```
TradingAgents-0.2.4/
├── tradingagents/           # 原有核心逻辑（不改动）
├── cli/                     # 原有 CLI（保留）
├── web/                     # 新增 Web 前端
│   ├── backend/             # FastAPI 后端
│   │   ├── main.py          # FastAPI 入口
│   │   ├── config.py        # 后端配置
│   │   ├── models.py        # SQLAlchemy 数据模型
│   │   ├── schemas.py       # Pydantic 请求/响应模型
│   │   ├── auth.py          # JWT 认证 + 角色权限
│   │   ├── routers/
│   │   │   ├── auth.py      # 登录/注册/用户管理
│   │   │   ├── analysis.py  # 分析任务 CRUD + 启动
│   │   │   ├── reports.py   # 报告查询 + 导出
│   │   │   ├── config.py    # 系统配置管理
│   │   │   └── ws.py        # WebSocket 实时推送
│   │   ├── services/
│   │   │   ├── analysis_service.py   # 分析任务执行（封装 TradingAgentsGraph）
│   │   │   ├── report_service.py     # 报告生成 + 存储
│   │   │   └── user_service.py       # 用户管理
│   │   └── database.py      # 数据库连接 + 会话管理
│   ├── frontend/            # Vue 前端
│   │   ├── src/
│   │   │   ├── views/       # 页面组件
│   │   │   │   ├── Dashboard.vue        # 仪表盘
│   │   │   │   ├── NewAnalysis.vue      # 新建分析
│   │   │   │   ├── Monitor.vue          # 实时监控
│   │   │   │   ├── Report.vue           # 分析报告
│   │   │   │   ├── History.vue          # 分析历史
│   │   │   │   ├── Compare.vue          # 股票对比
│   │   │   │   ├── SystemConfig.vue     # 系统配置
│   │   │   │   └── UserManage.vue       # 用户管理
│   │   │   ├── components/  # 通用组件
│   │   │   │   ├── KLineChart.vue       # K线图
│   │   │   │   ├── IndicatorPanel.vue   # 技术指标面板
│   │   │   │   ├── AgentStatus.vue      # Agent 状态树
│   │   │   │   ├── MessageStream.vue    # 消息流
│   │   │   │   ├── DecisionFlow.vue     # 决策流程图
│   │   │   │   ├── ReturnChart.vue      # 收益曲线
│   │   │   │   └── SignalBadge.vue      # 信号标签
│   │   │   ├── stores/      # Pinia 状态管理
│   │   │   ├── router/      # Vue Router 配置
│   │   │   ├── api/         # Axios API 封装
│   │   │   ├── i18n/        # 中文翻译文件
│   │   │   └── assets/      # 样式、图标
│   │   ├── package.json
│   │   └── vite.config.ts
│   └── nginx.conf           # Nginx 配置模板
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-05-07-tradingagents-web-design.md  # 本文档
```

## 页面设计

### 1. 仪表盘（Dashboard）

**路由**: `/`

- 统计卡片：总分析次数、平均收益率、夏普比率、运行中任务数
- 最近分析列表：股票、日期、信号、收益率、状态
- 快捷操作：新建分析、查看历史

### 2. 新建分析（NewAnalysis）

**路由**: `/analysis/new`

分步表单，4 个配置区块：

**① 基础信息**
- 股票代码（文本输入，支持交易所后缀如 7203.T、0700.HK）
- 分析日期（日期选择器，不可选未来日期）
- 输出语言（下拉：中文、English、日本語 等）

**② 分析师团队**
- 4 个分析师复选框卡片：技术分析师、情绪分析师、新闻分析师、基本面分析师
- 至少选择 1 个

**③ LLM 模型配置**
- LLM 提供商（下拉：OpenAI、Anthropic、Google、DeepSeek、通义千问、智谱 GLM、xAI、OpenRouter、Azure、Ollama）
- 快速思考模型（根据提供商动态加载选项）
- 深度思考模型（根据提供商动态加载选项）
- 推理深度（浅层/中等/深层，对应 debate rounds 1/3/5）
- 提供商特定配置（Google 思考模式、OpenAI 推理力度、Anthropic 努力等级）

**④ 高级配置**
- 辩论轮数（数字输入，1-10）
- 风控讨论轮数（数字输入，1-10）
- 数据源选择（股票数据、技术指标、基本面数据、新闻数据 各自独立选择 yfinance/Alpha Vantage）
- 断点恢复开关

**操作按钮**
- 保存为模板
- 开始分析

### 3. 实时监控（Monitor）

**路由**: `/analysis/:id/monitor`

左右分栏布局，通过 WebSocket 实时更新：

**左侧面板 — Agent 状态**
- 整体进度条（已完成/总数）
- 按团队分组的 Agent 状态树：
  - 分析师团队（技术、情绪、新闻、基本面）
  - 研究团队（多头、空头、研究经理）
  - 交易团队（交易员）
  - 风控团队（激进、保守、中性分析师）
  - 投资组合管理（投资组合经理）
- 状态标识：等待（灰色圆圈）、进行中（旋转动画 + 橙色）、完成（绿色对勾）
- 底部统计：LLM 调用次数、工具调用次数、输入/输出 Token 数

**右侧面板 — 消息流 + 报告**
- Tab 切换：消息流 / 当前报告 / 完整报告
- 消息流：按时间倒序，每条消息显示类型标签（Agent/工具/系统）、时间戳、内容
- 工具调用：显示函数名和参数
- 当前报告：Markdown 渲染，实时更新最新完成的报告章节

**WebSocket 协议**
```json
// 连接
ws://host/ws/analysis/{task_id}

// 服务端推送消息类型
{"type": "agent_status", "agent": "技术分析师", "status": "in_progress"}
{"type": "message", "msg_type": "Agent", "content": "...", "timestamp": "14:32:15"}
{"type": "tool_call", "tool_name": "get_indicators", "args": {...}, "timestamp": "14:32:16"}
{"type": "report_update", "section": "market_report", "content": "..."}
{"type": "stats", "llm_calls": 12, "tool_calls": 28, "tokens_in": 45200, "tokens_out": 12800}
{"type": "completed", "decision": "Buy", "final_report": "..."}
{"type": "error", "message": "..."}
```

### 4. 分析报告（Report）

**路由**: `/analysis/:id/report`

**顶部 — 信号摘要卡片**
- 信号（Buy/Sell/Hold 等，带颜色标签）
- 目标价
- 止损价
- 持仓周期
- 仓位建议

**左侧（2/3 宽度）— 图表区**
- K 线图（ECharts kline）：显示分析日期前后的价格走势，标注买入/卖出信号点，叠加目标价和止损价水平线
- 技术指标面板：6 个指标卡片（RSI、MACD、布林带、ADX、ATR、MFI），显示当前值、状态、颜色标识

**右侧（1/3 宽度）— 决策区**
- 决策流程时间线：5 个阶段（分析师→辩论→交易员→风控→最终决策），每阶段显示状态和关键结果
- 投资论点摘要：要点列表 + 风险提示

**底部 — 详细报告 Tab**
- 6 个 Tab：技术分析、情绪分析、新闻分析、基本面分析、多空辩论、风控讨论
- 每个 Tab 内容为 Markdown 渲染的完整报告

**导出功能**
- 导出 PDF
- 导出 Markdown

### 5. 分析历史（History）

**路由**: `/history`

**两种视图切换**

**按股票浏览**
- 搜索框（股票代码筛选）
- 信号筛选（全部/买入/持有/卖出）
- 股票卡片列表：股票代码、公司名、最新信号、分析次数、最新日期、平均收益、历史分析标签（日期 + 信号 + 收益）

**时间线视图**
- 按时间倒序展示所有分析记录
- 每条记录：股票、日期、信号、收益率、状态
- 点击跳转到报告详情

### 6. 股票对比（Compare）

**路由**: `/compare`

- 选择要对比的分析记录（可添加多个）
- 收益曲线叠加图（ECharts line）
- 关键指标对比表格：累计收益、年化收益、夏普比率、最大回撤
- 支持与 S&P 500 基准对比

### 7. 系统配置（SystemConfig）

**路由**: `/admin/config`（仅管理员）

3 个配置区块：

**LLM 提供商配置**
- 默认提供商选择
- API Key 管理（加密存储，界面显示掩码）
- 默认快速/深度模型
- 支持添加多个提供商

**数据源配置**
- 4 类数据源独立选择（股票数据、技术指标、基本面数据、新闻数据）
- 选项：yfinance（免费）、Alpha Vantage

**系统设置**
- 默认输出语言
- 最大并发任务数
- 报告保留天数
- Agent Prompt 语言（中文/英文，提示英文推理更准）
- 记忆日志开关
- 断点恢复开关

### 8. 用户管理（UserManage）

**路由**: `/admin/users`（仅管理员）

- 用户列表表格：头像、用户名、邮箱、角色标签、分析次数、最后登录时间、操作（编辑/禁用）
- 添加用户弹窗
- 角色权限说明卡片：
  - 管理员：配置系统、管理用户、查看所有记录、提交分析
  - 普通用户：提交分析、查看自己的记录、修改个人配置、导出报告

## 认证与权限

### 认证流程

1. 用户访问任意页面 → 检查 localStorage 中的 JWT token
2. 无 token → 跳转登录页
3. 有 token → 验证有效性（JWT 过期检查）
4. API 请求 → Header 携带 `Authorization: Bearer <token>`
5. 后端验证 token + 提取用户角色

### 路由守卫

```typescript
// 需要登录的页面
const authRoutes = ['/analysis/new', '/history', '/compare']

// 需要管理员权限的页面
const adminRoutes = ['/admin/config', '/admin/users']
```

### API 权限

| 接口 | 用户 | 管理员 |
|------|------|--------|
| 提交分析 | ✓ | ✓ |
| 查看自己的分析 | ✓ | ✓ |
| 查看所有分析 | ✗ | ✓ |
| 系统配置 | ✗ | ✓ |
| 用户管理 | ✗ | ✓ |

## 全中文化方案

### 三层翻译

1. **UI 界面** — Vue i18n，所有界面文字抽取到 `src/i18n/zh-CN.json`
2. **Agent 报告输出** — 通过 `config["output_language"] = "Chinese"` 控制，LLM 输出中文报告
3. **Agent 内部 Prompt** — 提供中文版 prompt 模板，通过配置切换（默认中文，可切英文以获得更准推理）

### i18n 文件结构

```
src/i18n/
├── zh-CN.json     # 中文（默认）
├── en-US.json     # 英文（备用）
└── index.ts       # i18n 配置
```

### Agent Prompt 中文化

在 `tradingagents/agents/` 目录下为每个 agent 提供中文 prompt 模板：

```python
# 例：tradingagents/agents/analysts/market_analyst.py
PROMPT_ZH = """你是一位技术分析师..."""
PROMPT_EN = """You are a market analyst..."""

def get_prompt(language="Chinese"):
    return PROMPT_ZH if language == "Chinese" else PROMPT_EN
```

通过 `config["agent_prompt_language"]` 控制使用哪套 prompt。

## 后端 API 设计

### 认证接口

```
POST   /api/auth/login          # 登录，返回 JWT
POST   /api/auth/register       # 注册（管理员可关闭开放注册）
GET    /api/auth/me              # 获取当前用户信息
PUT    /api/auth/password        # 修改密码
```

### 分析任务接口

```
POST   /api/analysis             # 创建并启动分析任务
GET    /api/analysis             # 获取分析列表（用户看自己的，管理员看所有）
GET    /api/analysis/{id}        # 获取单个分析详情
DELETE /api/analysis/{id}        # 删除分析记录
POST   /api/analysis/{id}/cancel # 取消运行中的分析
```

### 报告接口

```
GET    /api/reports/{id}                   # 获取报告详情
GET    /api/reports/{id}/export/pdf        # 导出 PDF
GET    /api/reports/{id}/export/markdown   # 导出 Markdown
GET    /api/reports/compare                # 对比多个报告
```

### 系统配置接口

```
GET    /api/config                # 获取系统配置
PUT    /api/config                # 更新系统配置
GET    /api/config/models/{provider}  # 获取提供商的模型列表
```

### 用户管理接口

```
GET    /api/users                 # 获取用户列表
POST   /api/users                 # 创建用户
PUT    /api/users/{id}            # 更新用户
PUT    /api/users/{id}/status     # 启用/禁用用户
DELETE /api/users/{id}            # 删除用户
```

### WebSocket 接口

```
WS     /ws/analysis/{task_id}    # 分析任务实时状态
```

## 数据模型

### User

```python
class User(Base):
    __tablename__ = "users"
    id: int              # 主键
    username: str         # 用户名（唯一）
    email: str            # 邮箱（唯一）
    password_hash: str    # bcrypt 哈希
    role: str             # "admin" | "user"
    is_active: bool       # 是否启用
    created_at: datetime
    last_login: datetime
```

### AnalysisTask

```python
class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"
    id: int              # 主键
    user_id: int         # 外键 → User
    ticker: str           # 股票代码
    analysis_date: str    # 分析日期
    status: str           # "pending" | "running" | "completed" | "failed" | "cancelled"
    config: JSON          # 分析配置快照（LLM、数据源、轮数等）
    signal: str           # 最终信号（Buy/Sell/Hold 等，完成后填入）
    return_pct: float     # 收益率（完成后填入）
    created_at: datetime
    completed_at: datetime
    report_dir: str       # 报告文件存储路径
```

### SystemConfig

```python
class SystemConfig(Base):
    __tablename__ = "system_config"
    id: int
    key: str              # 配置键（唯一）
    value: JSON           # 配置值
    updated_at: datetime
    updated_by: int       # 外键 → User
```

## 关键技术实现

### WebSocket 实时推送

后端在启动分析任务时，创建一个 WebSocket 广播通道。分析过程中，`TradingAgentsGraph` 的回调函数将状态推送到通道：

```python
# 后端：分析服务
class AnalysisService:
    async def run_analysis(self, task_id: int, config: dict):
        # 创建广播通道
        channel = f"analysis:{task_id}"

        # 包装回调，推送到 WebSocket
        callback = WebSocketCallbackHandler(channel)

        # 初始化 TradingAgentsGraph
        graph = TradingAgentsGraph(
            selected_analysts=config["analysts"],
            config=config,
            callbacks=[callback],
        )

        # 执行分析（在后台线程中运行）
        for chunk in graph.graph.stream(init_state, **args):
            # 每个 chunk 推送到 WebSocket
            await broadcast(channel, format_chunk(chunk))
```

### K 线图数据

通过 yfinance 获取 OHLCV 数据，传给前端 ECharts：

```python
@app.get("/api/stock/{ticker}/kline")
async def get_kline(ticker: str, period: str = "3mo"):
    data = yf.download(ticker, period=period)
    return {
        "dates": data.index.tolist(),
        "ohlc": data[["Open", "High", "Low", "Close"]].values.tolist(),
        "volumes": data["Volume"].tolist(),
    }
```

### Agent Prompt 中文化

在每个 agent 模块中维护双语 prompt：

```python
# tradingagents/agents/analysts/market_analyst.py
PROMPTS = {
    "Chinese": "你是一位专业的技术分析师...",
    "English": "You are a market analyst...",
}

def create_market_analyst(llm, config):
    language = config.get("agent_prompt_language", "Chinese")
    prompt = PROMPTS.get(language, PROMPTS["English"])
    # ... 创建 agent
```

## 部署方案

### 开发环境

```bash
# 后端
cd web/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 前端
cd web/frontend
npm install
npm run dev  # Vite dev server, 代理 API 到 localhost:8000
```

### 生产环境

```bash
# 构建前端
cd web/frontend
npm run build  # 输出到 dist/

# Nginx 配置
server {
    listen 80;
    server_name your-domain.com;

    # Vue 静态文件
    location / {
        root /path/to/web/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # FastAPI API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}

# 启动后端
cd web/backend
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker Compose（可选）

```yaml
version: '3.8'
services:
  nginx:
    image: nginx:alpine
    ports: ["80:80"]
    volumes:
      - ./web/frontend/dist:/usr/share/nginx/html
      - ./web/nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on: [backend]

  backend:
    build: ./web/backend
    ports: ["8000:8000"]
    env_file: .env
    volumes:
      - ./data:/app/data
```

## 实施计划概要

分 4 个阶段实施：

1. **后端基础** — FastAPI 框架、数据库模型、认证系统、核心 API
2. **前端框架** — Vue 项目搭建、路由、布局、登录页、仪表盘
3. **核心功能** — 新建分析表单、WebSocket 实时监控、分析报告页
4. **高级功能** — 历史记录、股票对比、系统配置、用户管理、全中文化

## 设计决策记录

| 决策 | 选择 | 原因 |
|------|------|------|
| 前端框架 | Vue 3 | 用户选择，中文社区友好 |
| UI 组件库 | Element Plus | Vue 3 生态最成熟的组件库，深色主题支持好 |
| 图表库 | ECharts | K 线图原生支持好，中文文档完善 |
| 数据库 | SQLite 起步 | 初期简单，通过 SQLAlchemy 可平滑切 PostgreSQL |
| 认证方式 | JWT | 无状态，适合前后端分离 |
| 实时通信 | WebSocket | 全双工，延迟低，适合流式推送 |
| 状态管理 | Pinia | Vue 3 官方推荐，比 Vuex 更简洁 |
