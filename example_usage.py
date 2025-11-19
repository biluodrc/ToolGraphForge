#!/usr/bin/env python3
"""
使用示例脚本
演示如何使用数据生成系统
"""

from src.generator import DataGenerator
import yaml


def example_build_graph():
    """示例：构建工具图"""
    config = {
        'data_dir': 'data/raw',
        'datasets': {
            'multi_step_traces': {
                'rlvr': ['data/raw/rlvr/train.jsonl'],
                'qwen': ['data/raw/qwen/qwen3-235b-shell-tasks.json']
            },
            'raw_corpus': {
                'stack_edu_shell': ['data/raw/stack_edu_shell/commands.txt']
            }
        },
        'tool_graph_path': 'data/generated/tool_graph.json',
        'alpha': 1.0,
        'beta': 0.2
    }
    
    generator = DataGenerator(config)
    tool_graph = generator.build_tool_graph(force_rebuild=True)
    
    print(f"工具图节点数: {tool_graph.graph.number_of_nodes()}")
    print(f"工具图边数: {tool_graph.graph.number_of_edges()}")
    print(f"最流行的工具: {tool_graph.get_popular_tools(top_k=10)}")


def example_generate_sample():
    """示例：生成单个样本"""
    config = {
        'data_dir': 'data/raw',
        'datasets': {},
        'tool_graph_path': 'data/generated/tool_graph.json',
        'executor_mode': 'simulate',
        'max_depth': 5,
        'max_paths': 3
    }
    
    generator = DataGenerator(config)
    generator.initialize_components()
    
    # 从指令生成
    instruction = "查找所有包含TODO的Python文件并统计行数"
    sample = generator.generate_from_instruction(instruction)
    
    if sample:
        print("生成的问题:", sample['question'])
        print("生成的答案:", sample['ground_truth'])
        print("使用的工具:", sample['tools_used'])
        print("步骤数:", sample['num_steps'])


def example_generate_batch():
    """示例：批量生成样本"""
    config = {
        'data_dir': 'data/raw',
        'datasets': {
            'multi_step_traces': {
                'rlvr': ['data/raw/rlvr/train.jsonl']
            }
        },
        'tool_graph_path': 'data/generated/tool_graph.json',
        'executor_mode': 'simulate',
        'num_samples': 100,
        'output_path': 'data/generated/example_samples.jsonl'
    }
    
    generator = DataGenerator(config)
    samples = generator.generate_samples(num_samples=100)
    
    print(f"成功生成 {len(samples)} 个样本")


if __name__ == '__main__':
    print("="*50)
    print("示例1: 构建工具图")
    print("="*50)
    # example_build_graph()
    
    print("\n" + "="*50)
    print("示例2: 生成单个样本")
    print("="*50)
    # example_generate_sample()
    
    print("\n" + "="*50)
    print("示例3: 批量生成样本")
    print("="*50)
    # example_generate_batch()
    
    print("\n请取消注释相应的函数调用来运行示例")

