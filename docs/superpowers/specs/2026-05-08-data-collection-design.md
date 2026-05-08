# 数据采集管理系统设计文档

## 概述

为TradingAgents A股平台构建数据采集管理系统，实现：本地SQLite数据存储、管理员采集控制、增量同步、数据校验、字段映射、异步高性能采集。Agent从本地DB读取数据，与API采集完全解耦。

## 架构决策

| 决策 | 选择 | 原因 |
|------|------|------|
| 数据流模式 | 方案A：完全解耦 | Agent只读DB，采集独立，职责分离最干净 |
| 存储方式 | 每个数据类别独立表 | 字段固定、类型明确、可建索引约束 |
| 采集器粒度 | 每个AKShare接口一个采集器 | 参数独立、故障隔离、易于维护 |
| 调度方式 | 仅手动触发（MVP） | 先跑通核心流程，定时调度后续迭代 |
| Agent读取方式 | 新增sqlite vendor | @tool函数零改动，自动优先读本地数据 |

## 架构总览

```
┌─────────────────────────────────────────────────────────────────┐
│                    管理员前端 (DataCollect.vue)                   │
│  采集器列表 → 配置参数 → 触发采集 → 查看日志 → 数据统计        │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP API
┌───────────────────────────▼─────────────────────────────────────┐
│                    FastAPI 后端                                   │
│  /api/collectors/*  →  CollectorService  →  SQLite DB            │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│              tradingagents/collectors/                            │
│  BaseCollector → 18个采集器实现 → map_fields → validate          │
│       │                                                          │
│       ▼                                                          │
│  AKShare API (ak.stock_zh_a_hist, ak.stock_margin_sse, ...)     │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│              Agent读取链路（零改动）                               │
│  Agent → @tool → route_to_vendor("sqlite") → SQLite DB          │
│                     ↓ 未命中时降级                                │
│              route_to_vendor("akshare") → AKShare API            │
└─────────────────────────────────────────────────────────────────┘
```

## 数据库设计

### 元数据表

#### collector_registry（采集器注册表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键 |
| name | TEXT NOT NULL UNIQUE | 唯一标识，如 "stock_zh_a_hist" |
| display_name | TEXT NOT NULL | 中文名，如 "A股日线行情" |
| category | TEXT NOT NULL | 所属类别 |
| description | TEXT | 描述 |
| params_schema | JSON NOT NULL | 可调参数的JSON Schema |
| default_params | JSON NOT NULL | 默认参数值 |
| target_table | TEXT NOT NULL | 写入哪张表 |
| akshare_func | TEXT NOT NULL | AKShare函数名 |
| is_enabled | BOOLEAN DEFAULT TRUE | 是否启用 |
| created_at | DATETIME | 创建时间 |

#### collection_log（采集任务日志表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键 |
| collector_id | INTEGER FK | 关联collector_registry |
| status | TEXT NOT NULL | running/success/failed/partial |
| params | JSON | 本次使用的参数 |
| records_count | INTEGER DEFAULT 0 | 采集条数 |
| error_message | TEXT | 错误信息 |
| started_at | DATETIME | 开始时间 |
| completed_at | DATETIME | 完成时间 |
| duration_ms | INTEGER | 耗时毫秒 |

### 数据表（约15张，按类别独立）

每张数据表通用结构：
- 业务字段（按类别不同）
- `collected_at` DATETIME — 数据采集时间戳
- `UNIQUE` 约束 — 支持增量去重（UPSERT）

#### stock_ohlcv（OHLCV行情）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 日期 |
| open/high/low/close | REAL | OHLC价格 |
| volume | REAL | 成交量 |
| turnover_rate | REAL | 换手率 |
| collected_at | DATETIME | 采集时间 |
| UNIQUE(symbol, date) | | |

#### stock_fundamentals（财务指标）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 报告期 |
| pe_ttm, pb, ps_ttm | REAL | 估值指标 |
| roe, eps | REAL | 盈利指标 |
| market_cap | REAL | 总市值 |
| ... | | 其他财务指标 |
| UNIQUE(symbol, date) | | |

#### stock_balance_sheet（资产负债表）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 报告期 |
| total_assets | REAL | 总资产 |
| total_liabilities | REAL | 总负债 |
| current_ratio | REAL | 流动比率 |
| debt_ratio | REAL | 资产负债率 |
| goodwill | REAL | 商誉 |
| ... | | 其他字段 |
| UNIQUE(symbol, date) | | |

#### stock_cashflow（现金流量表）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 报告期 |
| operating_cashflow | REAL | 经营现金流 |
| investing_cashflow | REAL | 投资现金流 |
| financing_cashflow | REAL | 筹资现金流 |
| free_cashflow | REAL | 自由现金流 |
| UNIQUE(symbol, date) | | |

#### stock_income_statement（利润表）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 报告期 |
| revenue | REAL | 营收 |
| net_profit | REAL | 净利润 |
| gross_margin | REAL | 毛利率 |
| net_margin | REAL | 净利率 |
| deducted_net_profit | REAL | 扣非净利润 |
| UNIQUE(symbol, date) | | |

#### stock_news（新闻）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT | 股票代码（全局新闻可为空） |
| title | TEXT NOT NULL | 标题 |
| content | TEXT | 内容/摘要 |
| source | TEXT | 来源 |
| publish_time | TEXT | 发布时间 |
| url | TEXT | 链接 |
| UNIQUE(symbol, title, publish_time) | | |

#### stock_insider_transactions（内部人交易）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| insider_name | TEXT | 内部人姓名 |
| role | TEXT | 职务 |
| transaction_type | TEXT | 增持/减持 |
| quantity | REAL | 数量 |
| price | REAL | 价格 |
| transaction_date | TEXT | 交易日期 |
| UNIQUE(symbol, insider_name, transaction_date) | | |

#### stock_lhb（龙虎榜）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 上榜日期 |
| reason | TEXT | 上榜原因 |
| net_buy_amount | REAL | 净买入额 |
| buy_seats | TEXT | 买入席位 |
| sell_seats | TEXT | 卖出席位 |
| UNIQUE(symbol, date) | | |

#### stock_margin（融资融券）

| 字段 | 类型 | 说明 |
|------|------|------|
| market | TEXT NOT NULL | "SSE"/"SZSE" |
| date | TEXT NOT NULL | 日期 |
| margin_buy | REAL | 融资买入额 |
| margin_balance | REAL | 融资余额 |
| short_sell | REAL | 融券卖出量 |
| short_balance | REAL | 融券余额 |
| UNIQUE(market, date) | | |

#### stock_northbound（北向资金）

| 字段 | 类型 | 说明 |
|------|------|------|
| date | TEXT NOT NULL | 日期 |
| net_buy | REAL | 当日净买入 |
| cumulative_net_buy | REAL | 累计净买入 |
| UNIQUE(date) | | |

#### stock_block_trade（大宗交易）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 交易日期 |
| price | REAL | 成交价 |
| close_price | REAL | 收盘价 |
| premium_rate | REAL | 溢价率 |
| volume | REAL | 成交量 |
| buyer | TEXT | 买方 |
| seller | TEXT | 卖方 |
| UNIQUE(symbol, date) | | |

#### stock_pledge（股权质押）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| pledge_ratio | REAL | 质押比例 |
| pledge_shares | REAL | 质押股数 |
| warning_line | REAL | 预警线 |
| close_line | REAL | 平仓线 |
| UNIQUE(symbol) | | |

#### stock_institutional（机构持仓）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 报告期 |
| fund_holding_ratio | REAL | 基金持仓比例 |
| institution_count | INTEGER | 机构数量 |
| UNIQUE(symbol, date) | | |

#### stock_sector（板块/行业）

| 字段 | 类型 | 说明 |
|------|------|------|
| sector_code | TEXT NOT NULL | 板块代码 |
| sector_name | TEXT | 板块名称 |
| change_pct | REAL | 涨跌幅 |
| leading_stock | TEXT | 领涨股票 |
| date | TEXT NOT NULL | 日期 |
| UNIQUE(sector_code, date) | | |

#### stock_dividend（分红历史）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| year | TEXT | 年份 |
| dividend_per_share | REAL | 每股分红 |
| dividend_yield | REAL | 股息率 |
| ex_dividend_date | TEXT | 除权除息日 |
| UNIQUE(symbol, year) | | |

#### stock_weibo_sentiment（微博情绪）

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | TEXT NOT NULL | 股票代码 |
| date | TEXT NOT NULL | 日期 |
| sentiment_score | REAL | 情绪分数 |
| mention_count | INTEGER | 提及次数 |
| UNIQUE(symbol, date) | | |

## 采集器架构

### 目录结构

```
tradingagents/collectors/
    __init__.py
    base.py                   ← BaseCollector抽象基类
    registry.py               ← 采集器自动注册
    field_maps.py             ← 字段映射定义
    validators.py             ← 校验规则
    implementations/
        stock_ohlcv.py        ← stock_zh_a_hist
        stock_indicators.py   ← 技术指标（从OHLCV计算）
        fundamentals_ind.py   ← stock_financial_analysis_indicator_em
        balance_sheet.py      ← stock_balance_sheet_by_report_em
        cashflow.py           ← stock_cash_flow_sheet_by_report_em
        income_statement.py   ← stock_profit_sheet_by_report_em
        news.py               ← stock_news_em
        insider.py            ← stock_hold_management_detail_em
        lhb.py                ← stock_lhb_detail_em
        margin_sse.py         ← stock_margin_sse
        margin_szse.py        ← stock_margin_szse
        northbound.py         ← stock_hsgt_hist_em
        block_trade.py        ← stock_dzjy_mrmx
        pledge.py             ← stock_gpzy_pledge_ratio_em
        institutional.py      ← stock_institute_hold
        sector.py             ← stock_board_industry_name_em
        dividend.py           ← stock_fhps_em
        weibo.py              ← stock_js_weibo_report
```

### BaseCollector

```python
class BaseCollector:
    name: str              # 唯一标识
    display_name: str      # 中文名
    category: str          # 所属类别
    target_table: str      # 写入的表名
    params_schema: dict    # 参数的JSON Schema
    
    async def collect(self, params: dict) -> pd.DataFrame:
        """执行采集，返回DataFrame"""
        raise NotImplementedError
    
    async def collect_incremental(self, params: dict, last_sync: datetime) -> pd.DataFrame:
        """增量采集：只拉取last_sync之后的数据"""
        raise NotImplementedError
    
    def validate(self, df: pd.DataFrame) -> ValidationResult:
        """校验采集到的数据"""
        raise NotImplementedError
    
    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """字段映射：供应商原始字段 → 标准化字段"""
        raise NotImplementedError
```

## 字段映射层

### 标准字段定义（TABLE_SCHEMAS）

每张数据表在 `field_maps.py` 中定义标准字段名和类型。

### 供应商映射（AKSHARE_FIELD_MAPS）

每个AKShare接口的原始字段名到标准字段名的映射字典。

换数据源时：新增映射字典，采集器切换映射，标准字段名不变，Agent代码零改动。

## 数据校验

### 采集时校验（入库前）

- 必填字段不为空
- 数值在合理范围内（PE不可能-1000，成交量不为负）
- OHLC逻辑校验（high >= open/close, low <= open/close）
- 日期连续性检查

校验结果入库但不阻断采集——标记warning让管理员决定。

### AKShare交叉验证（抽样）

用东财+腾讯两个接口比对收盘价，偏差超过0.1%则告警。

### 定期巡检（后台任务）

遍历所有数据表，执行全量校验，生成质量报告。

## 服务层与API

### CollectorService

```python
async def list_collectors(db) -> list[dict]
async def run_collector(db, name, params, force=False) -> CollectionLog
async def run_category(db, category, params=None, force=False) -> list[CollectionLog]
async def run_all(db, force=False) -> list[CollectionLog]
def get_collection_logs(db, collector_name=None, limit=50) -> list
def get_data_stats(db) -> dict
```

### API端点（全部需要管理员权限）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/collectors | 列出所有采集器 |
| GET | /api/collectors/{name} | 获取单个采集器详情 |
| POST | /api/collectors/{name}/run | 执行采集（?force=true强制同步） |
| POST | /api/collectors/category/{cat}/run | 按类别批量执行 |
| POST | /api/collectors/run-all | 执行所有采集器 |
| GET | /api/collectors/logs | 采集日志 |
| GET | /api/collectors/stats | 数据统计概览 |
| PUT | /api/collectors/{name}/config | 更新采集器参数配置 |
| PUT | /api/collectors/{name}/toggle | 启用/禁用采集器 |

## 管理员前端页面

路由：`/admin/collectors`

页面包含：
- 概览卡片（总采集器数、启用数、今日采集、数据量）
- 分类Tab过滤
- 采集器列表表格（名称、状态、最后采集、条数、操作按钮）
- 配置弹窗（根据params_schema动态渲染表单）
- 采集日志表格

## Agent集成

新增 `sqlite` vendor到 `interface.py`：
- VENDOR_LIST中sqlite排第一（最优先）
- VENDOR_METHODS每个方法加sqlite入口
- 默认data_vendors全部改为"sqlite"
- SQLiteVendor读DB，未命中时DataNotFoundError触发降级到akshare
- @tool函数零改动
