# 🏗️ 系统架构文档

## 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                    数据生成流程                              │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Step 1:     │    │  Step 2:     │    │  Step 3:     │
│  构建工具图   │───▶│  随机游走     │───▶│  执行+合成    │
└──────────────┘    └──────────────┘    └──────────────┘
```

## 核心模块

### 1. DataLoader (`src/data_loader.py`)

**职责**: 从多种数据源加载数据

**支持的数据格式**:
- RLVR-code-data-bash (JSON/JSONL)
- qwen3-235b-shell-tasks (JSON)
- shellm-V3-simple-unix (JSONL)
- text_to_bash (JSON)
- bashtrain (JSONL)
- 原始shell语料库 (TXT)

**关键方法**:
- `load_all()`: 加载所有配置的数据集
- `extract_tool_sequence()`: 从命令序列提取工具序列

### 2. ToolGraph (`src/tool_graph.py`)

**职责**: 构建和管理工具调用关系图

**核心概念**:
- **节点**: Bash工具（如grep, sed, awk）
- **边**: 工具之间的调用关系
- **强边**: 来自真实trace的转换关系（权重α）
- **弱边**: 来自共现的关系（权重β）

**工具层级**:
- Layer 1: 文件系统工具 (ls, cd, find, ...)
- Layer 2: 文本处理工具 (grep, sed, awk, ...)
- Layer 3: 执行/开发工具 (python, pytest, ...)
- Layer 4: 系统工具 (chmod, ps, ...)

**关键方法**:
- `build_from_traces()`: 从trace数据构建
- `build_from_raw_corpus()`: 从原始语料库构建
- `get_weighted_sample()`: 按权重采样下一个工具

### 3. RandomWalkGenerator (`src/random_walk.py`)

**职责**: 在工具图上执行随机游走，生成调用链/调用树

**生成策略**:
- **单路径**: 简单的工具链序列
- **多路径Action Tree**: 支持分支的工具调用树

**关键方法**:
- `generate_single_path()`: 生成单条路径
- `generate_action_tree()`: 生成多路径树
- `generate_from_instruction()`: 基于指令生成

### 4. BashExecutor (`src/executor.py`)

**职责**: 执行Bash命令（真实或模拟）

**执行模式**:
- **simulate**: 模拟执行，快速生成输出
- **real**: 真实执行，在沙箱环境中运行

**关键方法**:
- `execute_command()`: 执行单个命令
- `execute_path()`: 执行完整路径
- `execute_action_tree()`: 执行Action Tree的所有路径

### 5. QASynthesizer (`src/qa_synthesizer.py`)

**职责**: 根据工具链和执行结果生成QA对

**生成策略**:
- 从工具路径推断任务描述
- 从执行结果提取答案
- 使用模板生成自然语言问题

**关键方法**:
- `generate_question_from_path()`: 生成问题
- `generate_answer()`: 生成答案
- `synthesize_sample()`: 合成完整样本

### 6. DataGenerator (`src/generator.py`)

**职责**: 整合所有组件，实现完整生成流程

**工作流程**:
1. 加载配置
2. 构建工具图（或加载已有图）
3. 初始化组件
4. 生成样本（批量或单个）
5. 保存结果

## 数据流

```
原始数据集
    │
    ▼
DataLoader → 提取工具序列
    │
    ▼
ToolGraph → 构建工具图（节点+边+权重）
    │
    ▼
RandomWalkGenerator → 生成Action Tree
    │
    ▼
BashExecutor → 执行工具链
    │
    ▼
QASynthesizer → 生成QA对
    │
    ▼
最终样本（JSON/JSONL格式）
```

## 配置系统

配置文件: `config/config.yaml`

主要配置项:
- **数据集路径**: 指定各种数据源的位置
- **工具图参数**: alpha, beta权重系数
- **生成参数**: max_depth, max_paths, branching_prob
- **执行模式**: simulate 或 real
- **输出路径**: 生成样本的保存位置

## 输出格式

### 工具图格式
```json
{
  "nodes": ["grep", "sed", "awk", ...],
  "edges": [["grep", "sed", {"weight": 1.2}], ...],
  "tool_frequencies": {"grep": 1000, ...},
  "tool_layers": {...}
}
```

### 样本格式
```json
{
  "question": "请使用grep和wc来完成以下任务：...",
  "ground_truth": "统计结果：15 120 800",
  "action_tree": {
    "root": "grep",
    "paths": [["grep", "wc"]],
    "num_paths": 1,
    "max_depth": 2
  },
  "executions": {
    "paths": {
      "path_0": [
        {"command": "grep", "stdout": "...", "success": true},
        {"command": "wc", "stdout": "15 120 800", "success": true}
      ]
    },
    "final_results": {...}
  },
  "final_answer": "统计结果：15 120 800",
  "tools_used": ["grep", "wc"],
  "num_steps": 2
}
```

## 扩展点

### 添加新数据集
1. 在 `DataLoader` 中添加新的加载函数
2. 在配置文件中添加数据路径

### 添加新工具
1. 在 `ToolGraph.TOOL_LAYERS` 中添加工具
2. 在 `BashExecutor` 中添加模拟执行逻辑（如需要）

### 自定义生成策略
1. 继承 `RandomWalkGenerator` 实现新的游走策略
2. 继承 `QASynthesizer` 实现新的QA生成逻辑

## 性能考虑

- **工具图构建**: 一次性操作，可缓存
- **随机游走**: 轻量级操作，快速生成
- **执行**: simulate模式快速，real模式较慢
- **批量生成**: 支持并行化扩展（未来）

## 安全考虑

- **真实执行模式**: 使用沙箱目录，避免影响系统
- **命令超时**: 30秒超时限制
- **输入验证**: 对命令进行基本验证（可扩展）

