# MODULE_INVENTORY.md

## 外部代码库清单

> 声明: 以下外部代码库均以只读方式检视，未做任何修改。

### 路径灵活性说明 (MVP-0.1)

外部仓库是**可选的**本地参考仓库，CI 和默认流水线无需其存在即可运行。
如果不存在，`detect_external_repos()` 返回 `found=False`，不会报错。

外部仓库可能以不同的目录名存在，代码通过 `src/external_repos.py` 自动检测，
支持以下所有命名约定：

| 规范名称 | 支持的实际目录名 |
|---------|----------------|
| OpenClaw | `external/OpenClaw/`, `external/openclaw-main/`, `external/openclaw/` |
| TradingAgents | `external/TradingAgents/`, `external/TradingAgents-main/`, `external/tradingagents/` |

通过 `src.external_repos.detect_external_repos()` 可以安全地探测路径，
**不会导入任何外部代码**。

---

## external/OpenClaw (规范名 OpenClaw)

### 语言与生态

- **语言**: TypeScript / JavaScript (Node.js)
- **版本**: 2026.6.2
- **包管理**: pnpm / npm
- **定位**: 多渠道 AI 网关，支持 150+ 消息通道（Slack、Discord、Telegram、WeChat、飞书等）

### 关键目录与文件

```
openclaw-main/
├── extensions/          # 150+ 渠道集成（每个渠道一个独立目录）
│   ├── slack/src/channel.ts         # Slack 渠道集成示例
│   ├── clickclack/src/gateway.ts    # 网关模式示例
│   ├── codex/src/app-server/
│   │   ├── attempt-notifications.ts # 通知尝试处理
│   │   └── notification-correlation.ts # 通知与会话关联
│   └── device-pair/notify.ts        # 设备配对通知
├── src/                 # 核心 TypeScript 源码
├── packages/            # 共享包
├── apps/                # 应用程序
├── skills/              # 技能/插件
└── openclaw.mjs         # 主入口
```

### 通知/渠道/网关相关代码

- **网关模式**: 每个渠道（extensions/<channel>/src/gateway.ts）实现入站/出站适配器
- **通知关联**: `notification-correlation.ts` 将通知与原始会话对应
- **多渠道路由**: 通过 OpenClaw 核心路由器，一条消息可分发到多个渠道

### 可能的适配策略

```
[ card_payload.json ] → [ OpenClaw REST API ] → [ 飞书/微信/Slack/Discord ]

在 MVP 中：
  - card_builder.py 生成 card_payload.json
  - openclaw_adapter.py 负责将来对接 OpenClaw REST 端点
  - OpenClaw 作为 sidecar 服务运行（docker-compose）
  - 无需直接 Python 导入 TypeScript 代码
```

### 依赖风险

| 风险 | 说明 |
|------|------|
| 大型 monorepo | 150+ extensions，vendoring 不可行 |
| 构建基础设施 | 需要 Node.js + pnpm + TypeScript 编译 |
| 渠道 API Token | 各渠道需独立配置密钥（飞书、Slack 等） |
| 网络依赖 | 所有通知均需真实网络连接 |

### 安全风险

- 扩展可能持有第三方渠道 API Token，需安全存储
- MVP 禁止使用，避免意外发送真实消息

### MVP 未直接导入的原因

1. OpenClaw 是 TypeScript/Node.js 生态，Python 不能直接 import
2. 需要运行 OpenD 守护进程或 REST 服务桥
3. MVP 为纯离线、无网络环境
4. external/ 目录为只读参考，不可修改

---

## external/TradingAgents (规范名 TradingAgents)

### 语言与生态

- **语言**: Python 3.11+
- **框架**: LangGraph（多智能体编排）
- **版本**: 0.2.5
- **定位**: 多智能体 LLM 金融交易框架，含 bull/bear 辩论、风险辩论、结构化输出

### 关键目录与文件

```
TradingAgents-main/
├── tradingagents/
│   ├── agents/
│   │   ├── analysts/               # 基本面、市场、新闻、情绪、社交媒体分析师
│   │   ├── managers/
│   │   │   └── research_manager.py # 辩论综合 → 投资计划（Pydantic 结构化输出）
│   │   ├── researchers/
│   │   │   ├── bull_researcher.py  # 多头研究员
│   │   │   └── bear_researcher.py  # 空头研究员
│   │   ├── risk_mgmt/
│   │   │   ├── aggressive_debator.py  # 激进风险辩论者
│   │   │   ├── neutral_debator.py     # 中性风险辩论者
│   │   │   └── conservative_debator.py # 保守风险辩论者
│   │   ├── trader/                 # 交易员智能体
│   │   └── utils/
│   │       └── schemas.py          # Pydantic 模型（ResearchPlan, TraderAction, PortfolioRating）
│   ├── dataflows/                  # 数据流（Alpha Vantage, yfinance, Reddit, StockTwits）
│   ├── graph/
│   │   └── trading_graph.py        # LangGraph 主编排入口
│   └── llm_clients/                # 多 LLM 提供商支持
├── cli/main.py                     # Rich CLI 入口
├── main.py                         # 直接 Python 用法示例
└── requirements.txt                # 依赖列表
```

### 智能体/辩论/推理相关代码

**辩论架构**:
```
Bull Researcher + Bear Researcher
          ↓ 辩论
  Research Manager (结构化输出: ResearchPlan)
          ↓
    Trader (Buy/Hold/Sell)
          ↓
  Aggressive + Neutral + Conservative Debators
          ↓
  Portfolio Manager (最终决策)
```

**可能的入口点**:
- `main.py`: `TradingAgentsGraph` API 直接使用
- `cli/main.py`: Rich CLI 运行
- `tradingagents/graph/trading_graph.py`: LangGraph 编排

### 可能的适配策略

```python
# 在 src/reasoning_layer/tradingagents_adapter.py 中：
# 1. 检测 TradingAgents 是否可导入
# 2. 若可用且有 LLM API Key → 调用 TradingAgentsGraph
# 3. 若不可用 → 回退到 MockDebateAdapter

# MVP 中始终回退到 MockDebateAdapter：
#   因为 TradingAgents 需要 LLM API Key + 外部数据源
```

### 依赖风险

| 风险 | 说明 |
|------|------|
| LangGraph | 需要 pip install langgraph，版本兼容性风险 |
| LLM API Key | 需要 OpenAI/Gemini/Anthropic Key |
| 外部数据源 | Alpha Vantage、yfinance、Reddit API 有频率限制 |
| 网络依赖 | 所有数据流均需真实网络 |
| 响应时间 | 多智能体辩论可能需要数分钟 |

### 安全风险

- LLM API Key 不可提交到代码仓库
- 外部数据源可能返回不准确信息
- 多智能体系统存在"幻觉"风险，风控层必须有最终决策权

### MVP 回退到 MockDebateAdapter 的原因

1. TradingAgents 需要 LLM API Key（MVP 禁止使用真实 API）
2. 需要外部网络数据（MVP 为离线 MOCK 模式）
3. LangGraph 等重型依赖可能影响 MVP 轻量目标
4. 即使 TradingAgents 输出 BUY，风控层仍会因 MOCK 数据而拦截
5. Mock 适配器完全确定性，便于测试和审计

---

## 声明

- external/OpenClaw (openclaw-main) 和 external/TradingAgents (TradingAgents-main) 均以**只读参考**方式检视
- **未修改任何 external/ 目录下的文件**
- external/OpenClaw 参考用途：通知/渠道/网关设计思路
- external/TradingAgents 参考用途：多智能体辩论/推理架构思路
- 路径检测通过 `src/external_repos.py` 实现，支持多种命名约定，不执行任何导入
