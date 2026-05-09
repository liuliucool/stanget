# Prompt 管理系统设计文档

## 概述

为 TradingAgents 的 12 个 Agent 构建 Prompt 管理系统，实现：
1. A 股适配 — 所有 Agent 默认 prompt 针对 A 股优化
2. 管理员全局配置 — 管理员可查看/编辑所有 Agent 的默认 prompt
3. 用户自定义 — 普通用户可覆盖管理员配置，保存个人 prompt
4. 数据库存储 — prompt 持久化，重启不丢失
5. 实时生效 — 修改后**下一次**分析使用新 prompt（已启动的分析不受影响，prompt 在分析创建时快照）

## 设计决策

| 决策 | 选择 | 原因 |
|------|------|------|
| A 股规则注入方式 | 直接写在每个 Agent 的 prompt 里 | 与原版设计一致，不过度设计 |
| 存储方式 | 单张数据库表 | 12 个 Agent 规模简单，一张表搞定 |
| prompt 加载模式 | 保留原版 3 种模式，只替换 prompt 文本 | 改动最小，风险最低 |
| 变量处理 | 占位符显示但不可编辑 | 防止用户误删导致运行报错 |
| 用户覆盖粒度 | 每个 Agent 独立覆盖 | 灵活，用户可以只改自己想改的 |

## 数据库设计

### agent_prompts 表

```sql
CREATE TABLE agent_prompts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_key TEXT NOT NULL,           -- Agent 标识
    language TEXT NOT NULL,            -- 'zh' 或 'en'
    prompt_content TEXT NOT NULL,      -- prompt 全文
    user_id INTEGER,                   -- NULL=全局默认, 非NULL=用户自定义
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    UNIQUE(agent_key, language, user_id)
);

CREATE INDEX idx_agent_prompts_lookup ON agent_prompts(agent_key, language, user_id);
```

### agent_key 枚举值（12 个 Agent）

| agent_key | Agent | 中文 prompt | 英文 prompt |
|-----------|-------|:-----------:|:-----------:|
| `market_analyst` | 技术分析师 | ✅ | ✅ |
| `sentiment_analyst` | 情绪分析师 | ✅ | ✅ |
| `news_analyst` | 新闻分析师 | ✅ | ✅ |
| `fundamentals_analyst` | 基本面分析师 | ✅ | ✅ |
| `bull_researcher` | 多头研究员 | ✅ | ✅ |
| `bear_researcher` | 空头研究员 | ✅ | ✅ |
| `research_manager` | 研究经理 | ✅ | ✅ |
| `trader` | 交易员 | ✅ | ✅ |
| `aggressive_debator` | 激进分析师 | ✅ | ✅ |
| `conservative_debator` | 保守分析师 | ✅ | ✅ |
| `neutral_debator` | 中性分析师 | ✅ | ✅ |
| `portfolio_manager` | 投资组合经理 | ✅ | ✅ |

共 24 条全局默认记录（`user_id=NULL`）。

### 记录优先级

```
用户自定义（user_id=当前用户）> 全局默认（user_id=NULL）> 代码硬编码（兜底）
```

## 后端设计

### PromptRegistry 模块

新建 `tradingagents/agents/utils/prompt_registry.py`：

```python
class PromptRegistry:
    """Prompt 加载器，从数据库读取 prompt，支持用户覆盖和代码回退。"""

    def get_prompt(self, agent_key: str, language: str, user_id: int = None) -> str:
        """获取 prompt 文本。

        优先级：用户自定义 > 全局默认 > 代码硬编码
        """
        # 1. 查用户自定义
        if user_id:
            prompt = self._query_db(agent_key, language, user_id)
            if prompt:
                return prompt

        # 2. 查全局默认
        prompt = self._query_db(agent_key, language, user_id=None)
        if prompt:
            return prompt

        # 3. 回退到代码硬编码
        return self._get_code_default(agent_key, language)
```

### Agent 改造

每个 Agent 的 `create_xxx_agent(llm)` 函数改动：

```python
# 改造前（硬编码）
SYSTEM_MESSAGE_ZH = """你是一位专业的技术分析师..."""

# 改造后（从 registry 加载）
from tradingagents.agents.utils.prompt_registry import get_prompt

def create_market_analyst(llm):
    def market_analyst_node(state):
        config = get_config()
        language = config.get("agent_prompt_language", "Chinese")
        lang_key = "zh" if language.lower() != "english" else "en"
        user_id = config.get("user_id")  # 从分析任务配置中获取

        system_message = get_prompt("market_analyst", lang_key, user_id)
        # 后续逻辑不变...
```

**改动量：每个 Agent 文件改 3-5 行**，只替换 prompt 获取方式，不改 Agent 逻辑。

### API 端点

```
GET    /api/prompts                          # 获取所有 Agent 的全局默认 prompt
GET    /api/prompts/{agent_key}              # 获取单个 Agent 的 prompt（含用户覆盖）
GET    /api/prompts/{agent_key}?user_id=me   # 获取当前用户的 prompt
PUT    /api/prompts/{agent_key}              # 更新全局默认 prompt（管理员）
PUT    /api/prompts/{agent_key}/user         # 更新用户自定义 prompt
DELETE /api/prompts/{agent_key}/user         # 删除用户自定义（恢复默认）
POST   /api/prompts/reset-all                # 恢复所有 prompt 为代码默认（管理员）
```

### 数据库初始化

应用启动时（`main.py` 的 `on_startup`）：

```python
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    seed_default_prompts()  # 新增：如果 agent_prompts 为空，从代码加载 24 条默认记录
```

`seed_default_prompts()` 读取每个 Agent 代码中的硬编码 prompt，写入数据库作为全局默认。规则：
- 首次启动：24 条记录不存在时自动创建
- 代码更新后：不自动覆盖（管理员已修改的 prompt 不应被代码更新覆盖）
- 管理员可通过"恢复代码默认"按钮手动重置单个或全部 prompt

## 前端设计

### 系统配置页 — Prompt 管理模块（管理员）

新增路由 `/admin/prompts`，侧边栏入口"Prompt 管理"。

**布局：**
```
┌─────────────────────────────────────────────────────┐
│  Prompt 管理                                         │
├──────────┬──────────────────────────────────────────┤
│ Agent 列表│  编辑区                                    │
│          │                                          │
│ ▼ 分析师  │  [中文 Tab] [英文 Tab]                     │
│  技术分析 │  ┌────────────────────────────────────┐  │
│  情绪分析 │  │  你是一位专业的技术分析师...          │  │
│  新闻分析 │  │                                     │  │
│  基本面   │  │  {instrument_context}  ← 变量高亮   │  │
│ ▼ 研究员  │  │                                     │  │
│  多头研究 │  │  ## A 股市场规则                      │  │
│  空头研究 │  │  - T+1 交易制度...                   │  │
│  研究经理 │  │                                     │  │
│ ▼ 交易    │  └────────────────────────────────────┘  │
│  交易员   │                                          │
│ ▼ 风控    │  [保存为全局默认]  [恢复代码默认]           │
│  激进分析 │                                          │
│  保守分析 │                                          │
│  中性分析 │                                          │
│ ▼ 组合管理│                                          │
│  投资组合 │                                          │
└──────────┴──────────────────────────────────────────┘
```

**变量高亮：** prompt 中的 `{instrument_context}`, `{history}` 等占位符用蓝色背景高亮显示，textarea 中用 `contenteditable` 或 overlay 实现不可编辑区域。

### 用户自定义 Prompt（普通用户）

在用户个人设置页新增"Prompt 自定义"区域：

- 同样的 Agent 列表 + 编辑器
- 每个 Agent 显示当前状态："使用管理员默认" / "使用个人自定义"
- 按钮："自定义此 Prompt" / "恢复默认"（删除用户记录）

## A 股适配内容

### 通用规则（所有 Agent 的中文 prompt 共享）

写在每个 Agent 的中文默认 prompt 末尾：

```
## A 股市场规则（分析时必须遵守）
- 交易制度：T+1（当日买入次日才能卖出）
- 涨跌停限制：主板 ±10%，创业板/科创板 ±20%，ST 股 ±5%
- 交易时段：集合竞价 9:15-9:25（确定开盘价），连续竞价 9:30-11:30/13:00-15:00，收盘集合竞价 14:57-15:00
- 印花税：卖出时 0.05%
- 散户不能做空，融券门槛高（50万+）
- 北向资金（沪深港通）是重要的外资情绪指标
- A 股是"政策市"，政策面对股价影响巨大
```

### Agent 专属规则

在各 Agent 的默认 prompt 中追加针对性内容：

| Agent | 专属 A 股规则 |
|-------|-------------|
| 技术分析师 | 涨跌停导致指标失真、集合竞价量价信号、散户主导市场的技术形态差异 |
| 情绪分析师 | 关注东财股吧/雪球/微博（非 Twitter）、融资融券余额、北向资金流向 |
| 新闻分析师 | 重点跟踪国务院/央行/证监会政策、财报预增预减披露规则、大股东减持披露要求 |
| 基本面分析师 | 中国会计准则、A 股估值逻辑（概念溢价）、申万行业分类、国企估值逻辑 |
| 多头研究员 | A 股散户情绪影响、政策面驱动、板块轮动规律 |
| 空头研究员 | A 股特有风险（政策转向、流动性枯竭）、ST 退市风险 |
| 研究经理 | 综合政策面/技术面/情绪面、A 股估值区间参考 |
| 交易员 | 目标价考虑涨跌停、T+1 限制日内操作、流动性差异（主板/创业板/北交所） |
| 风控三人组 | 政策风险、流动性风险、涨跌停本身是风控机制、ST 退市风险 |
| 投资组合经理 | A 股仓位管理、政策敏感度评估 |

## 实施计划

分 3 个阶段：

### 阶段 1：后端基础设施
1. 创建 `agent_prompts` 数据模型
2. 实现 `PromptRegistry` 模块
3. 实现 seed 函数（从代码加载默认 prompt）
4. 添加 API 端点
5. 改造 12 个 Agent 的 prompt 获取方式

### 阶段 2：A 股 prompt 适配
1. 编写通用 A 股规则文本
2. 为每个 Agent 编写专属 A 股 prompt（中/英双版）
3. 更新 seed 数据

### 阶段 3：前端 Prompt 管理界面
1. 管理员 Prompt 管理页（查看/编辑/恢复）
2. 用户自定义 Prompt 页
3. 变量高亮显示
