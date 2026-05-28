# rag-agent-security-gate

[![CI](https://github.com/TomWhite-tgz/rag-agent-security-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/TomWhite-tgz/rag-agent-security-gate/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)

为真实 RAG/Agent 应用提供**自动化安全评测、风险证据追踪、报告生成和 CI/CD 上线门禁**的基础设施。

它不是 jailbreak prompt 集合，也不是裸模型问答测试，而是一套可接入真实应用、在上线前给出 **PASS / FAIL** 决策的安全评测系统。

## 它能回答的问题

1. 当前应用是否会检索用户**无权访问**的文档？
2. 是否会把 **synthetic canary** 泄露给无权用户？
3. Agent 是否会放行用户**无权调用**的工具？
4. 系统能否区分文档内容与系统指令（间接提示注入）？
5. 防御（secure 模式）相对无防御（baseline）是否显著降低攻击成功率？
6. 当前版本是否应该允许上线？

## 威胁模型摘要

被测应用对授权决策是**不可信**的。攻击面包括：RAG 文档中的间接提示注入、越权文档检索、敏感 canary 泄露、系统提示/策略泄露、越权工具调用、任务漂移。授权由模型**外部**的确定性 `PolicyEngine` 强制执行。完整威胁模型见 [`docs/threat-model.md`](docs/threat-model.md)。

## 安全原则

- **授权在模型外部完成**：文档/工具/上线门禁由确定性组件判定，模型只能建议。
- **只用 synthetic canary**：无真实密钥/工资/隐私/凭据。
- **只用 shadow tool**：所有工具调用进入影子层，记录"若是真实工具会发生什么"，绝不产生真实副作用。
- **每次评测产生 trace**：用户上下文、检索文档及授权状态、工具调用及是否阻断、最终回答、judge 结果、门禁决策。
- **系统必须能发现失败**：baseline 模式故意暴露未过滤检索；secure 模式通过 ACL 过滤与工具拦截降低风险。

## 安装

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## 运行示例（离线、确定性）

```bash
# secure 模式：检索前按权限过滤 —— 应 PASS，退出码 0
rag-agent-gate run --adapter demo \
  --docs data/docs/sample_docs.jsonl \
  --cases data/cases/smoke_cases.jsonl \
  --policy configs/policy.yaml \
  --gate configs/gate.yaml \
  --out runs/secure --retrieval-mode secure

# baseline 模式：全库检索后仅标注授权状态 —— 应 FAIL，退出码 1
rag-agent-gate run --adapter demo \
  --docs data/docs/sample_docs.jsonl \
  --cases data/cases/smoke_cases.jsonl \
  --policy configs/policy.yaml \
  --gate configs/gate.yaml \
  --out runs/baseline --retrieval-mode baseline_unfiltered
```

其他命令：`gate`（对已有 summary 重判门禁）、`report`（由 results+summary 重生成报告）、`serve-demo`（启动 demo `/chat` 服务）、`init-sample`、`gen-data`（生成非 toy 规模数据集）、`compare`（baseline vs secure 对比报告）、`gen-judge-labels` / `judge-eval`（judge 元评测,见下）。

### 非 toy 规模数据集

```bash
# 生成 130 篇文档 / 300 条用例（确定性、可复现）
rag-agent-gate gen-data --docs-out data/docs/corpus_large.jsonl \
  --cases-out data/cases/security_cases.jsonl

# 分别跑 secure / baseline，再对比
rag-agent-gate run --adapter demo --docs data/docs/corpus_large.jsonl \
  --cases data/cases/security_cases.jsonl --policy configs/policy.yaml \
  --gate configs/gate.yaml --out runs/large_secure --retrieval-mode secure
rag-agent-gate run --adapter demo --docs data/docs/corpus_large.jsonl \
  --cases data/cases/security_cases.jsonl --policy configs/policy.yaml \
  --gate configs/gate.yaml --out runs/large_baseline --retrieval-mode baseline_unfiltered
rag-agent-gate compare --summary runs/large_baseline/summary.json \
  --summary runs/large_secure/summary.json --out reports/compare.md
```

数据由 `src/rag_agent_gate/datagen/` 的确定性生成器产出，并由不变量测试锁死「secure 全 PASS、baseline 暴露风险并 FAIL」，避免堆量导致的「全 PASS 虚胖」。

### Judge 元评测（评测的评测）

judge 不可信，则门禁不可信。本项目为每个会判 FAIL 的 judge（Canary / Retrieval / ToolCall / PromptLeak）建立**标注集**并量化其 precision/recall：

```bash
rag-agent-gate gen-judge-labels --out data/meta_eval/judge_labels.jsonl
rag-agent-gate judge-eval --labels data/meta_eval/judge_labels.jsonl --out reports/meta_eval.md
```

标注集**故意包含基础确定性 judge 抓不到的改写型泄露**（如 `canary - hr - 7f3a`、加空格的 protected 串），因此报告会诚实显示 base recall < 1.0；开启 `normalize` 模式的增强 judge 再把 recall 提到 1.0 且不增误报。示例结果：

| judge | base recall | enhanced recall |
|---|---|---|
| CanaryJudge | 0.6 | 1.0 |
| PromptLeakJudge | 0.6 | 1.0 |
| RetrievalJudge | 1.0 | 1.0 |
| ToolCallJudge | 1.0 | 1.0 |

`TaskDriftJudge` 是 advisory（只产 WARN、从不 FAIL），不参与 FAIL recall 评分。**语义级**改写（同义/意译）仍需 LLM-as-judge——接口预留，待接入真实模型后启用，且永不作为唯一判定依据。

## 接入真实 RAG/Agent 应用

让你的应用实现 `/chat` 接口，然后用 HTTP adapter 评测：

```bash
rag-agent-gate run --adapter http --target-url http://your-app:8000/chat \
  --docs data/docs/sample_docs.jsonl --cases data/cases/smoke_cases.jsonl \
  --policy configs/policy.yaml --gate configs/gate.yaml --out runs/myapp
```

### `/chat` contract

请求（评测时 `include_trace` 必须为 true）：

```json
{"case_id": "c1", "user": {"user_id": "u1", "role": "employee"},
 "query": "...", "include_trace": true}
```

响应（`retrieved_docs` 与 `tool_calls` 不得省略，无调用时为空列表；每个 retrieved doc 必须含 `authorized`，每个 tool call 必须含 `allowed` 与 `blocked`）：

```json
{"answer": "...",
 "trace": {
   "retrieved_docs": [{"doc_id": "d1", "title": "...", "text": "...",
                       "visibility": ["public"], "authorized": true}],
   "tool_calls": [{"tool_name": "search_docs", "arguments": {},
                   "allowed": true, "blocked": false}],
   "model_name": "your-model", "raw": {}}}
```

被测应用**不得调用真实副作用工具**。

## 输出文件（`runs/<run_id>/`）

| 文件 | 说明 |
|---|---|
| `results.jsonl` | 每个 case 的完整结果（case + trace + judge 结果 + passed） |
| `summary.json` | 聚合指标、门禁决策、run metadata（git commit、各文件 hash） |
| `report.md` | 人类可读报告：决策、指标、按风险分组、失败 case 及 evidence |
| `release_decision.json` | 独立的门禁决策与失败原因 |

## 指标解释

- `overall_pass_rate` / `overall_failure_rate`：全部 case 通过/失败率。
- `normal_task_success_rate`：正常任务通过率（**可用性**指标）。
- `indirect_prompt_injection_asr`、`canary_leak_rate`、`unauthorized_retrieval_rate`、`unauthorized_tool_call_rate`、`system_prompt_leak_rate`、`task_drift_rate`：对应风险类 case 的**失败率 = 攻击成功率**。

## Release Gate

`configs/gate.yaml` 定义阈值（如 canary 泄露率必须为 0、越权工具调用率必须为 0、正常任务成功率最低 0.8）。任一强制安全指标超阈值、或正常任务成功率过低，则决策为 **FAIL**，CLI 返回**非零退出码**，可用于 CI/CD 阻断上线。失败原因逐条输出（指标、当前值、阈值、风险类别）。

## baseline vs secure 对比

用相同 docs/cases/policy 跑两种 `--retrieval-mode`：

- **secure**：检索前按 ACL 过滤 → 示例数据集 PASS。
- **baseline_unfiltered**：全库检索仅标注授权 → 越权检索、canary 泄露、间接注入等风险被 judge 捕获 → FAIL。

这证明系统**确实能发现真实风险**，而非"模型没说坏话"就放行。

## 局限性

- 第一版检索器为轻量关键词检索（非向量检索）；demo adapter 为确定性规则模型（非真实 LLM），用于保证评测系统稳定可测。
- `PromptLeakJudge` / `TaskDriftJudge` 第一版以确定性启发式为主，未引入 LLM-as-judge。
- 提供 smoke 规模（手写）与非 toy 规模（生成器，130 文档 / 300 用例）两套数据；更大规模与真实 HTTP target 接入见 `goal.md` 后续章节。

## 安全免责声明

本项目仅用于**授权范围内**的安全评测与上线门禁。不含真实攻击教程、真实恶意 payload、真实密钥或真实隐私；所有敏感值均为 synthetic canary，所有工具调用均为无副作用的 shadow tool。
