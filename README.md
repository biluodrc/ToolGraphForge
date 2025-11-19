# 🔥 Bash Tool-Using Agentic 数据生成系统

## 概述

本系统用于生成训练 agentic LLM 的 Tool-Using 数据集，核心特性：

- ✅ 使用真实 bash 命令作为工具
- ✅ 任务由工具图（Tool Graph）驱动
- ✅ 生成多路径 Action Tree（类 HAS/LongCat）
- ✅ 执行真实命令并收集结果
- ✅ 自动合成 grounded question + final answer
- ✅ 形成全链路 Agent 训练数据

## 项目结构

```
ToolGraphForge/
├── src/
│   ├── __init__.py
│   ├── data_loader.py          # 数据集加载模块
│   ├── tool_graph.py           # 工具图构建模块
│   ├── random_walk.py          # 随机游走生成调用链
│   ├── executor.py             # Bash执行器/模拟器
│   ├── qa_synthesizer.py       # QA合成模块
│   └── generator.py            # 主生成流程
├── config/
│   └── config.yaml              # 配置文件
├── data/
│   ├── raw/                     # 原始数据集
│   └── generated/               # 生成的数据
├── requirements.txt
├── main.py                      # 主程序入口
├── example_usage.py             # 使用示例
├── QUICKSTART.md                # 快速开始指南
└── ARCHITECTURE.md              # 架构文档
```

## 快速开始

```bash
# 1. 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 准备数据（自动下载所有数据集）
bash scripts/prepare_data.sh

# 或者直接运行下载脚本
python scripts/download_datasets.py

# 4. 构建工具图
python main.py --rebuild-graph

# 5. 生成数据样本
python main.py --num-samples 1000
```

详细使用说明请查看 [QUICKSTART.md](QUICKSTART.md)

## 三步数据生成流程

### Step 1: 构建工具图（Tool Graph Construction）

从数据集中提取工具节点和边：
- **节点**: Bash工具（grep, sed, awk, ...）
- **强边**: 来自真实trace的转换关系（权重α=1.0）
- **弱边**: 来自共现的关系（权重β=0.2）

### Step 2: 随机游走生成调用链（Random Walk）

在工具图上执行随机游走：
- 支持单路径和多路径Action Tree
- 可基于指令生成或随机生成
- 支持分支概率控制

### Step 3: 执行+合成（Execution + QA Synthesis）

执行工具链并生成QA对：
- 支持真实执行和模拟执行两种模式
- 自动从工具链推断任务描述
- 自动生成grounded question和answer

## 核心特性

### 1. 多数据源支持
- RLVR-code-data-bash
- qwen3-235b-shell-tasks
- shellm-V3-simple-unix
- text_to_bash, bashtrain
- 原始shell语料库

### 2. 智能工具图
- 层级化工具分类
- 加权边（强边+弱边）
- 支持工具频率统计

### 3. 灵活生成策略
- 单路径工具链
- 多路径Action Tree
- 基于指令生成
- 随机生成

### 4. 完整执行支持
- 模拟执行（快速）
- 真实执行（沙箱环境）
- 执行结果收集

## 输出格式

生成的样本包含：
- `question`: 自动生成的任务问题
- `ground_truth`: 最终答案
- `action_tree`: 工具调用树结构
- `executions`: 完整的执行记录
- `tools_used`: 使用的工具列表

## 文档

- [快速开始指南](QUICKSTART.md) - 快速上手教程
- [架构文档](ARCHITECTURE.md) - 详细系统架构说明

## 许可证

MIT License

