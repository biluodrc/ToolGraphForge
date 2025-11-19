#!/bin/bash
# 数据准备脚本
# 用于创建目录结构和自动下载数据集

echo "📁 创建数据目录结构..."

# 创建主目录
mkdir -p data/raw
mkdir -p data/generated

# 创建各数据集子目录
mkdir -p data/raw/rlvr
mkdir -p data/raw/qwen
mkdir -p data/raw/shellm
mkdir -p data/raw/text_to_bash
mkdir -p data/raw/bashtrain
mkdir -p data/raw/toolmaxx
mkdir -p data/raw/stack_edu_shell
mkdir -p data/raw/the_stack
mkdir -p data/raw/shell_alpaca
mkdir -p data/raw/shell_dataset
mkdir -p data/raw/agentbench
mkdir -p data/raw/koala

echo "✅ 目录结构创建完成！"
echo ""
echo "📥 开始自动下载数据集..."
echo ""

# 检查是否在虚拟环境中
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  建议先激活虚拟环境: source venv/bin/activate"
    echo ""
fi

# 运行Python下载脚本
python3 scripts/download_datasets.py

echo ""
echo "✅ 数据准备完成！"

