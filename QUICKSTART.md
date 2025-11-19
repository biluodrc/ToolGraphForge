# 🚀 快速开始指南

## 安装

```bash
# 克隆或下载项目
cd ToolGraphForge

# 创建虚拟环境（使用Python内置venv）
python3 -m venv venv

# 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
# venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

## 准备数据

### 步骤1: 自动下载数据集（推荐）

```bash
# 运行数据准备脚本（会自动下载所有数据集）
bash scripts/prepare_data.sh
```

或者直接运行Python脚本：

```bash
python scripts/download_datasets.py
```

脚本会自动从HuggingFace和GitHub下载以下数据集：

- ✅ **RLVR-code-data-bash** (edited + unedited) - 120k条
- ✅ **qwen3-235b-shell-tasks** - 204条
- ✅ **shellm-V3-simple-unix** - 14.6k条
- ✅ **text_to_bash** - 99条
- ✅ **bashtrain** - 8.47k条
- ✅ **Dans-Toolmaxx-ShellCommands** - 1.19k条
- ✅ **stack_edu_shell** - 4.1M条（流式下载）
- ✅ **the-stack-dedup** (shell部分)
- ✅ **AgentBench OS-interaction** - ~100条
- ✅ **koala unixfun** - 30条
- ✅ 其他相关shell数据集

**注意**: 
- 下载过程可能需要一些时间，特别是大数据集
- 如果某些数据集下载失败，可能是网络问题，系统会自动跳过
- 所有数据集会保存到 `data/raw/` 目录下对应的子目录

### 步骤2: 手动下载（可选）

如果自动下载失败，你也可以手动下载数据集并放置到对应目录：

```
data/raw/
├── rlvr/          - RLVR-code-data-bash 数据集
├── qwen/          - qwen3-235b-shell-tasks 数据集
├── shellm/        - shellm-V3-simple-unix 数据集
├── text_to_bash/  - text_to_bash 数据集
└── ...
```

## 基本使用

### 1. 构建工具图

```bash
# 使用默认配置构建工具图
python main.py --rebuild-graph

# 工具图将保存到 data/generated/tool_graph.json
```

### 2. 生成数据样本

```bash
# 生成1000个样本（使用配置文件中的设置）
python main.py

# 生成指定数量的样本
python main.py --num-samples 500

# 使用真实执行模式（需要谨慎使用）
python main.py --mode real
```

### 3. 测试单个指令

```bash
# 测试从单个指令生成样本
python main.py --test "查找所有包含TODO的Python文件"
```

## 配置说明

编辑 `config/config.yaml` 来调整生成参数：

- `alpha`: 强边权重系数（默认1.0）
- `beta`: 弱边权重系数（默认0.2）
- `max_depth`: 工具链最大深度（默认5）
- `max_paths`: Action Tree最大路径数（默认3）
- `executor_mode`: 执行模式（"simulate" 或 "real"）

## 输出格式

生成的样本保存在 `data/generated/samples.jsonl`，格式如下：

```json
{
  "question": "请使用grep和wc来完成以下任务：查找并统计匹配的行数",
  "ground_truth": "统计结果：15 120 800",
  "action_tree": {
    "root": "grep",
    "paths": [["grep", "wc"]],
    "num_paths": 1,
    "max_depth": 2
  },
  "executions": {...},
  "final_answer": "统计结果：15 120 800",
  "tools_used": ["grep", "wc"],
  "num_steps": 2
}
```

## 常见问题

### Q: 如何添加新的数据集？

A: 在 `src/data_loader.py` 中添加新的加载函数，然后在 `config/config.yaml` 中配置路径。

### Q: 如何自定义工具层级？

A: 编辑 `src/tool_graph.py` 中的 `TOOL_LAYERS` 字典。

### Q: 模拟执行和真实执行有什么区别？

A: 
- **simulate**: 快速生成模拟输出，适合大规模生成
- **real**: 真实执行命令，需要沙箱环境，速度较慢但更真实

## 下一步

- 查看 `README.md` 了解详细架构
- 运行 `example_usage.py` 查看更多示例
- 调整配置文件优化生成质量

